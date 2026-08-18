"""
Local-disk "blob storage". Saves uploads under
backend/{STORAGE_LOCAL_DIR}/{container}/{uuid}_{filename} and returns a URL
path that app.main mounts as static files at /media.
"""
import re
import uuid
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.storage.base import BlobStorageProvider

# backend/
_BACKEND_ROOT = Path(__file__).resolve().parents[2]

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _sanitize_filename(filename: str) -> str:
    filename = filename.strip().replace("\\", "_").replace("/", "_")
    filename = _SAFE_NAME_RE.sub("_", filename)
    return filename or "file"


class MockBlobStorageProvider(BlobStorageProvider):
    def __init__(self) -> None:
        self._base_dir = _BACKEND_ROOT / settings.STORAGE_LOCAL_DIR
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def upload(self, container: str, filename: str, data: bytes, content_type: Optional[str] = None) -> str:
        container = _sanitize_filename(container)
        safe_name = _sanitize_filename(filename)
        stored_name = f"{uuid.uuid4().hex}_{safe_name}"

        container_dir = self._base_dir / container
        container_dir.mkdir(parents=True, exist_ok=True)

        target_path = container_dir / stored_name
        target_path.write_bytes(data)

        media_prefix = settings.MEDIA_URL_PREFIX.rstrip("/")
        return f"{media_prefix}/{container}/{stored_name}"
