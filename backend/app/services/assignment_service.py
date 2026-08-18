"""
Turns an assignment_engine recommendation (or an explicit admin/manager
override) into a persisted `complaint_assignments` row, advances the
complaint's status, and records status history + a notification. Used both
by complaint_service (auto-assignment at creation time) and the
POST /complaints/{id}/assign endpoint (accept-or-override).
"""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai import assignment_engine
from app.core.logging import get_logger
from app.models.complaint import Complaint
from app.models.complaint_assignment import ComplaintAssignment
from app.models.complaint_status_history import ComplaintStatusHistory
from app.models.enums import AssignmentStatus, ComplaintStatus
from app.models.officer import Officer
from app.services import notification_service

logger = get_logger(__name__)


def create_assignment(
    db: Session,
    complaint: Complaint,
    officer: Officer,
    assigned_by_user_id: Optional[UUID] = None,
    reason: Optional[str] = None,
) -> ComplaintAssignment:
    assignment = ComplaintAssignment(
        complaint_id=complaint.id,
        officer_id=officer.id,
        assigned_by=assigned_by_user_id,
        assignment_reason=reason,
        status=AssignmentStatus.assigned,
    )
    db.add(assignment)

    old_status = complaint.status
    complaint.status = ComplaintStatus.assigned
    complaint.updated_at = datetime.now(timezone.utc)
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=ComplaintStatus.assigned,
            changed_by=assigned_by_user_id,
            notes=reason,
        )
    )
    db.flush()

    try:
        notification_service.notify_assigned(db, complaint, officer)
    except Exception:
        logger.exception("Notification failed for assignment on complaint %s (non-fatal).", complaint.id)

    return assignment


def auto_assign_officer(db: Session, complaint: Complaint) -> Optional[ComplaintAssignment]:
    """Best-effort auto-assignment used during complaint creation. Never
    raises -- an assignment failure just means the complaint stays
    unassigned for a human to pick up."""
    if complaint.department_id is None:
        return None
    try:
        officer = assignment_engine.recommend_officer(db, complaint.department_id, complaint.ward_id)
    except Exception:
        logger.exception("Officer recommendation failed for complaint %s.", complaint.id)
        return None

    if officer is None:
        logger.info("No available officer found for complaint %s (department %s).", complaint.id, complaint.department_id)
        return None

    return create_assignment(
        db,
        complaint,
        officer,
        assigned_by_user_id=None,
        reason="Auto-assigned: least-loaded available officer in the department.",
    )
