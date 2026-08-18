import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=3)
    ward_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None  # citizen's own guess; AI may confirm or override
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    location_address: Optional[str] = None
    language: str = "en"
    source: str = "web"


class ComplaintAttachmentOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    file_url: str
    file_type: Optional[str] = None
    is_before_photo: bool
    is_after_photo: bool
    created_at: datetime


class ComplaintOut(ORMBase):
    id: uuid.UUID
    complaint_number: str
    citizen_id: uuid.UUID
    category_id: Optional[uuid.UUID] = None
    category_name: Optional[str] = None
    department_id: Optional[uuid.UUID] = None
    department_name: Optional[str] = None
    ward_id: Optional[uuid.UUID] = None
    title: str
    description: str
    status: str
    priority: str
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    location_address: Optional[str] = None
    language: str
    source: str
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


class ComplaintCreateResult(BaseModel):
    complaint: ComplaintOut
    ai_analysis_applied: bool
    duplicate_warning: bool
    duplicate_count: int
    auto_assigned: bool


class ComplaintStatusHistoryOut(ORMBase):
    id: uuid.UUID
    old_status: Optional[str] = None
    new_status: str
    changed_by: Optional[uuid.UUID] = None
    notes: Optional[str] = None
    created_at: datetime


class ComplaintTimelineOut(BaseModel):
    complaint_id: uuid.UUID
    history: List[ComplaintStatusHistoryOut]


class FeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None


class FeedbackOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    citizen_id: uuid.UUID
    rating: int
    comment: Optional[str] = None
    created_at: datetime
