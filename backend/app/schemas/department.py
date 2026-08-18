import uuid
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class DepartmentOut(ORMBase):
    id: uuid.UUID
    name: str
    code: str
    description: Optional[str] = None
    keywords: List[str] = []
    default_sla_hours: int


class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    code: str = Field(..., min_length=2, max_length=30)
    description: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    default_sla_hours: int = Field(72, ge=1)


class WardOut(ORMBase):
    id: uuid.UUID
    name: str
    code: str
    city: str
    center_lat: Optional[float] = None
    center_lng: Optional[float] = None


class ComplaintCategoryOut(ORMBase):
    id: uuid.UUID
    name: str
    department_id: Optional[uuid.UUID] = None
    parent_category_id: Optional[uuid.UUID] = None
    keywords: List[str] = []
