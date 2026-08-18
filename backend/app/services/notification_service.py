"""
Creates in-app `notifications` rows on key complaint lifecycle events. No
external email/SMS/push integration exists in this pass -- these are purely
read via GET /notifications. Every call here is wrapped by callers in a
try/except (or is itself defensive) so a notification failure never blocks
the underlying business operation.
"""
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.complaint import Complaint
from app.models.notification import Notification
from app.models.officer import Officer

logger = get_logger(__name__)


def _create(db: Session, user_id: UUID, type_: str, title: str, body: Optional[str], related_complaint_id: Optional[UUID]) -> Notification:
    notification = Notification(
        user_id=user_id,
        type=type_,
        title=title,
        body=body,
        related_complaint_id=related_complaint_id,
    )
    db.add(notification)
    return notification


def notify_complaint_created(db: Session, complaint: Complaint) -> None:
    try:
        _create(
            db,
            complaint.citizen_id,
            "created",
            f"Complaint {complaint.complaint_number} received",
            "We've received your complaint and it's being reviewed.",
            complaint.id,
        )
    except Exception:
        logger.exception("Failed to create 'created' notification for complaint %s.", complaint.id)


def notify_assigned(db: Session, complaint: Complaint, officer: Officer) -> None:
    try:
        _create(
            db,
            complaint.citizen_id,
            "assigned",
            f"Complaint {complaint.complaint_number} assigned",
            "Your complaint has been assigned to a field officer.",
            complaint.id,
        )
        _create(
            db,
            officer.user_id,
            "assigned",
            f"New assignment: {complaint.complaint_number}",
            complaint.title,
            complaint.id,
        )
    except Exception:
        logger.exception("Failed to create 'assigned' notifications for complaint %s.", complaint.id)


def notify_status_changed(db: Session, complaint: Complaint, new_status: str) -> None:
    try:
        _create(
            db,
            complaint.citizen_id,
            "status_changed",
            f"Complaint {complaint.complaint_number} updated",
            f"Status changed to '{new_status}'.",
            complaint.id,
        )
    except Exception:
        logger.exception("Failed to create 'status_changed' notification for complaint %s.", complaint.id)


def notify_sla_warning(db: Session, complaint: Complaint) -> None:
    try:
        _create(
            db,
            complaint.citizen_id,
            "sla_warning",
            f"Complaint {complaint.complaint_number} at risk",
            "This complaint is at risk of missing its resolution SLA.",
            complaint.id,
        )
    except Exception:
        logger.exception("Failed to create 'sla_warning' notification for complaint %s.", complaint.id)


def notify_resolved(db: Session, complaint: Complaint) -> None:
    try:
        _create(
            db,
            complaint.citizen_id,
            "resolved",
            f"Complaint {complaint.complaint_number} resolved",
            "Please confirm the fix or reopen it if the issue persists.",
            complaint.id,
        )
    except Exception:
        logger.exception("Failed to create 'resolved' notification for complaint %s.", complaint.id)


def notify_reopened(db: Session, complaint: Complaint) -> None:
    try:
        if complaint.department_id:
            pass  # department-level inbox is out of scope for this pass
        _create(
            db,
            complaint.citizen_id,
            "reopened",
            f"Complaint {complaint.complaint_number} reopened",
            "Your complaint has been reopened and will be reviewed again.",
            complaint.id,
        )
    except Exception:
        logger.exception("Failed to create 'reopened' notification for complaint %s.", complaint.id)
