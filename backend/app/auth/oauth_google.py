"""
Real (if unexercised) Google OIDC implementation using plain httpx calls
against Google's well-known endpoints. Requires GOOGLE_CLIENT_ID /
GOOGLE_CLIENT_SECRET / GOOGLE_REDIRECT_URI, all empty by default in this
demo pass.
"""
from typing import Optional

import httpx

from app.auth.base import OAuthProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

GOOGLE_AUTHORIZE_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo"


class GoogleOAuthProvider(OAuthProvider):
    def __init__(self) -> None:
        if not (settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET):
            raise RuntimeError("Google OAuth is not configured (missing client id/secret).")

    def get_authorize_url(self, state: Optional[str] = None) -> str:
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline",
            "prompt": "select_account",
        }
        if state:
            params["state"] = state
        return f"{GOOGLE_AUTHORIZE_ENDPOINT}?{httpx.QueryParams(params)}"

    def handle_callback(self, code: str) -> dict:
        try:
            with httpx.Client(timeout=10.0) as client:
                token_response = client.post(
                    GOOGLE_TOKEN_ENDPOINT,
                    data={
                        "code": code,
                        "client_id": settings.GOOGLE_CLIENT_ID,
                        "client_secret": settings.GOOGLE_CLIENT_SECRET,
                        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                        "grant_type": "authorization_code",
                    },
                )
                token_response.raise_for_status()
                access_token = token_response.json()["access_token"]

                userinfo_response = client.get(
                    GOOGLE_USERINFO_ENDPOINT, headers={"Authorization": f"Bearer {access_token}"}
                )
                userinfo_response.raise_for_status()
                userinfo = userinfo_response.json()
        except httpx.HTTPError:
            logger.exception("Google OAuth callback exchange failed.")
            raise

        return {
            "external_id": userinfo["sub"],
            "email": userinfo.get("email"),
            "name": userinfo.get("name") or userinfo.get("email"),
        }
