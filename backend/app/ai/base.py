"""
Abstract base classes for every AI capability CivicPulse uses. Every
capability has exactly two implementations selectable via a `.env` var:
a `mock` implementation that works with zero external dependencies, and an
`azure` implementation that calls a real Azure SDK/endpoint (unexercised
until real credentials are supplied).

Callers should obtain instances via app.ai.factory, never by importing a
concrete class directly, so the provider can be swapped purely by config.
"""
from abc import ABC, abstractmethod
from typing import Any, Optional, TypedDict


class DepartmentHint(TypedDict, total=False):
    id: str
    name: str
    code: str
    keywords: list[str]
    default_sla_hours: int


class CategoryHint(TypedDict, total=False):
    id: str
    name: str
    department_id: Optional[str]
    keywords: list[str]


class ClassificationResult(TypedDict, total=False):
    category_id: Optional[str]
    category_name: Optional[str]
    department_id: Optional[str]
    department_name: Optional[str]
    priority: str
    severity: str
    risk: str
    sentiment: str
    summary: str
    confidence: float
    provider: str
    reasoning: str


class KnowledgeChunkHint(TypedDict, total=False):
    title: str
    section: str
    content: str


class LLMProvider(ABC):
    """Complaint text classification (category / department / priority / sentiment / summary)
    and RAG answer generation, grounded strictly in retrieved knowledge-base chunks."""

    @abstractmethod
    def classify(
        self,
        text: str,
        language: str,
        departments: list[DepartmentHint],
        categories: list[CategoryHint],
    ) -> ClassificationResult:
        ...

    @abstractmethod
    def answer_question(self, question: str, context_chunks: list[KnowledgeChunkHint]) -> dict:
        """Returns {"answer": str, "confidence": float}. Must never fabricate
        content beyond what's in context_chunks; if context_chunks is empty,
        implementations should say so rather than guessing."""
        ...


class EmbeddingProvider(ABC):
    """Text -> 1536-dim vector, used for both complaint dedup and RAG."""

    DIMENSIONS = 1536

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        ...


class SpeechProvider(ABC):
    """Speech-to-text. Not wired to any endpoint yet -- interface only."""

    @abstractmethod
    def transcribe(self, audio_bytes: bytes, language_hint: str = "en") -> dict[str, Any]:
        ...


class VisionProvider(ABC):
    """Before/after photo comparison for resolution verification."""

    @abstractmethod
    def compare(self, before_url: Optional[str], after_url: Optional[str]) -> dict[str, Any]:
        ...
