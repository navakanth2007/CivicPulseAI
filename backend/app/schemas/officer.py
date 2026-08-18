import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr

from app.schemas.common import ORMBase


class OfficerOut(ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    department_id: uuid.UUID
    ward_id: Optional[uuid.UUID] = None
    designation: Optional[str] = None
    is_available: bool
    max_active_complaints: int
    full_name: str
    email: str
    department_name: Optional[str] = None
    ward_name: Optional[str] = None


class OfficerCreate(BaseModel):
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    department_id: uuid.UUID
    ward_id: Optional[uuid.UUID] = None
    designation: Optional[str] = None
    max_active_complaints: int = 15


class AssignmentCreate(BaseModel):
    officer_id: Optional[uuid.UUID] = None  # omit to accept the AI-recommended officer
    reason: Optional[str] = None


class AssignmentOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    officer_id: uuid.UUID
    assignment_reason: Optional[str] = None
    status: str
    assigned_at: datetime
    accepted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class OfficerStatusUpdate(BaseModel):
    status: str  # complaint_status_enum value, e.g. "in_progress"
    notes: Optional[str] = None


class ResolutionEvidenceCreate(BaseModel):
    evidence_type: str  # before_photo | after_photo | note
    file_url: Optional[str] = None
    notes: Optional[str] = None


class ResolutionEvidenceOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    officer_id: uuid.UUID
    evidence_type: str
    file_url: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime


class ResolveComplaintIn(BaseModel):
    notes: Optional[str] = None


class ResolutionVerificationOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    method: str
    match_score: Optional[float] = None
    verified: bool
    notes: Optional[str] = None
    created_at: datetime


class ResolveComplaintResult(BaseModel):
    verification: ResolutionVerificationOut
