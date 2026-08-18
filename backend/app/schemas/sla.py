import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.common import ORMBase


class SLAPolicyOut(ORMBase):
    id: uuid.UUID
    department_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    priority: str
    resolution_hours: int
    escalation_hours: int


class SLAInstanceOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    sla_policy_id: uuid.UUID
    due_at: datetime
    escalated_at: Optional[datetime] = None
    breached: bool
    status: str


class SLAAtRiskItem(BaseModel):
    complaint_id: uuid.UUID
    complaint_number: str
    title: str
    department_id: Optional[uuid.UUID] = None
    priority: str
    due_at: datetime
    status: str
    hours_remaining: float
