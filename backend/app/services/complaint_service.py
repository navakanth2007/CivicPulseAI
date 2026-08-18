"""
Orchestrates complaint creation end-to-end: save the row, run AI
classification, embed + duplicate-check, create the SLA instance, and
attempt auto-assignment -- all synchronously inline (no background job
queue in this pass).

Golden rule enforced throughout: AI/embedding/assignment failures are always
caught, logged, and degrade gracefully. They must NEVER prevent the citizen
from successfully filing a complaint.
"""
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Select, false, select
from sqlalchemy.orm import Session

from app.ai.duplicate_detector import detect_and_record_duplicates
from app.ai.factory import get_embedding_provider, get_llm_provider
from app.core.deps import get_user_role_names
from app.core.logging import get_logger
from app.models.ai_analysis import AIAnalysis
from app.models.complaint import Complaint
from app.models.complaint_assignment import ComplaintAssignment
from app.models.complaint_category import ComplaintCategory
from app.models.complaint_status_history import ComplaintStatusHistory
from app.models.department import Department
from app.models.enums import AIProviderEnum, ComplaintPriority, ComplaintSource, ComplaintStatus, RoleName, Sentiment
from app.models.officer import Officer
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole
from app.schemas.complaint import ComplaintCreate
from app.services import notification_service
from app.services.assignment_service import auto_assign_officer
from app.services.audit_service import write_audit_log
from app.services.sla_service import create_sla_instance

logger = get_logger(__name__)


def _department_hints(db: Session) -> list[dict]:
    departments = db.execute(select(Department)).scalars().all()
    return [
        {
            "id": str(d.id),
            "name": d.name,
            "code": d.code,
            "keywords": list(d.keywords or []),
            "default_sla_hours": d.default_sla_hours,
        }
        for d in departments
    ]


def _category_hints(db: Session) -> list[dict]:
    categories = db.execute(select(ComplaintCategory)).scalars().all()
    return [
        {
            "id": str(c.id),
            "name": c.name,
            "department_id": str(c.department_id) if c.department_id else None,
            "keywords": list(c.keywords or []),
        }
        for c in categories
    ]


def _record_status_transition(db: Session, complaint: Complaint, new_status: ComplaintStatus, changed_by: Optional[uuid.UUID], notes: Optional[str] = None) -> None:
    old_status = complaint.status
    if old_status == new_status:
        return
    complaint.status = new_status
    complaint.updated_at = datetime.now(timezone.utc)
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            changed_by=changed_by,
            notes=notes,
        )
    )


def create_complaint(db: Session, citizen: User, payload: ComplaintCreate) -> dict:
    complaint = Complaint(
        citizen_id=citizen.id,
        category_id=payload.category_id,
        ward_id=payload.ward_id,
        title=payload.title,
        description=payload.description,
        status=ComplaintStatus.submitted,
        priority=ComplaintPriority.medium,
        location_lat=payload.location_lat,
        location_lng=payload.location_lng,
        location_address=payload.location_address,
        language=payload.language or "en",
        source=ComplaintSource(payload.source) if payload.source else ComplaintSource.web,
    )
    db.add(complaint)
    db.flush()  # populate complaint.id / complaint_number / created_at via DB defaults

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=None,
            new_status=ComplaintStatus.submitted,
            changed_by=citizen.id,
            notes="Complaint submitted.",
        )
    )

    ai_analysis_applied = False
    duplicate_count = 0
    auto_assigned = False

    # --- 1. AI classification -------------------------------------------------
    try:
        llm = get_llm_provider()
        departments = _department_hints(db)
        categories = _category_hints(db)
        classification = llm.classify(
            text=f"{payload.title}. {payload.description}",
            language=complaint.language,
            departments=departments,
            categories=categories,
        )

        if classification.get("category_id"):
            complaint.category_id = uuid.UUID(classification["category_id"])
        if classification.get("department_id"):
            complaint.department_id = uuid.UUID(classification["department_id"])
        if classification.get("priority"):
            try:
                complaint.priority = ComplaintPriority(classification["priority"])
            except ValueError:
                logger.warning("AI returned unknown priority %r; keeping default.", classification.get("priority"))

        sentiment_value = None
        if classification.get("sentiment"):
            try:
                sentiment_value = Sentiment(classification["sentiment"])
            except ValueError:
                sentiment_value = None

        db.add(
            AIAnalysis(
                complaint_id=complaint.id,
                provider=AIProviderEnum.azure if classification.get("provider") == "azure" else AIProviderEnum.mock,
                suggested_category_id=complaint.category_id,
                suggested_department_id=complaint.department_id,
                suggested_priority=complaint.priority,
                sentiment=sentiment_value,
                summary=classification.get("summary"),
                confidence_score=classification.get("confidence"),
                raw_response=classification,
            )
        )
        _record_status_transition(db, complaint, ComplaintStatus.ai_analyzed, changed_by=None, notes="AI classification applied.")
        ai_analysis_applied = True
    except Exception:
        logger.exception("AI classification failed for a new complaint; continuing without it.")

    # --- 2. Embedding (best-effort; powers duplicate detection + RAG-style search) ---
    try:
        embedding_provider = get_embedding_provider()
        complaint.embedding = embedding_provider.embed(f"{payload.title}\n{payload.description}")
    except Exception:
        logger.exception("Embedding generation failed for a new complaint; duplicate detection will be skipped.")

    # --- 3. Duplicate detection -------------------------------------------
    try:
        if complaint.embedding is not None:
            matches = detect_and_record_duplicates(db, complaint)
            duplicate_count = len(matches)
    except Exception:
        logger.exception("Duplicate detection failed for a new complaint; continuing without it.")

    # --- 4. SLA instance ----------------------------------------------------
    try:
        create_sla_instance(db, complaint)
    except Exception:
        logger.exception("SLA instance creation failed for a new complaint; continuing without it.")

    # --- 5. Auto-assignment ---------------------------------------------------
    try:
        assignment = auto_assign_officer(db, complaint)
        auto_assigned = assignment is not None
    except Exception:
        logger.exception("Auto-assignment failed for a new complaint; it will need manual assignment.")

    try:
        write_audit_log(
            db,
            user_id=citizen.id,
            action="complaint_created",
            entity_type="complaint",
            entity_id=complaint.id,
            metadata={"complaint_number": complaint.complaint_number},
        )
    except Exception:
        logger.exception("Audit log write failed for complaint %s (non-fatal).", complaint.id)

    try:
        notification_service.notify_complaint_created(db, complaint)
    except Exception:
        logger.exception("Notification failed for complaint %s (non-fatal).", complaint.id)

    db.commit()
    db.refresh(complaint)

    return {
        "complaint": complaint,
        "ai_analysis_applied": ai_analysis_applied,
        "duplicate_warning": duplicate_count > 0,
        "duplicate_count": duplicate_count,
        "auto_assigned": auto_assigned,
    }


def build_visible_complaints_query(db: Session, user: User) -> Select:
    """
    Role-aware base query for `GET /complaints` (and dashboards): citizens
    see their own complaints, field officers see complaints assigned to
    them, department managers see complaints in departments they manage,
    and admins see everything. Callers add further .where(...) filters and
    ordering/pagination on top of the returned Select.
    """
    role_names = get_user_role_names(db, user.id)
    query = select(Complaint)

    if RoleName.SUPER_ADMIN in role_names or RoleName.GOVERNMENT_ADMIN in role_names:
        return query

    if RoleName.DEPARTMENT_MANAGER in role_names:
        dept_ids = [
            row[0]
            for row in db.execute(
                select(UserRole.department_id)
                .join(Role, Role.id == UserRole.role_id)
                .where(
                    UserRole.user_id == user.id,
                    Role.name == RoleName.DEPARTMENT_MANAGER,
                    UserRole.department_id.isnot(None),
                )
            ).all()
        ]
        if dept_ids:
            return query.where(Complaint.department_id.in_(dept_ids))
        return query.where(false())

    if RoleName.FIELD_OFFICER in role_names:
        officer = db.execute(select(Officer).where(Officer.user_id == user.id)).scalar_one_or_none()
        if officer is None:
            return query.where(false())
        assigned_subq = select(ComplaintAssignment.complaint_id).where(ComplaintAssignment.officer_id == officer.id)
        return query.where(Complaint.id.in_(assigned_subq))

    return query.where(Complaint.citizen_id == user.id)


def user_can_access_complaint(db: Session, user: User, complaint: Complaint) -> bool:
    """Single-complaint version of the same access rules as build_visible_complaints_query."""
    role_names = get_user_role_names(db, user.id)

    if RoleName.SUPER_ADMIN in role_names or RoleName.GOVERNMENT_ADMIN in role_names:
        return True
    if complaint.citizen_id == user.id:
        return True

    if RoleName.DEPARTMENT_MANAGER in role_names and complaint.department_id is not None:
        dept_ids = {
            row[0]
            for row in db.execute(
                select(UserRole.department_id)
                .join(Role, Role.id == UserRole.role_id)
                .where(UserRole.user_id == user.id, Role.name == RoleName.DEPARTMENT_MANAGER)
            ).all()
        }
        if complaint.department_id in dept_ids:
            return True

    if RoleName.FIELD_OFFICER in role_names:
        officer = db.execute(select(Officer).where(Officer.user_id == user.id)).scalar_one_or_none()
        if officer is not None:
            assigned = db.execute(
                select(ComplaintAssignment.id).where(
                    ComplaintAssignment.complaint_id == complaint.id,
                    ComplaintAssignment.officer_id == officer.id,
                )
            ).first()
            if assigned is not None:
                return True

    return False
