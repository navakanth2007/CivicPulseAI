from sqlalchemy import Column, DateTime, ForeignKey, Numeric, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import RecommendationType, pg_enum


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recommendation_type = Column(pg_enum(RecommendationType, "recommendation_type_enum"), nullable=False)
    content = Column(Text, nullable=False)
    source_chunks = Column(JSONB, nullable=True)
    confidence = Column(Numeric(4, 3), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
