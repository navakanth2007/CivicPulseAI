from app.auth.base import OAuthProvider
from app.core.config import settings
from app.core.exceptions import BadRequestError

SUPPORTED_PROVIDERS = ("google", "microsoft")


def get_oauth_provider(provider_name: str) -> OAuthProvider:
    """
    AUTH_PROVIDER=mock (the default) always returns the mock fixture-identity
    provider regardless of which {provider} path segment was requested --
    that's what lets the whole login flow work with zero credentials. Set
    AUTH_PROVIDER=azure to use the real Google/Microsoft OIDC implementations
    selected by `provider_name`.
    """
    provider_name = (provider_name or "").lower()

    if settings.AUTH_PROVIDER != "azure":
        from app.auth.oauth_mock import MockOAuthProvider

        return MockOAuthProvider(provider_name or "mock")

    if provider_name == "google":
        from app.auth.oauth_google import GoogleOAuthProvider

        return GoogleOAuthProvider()
    if provider_name == "microsoft":
        from app.auth.oauth_microsoft import MicrosoftOAuthProvider

        return MicrosoftOAuthProvider()

    raise BadRequestError(f"Unsupported OAuth provider: {provider_name!r}. Supported: {SUPPORTED_PROVIDERS}")
