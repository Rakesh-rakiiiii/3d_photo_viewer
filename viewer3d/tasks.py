"""
Background job runner for "photo -> 3D model" jobs.

Uses a simple daemon thread per job — no Celery/Redis required, which
keeps local Windows setup minimal. For production / multi-user
deployments, swap `run_reconstruction_job` calls for a Celery task
(stubs for this are noted in requirements.txt and README.md).
"""

from __future__ import annotations

import threading
import traceback
from pathlib import Path

from django.core.files import File
from django.conf import settings

from .models import ProductModel


def start_reconstruction_job(product_model_id):
    """
    Kick off background processing for the given ProductModel id.
    Returns immediately; the job updates `status` as it progresses.
    """
    thread = threading.Thread(
        target=_run_job, args=(product_model_id,), daemon=True
    )
    thread.start()


def _run_job(product_model_id):
    from ai_engine import background_removal, reconstruct

    try:
        product = ProductModel.objects.get(id=product_model_id)
    except ProductModel.DoesNotExist:
        return

    try:
        product.status = "processing"
        product.save(update_fields=["status", "updated_at"])

        media_root = Path(settings.MEDIA_ROOT)
        job_dir = media_root / "uploads" / "cleaned"
        job_dir.mkdir(parents=True, exist_ok=True)

        source_path = product.source_image.path
        cleaned_rgba_path = job_dir / f"{product.id}_rgba.png"
        resized_rgba_path = job_dir / f"{product.id}_resized.png"
        cleaned_rgb_path = job_dir / f"{product.id}_rgb.png"

        # 1. Remove background
        background_removal.remove_background(source_path, str(cleaned_rgba_path))

        # 2. Crop to the object's bounding box and re-center it on a
        #    square canvas (TripoSR's expected input layout). This step
        #    is important for reconstruction quality / depth.
        background_removal.resize_foreground(
            str(cleaned_rgba_path),
            str(resized_rgba_path),
            ratio=settings.AI_ENGINE.get("FOREGROUND_RATIO", 0.85),
        )

        background_removal.composite_on_white(str(resized_rgba_path), str(cleaned_rgb_path))

        with open(cleaned_rgb_path, "rb") as f:
            product.cleaned_image.save(
                f"{product.id}_cleaned.png", File(f), save=False
            )

        # 3. Run TripoSR reconstruction
        models_dir = media_root / "models"
        result = reconstruct.image_to_3d(
            str(cleaned_rgb_path), str(models_dir), basename=str(product.id)
        )

        with open(result["glb_path"], "rb") as f:
            product.glb_file.save(f"{product.id}.glb", File(f), save=False)

        with open(result["obj_path"], "rb") as f:
            product.obj_file.save(f"{product.id}.obj", File(f), save=False)

        product.status = "done"
        product.save()

    except Exception as exc:  # noqa: BLE001
        product.status = "failed"
        product.error_message = f"{exc}\n\n{traceback.format_exc()}"
        product.save(update_fields=["status", "error_message", "updated_at"])