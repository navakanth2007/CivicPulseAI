import uuid
from datetime import datetime
from typing import Optional

from app.schemas.common import ORMBase


class NotificationOut(ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    type: str
    title: str
    body: Optional[str] = None
    is_read: bool
    related_complaint_id: Optional[uuid.UUID] = None
    created_at: datetime
