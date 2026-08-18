import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr

from app.schemas.common import ORMBase


class UserOut(ORMBase):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    preferred_language: str
    auth_provider: str
    is_active: bool
    created_at: datetime
    roles: List[str] = []


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    preferred_language: Optional[str] = None


class RoleAssignRequest(BaseModel):
    role_name: str
    department_id: Optional[uuid.UUID] = None
