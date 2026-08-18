"""
Mock OAuth provider: simulates "the user picked account #N" from a fixed set
of demo fixture identities, keyed by the `code` the frontend passes back
(instead of a real provider consent screen + authorization code exchange).
Works with zero external dependencies or credentials.
"""
from typing import Optional

from app.auth.base import OAuthProvider

FIXTURE_IDENTITIES: dict[str, dict] = {
    "1": {"external_id": "mock-oauth-1", "email": "asha.verma@example.com", "name": "Asha Verma"},
    "2": {"external_id": "mock-oauth-2", "email": "rahul.singh@example.com", "name": "Rahul Singh"},
    "3": {"external_id": "mock-oauth-3", "email": "fatima.khan@example.com", "name": "Fatima Khan"},
    "4": {"external_id": "mock-oauth-4", "email": "david.thomas@example.com", "name": "David Thomas"},
}

DEFAULT_FIXTURE_CODE = "1"


class MockOAuthProvider(OAuthProvider):
    def __init__(self, provider_name: str = "mock") -> None:
        self._provider_name = provider_name

    def get_authorize_url(self, state: Optional[str] = None) -> str:
        # There is no real consent screen in mock mode. The frontend is
        # expected to show its own "choose a demo account" picker (using
        # list_fixtures()) and then call the callback endpoint directly with
        # `code` set to the chosen fixture's key.
        state_part = f"&state={state}" if state else ""
        return f"/api/v1/auth/oauth/{self._provider_name}/callback?code={DEFAULT_FIXTURE_CODE}{state_part}"

    def handle_callback(self, code: str) -> dict:
        fixture = FIXTURE_IDENTITIES.get((code or "").strip(), FIXTURE_IDENTITIES[DEFAULT_FIXTURE_CODE])
        return dict(fixture)

    @staticmethod
    def list_fixtures() -> list[dict]:
        return [{"code": code, **identity} for code, identity in FIXTURE_IDENTITIES.items()]
