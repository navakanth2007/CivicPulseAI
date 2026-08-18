import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from app.schemas.complaint import ComplaintOut


class StatusBreakdownItem(BaseModel):
    status: str
    count: int


class CategoryBreakdownItem(BaseModel):
    category_id: Optional[uuid.UUID] = None
    category_name: str
    count: int


class DepartmentBreakdownItem(BaseModel):
    department_id: Optional[uuid.UUID] = None
    department_name: str
    count: int


class CitizenDashboardOut(BaseModel):
    total_complaints: int
    open_complaints: int
    resolved_complaints: int
    recent_complaints: List[ComplaintOut]


class OfficerDashboardOut(BaseModel):
    assigned_count: int
    in_progress_count: int
    completed_count: int
    at_risk_count: int
    queue: List[ComplaintOut]


class AdminDashboardOut(BaseModel):
    total_complaints: int
    status_breakdown: List[StatusBreakdownItem]
    category_breakdown: List[CategoryBreakdownItem]
    department_breakdown: List[DepartmentBreakdownItem]
    sla_on_track: int
    sla_at_risk: int
    sla_breached: int
    avg_resolution_hours: Optional[float] = None


class InsightOut(BaseModel):
    type: str
    severity: str
    message: str
    data: Dict[str, Any]
