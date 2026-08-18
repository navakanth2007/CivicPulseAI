"""
Maps onto the (new, additive) magic_link_codes table defined in
backend/db/init/002_magic_link.sql. Only used as a durable fallback /
audit trail; app.auth.magic_link keeps a fast in-memory cache as the
primary store for this demo pass (see that module's docstring).
"""
from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from app.db.base import Base


class MagicLinkCode(Base):
    __tablename__ = "magic_link_codes"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    email = Column(String(255), nullable=False, index=True)
    code = Column(String(6), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    consumed = Column(Boolean, nullable=False, server_default=text("false"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
