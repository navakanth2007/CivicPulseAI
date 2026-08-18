import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.ai_analysis import AIAnalysis
from app.models.complaint import Complaint
from app.models.duplicate_match import DuplicateMatch
from app.models.user import User
from app.schemas.ai import AIAnalysisOut, DuplicateMatchOut
from app.services import complaint_service

router = APIRouter(prefix="/complaints", tags=["ai"])


def _get_visible_complaint_or_404(db: Session, user: User, complaint_id: uuid.UUID) -> Complaint:
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    if not complaint_service.user_can_access_complaint(db, user, complaint):
        raise ForbiddenError("You do not have access to this complaint.")
    return complaint


@router.get("/{complaint_id}/ai-analysis", response_model=List[AIAnalysisOut])
def get_ai_analysis(complaint_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    complaint = _get_visible_complaint_or_404(db, user, complaint_id)
    return db.execute(
        select(AIAnalysis).where(AIAnalysis.complaint_id == complaint.id).order_by(AIAnalysis.created_at.desc())
    ).scalars().all()


@router.get("/{complaint_id}/duplicates", response_model=List[DuplicateMatchOut])
def get_duplicates(complaint_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    complaint = _get_visible_complaint_or_404(db, user, complaint_id)
    return db.execute(
        select(DuplicateMatch)
        .where(DuplicateMatch.complaint_id == complaint.id)
        .order_by(DuplicateMatch.similarity_score.desc())
    ).scalars().all()
