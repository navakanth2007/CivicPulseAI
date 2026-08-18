"""
CivicAI retrieval-augmented answering.

Embeds the question with the active embedding provider, retrieves the top-K
most similar knowledge_chunks, and asks the active LLM provider to answer
strictly from that retrieved context. Never fabricates: if nothing relevant
is retrieved, says so instead of guessing.

No pgvector extension is required: every chunk with a non-null embedding is
fetched (the knowledge base is small -- a few hundred chunks at most for a
hackathon-scale demo) and cosine similarity is computed in Python (numpy).
"""
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.factory import get_embedding_provider, get_llm_provider
from app.core.logging import get_logger
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument

# Re-exported so app/api/v1/rag.py and any standalone ingestion script can
# both depend on a single implementation.
from app.services.knowledge_service import ingest_knowledge_base  # noqa: F401

logger = get_logger(__name__)

TOP_K = 5
MIN_SIMILARITY = 0.15
NO_ANSWER = "I couldn't find a reliable answer in the CivicPulse knowledge base."


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    va, vb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    if denom == 0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def ask(db: Session, question: str) -> dict:
    question = (question or "").strip()
    if not question:
        return {"answer": "Please ask a question.", "confidence": 0.0, "sources": []}

    embedding_provider = get_embedding_provider()
    try:
        query_vector = embedding_provider.embed(question)
    except Exception:
        logger.exception("Embedding the RAG question failed.")
        return {"answer": NO_ANSWER, "confidence": 0.0, "sources": []}

    all_rows = db.execute(
        select(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .where(KnowledgeChunk.embedding.isnot(None))
    ).all()

    scored = [
        (chunk, document, _cosine_similarity(query_vector, chunk.embedding))
        for chunk, document in all_rows
    ]
    scored.sort(key=lambda triple: triple[2], reverse=True)
    rows = scored[:TOP_K]

    if not rows:
        return {"answer": NO_ANSWER, "confidence": 0.0, "sources": []}

    best_similarity = rows[0][2]
    if best_similarity < MIN_SIMILARITY:
        return {"answer": NO_ANSWER, "confidence": 0.0, "sources": []}

    context_chunks: list[dict] = []
    sources: list[dict] = []
    for chunk, document, similarity in rows:
        if similarity <= 0:
            continue
        section = f"chunk {chunk.chunk_index}"
        context_chunks.append({"title": document.title, "section": section, "content": chunk.content})
        sources.append({"title": document.title, "section": section})

    llm = get_llm_provider()
    try:
        result = llm.answer_question(question, context_chunks)
    except Exception:
        logger.exception("LLM RAG answer generation failed; degrading to a safe 'no answer' response.")
        return {"answer": NO_ANSWER, "confidence": 0.0, "sources": []}

    llm_confidence = float(result.get("confidence", 0.0))
    combined_confidence = round(min(0.95, (llm_confidence + best_similarity) / 2), 3)
    return {"answer": result.get("answer", NO_ANSWER), "confidence": combined_confidence, "sources": sources}
