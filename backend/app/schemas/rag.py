from typing import List

from pydantic import BaseModel, Field


class CivicAIAskIn(BaseModel):
    question: str = Field(..., min_length=1)


class RAGSource(BaseModel):
    title: str
    section: str


class CivicAIAskOut(BaseModel):
    answer: str
    confidence: float
    sources: List[RAGSource]


class IngestOut(BaseModel):
    documents_processed: int
    documents_skipped: int
    chunks_created: int
    used_builtin_fallback: bool
    source_dir: str
