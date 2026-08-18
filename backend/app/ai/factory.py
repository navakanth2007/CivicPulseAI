"""
Single place that turns `.env` provider selections into concrete instances.
Azure-specific modules are imported lazily (only when actually selected) so
that running entirely in `mock` mode never requires any Azure SDK to be
installed.
"""
from functools import lru_cache

from app.ai.base import EmbeddingProvider, LLMProvider, SpeechProvider, VisionProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache
def get_llm_provider() -> LLMProvider:
    if settings.LLM_PROVIDER == "azure":
        try:
            from app.ai.complaint_analyzer import AzureComplaintAnalyzer

            return AzureComplaintAnalyzer()
        except Exception:  # pragma: no cover - defensive, azure SDK/creds may be absent
            logger.exception("Failed to initialize Azure LLM provider, falling back to mock.")
    from app.ai.complaint_analyzer import MockComplaintAnalyzer

    return MockComplaintAnalyzer()


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    if settings.EMBEDDING_PROVIDER == "azure":
        try:
            from app.ai.embeddings_azure import AzureEmbeddingProvider

            return AzureEmbeddingProvider()
        except Exception:  # pragma: no cover
            logger.exception("Failed to initialize Azure embedding provider, falling back to mock.")
    from app.ai.embeddings_mock import MockEmbeddingProvider

    return MockEmbeddingProvider()


@lru_cache
def get_speech_provider() -> SpeechProvider:
    if settings.SPEECH_PROVIDER == "azure":
        try:
            from app.ai.speech_azure import AzureSpeechProvider

            return AzureSpeechProvider()
        except Exception:  # pragma: no cover
            logger.exception("Failed to initialize Azure speech provider, falling back to mock.")
    from app.ai.speech_mock import MockSpeechProvider

    return MockSpeechProvider()


@lru_cache
def get_vision_provider() -> VisionProvider:
    if settings.VISION_PROVIDER == "azure":
        try:
            from app.ai.resolution_verifier import AzureVisionProvider

            return AzureVisionProvider()
        except Exception:  # pragma: no cover
            logger.exception("Failed to initialize Azure vision provider, falling back to mock.")
    from app.ai.resolution_verifier import MockVisionProvider

    return MockVisionProvider()
