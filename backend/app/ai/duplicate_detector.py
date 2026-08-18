"""
Vector-similarity duplicate detection for newly created complaints.

Scopes the search to the same ward and category where possible (falls back
to ward-only, then skips entirely if neither is known -- there's no useful
way to bound the search otherwise) and the last 30 days. No pgvector
extension is required: candidates are fetched with a normal SQL filter and
cosine similarity is computed in Python (numpy) against each candidate's
JSON-array embedding. This is intentionally simple rather than SQL-side ANN
search -- fine at this dataset's scale (dozens to low hundreds of rows per
ward/category), where fetching every candidate and comparing in-process is
both simpler and fast enough. A match is recorded (in `duplicate_matches`)
whenever cosine similarity exceeds 0.82.
"""
from datetime import datetime, timedelta, timezone

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.complaint import Complaint
from app.models.duplicate_match import DuplicateMatch
from app.models.enums import DuplicateMethod

logger = get_logger(__name__)

SIMILARITY_THRESHOLD = 0.82
LOOKBACK_DAYS = 30
MAX_CANDIDATES = 10


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    va, vb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    if denom == 0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def find_duplicate_candidates(db: Session, complaint: Complaint) -> list[tuple[Complaint, float]]:
    """Read-only lookup: returns [(matched_complaint, similarity_score), ...]."""
    if complaint.embedding is None:
        return []

    cutoff = datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)

    query = (
        select(Complaint)
        .where(Complaint.id != complaint.id)
        .where(Complaint.embedding.isnot(None))
        .where(Complaint.created_at >= cutoff)
    )
    if complaint.ward_id is not None:
        query = query.where(Complaint.ward_id == complaint.ward_id)
    if complaint.category_id is not None:
        query = query.where(Complaint.category_id == complaint.category_id)
    if complaint.ward_id is None and complaint.category_id is None:
        # Nothing to scope the search by -- comparing against the entire
        # complaint history is too noisy/expensive to be meaningful here.
        return []

    candidates = db.execute(query).scalars().all()

    scored = [
        (candidate, round(_cosine_similarity(complaint.embedding, candidate.embedding), 3))
        for candidate in candidates
    ]
    scored = [pair for pair in scored if pair[1] > SIMILARITY_THRESHOLD]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:MAX_CANDIDATES]


def detect_and_record_duplicates(db: Session, complaint: Complaint) -> list[DuplicateMatch]:
    """
    Runs the lookup and persists any matches to `duplicate_matches`. Caller
    is responsible for the transaction (this function adds + flushes but
    does not commit), and for wrapping this in a try/except so a failure
    here never blocks complaint creation.
    """
    method = DuplicateMethod.azure_embedding if settings.EMBEDDING_PROVIDER == "azure" else DuplicateMethod.mock_vector
    candidates = find_duplicate_candidates(db, complaint)

    created: list[DuplicateMatch] = []
    for matched_complaint, similarity in candidates:
        match = DuplicateMatch(
            complaint_id=complaint.id,
            matched_complaint_id=matched_complaint.id,
            similarity_score=similarity,
            method=method,
        )
        db.add(match)
        created.append(match)

    if created:
        db.flush()
        logger.info("Recorded %d potential duplicate(s) for complaint %s.", len(created), complaint.id)
    return created
