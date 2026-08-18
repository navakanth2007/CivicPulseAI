from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import insight_generator
from app.core.deps import get_current_user, get_db, require_role
from app.core.exceptions import NotFoundError
from app.models.complaint import Complaint
from app.models.complaint_assignment import ComplaintAssignment
from app.models.complaint_category import ComplaintCategory
from app.models.department import Department
from app.models.enums import AssignmentStatus, ComplaintStatus, RoleName
from app.models.officer import Officer
from app.models.sla_instance import SLAInstance
from app.models.user import User
from app.schemas.complaint import ComplaintOut
from app.schemas.dashboard import (
    AdminDashboardOut,
    CategoryBreakdownItem,
    CitizenDashboardOut,
    DepartmentBreakdownItem,
    InsightOut,
    OfficerDashboardOut,
    StatusBreakdownItem,
)
from app.services import sla_service

router = APIRouter(tags=["dashboard"])

RESOLVED_STATUSES = (ComplaintStatus.resolved, ComplaintStatus.verified, ComplaintStatus.closed)
ACTIVE_ASSIGNMENT_STATUSES = (AssignmentStatus.assigned, AssignmentStatus.accepted, AssignmentStatus.in_progress)


@router.get("/dashboard/citizen", response_model=CitizenDashboardOut)
def citizen_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    total = db.execute(
        select(func.count()).select_from(Complaint).where(Complaint.citizen_id == user.id)
    ).scalar_one()
    open_count = db.execute(
        select(func.count())
        .select_from(Complaint)
        .where(Complaint.citizen_id == user.id, Complaint.status.notin_(RESOLVED_STATUSES))
    ).scalar_one()
    recent = db.execute(
        select(Complaint).where(Complaint.citizen_id == user.id).order_by(Complaint.created_at.desc()).limit(5)
    ).scalars().all()

    return CitizenDashboardOut(
        total_complaints=total,
        open_complaints=open_count,
        resolved_complaints=total - open_count,
        recent_complaints=[ComplaintOut.model_validate(c) for c in recent],
    )


@router.get("/dashboard/officer", response_model=OfficerDashboardOut)
def officer_dashboard(db: Session = Depends(get_db), user: User = Depends(require_role(RoleName.FIELD_OFFICER))):
    officer = db.execute(select(Officer).where(Officer.user_id == user.id)).scalar_one_or_none()
    if officer is None:
        raise NotFoundError("No officer profile is associated with this account.")

    assignments = db.execute(select(ComplaintAssignment).where(ComplaintAssignment.officer_id == officer.id)).scalars().all()
    assigned_count = sum(1 for a in assignments if a.status == AssignmentStatus.assigned)
    in_progress_count = sum(1 for a in assignments if a.status == AssignmentStatus.in_progress)
    completed_count = sum(1 for a in assignments if a.status == AssignmentStatus.completed)

    active_complaint_ids = [a.complaint_id for a in assignments if a.status in ACTIVE_ASSIGNMENT_STATUSES]

    queue: List[Complaint] = []
    at_risk_count = 0
    if active_complaint_ids:
        queue = db.execute(
            select(Complaint).where(Complaint.id.in_(active_complaint_ids)).order_by(Complaint.created_at.desc())
        ).scalars().all()
        risk_rows = sla_service.list_at_risk(db, limit=500)
        risk_ids = {r["complaint_id"] for r in risk_rows}
        at_risk_count = sum(1 for c in queue if c.id in risk_ids)

    return OfficerDashboardOut(
        assigned_count=assigned_count,
        in_progress_count=in_progress_count,
        completed_count=completed_count,
        at_risk_count=at_risk_count,
        queue=[ComplaintOut.model_validate(c) for c in queue],
    )


@router.get("/dashboard/admin", response_model=AdminDashboardOut)
def admin_dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN, RoleName.DEPARTMENT_MANAGER)),
):
    total = db.execute(select(func.count()).select_from(Complaint)).scalar_one()

    status_rows = db.execute(select(Complaint.status, func.count()).group_by(Complaint.status)).all()
    status_breakdown = [
        StatusBreakdownItem(status=s.value if hasattr(s, "value") else s, count=c) for s, c in status_rows
    ]

    category_rows = db.execute(
        select(ComplaintCategory.id, ComplaintCategory.name, func.count(Complaint.id))
        .join(Complaint, Complaint.category_id == ComplaintCategory.id)
        .group_by(ComplaintCategory.id, ComplaintCategory.name)
        .order_by(func.count(Complaint.id).desc())
    ).all()
    category_breakdown = [
        CategoryBreakdownItem(category_id=cid, category_name=name, count=c) for cid, name, c in category_rows
    ]

    department_rows = db.execute(
        select(Department.id, Department.name, func.count(Complaint.id))
        .join(Complaint, Complaint.department_id == Department.id)
        .group_by(Department.id, Department.name)
        .order_by(func.count(Complaint.id).desc())
    ).all()
    department_breakdown = [
        DepartmentBreakdownItem(department_id=did, department_name=name, count=c) for did, name, c in department_rows
    ]

    at_risk_rows = sla_service.list_at_risk(db, limit=1000)
    sla_at_risk = sum(1 for r in at_risk_rows if r["status"] == "at_risk")
    sla_breached = sum(1 for r in at_risk_rows if r["status"] == "breached")
    total_sla_instances = db.execute(select(func.count()).select_from(SLAInstance)).scalar_one()
    sla_on_track = max(0, total_sla_instances - sla_at_risk - sla_breached)

    avg_row = db.execute(
        select(func.avg(func.extract("epoch", Complaint.resolved_at - Complaint.created_at) / 3600.0)).where(
            Complaint.resolved_at.isnot(None)
        )
    ).scalar_one()
    avg_resolution_hours = round(float(avg_row), 2) if avg_row is not None else None

    return AdminDashboardOut(
        total_complaints=total,
        status_breakdown=status_breakdown,
        category_breakdown=category_breakdown,
        department_breakdown=department_breakdown,
        sla_on_track=sla_on_track,
        sla_at_risk=sla_at_risk,
        sla_breached=sla_breached,
        avg_resolution_hours=avg_resolution_hours,
    )


@router.get("/insights", response_model=List[InsightOut])
def insights(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN, RoleName.DEPARTMENT_MANAGER)),
):
    return insight_generator.generate_insights(db)
