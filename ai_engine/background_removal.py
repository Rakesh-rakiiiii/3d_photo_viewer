"""
Background removal wrapper.

Uses `rembg` (ONNX-based, CPU-friendly) to strip the background from a
product photo before it's fed into the 3D reconstruction model. This
single step dramatically improves TripoSR mesh quality, since the model
expects a clean, centered, isolated subject (typically on a uniform
background).
"""

from __future__ import annotations

import io

from PIL import Image


_SESSION = None


def _get_session():
    """
    Lazily create and cache the rembg session (loads the ONNX model
    into memory on first use only).
    """
    global _SESSION
    if _SESSION is None:
        from rembg import new_session

        # "u2net" is the default general-purpose model; "isnet-general-use"
        # also works well for products and is sometimes more accurate.
        _SESSION = new_session(model_name="u2net")
    return _SESSION


def remove_background(input_path: str, output_path: str) -> str:
    """
    Remove the background from the image at `input_path` and save the
    result (RGBA PNG with transparent background) to `output_path`.

    Returns the output_path for convenience.
    """
    from rembg import remove

    with open(input_path, "rb") as f:
        input_bytes = f.read()

    session = _get_session()
    output_bytes = remove(input_bytes, session=session)

    image = Image.open(io.BytesIO(output_bytes)).convert("RGBA")
    image.save(output_path)
    return output_path


def composite_on_white(rgba_path: str, output_path: str) -> str:
    """
    Some downstream tools expect an RGB image (no alpha channel).
    Composite the transparent-background RGBA image onto a plain white
    background and save as RGB.
    """
    image = Image.open(rgba_path).convert("RGBA")
    background = Image.new("RGBA", image.size, (255, 255, 255, 255))
    composited = Image.alpha_composite(background, image).convert("RGBA")
    composited = composited.convert("RGB")
    composited.save(output_path)
    return output_path


def resize_foreground(rgba_path: str, output_path: str, ratio: float = 0.85, target_size: int = 512) -> str:
    """
    Crop to the foreground object's bounding box, place it centered on a
    square canvas so the object occupies `ratio` of the canvas, then
    resize the whole canvas down to `target_size` x `target_size`.

    This matches TripoSR's official preprocessing (see their run.py /
    resize_foreground helper). Two things matter here:

    1. Centering/padding the object on a square canvas helps the model
       judge the object's true scale/proportions (fixes "flat /
       cardboard cutout" reconstructions).
    2. The final resize to a fixed small size (512x512) is IMPORTANT for
       speed: without it, a large phone-camera photo (e.g. 3000x4000)
       gets passed almost as-is into the model's image encoder, and
       inference time blows up (minutes instead of tens of seconds).
    """
    image = Image.open(rgba_path).convert("RGBA")
    alpha = image.split()[-1]

    bbox = alpha.getbbox()
    if bbox is None:
        # Fully transparent image (background removal failed) - just
        # resize the original down and return it.
        image = image.resize((target_size, target_size), Image.LANCZOS)
        image.save(output_path)
        return output_path

    # Crop to the tight bounding box of the visible object.
    cropped = image.crop(bbox)

    cw, ch = cropped.size
    side = max(cw, ch)

    # Canvas size so that the object occupies `ratio` of it.
    canvas_size = int(round(side / ratio))

    canvas = Image.new("RGBA", (canvas_size, canvas_size), (255, 255, 255, 0))
    paste_x = (canvas_size - cw) // 2
    paste_y = (canvas_size - ch) // 2
    canvas.paste(cropped, (paste_x, paste_y), cropped)

    # Resize down to the model's expected input size.
    canvas = canvas.resize((target_size, target_size), Image.LANCZOS)

    canvas.save(output_path)
    return output_path 