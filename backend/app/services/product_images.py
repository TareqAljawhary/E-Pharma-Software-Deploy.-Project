"""Product photos uploaded by the admin.

Same safety rules as prescriptions (OWASP File Upload Cheat Sheet): size limit, the real file
type is read from the first bytes (the file name and the browser's content type are ignored),
and the file is saved under a new random name. Only JPEG, PNG and WebP are accepted: SVG is
refused on purpose because an SVG can contain JavaScript.
"""
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

MEDIA_PREFIX = "/media/products/"


def image_dir() -> Path:
    folder = Path(get_settings().product_image_dir)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _detect(data: bytes) -> str | None:
    """Return the file extension for a supported image, or None."""
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


async def validate_image(file: UploadFile) -> tuple[bytes, str]:
    """Return (data, extension) or raise 413/415."""
    max_size = get_settings().max_image_bytes
    data = await file.read(max_size + 1)
    if len(data) > max_size:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "The photo is larger than 5 MB")
    if not data:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "The file is empty")
    ext = _detect(data)
    if ext is None:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            "Only JPG, PNG or WebP photos are accepted")
    return data, ext


def save_image(data: bytes, extension: str) -> str:
    """Save under a random name and return the public address, e.g. /media/products/ab12....jpg"""
    name = f"{uuid.uuid4().hex}{extension}"
    (image_dir() / name).write_bytes(data)
    return MEDIA_PREFIX + name


def delete_uploaded_image(url: str | None) -> None:
    """Delete a photo file we stored earlier. Addresses we did not create (the 15 built-in
    photos in the frontend, or a web address) are left alone."""
    if not url or not url.startswith(MEDIA_PREFIX):
        return
    name = url[len(MEDIA_PREFIX):]
    # Only a plain file name we generated: no folders, no "..".
    if "/" in name or "\\" in name or name.startswith("."):
        return
    path = image_dir() / name
    if path.is_file():
        path.unlink()
