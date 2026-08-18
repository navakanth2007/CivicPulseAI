from sqlalchemy import Column, DateTime, ForeignKey, Numeric, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import text

from app.db.base import Base
from app.models.enums import AIProviderEnum, ComplaintPriority, Sentiment, pg_enum


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider = Column(pg_enum(AIProviderEnum, "ai_provider_enum"), nullable=False, server_default=text("'mock'"))
    suggested_category_id = Column(
        UUID(as_uuid=True), ForeignKey("complaint_categories.id", ondelete="SET NULL"), nullable=True
    )
    suggested_department_id = Column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    suggested_priority = Column(pg_enum(ComplaintPriority, "complaint_priority_enum"), nullable=True)
    sentiment = Column(pg_enum(Sentiment, "sentiment_enum"), nullable=True)
    summary = Column(Text, nullable=True)
    confidence_score = Column(Numeric(4, 3), nullable=True)
    raw_response = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
