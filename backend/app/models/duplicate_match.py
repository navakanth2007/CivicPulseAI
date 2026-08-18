from sqlalchemy import Column, DateTime, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import DuplicateMethod, DuplicateStatus, pg_enum


class DuplicateMatch(Base):
    __tablename__ = "duplicate_matches"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True
    )
    matched_complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False
    )
    similarity_score = Column(Numeric(4, 3), nullable=False)
    method = Column(
        pg_enum(DuplicateMethod, "duplicate_method_enum"), nullable=False, server_default=text("'mock_vector'")
    )
    status = Column(
        pg_enum(DuplicateStatus, "duplicate_status_enum"), nullable=False, server_default=text("'pending_review'")
    )
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    matched_complaint = relationship("Complaint", foreign_keys=[matched_complaint_id], lazy="joined")
