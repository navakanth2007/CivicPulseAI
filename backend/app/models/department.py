from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.sql import text

from app.db.base import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(String(150), nullable=False)
    code = Column(String(30), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    keywords = Column(ARRAY(String), nullable=False, server_default=text("'{}'"))
    default_sla_hours = Column(Integer, nullable=False, server_default=text("72"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
