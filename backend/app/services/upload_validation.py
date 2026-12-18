"""Prescription upload checks, following the OWASP File Upload Cheat Sheet:
size limit, real file type from the first bytes (not the browser's content type),
random file name, stored outside the public web folder."""
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

SIGNATURES: dict[bytes, tuple[str, str]] = {
    b"%PDF-": ("application/pdf", ".pdf"),
    b"\x89PNG\r\n\x1a\n": ("image/png", ".png"),
}


async def validate_prescription(file: UploadFile) -> tuple[bytes, str, str]:
    """Return (data, mime_type, extension) or raise 413/415."""
    max_size = get_settings().max_upload_bytes
    data = await file.read(max_size + 1)
    if len(data) > max_size:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File is larger than 5 MB")
    if not data:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "File is empty")
    for magic, (mime, ext) in SIGNATURES.items():
        if data.startswith(magic):
            return data, mime, ext
    raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF or PNG files are accepted")


def store_file(data: bytes, extension: str) -> str:
    """Save under a random name and return the path."""
    folder = Path(get_settings().upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}{extension}"
    path.write_bytes(data)
    return str(path)
