"""
Blob storage abstraction. `upload` always returns a URL string the frontend
can load an <img>/<a> from -- for the mock provider that's a local
`/media/...` path served as a static mount by app.main; for the Azure
provider it's the blob's real https URL.
"""
from abc import ABC, abstractmethod
from typing import Optional


class BlobStorageProvider(ABC):
    @abstractmethod
    def upload(self, container: str, filename: str, data: bytes, content_type: Optional[str] = None) -> str:
        ...
