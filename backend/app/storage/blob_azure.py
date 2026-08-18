"""
Real (if unexercised) Azure Blob Storage implementation. Requires
AZURE_STORAGE_CONNECTION_STRING (empty by default in this demo pass).
"""
import uuid
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.storage.base import BlobStorageProvider

logger = get_logger(__name__)


class AzureBlobStorageProvider(BlobStorageProvider):
    def __init__(self) -> None:
        if not settings.AZURE_STORAGE_CONNECTION_STRING:
            raise RuntimeError("Azure Blob Storage is not configured (missing connection string).")
        from azure.storage.blob import BlobServiceClient, ContentSettings  # local import: optional dependency

        self._content_settings_cls = ContentSettings
        self._client = BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)

    def _get_or_create_container(self, container: str):
        container_client = self._client.get_container_client(container)
        try:
            container_client.create_container()
        except Exception:
            pass  # already exists
        return container_client

    def upload(self, container: str, filename: str, data: bytes, content_type: Optional[str] = None) -> str:
        container_client = self._get_or_create_container(container)
        blob_name = f"{uuid.uuid4().hex}_{filename}"
        try:
            content_settings = self._content_settings_cls(content_type=content_type) if content_type else None
            container_client.upload_blob(name=blob_name, data=data, overwrite=True, content_settings=content_settings)
            blob_client = container_client.get_blob_client(blob_name)
            return blob_client.url
        except Exception:
            logger.exception("Azure Blob upload failed.")
            raise
