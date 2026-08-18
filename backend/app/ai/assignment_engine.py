"""
Department + officer assignment heuristics.

Department recommendation combines the (already AI-classified) category's
own department mapping with a simple historical signal -- which department
most often ends up resolving complaints in this category. Officer
recommendation is a straightforward least-loaded-first pick among available,
department-(and ideally ward-)matching officers who aren't already at their
`max_active_complaints` cap.
"""
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.complaint import Complaint
from app.models.complaint_assignment import ComplaintAssignment
from app.models.complaint_category import ComplaintCategory
from app.models.enums import AssignmentStatus, ComplaintStatus
from app.models.officer import Officer

ACTIVE_ASSIGNMENT_STATUSES = (
    AssignmentStatus.assigned,
    AssignmentStatus.accepted,
    AssignmentStatus.in_progress,
)
RESOLVED_STATUSES = (ComplaintStatus.resolved, ComplaintStatus.verified, ComplaintStatus.closed)


def recommend_department(db: Session, complaint: Complaint) -> dict:
    """Returns {"department_id": str|None, "confidence": float, "reason": str}."""
    mapped_department_id: Optional[UUID] = None
    if complaint.category_id:
        category = db.get(ComplaintCategory, complaint.category_id)
        if category is not None:
            mapped_department_id = category.department_id

    historical_rows: list[tuple] = []
    if complaint.category_id:
        historical_rows = db.execute(
            select(Complaint.department_id, func.count().label("cnt"))
            .where(Complaint.category_id == complaint.category_id)
            .where(Complaint.status.in_(RESOLVED_STATUSES))
            .where(Complaint.department_id.isnot(None))
            .group_by(Complaint.department_id)
            .order_by(func.count().desc())
        ).all()

    top_department_id = historical_rows[0][0] if historical_rows else None
    top_count = historical_rows[0][1] if historical_rows else 0
    total_resolved = sum(cnt for _, cnt in historical_rows)
    historical_ratio = (top_count / total_resolved) if total_resolved else 0.0

    if mapped_department_id:
        confidence = 0.75
        reason = "Matched via the complaint's category-to-department mapping."
        if top_department_id == mapped_department_id and total_resolved:
            confidence = round(min(0.95, confidence + historical_ratio * 0.2), 3)
            reason += f" Reinforced by history ({top_count}/{total_resolved} similar resolved complaints)."
        department_id = mapped_department_id
    elif top_department_id:
        department_id = top_department_id
        confidence = round(min(0.85, 0.5 + historical_ratio * 0.4), 3)
        reason = (
            f"No direct category mapping; historically {top_count}/{total_resolved} resolved "
            "complaints in this category went to this department."
        )
    else:
        department_id = complaint.department_id
        confidence = 0.3
        reason = "Insufficient signal to recommend a department confidently."

    return {
        "department_id": str(department_id) if department_id else None,
        "confidence": confidence,
        "reason": reason,
    }


def recommend_officer(db: Session, department_id: UUID, ward_id: Optional[UUID] = None) -> Optional[Officer]:
    """Least-loaded-first pick among available officers under their cap."""
    base_query = select(Officer).where(Officer.department_id == department_id, Officer.is_available.is_(True))

    officers: list[Officer] = []
    if ward_id is not None:
        officers = list(db.execute(base_query.where(Officer.ward_id == ward_id)).scalars().all())
    if not officers:
        officers = list(db.execute(base_query).scalars().all())
    if not officers:
        return None

    best_officer: Optional[Officer] = None
    best_load: Optional[int] = None
    for officer in officers:
        active_count = db.execute(
            select(func.count())
            .select_from(ComplaintAssignment)
            .where(ComplaintAssignment.officer_id == officer.id)
            .where(ComplaintAssignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES))
        ).scalar_one()
        if active_count >= officer.max_active_complaints:
            continue
        if best_load is None or active_count < best_load:
            best_officer = officer
            best_load = active_count

    return best_officer
