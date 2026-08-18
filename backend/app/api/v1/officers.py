import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import assignment_engine
from app.ai.factory import get_vision_provider
from app.core.deps import get_db, require_role
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.logging import get_logger
from app.models.complaint import Complaint
from app.models.complaint_assignment import ComplaintAssignment
from app.models.complaint_attachment import ComplaintAttachment
from app.models.complaint_status_history import ComplaintStatusHistory
from app.models.department import Department
from app.models.enums import AssignmentStatus, AuthProvider, ComplaintStatus, EvidenceType, RoleName, VerificationMethod
from app.models.officer import Officer
from app.models.resolution_evidence import ResolutionEvidence
from app.models.resolution_verification import ResolutionVerification
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole
from app.models.ward import Ward
from app.schemas.common import PaginatedResponse
from app.schemas.complaint import ComplaintOut
from app.schemas.officer import (
    AssignmentCreate,
    AssignmentOut,
    OfficerCreate,
    OfficerOut,
    OfficerStatusUpdate,
    ResolutionEvidenceOut,
    ResolutionVerificationOut,
    ResolveComplaintIn,
    ResolveComplaintResult,
)
from app.services import assignment_service, notification_service, sla_service
from app.services.audit_service import write_audit_log
from app.storage.factory import get_storage_provider

logger = get_logger(__name__)
router = APIRouter(tags=["officers"])


def _current_officer_or_404(db: Session, user: User) -> Officer:
    officer = db.execute(select(Officer).where(Officer.user_id == user.id)).scalar_one_or_none()
    if officer is None:
        raise NotFoundError("No officer profile is associated with this account.")
    return officer


def _to_officer_out(officer: Officer) -> OfficerOut:
    return OfficerOut(
        id=officer.id,
        user_id=officer.user_id,
        department_id=officer.department_id,
        ward_id=officer.ward_id,
        designation=officer.designation,
        is_available=officer.is_available,
        max_active_complaints=officer.max_active_complaints,
        full_name=officer.user.full_name,
        email=officer.user.email,
        department_name=officer.department.name if officer.department else None,
        ward_name=officer.ward.name if officer.ward else None,
    )


@router.get("/officers", response_model=List[OfficerOut])
def list_officers(
    department_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
    _admin: User = Depends(
        require_role(RoleName.DEPARTMENT_MANAGER, RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)
    ),
):
    query = select(Officer)
    if department_id is not None:
        query = query.where(Officer.department_id == department_id)
    officers = db.execute(query.order_by(Officer.created_at.desc())).scalars().all()
    return [_to_officer_out(o) for o in officers]


@router.post("/officers", response_model=OfficerOut, status_code=201)
def create_officer(
    payload: OfficerCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)),
):
    department = db.get(Department, payload.department_id)
    if department is None:
        raise NotFoundError("Department not found.")
    if payload.ward_id is not None and db.get(Ward, payload.ward_id) is None:
        raise NotFoundError("Ward not found.")

    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is None:
        user = User(email=email, full_name=payload.full_name, phone=payload.phone, auth_provider=AuthProvider.email)
        db.add(user)
        db.flush()
    elif db.execute(select(Officer.id).where(Officer.user_id == user.id)).first() is not None:
        raise ConflictError("This user is already registered as an officer.")

    officer_role = db.query(Role).filter(Role.name == RoleName.FIELD_OFFICER).one_or_none()
    if officer_role is not None:
        has_role = (
            db.query(UserRole)
            .filter(UserRole.user_id == user.id, UserRole.role_id == officer_role.id)
            .one_or_none()
        )
        if has_role is None:
            db.add(UserRole(user_id=user.id, role_id=officer_role.id, department_id=department.id))

    officer = Officer(
        user_id=user.id,
        department_id=department.id,
        ward_id=payload.ward_id,
        designation=payload.designation,
        max_active_complaints=payload.max_active_complaints,
    )
    db.add(officer)
    db.flush()

    try:
        write_audit_log(db, admin.id, "officer_created", "officer", officer.id, {"department_id": str(department.id)})
    except Exception:
        logger.exception("Audit log write failed for officer creation on %s (non-fatal).", officer.id)

    db.commit()
    db.refresh(officer)
    return _to_officer_out(officer)


@router.post("/complaints/{complaint_id}/assign", response_model=AssignmentOut, status_code=201)
def assign_complaint(
    complaint_id: uuid.UUID,
    payload: AssignmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.DEPARTMENT_MANAGER, RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)),
):
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    if complaint.department_id is None:
        raise BadRequestError("This complaint has no department yet -- assign one before picking an officer.")

    if payload.officer_id:
        officer = db.get(Officer, payload.officer_id)
        if officer is None or officer.department_id != complaint.department_id:
            raise BadRequestError("That officer was not found in this complaint's department.")
        reason = payload.reason or "Manually assigned, overriding/confirming the AI recommendation."
    else:
        officer = assignment_engine.recommend_officer(db, complaint.department_id, complaint.ward_id)
        if officer is None:
            raise ConflictError("No available officer could be recommended for this department right now.")
        reason = payload.reason or "AI-recommended officer accepted."

    # Department is now definitely known -- make sure an SLA instance exists.
    try:
        sla_service.create_sla_instance(db, complaint)
    except Exception:
        logger.exception("SLA instance creation failed during manual assignment of complaint %s.", complaint.id)

    assignment = assignment_service.create_assignment(
        db, complaint, officer, assigned_by_user_id=user.id, reason=reason
    )

    try:
        write_audit_log(
            db, user.id, "complaint_assigned", "complaint", complaint.id, {"officer_id": str(officer.id)}
        )
    except Exception:
        logger.exception("Audit log write failed for assignment on complaint %s (non-fatal).", complaint.id)

    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("/officer/complaints", response_model=PaginatedResponse[ComplaintOut])
def officer_queue(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.FIELD_OFFICER)),
):
    officer = _current_officer_or_404(db, user)
    query = (
        select(Complaint)
        .join(ComplaintAssignment, ComplaintAssignment.complaint_id == Complaint.id)
        .where(ComplaintAssignment.officer_id == officer.id)
    )
    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    rows = (
        db.execute(query.order_by(Complaint.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    return PaginatedResponse[ComplaintOut](
        items=[ComplaintOut.model_validate(c) for c in rows], total=total, page=page, page_size=page_size
    )


@router.patch("/officer/complaints/{complaint_id}/status", response_model=ComplaintOut)
def update_officer_status(
    complaint_id: uuid.UUID,
    payload: OfficerStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.FIELD_OFFICER)),
):
    officer = _current_officer_or_404(db, user)
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")

    assignment = db.execute(
        select(ComplaintAssignment)
        .where(ComplaintAssignment.complaint_id == complaint.id, ComplaintAssignment.officer_id == officer.id)
        .order_by(ComplaintAssignment.assigned_at.desc())
    ).scalars().first()
    if assignment is None:
        raise ForbiddenError("This complaint is not assigned to you.")

    try:
        new_status = ComplaintStatus(payload.status)
    except ValueError:
        raise BadRequestError(f"Invalid status: {payload.status!r}")

    old_status = complaint.status
    now = datetime.now(timezone.utc)
    complaint.status = new_status
    complaint.updated_at = now
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id, old_status=old_status, new_status=new_status, changed_by=user.id, notes=payload.notes
        )
    )

    if new_status == ComplaintStatus.in_progress:
        assignment.status = AssignmentStatus.in_progress
        if assignment.accepted_at is None:
            assignment.accepted_at = now
    elif new_status in (ComplaintStatus.resolved, ComplaintStatus.verified, ComplaintStatus.closed):
        assignment.status = AssignmentStatus.completed
        assignment.completed_at = now

    db.commit()
    db.refresh(complaint)

    try:
        notification_service.notify_status_changed(db, complaint, new_status.value)
        db.commit()
    except Exception:
        logger.exception("Notification failed for status change on complaint %s (non-fatal).", complaint.id)

    return complaint


@router.post("/officer/complaints/{complaint_id}/resolution-evidence", response_model=ResolutionEvidenceOut, status_code=201)
async def add_resolution_evidence(
    complaint_id: uuid.UUID,
    evidence_type: str = Form(...),
    notes: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.FIELD_OFFICER)),
):
    officer = _current_officer_or_404(db, user)
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")

    is_assigned = db.execute(
        select(ComplaintAssignment.id).where(
            ComplaintAssignment.complaint_id == complaint.id, ComplaintAssignment.officer_id == officer.id
        )
    ).first()
    if is_assigned is None:
        raise ForbiddenError("This complaint is not assigned to you.")

    try:
        ev_type = EvidenceType(evidence_type)
    except ValueError:
        raise BadRequestError(f"Invalid evidence_type: {evidence_type!r}")

    file_url = None
    content_type = None
    if file is not None:
        data = await file.read()
        content_type = file.content_type
        storage = get_storage_provider()
        try:
            file_url = storage.upload(
                container="resolution-evidence", filename=file.filename or "evidence", data=data, content_type=content_type
            )
        except Exception:
            logger.exception("Resolution-evidence upload failed for complaint %s.", complaint.id)
            raise BadRequestError("File upload failed. Please try again.")

    evidence = ResolutionEvidence(
        complaint_id=complaint.id, officer_id=officer.id, evidence_type=ev_type, file_url=file_url, notes=notes
    )
    db.add(evidence)

    if file_url and ev_type in (EvidenceType.before_photo, EvidenceType.after_photo):
        db.add(
            ComplaintAttachment(
                complaint_id=complaint.id,
                file_url=file_url,
                file_type=content_type,
                uploaded_by=user.id,
                is_before_photo=ev_type == EvidenceType.before_photo,
                is_after_photo=ev_type == EvidenceType.after_photo,
            )
        )

    db.commit()
    db.refresh(evidence)
    return evidence


@router.post("/officer/complaints/{complaint_id}/resolve", response_model=ResolveComplaintResult, status_code=201)
def resolve_complaint(
    complaint_id: uuid.UUID,
    payload: ResolveComplaintIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.FIELD_OFFICER)),
):
    officer = _current_officer_or_404(db, user)
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")

    assignment = db.execute(
        select(ComplaintAssignment)
        .where(ComplaintAssignment.complaint_id == complaint.id, ComplaintAssignment.officer_id == officer.id)
        .order_by(ComplaintAssignment.assigned_at.desc())
    ).scalars().first()
    if assignment is None:
        raise ForbiddenError("This complaint is not assigned to you.")

    before_url = db.execute(
        select(ResolutionEvidence.file_url)
        .where(ResolutionEvidence.complaint_id == complaint.id, ResolutionEvidence.evidence_type == EvidenceType.before_photo)
        .order_by(ResolutionEvidence.created_at.desc())
    ).scalars().first()
    after_url = db.execute(
        select(ResolutionEvidence.file_url)
        .where(ResolutionEvidence.complaint_id == complaint.id, ResolutionEvidence.evidence_type == EvidenceType.after_photo)
        .order_by(ResolutionEvidence.created_at.desc())
    ).scalars().first()

    try:
        vision = get_vision_provider()
        result = vision.compare(before_url, after_url)
    except Exception:
        logger.exception("Vision verification failed for complaint %s; recording an unverified result.", complaint.id)
        result = {
            "match_score": 0.0,
            "verified": False,
            "notes": "Automated verification failed; please review the photos manually.",
            "provider": "mock",
        }

    verification = ResolutionVerification(
        complaint_id=complaint.id,
        method=VerificationMethod.azure_vision if result.get("provider") == "azure" else VerificationMethod.mock,
        match_score=result.get("match_score"),
        verified=result.get("verified", False),
        notes=result.get("notes"),
    )
    db.add(verification)

    old_status = complaint.status
    now = datetime.now(timezone.utc)
    complaint.status = ComplaintStatus.resolved
    complaint.resolved_at = now
    complaint.updated_at = now
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=ComplaintStatus.resolved,
            changed_by=user.id,
            notes=payload.notes,
        )
    )

    assignment.status = AssignmentStatus.completed
    assignment.completed_at = now

    db.commit()
    db.refresh(complaint)
    db.refresh(verification)

    try:
        notification_service.notify_resolved(db, complaint)
        db.commit()
    except Exception:
        logger.exception("Notification failed after resolving complaint %s (non-fatal).", complaint.id)

    return ResolveComplaintResult(verification=ResolutionVerificationOut.model_validate(verification))
