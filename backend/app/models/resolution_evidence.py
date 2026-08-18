from sqlalchemy import Column, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import EvidenceType, pg_enum


class ResolutionEvidence(Base):
    __tablename__ = "resolution_evidence"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True
    )
    officer_id = Column(UUID(as_uuid=True), ForeignKey("officers.id", ondelete="CASCADE"), nullable=False)
    evidence_type = Column(pg_enum(EvidenceType, "evidence_type_enum"), nullable=False)
    file_url = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
