import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.logging import get_logger
from app.models.citizen_feedback import CitizenFeedback
from app.models.complaint import Complaint
from app.models.complaint_attachment import ComplaintAttachment
from app.models.complaint_status_history import ComplaintStatusHistory
from app.models.enums import ComplaintStatus
from app.models.user import User
from app.schemas.complaint import (
    ComplaintAttachmentOut,
    ComplaintCreate,
    ComplaintCreateResult,
    ComplaintOut,
    ComplaintStatusHistoryOut,
    ComplaintTimelineOut,
    FeedbackCreate,
    FeedbackOut,
)
from app.schemas.common import PaginatedResponse
from app.services import complaint_service, notification_service
from app.storage.factory import get_storage_provider

logger = get_logger(__name__)
router = APIRouter(prefix="/complaints", tags=["complaints"])

RESOLVED_STATUSES = (ComplaintStatus.resolved, ComplaintStatus.verified, ComplaintStatus.closed)


def _get_visible_complaint_or_404(db: Session, user: User, complaint_id: uuid.UUID) -> Complaint:
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    if not complaint_service.user_can_access_complaint(db, user, complaint):
        raise ForbiddenError("You do not have access to this complaint.")
    return complaint


@router.post("", response_model=ComplaintCreateResult, status_code=201)
def create_complaint(
    payload: ComplaintCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = complaint_service.create_complaint(db, user, payload)
    return ComplaintCreateResult(
        complaint=ComplaintOut.model_validate(result["complaint"]),
        ai_analysis_applied=result["ai_analysis_applied"],
        duplicate_warning=result["duplicate_warning"],
        duplicate_count=result["duplicate_count"],
        auto_assigned=result["auto_assigned"],
    )


@router.get("", response_model=PaginatedResponse[ComplaintOut])
def list_complaints(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    department_id: Optional[uuid.UUID] = Query(None),
    ward_id: Optional[uuid.UUID] = Query(None),
    category_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = complaint_service.build_visible_complaints_query(db, user)

    if status:
        query = query.where(Complaint.status == status)
    if priority:
        query = query.where(Complaint.priority == priority)
    if department_id:
        query = query.where(Complaint.department_id == department_id)
    if ward_id:
        query = query.where(Complaint.ward_id == ward_id)
    if category_id:
        query = query.where(Complaint.category_id == category_id)

    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    rows = (
        db.execute(query.order_by(Complaint.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    items = [ComplaintOut.model_validate(c) for c in rows]
    return PaginatedResponse[ComplaintOut](items=items, total=total, page=page, page_size=page_size)


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_visible_complaint_or_404(db, user, complaint_id)


@router.get("/{complaint_id}/timeline", response_model=ComplaintTimelineOut)
def get_timeline(complaint_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    complaint = _get_visible_complaint_or_404(db, user, complaint_id)
    history = db.execute(
        select(ComplaintStatusHistory)
        .where(ComplaintStatusHistory.complaint_id == complaint.id)
        .order_by(ComplaintStatusHistory.created_at)
    ).scalars().all()
    return ComplaintTimelineOut(
        complaint_id=complaint.id,
        history=[ComplaintStatusHistoryOut.model_validate(h) for h in history],
    )


@router.post("/{complaint_id}/attachments", response_model=ComplaintAttachmentOut, status_code=201)
async def upload_attachment(
    complaint_id: uuid.UUID,
    file: UploadFile = File(...),
    is_before_photo: bool = Form(False),
    is_after_photo: bool = Form(False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    complaint = _get_visible_complaint_or_404(db, user, complaint_id)

    data = await file.read()
    storage = get_storage_provider()
    try:
        file_url = storage.upload(
            container="complaints", filename=file.filename or "upload", data=data, content_type=file.content_type
        )
    except Exception:
        logger.exception("Attachment upload failed for complaint %s.", complaint_id)
        raise BadRequestError("File upload failed. Please try again.")

    attachment = ComplaintAttachment(
        complaint_id=complaint.id,
        file_url=file_url,
        file_type=file.content_type,
        uploaded_by=user.id,
        is_before_photo=is_before_photo,
        is_after_photo=is_after_photo,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.post("/{complaint_id}/feedback", response_model=FeedbackOut, status_code=201)
def submit_feedback(
    complaint_id: uuid.UUID,
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    if complaint.citizen_id != user.id:
        raise ForbiddenError("Only the citizen who filed this complaint can leave feedback.")
    if complaint.status not in RESOLVED_STATUSES:
        raise BadRequestError("Feedback can only be submitted after a complaint has been marked resolved.")

    existing = db.execute(
        select(CitizenFeedback).where(CitizenFeedback.complaint_id == complaint.id)
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("Feedback has already been submitted for this complaint.")

    feedback = CitizenFeedback(
        complaint_id=complaint.id, citizen_id=user.id, rating=payload.rating, comment=payload.comment
    )
    db.add(feedback)

    old_status = complaint.status
    now = datetime.now(timezone.utc)
    complaint.updated_at = now

    # A low rating means the fix didn't actually hold -- reopen for another
    # look. A satisfactory rating closes the loop.
    if payload.rating <= 2:
        complaint.status = ComplaintStatus.reopened
        note = payload.comment or "Citizen reopened the complaint via a low satisfaction rating."
    else:
        complaint.status = ComplaintStatus.closed
        note = "Citizen confirmed the resolution."

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=complaint.status,
            changed_by=user.id,
            notes=note,
        )
    )
    db.commit()
    db.refresh(feedback)
    db.refresh(complaint)

    try:
        if complaint.status == ComplaintStatus.reopened:
            notification_service.notify_reopened(db, complaint)
        db.commit()
    except Exception:
        logger.exception("Notification failed after feedback on complaint %s (non-fatal).", complaint.id)

    return feedback
