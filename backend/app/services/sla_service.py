"""
SLA policy lookup + due-date computation, and on-read status derivation.

There is no background scheduler in this pass: `sla_instances.status` /
`breached` are set at creation time and are otherwise recomputed on the fly
(via `effective_status`) wherever they're displayed (dashboards, the
/sla/at-risk endpoint, a single complaint's SLA view) rather than being
kept continuously up to date by a cron job.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.complaint import Complaint
from app.models.department import Department
from app.models.enums import ComplaintStatus, SLAStatus
from app.models.sla_instance import SLAInstance
from app.models.sla_policy import SLAPolicy

logger = get_logger(__name__)

RESOLVED_STATUSES = (ComplaintStatus.resolved, ComplaintStatus.verified, ComplaintStatus.closed)


def _find_policy(db: Session, department_id, category_id, priority) -> Optional[SLAPolicy]:
    if department_id and category_id:
        policy = db.execute(
            select(SLAPolicy).where(
                SLAPolicy.department_id == department_id,
                SLAPolicy.category_id == category_id,
                SLAPolicy.priority == priority,
            )
        ).scalar_one_or_none()
        if policy is not None:
            return policy

    if department_id:
        policy = db.execute(
            select(SLAPolicy).where(
                SLAPolicy.department_id == department_id,
                SLAPolicy.category_id.is_(None),
                SLAPolicy.priority == priority,
            )
        ).scalar_one_or_none()
        if policy is not None:
            return policy

    return None


def create_sla_instance(db: Session, complaint: Complaint) -> Optional[SLAInstance]:
    """
    Looks up the most specific matching sla_policies row (department +
    category + priority, then department-level default, then finally
    synthesizes one from the department's default_sla_hours). Returns None
    if the complaint has no department yet -- there's nothing to compute a
    deadline against until routing is known.
    """
    if complaint.department_id is None:
        logger.info("Skipping SLA instance for complaint %s: no department assigned yet.", complaint.id)
        return None

    existing = db.execute(
        select(SLAInstance).where(SLAInstance.complaint_id == complaint.id)
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    policy = _find_policy(db, complaint.department_id, complaint.category_id, complaint.priority)

    if policy is None:
        department = db.get(Department, complaint.department_id)
        default_hours = department.default_sla_hours if department else 72
        policy = SLAPolicy(
            department_id=complaint.department_id,
            category_id=complaint.category_id,
            priority=complaint.priority,
            resolution_hours=default_hours,
            escalation_hours=max(1, int(default_hours * 0.8)),
        )
        db.add(policy)
        db.flush()

    due_at = complaint.created_at + timedelta(hours=policy.resolution_hours)
    instance = SLAInstance(
        complaint_id=complaint.id,
        sla_policy_id=policy.id,
        due_at=due_at,
        status=SLAStatus.on_track,
    )
    db.add(instance)
    db.flush()
    return instance


def effective_status(instance: SLAInstance, policy: SLAPolicy, complaint_status: ComplaintStatus, now: Optional[datetime] = None) -> str:
    """Pure function: derives the *current* SLA status without mutating anything."""
    now = now or datetime.now(timezone.utc)

    if complaint_status in RESOLVED_STATUSES:
        return SLAStatus.breached.value if now > instance.due_at else SLAStatus.met.value

    if now >= instance.due_at:
        return SLAStatus.breached.value

    escalation_window = timedelta(hours=policy.escalation_hours)
    if now >= instance.due_at - escalation_window:
        return SLAStatus.at_risk.value

    return SLAStatus.on_track.value


def hours_remaining(instance: SLAInstance, now: Optional[datetime] = None) -> float:
    now = now or datetime.now(timezone.utc)
    delta = instance.due_at - now
    return round(delta.total_seconds() / 3600.0, 2)


def list_at_risk(db: Session, limit: int = 100) -> list[dict]:
    """Complaints whose SLA is currently at_risk or breached and are still open."""
    now = datetime.now(timezone.utc)
    rows = db.execute(
        select(SLAInstance, SLAPolicy, Complaint)
        .join(SLAPolicy, SLAPolicy.id == SLAInstance.sla_policy_id)
        .join(Complaint, Complaint.id == SLAInstance.complaint_id)
        .where(Complaint.status.notin_(RESOLVED_STATUSES))
        .order_by(SLAInstance.due_at)
        .limit(limit)
    ).all()

    results = []
    for instance, policy, complaint in rows:
        status = effective_status(instance, policy, complaint.status, now)
        if status in (SLAStatus.at_risk.value, SLAStatus.breached.value):
            results.append(
                {
                    "complaint_id": complaint.id,
                    "complaint_number": complaint.complaint_number,
                    "title": complaint.title,
                    "department_id": complaint.department_id,
                    "priority": complaint.priority.value if hasattr(complaint.priority, "value") else complaint.priority,
                    "due_at": instance.due_at,
                    "status": status,
                    "hours_remaining": hours_remaining(instance, now),
                }
            )
    return results
