from sqlalchemy import Column, DateTime, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import ComplaintPriority, pg_enum


class SLAPolicy(Base):
    __tablename__ = "sla_policies"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id", ondelete="CASCADE"), nullable=True)
    category_id = Column(
        UUID(as_uuid=True), ForeignKey("complaint_categories.id", ondelete="CASCADE"), nullable=True
    )
    priority = Column(pg_enum(ComplaintPriority, "complaint_priority_enum"), nullable=False)
    resolution_hours = Column(Integer, nullable=False)
    escalation_hours = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
