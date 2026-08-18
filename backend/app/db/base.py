"""
Declarative base shared by every SQLAlchemy model.

NOTE: the actual schema (tables, enums, indexes, the fixed `roles` seed rows)
is created by backend/db/init/001_schema.sql (and backend/db/init/002_magic_link.sql)
against a plain PostgreSQL instance (no extensions beyond the built-in
pgcrypto, no pgvector required). Run those files manually (e.g. via psql)
against a fresh database; this application does NOT call
Base.metadata.create_all() -- the models below exist purely to map onto
that already-created schema. Alembic (see app/db/migrations/) is scaffolded
for future incremental changes.
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
