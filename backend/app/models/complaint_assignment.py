from sqlalchemy import Column, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import AssignmentStatus, pg_enum


class ComplaintAssignment(Base):
    __tablename__ = "complaint_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True
    )
    officer_id = Column(
        UUID(as_uuid=True), ForeignKey("officers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assignment_reason = Column(Text, nullable=True)
    status = Column(
        pg_enum(AssignmentStatus, "assignment_status_enum"), nullable=False, server_default=text("'assigned'")
    )
    assigned_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    accepted_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    officer = relationship("Officer", foreign_keys=[officer_id], lazy="joined")
