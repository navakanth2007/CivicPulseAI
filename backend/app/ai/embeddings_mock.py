"""
Deterministic, dependency-light embedding provider used for local/demo runs.

Uses scikit-learn's HashingVectorizer to turn arbitrary text into a fixed
1536-dim sparse vector (no vocabulary/training needed -- that's the point of
the hashing trick), then L2-normalizes it so a plain Python cosine-similarity
comparison (see app/ai/duplicate_detector.py, app/ai/rag_service.py) behaves
sensibly. Different input text reliably produces different vectors, and the
same text always produces the same vector, which is exactly what's needed
for duplicate detection and RAG retrieval in this demo pass.
"""
import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

from app.ai.base import EmbeddingProvider

_vectorizer = HashingVectorizer(
    n_features=EmbeddingProvider.DIMENSIONS,
    alternate_sign=False,
    norm=None,
    lowercase=True,
)


class MockEmbeddingProvider(EmbeddingProvider):
    def embed(self, text: str) -> list[float]:
        text = text or ""
        vector = _vectorizer.transform([text]).toarray()[0].astype(np.float64)
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector.tolist()
