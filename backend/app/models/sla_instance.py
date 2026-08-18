from sqlalchemy import Boolean, Column, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import SLAStatus, pg_enum


class SLAInstance(Base):
    __tablename__ = "sla_instances"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    sla_policy_id = Column(UUID(as_uuid=True), ForeignKey("sla_policies.id", ondelete="CASCADE"), nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False, index=True)
    escalated_at = Column(DateTime(timezone=True), nullable=True)
    breached = Column(Boolean, nullable=False, server_default=text("false"))
    status = Column(pg_enum(SLAStatus, "sla_status_enum"), nullable=False, server_default=text("'on_track'"))
