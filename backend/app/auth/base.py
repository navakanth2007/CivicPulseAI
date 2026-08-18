"""
Common interface for every OAuth/OIDC identity provider. `handle_callback`
must return a plain dict with exactly these keys: external_id, email, name.
"""
from abc import ABC, abstractmethod
from typing import Optional


class OAuthProvider(ABC):
    @abstractmethod
    def get_authorize_url(self, state: Optional[str] = None) -> str:
        ...

    @abstractmethod
    def handle_callback(self, code: str) -> dict:
        ...
