from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Numeric, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import VerificationMethod, pg_enum


class ResolutionVerification(Base):
    __tablename__ = "resolution_verifications"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True
    )
    method = Column(
        pg_enum(VerificationMethod, "verification_method_enum"), nullable=False, server_default=text("'mock'")
    )
    match_score = Column(Numeric(4, 3), nullable=True)
    verified = Column(Boolean, nullable=False, server_default=text("false"))
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
