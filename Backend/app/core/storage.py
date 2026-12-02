import uuid
from pathlib import Path
from typing import Tuple
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings
from app.core.supabase_client import get_supabase_admin_client

settings = get_settings()

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".mov", ".webm", ".mp3", ".wav", ".m4a"}
MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB


def save_upload_file(file: UploadFile, subfolder: str = "incidents") -> Tuple[str, str, int]:
    """
    Validate and store an uploaded file.
    Uses private Supabase Storage bucket when STORAGE_BACKEND=supabase and configured;
    otherwise stores in local object storage directory.
    """
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    content = file.file.read()
    size_bytes = len(content)
    if size_bytes == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if size_bytes > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 20 MB limit.",
        )

    mime_type = file.content_type or "application/octet-stream"
    safe_name = f"{uuid.uuid4().hex}{ext}"

    if settings.STORAGE_BACKEND.lower() == "supabase":
        supa = get_supabase_admin_client()
        if supa:
            object_path = f"{subfolder}/{safe_name}"
            supa.storage.from_(settings.SUPABASE_STORAGE_BUCKET).upload(
                object_path,
                content,
                file_options={"content-type": mime_type},
            )
            return f"supabase://{settings.SUPABASE_STORAGE_BUCKET}/{object_path}", mime_type, size_bytes

    target_dir = Path(settings.UPLOAD_DIR) / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / safe_name
    target_path.write_bytes(content)

    relative_url = f"/uploads/{subfolder}/{safe_name}"
    return relative_url, mime_type, size_bytes


def resolve_signed_media_url(stored_url: str, expires_in: int = 3600) -> str:
    """Converts private supabase://bucket/path references into short-lived signed URLs."""
    if stored_url.startswith("supabase://"):
        supa = get_supabase_admin_client()
        if supa:
            without_scheme = stored_url[len("supabase://"):]
            bucket, _, obj_path = without_scheme.partition("/")
            res = supa.storage.from_(bucket).create_signed_url(obj_path, expires_in)
            if isinstance(res, dict) and res.get("signedURL"):
                return res["signedURL"]
    return stored_url
