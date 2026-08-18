"""
Real (if unexercised) Azure OpenAI embeddings implementation. Requires
AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_API_KEY / AZURE_OPENAI_EMBEDDING_DEPLOYMENT.
"""
from app.ai.base import EmbeddingProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AzureEmbeddingProvider(EmbeddingProvider):
    def __init__(self) -> None:
        if not (
            settings.AZURE_OPENAI_ENDPOINT
            and settings.AZURE_OPENAI_API_KEY
            and settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT
        ):
            raise RuntimeError("Azure OpenAI embeddings are not configured (missing endpoint/key/deployment).")
        from openai import AzureOpenAI  # local import: optional dependency

        self._client = AzureOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
        )
        self._deployment = settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT

    def embed(self, text: str) -> list[float]:
        try:
            response = self._client.embeddings.create(model=self._deployment, input=text or "")
            vector = response.data[0].embedding
        except Exception:
            logger.exception("Azure OpenAI embedding call failed.")
            raise
        if len(vector) != self.DIMENSIONS:
            raise RuntimeError(
                f"Azure embedding deployment returned {len(vector)} dims, expected {self.DIMENSIONS}."
            )
        return list(vector)
