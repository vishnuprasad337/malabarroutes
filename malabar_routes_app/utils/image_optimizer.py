import io
import os

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_DIMENSION = 1920
TARGET_KB = 200
MIN_QUALITY = 40
MAX_QUALITY = 85
WEBP_METHOD = 4  # 4 is much faster and lighter than 6, with almost the same quality

# width in px -> target size in KB
VARIANTS = {480: 60, 900: 120}


def _encode(img, quality):
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=quality, method=WEBP_METHOD)
    return buf


def convert_to_webp(file_obj, original_name, target_kb=TARGET_KB, max_dimension=MAX_DIMENSION):
    """Return a ContentFile (.webp) from any image, kept under target_kb."""
    file_obj.seek(0)
    img = Image.open(file_obj)
    # JPEG only: decode at a reduced size to save RAM (ignored for other formats)
    img.draft("RGB", (max_dimension * 2, max_dimension * 2))
    img = ImageOps.exif_transpose(img)

    has_alpha = img.mode in ("RGBA", "LA") or (
        img.mode == "P" and "transparency" in img.info
    )
    img = img.convert("RGBA" if has_alpha else "RGB")
    img.thumbnail((max_dimension, max_dimension), Image.LANCZOS)

    target = target_kb * 1024
    min_side = min(400, max_dimension // 2)

    while True:
        # Binary search for the highest quality that fits the target
        # (about 6 encodes instead of 10+ per size step)
        lo, hi, best = MIN_QUALITY, MAX_QUALITY, None
        while lo <= hi:
            mid = (lo + hi) // 2
            buf = _encode(img, mid)
            if buf.tell() <= target:
                best = buf
                lo = mid + 1
            else:
                hi = mid - 1

        if best is not None:
            buf = best
            break

        # Even the lowest quality is too big: stop if already small, else shrink
        if min(img.size) <= min_side:
            buf = _encode(img, MIN_QUALITY)
            break
        w, h = img.size
        img = img.resize((int(w * 0.8), int(h * 0.8)), Image.LANCZOS)

    base = os.path.splitext(os.path.basename(original_name))[0]
    return ContentFile(buf.getvalue(), name=f"{base}.webp")


def variant_name(name, width):
    root, _ = os.path.splitext(name)
    return f"{root}_{width}.webp"


def generate_variants(field_file):
    """Create the small versions next to the main image (skips existing ones)."""
    storage = field_file.storage
    for width, kb in VARIANTS.items():
        name = variant_name(field_file.name, width)
        if storage.exists(name):
            continue
        with storage.open(field_file.name) as src:
            webp = convert_to_webp(src, name, kb, width)
        storage.save(name, webp)


def delete_variants(field_file):
    for width in VARIANTS:
        name = variant_name(field_file.name, width)
        if field_file.storage.exists(name):
            field_file.storage.delete(name)