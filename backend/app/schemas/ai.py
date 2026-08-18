import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from app.schemas.common import ORMBase


class AIAnalysisOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    provider: str
    suggested_category_id: Optional[uuid.UUID] = None
    suggested_department_id: Optional[uuid.UUID] = None
    suggested_priority: Optional[str] = None
    sentiment: Optional[str] = None
    summary: Optional[str] = None
    confidence_score: Optional[float] = None
    raw_response: Optional[Dict[str, Any]] = None
    created_at: datetime


class DuplicateMatchOut(ORMBase):
    id: uuid.UUID
    complaint_id: uuid.UUID
    matched_complaint_id: uuid.UUID
    similarity_score: float
    method: str
    status: str
    created_at: datetime
