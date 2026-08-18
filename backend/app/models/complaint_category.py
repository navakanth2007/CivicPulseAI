from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import text

from app.db.base import Base


class ComplaintCategory(Base):
    __tablename__ = "complaint_categories"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(String(150), nullable=False)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    parent_category_id = Column(
        UUID(as_uuid=True), ForeignKey("complaint_categories.id", ondelete="SET NULL"), nullable=True
    )
    keywords = Column(ARRAY(String), nullable=False, server_default=text("'{}'"))

    department = relationship("Department", foreign_keys=[department_id], lazy="joined")
