from functools import lru_cache

from app.core.config import settings
from app.core.logging import get_logger
from app.storage.base import BlobStorageProvider

logger = get_logger(__name__)


@lru_cache
def get_storage_provider() -> BlobStorageProvider:
    if settings.STORAGE_PROVIDER == "azure":
        try:
            from app.storage.blob_azure import AzureBlobStorageProvider

            return AzureBlobStorageProvider()
        except Exception:  # pragma: no cover - defensive, azure SDK/creds may be absent
            logger.exception("Failed to initialize Azure blob storage, falling back to mock.")
    from app.storage.blob_mock import MockBlobStorageProvider

    return MockBlobStorageProvider()
