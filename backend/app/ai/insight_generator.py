"""
Aggregate-based textual insights for the admin dashboard. Every insight here
is computed from a real SQL aggregate against complaints/sla_instances --
nothing is fabricated or hardcoded.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.complaint import Complaint
from app.models.complaint_category import ComplaintCategory
from app.models.department import Department
from app.models.enums import ComplaintStatus
from app.models.sla_instance import SLAInstance
from app.models.ward import Ward

OPEN_STATUSES = (
    ComplaintStatus.submitted,
    ComplaintStatus.ai_analyzed,
    ComplaintStatus.assigned,
    ComplaintStatus.in_progress,
    ComplaintStatus.reopened,
)


def _sla_risk_insight(db: Session) -> list[dict]:
    now = datetime.now(timezone.utc)
    window_end = now + timedelta(hours=24)

    count = db.execute(
        select(func.count())
        .select_from(SLAInstance)
        .join(Complaint, Complaint.id == SLAInstance.complaint_id)
        .where(SLAInstance.due_at <= window_end)
        .where(SLAInstance.breached.is_(False))
        .where(Complaint.status.in_(OPEN_STATUSES))
    ).scalar_one()

    if not count:
        return []

    return [
        {
            "type": "sla_risk",
            "severity": "high" if count >= 5 else "medium",
            "message": f"{count} complaint{'s' if count != 1 else ''} may breach SLA within the next 24 hours.",
            "data": {"count": count},
        }
    ]


def _category_trend_insight(db: Session) -> list[dict]:
    now = datetime.now(timezone.utc)
    this_week_start = now - timedelta(days=7)
    last_week_start = now - timedelta(days=14)

    this_week_rows = db.execute(
        select(Complaint.category_id, Complaint.ward_id, func.count())
        .where(Complaint.created_at >= this_week_start)
        .group_by(Complaint.category_id, Complaint.ward_id)
    ).all()
    last_week_rows = db.execute(
        select(Complaint.category_id, Complaint.ward_id, func.count())
        .where(Complaint.created_at >= last_week_start)
        .where(Complaint.created_at < this_week_start)
        .group_by(Complaint.category_id, Complaint.ward_id)
    ).all()
    last_week_map = {(c, w): cnt for c, w, cnt in last_week_rows}

    best: dict | None = None
    for category_id, ward_id, cnt in this_week_rows:
        if category_id is None:
            continue
        prev = last_week_map.get((category_id, ward_id), 0)
        if prev == 0:
            if cnt < 3:
                continue
            pct = 100.0
        else:
            pct = round((cnt - prev) / prev * 100, 1)
        if pct <= 0:
            continue
        if best is None or pct > best["pct"]:
            best = {"category_id": category_id, "ward_id": ward_id, "cnt": cnt, "prev": prev, "pct": pct}

    if not best:
        return []

    category = db.get(ComplaintCategory, best["category_id"]) if best["category_id"] else None
    ward = db.get(Ward, best["ward_id"]) if best["ward_id"] else None
    category_name = category.name if category else "Uncategorized"
    ward_name = ward.name if ward else "all wards"

    return [
        {
            "type": "category_trend",
            "severity": "medium",
            "message": (
                f"{category_name} complaints increased {best['pct']:.0f}% this week in {ward_name} "
                f"({best['prev']} -> {best['cnt']})."
            ),
            "data": {
                "category_id": str(best["category_id"]),
                "ward_id": str(best["ward_id"]) if best["ward_id"] else None,
                "previous_count": best["prev"],
                "current_count": best["cnt"],
                "percent_change": best["pct"],
            },
        }
    ]


def _department_load_insight(db: Session) -> list[dict]:
    rows = db.execute(
        select(Complaint.department_id, func.count())
        .where(Complaint.status.in_(OPEN_STATUSES))
        .where(Complaint.department_id.isnot(None))
        .group_by(Complaint.department_id)
        .order_by(func.count().desc())
        .limit(1)
    ).all()

    if not rows:
        return []

    department_id, count = rows[0]
    if count < 5:
        return []

    department = db.get(Department, department_id)
    if not department:
        return []

    return [
        {
            "type": "department_load",
            "severity": "medium",
            "message": f"{department.name} currently has the highest open-complaint load ({count} open complaints).",
            "data": {"department_id": str(department_id), "count": count},
        }
    ]


def generate_insights(db: Session) -> list[dict]:
    insights: list[dict] = []
    insights.extend(_sla_risk_insight(db))
    insights.extend(_category_trend_insight(db))
    insights.extend(_department_load_insight(db))
    return insights
