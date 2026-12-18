"""Pharmacist proof documents (diploma, pharmacy licence). Same checks as prescriptions:
size limit, real type from the first bytes, random file name, private folder."""
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

MAX_DOCUMENTS = 6
SIGNATURES = {
    b"%PDF-": ("application/pdf", ".pdf"),
    b"\x89PNG\r\n\x1a\n": ("image/png", ".png"),
    b"\xff\xd8\xff": ("image/jpeg", ".jpg"),
}


async def validate_document(file: UploadFile) -> tuple[bytes, str, str]:
    max_size = get_settings().max_upload_bytes
    data = await file.read(max_size + 1)
    if len(data) > max_size:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "A document is larger than 5 MB")
    if not data:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "A document is empty")
    for magic, (mime, ext) in SIGNATURES.items():
        if data.startswith(magic):
            return data, mime, ext
    raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Documents must be PDF, PNG or JPG files")


def store_document(data: bytes, ext: str) -> str:
    folder = Path(get_settings().document_dir)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(data)
    return str(path)


def safe_name(name: str | None) -> str:
    base = Path(name or "document").name
    return base[:200] or "document"
