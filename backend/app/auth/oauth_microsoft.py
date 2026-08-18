"""
Real (if unexercised) Microsoft Entra ID (Azure AD) OIDC implementation using
plain httpx calls. Requires MICROSOFT_CLIENT_ID / MICROSOFT_CLIENT_SECRET /
MICROSOFT_REDIRECT_URI, all empty by default in this demo pass.
"""
from typing import Optional

import httpx

from app.auth.base import OAuthProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _authorize_endpoint() -> str:
    return f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}/oauth2/v2.0/authorize"


def _token_endpoint() -> str:
    return f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}/oauth2/v2.0/token"


GRAPH_USERINFO_ENDPOINT = "https://graph.microsoft.com/oidc/userinfo"


class MicrosoftOAuthProvider(OAuthProvider):
    def __init__(self) -> None:
        if not (settings.MICROSOFT_CLIENT_ID and settings.MICROSOFT_CLIENT_SECRET):
            raise RuntimeError("Microsoft OAuth is not configured (missing client id/secret).")

    def get_authorize_url(self, state: Optional[str] = None) -> str:
        params = {
            "client_id": settings.MICROSOFT_CLIENT_ID,
            "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
            "response_type": "code",
            "response_mode": "query",
            "scope": "openid email profile",
        }
        if state:
            params["state"] = state
        return f"{_authorize_endpoint()}?{httpx.QueryParams(params)}"

    def handle_callback(self, code: str) -> dict:
        try:
            with httpx.Client(timeout=10.0) as client:
                token_response = client.post(
                    _token_endpoint(),
                    data={
                        "code": code,
                        "client_id": settings.MICROSOFT_CLIENT_ID,
                        "client_secret": settings.MICROSOFT_CLIENT_SECRET,
                        "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
                        "grant_type": "authorization_code",
                        "scope": "openid email profile",
                    },
                )
                token_response.raise_for_status()
                access_token = token_response.json()["access_token"]

                userinfo_response = client.get(
                    GRAPH_USERINFO_ENDPOINT, headers={"Authorization": f"Bearer {access_token}"}
                )
                userinfo_response.raise_for_status()
                userinfo = userinfo_response.json()
        except httpx.HTTPError:
            logger.exception("Microsoft OAuth callback exchange failed.")
            raise

        return {
            "external_id": userinfo.get("sub"),
            "email": userinfo.get("email") or userinfo.get("preferred_username"),
            "name": userinfo.get("name") or userinfo.get("email"),
        }
