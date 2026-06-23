"""
TripoSR reconstruction pipeline wrapper.

TripoSR (https://github.com/VAST-AI-Research/TripoSR) is a fast
feed-forward single-image-to-3D model. This module wraps the model
loading + inference + mesh export in a way that:

  - Runs entirely on CPU (no CUDA required) — set device="cpu".
  - Lazily loads the model once into a module-level singleton, so
    repeated requests (e.g. from a Django dev server) don't reload
    multi-GB weights every time.
  - Downloads weights automatically via huggingface_hub on first run
    (cached under AI_ENGINE['MODEL_CACHE_DIR']).
  - Exports the resulting mesh to both .glb (for <model-viewer> in the
    browser) and .obj (for download / use in other 3D software).

NOTE: TripoSR's official repo ships its model code as a small Python
package (`tsr`). For this project we vendor a minimal compatible
loader using `huggingface_hub` + the published `tsr` package install.
If you haven't installed the `tsr` package, run:

    pip install git+https://github.com/VAST-AI-Research/TripoSR.git

This wrapper degrades gracefully: if `tsr` isn't importable, it raises
a clear RuntimeError instructing the user how to install it, rather
than crashing with an obscure ImportError deep in a worker thread.
"""

from __future__ import annotations

import os
from pathlib import Path

from django.conf import settings

_MODEL = None


class ReconstructionError(RuntimeError):
    pass


def _get_model():
    """
    Lazily load and cache the TripoSR model on CPU.
    """
    global _MODEL
    if _MODEL is not None:
        return _MODEL

    try:
        import torch
        from tsr.system import TSR
    except ImportError as exc:
        raise ReconstructionError(
            "The TripoSR package ('tsr') is not installed.\n"
            "Install it with:\n"
            "  pip install git+https://github.com/VAST-AI-Research/TripoSR.git\n"
            "Then re-run this command."
        ) from exc

    cache_dir = Path(settings.AI_ENGINE["MODEL_CACHE_DIR"])
    cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HOME", str(cache_dir))

    device = settings.AI_ENGINE.get("DEVICE", "cpu")

    model = TSR.from_pretrained(
        "stabilityai/TripoSR",
        config_name="config.yaml",
        weight_name="model.ckpt",
    )
    model.renderer.set_chunk_size(8192)
    model.to(device)

    _MODEL = model
    return _MODEL


def download_weights():
    """
    Convenience function used by `manage.py download_models` to
    pre-fetch TripoSR weights before the first user request, so the
    first upload doesn't time out waiting for a multi-GB download.
    """
    _get_model()
    return "TripoSR weights downloaded and cached."


def image_to_3d(image_path: str, output_dir: str, basename: str = "model") -> dict:
    """
    Run the full single-image -> 3D pipeline on a (background-removed)
    product image.

    Args:
        image_path: path to an RGBA/RGB PNG, ideally background-removed
                    and roughly centered (see ai_engine.background_removal).
        output_dir: directory to write the exported mesh files into.
        basename: filename stem for outputs (e.g. "model" -> model.glb,
                  model.obj).

    Returns:
        dict with keys "glb_path" and "obj_path" (absolute paths).
    """
    import torch
    from PIL import Image

    model = _get_model()
    device = settings.AI_ENGINE.get("DEVICE", "cpu")
    mc_resolution = settings.AI_ENGINE.get("MC_RESOLUTION", 128)

    image = Image.open(image_path).convert("RGB")

    with torch.no_grad():
        scene_codes = model([image], device=device)
        meshes = model.extract_mesh(scene_codes, has_vertex_color=True, resolution=mc_resolution)

    mesh = meshes[0]

    output_dir_path = Path(output_dir)
    output_dir_path.mkdir(parents=True, exist_ok=True)

    glb_path = output_dir_path / f"{basename}.glb"
    obj_path = output_dir_path / f"{basename}.obj"

    # trimesh export handles both .glb and .obj from the same mesh object
    mesh.export(str(glb_path))
    mesh.export(str(obj_path))

    return {"glb_path": str(glb_path), "obj_path": str(obj_path)}
