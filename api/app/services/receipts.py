import os

from PIL import Image, ImageOps

THUMBNAIL_SIZE = (320, 320)


def thumbnail_path(path: str) -> str:
    root, ext = os.path.splitext(path)
    return f"{root}_thumb{ext}"


def make_thumbnail(path: str) -> str:
    """Write a small preview next to the original and return its path."""
    thumb = thumbnail_path(path)
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        image.thumbnail(THUMBNAIL_SIZE)
        image.save(thumb)
    return thumb
