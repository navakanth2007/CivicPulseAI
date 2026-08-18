"""
Python mirrors of the Postgres ENUM types created in
backend/db/init/001_schema.sql. Values must match exactly.
"""
import enum

from sqlalchemy import Enum as SAEnum


class AuthProvider(str, enum.Enum):
    email = "email"
    google = "google"
    microsoft = "microsoft"


class ComplaintStatus(str, enum.Enum):
    submitted = "submitted"
    ai_analyzed = "ai_analyzed"
    assigned = "assigned"
    in_progress = "in_progress"
    resolved = "resolved"
    verified = "verified"
    closed = "closed"
    reopened = "reopened"


class ComplaintPriority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class ComplaintSource(str, enum.Enum):
    web = "web"
    voice = "voice"


class AssignmentStatus(str, enum.Enum):
    assigned = "assigned"
    accepted = "accepted"
    in_progress = "in_progress"
    completed = "completed"
    reassigned = "reassigned"


class AIProviderEnum(str, enum.Enum):
    mock = "mock"
    azure = "azure"


class Sentiment(str, enum.Enum):
    negative = "negative"
    neutral = "neutral"
    positive = "positive"


class DuplicateMethod(str, enum.Enum):
    mock_vector = "mock_vector"
    azure_embedding = "azure_embedding"


class DuplicateStatus(str, enum.Enum):
    pending_review = "pending_review"
    confirmed = "confirmed"
    rejected = "rejected"


class RecommendationType(str, enum.Enum):
    department_assignment = "department_assignment"
    resolution_guidance = "resolution_guidance"
    duplicate_flag = "duplicate_flag"


class KnowledgeCategory(str, enum.Enum):
    departments = "departments"
    sla = "sla"
    policies = "policies"
    faq = "faq"
    resolution_guidelines = "resolution_guidelines"


class SLAStatus(str, enum.Enum):
    on_track = "on_track"
    at_risk = "at_risk"
    breached = "breached"
    met = "met"


class EvidenceType(str, enum.Enum):
    before_photo = "before_photo"
    after_photo = "after_photo"
    note = "note"


class VerificationMethod(str, enum.Enum):
    mock = "mock"
    azure_vision = "azure_vision"


def pg_enum(enum_cls: type[enum.Enum], name: str) -> SAEnum:
    """
    Build a SQLAlchemy Enum column type bound to an ENUM type that already
    exists in Postgres (created by the SQL init scripts). create_type=False
    stops SQLAlchemy from ever trying to CREATE TYPE for it (e.g. under
    Alembic autogenerate or a stray metadata.create_all call).
    """
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=True,
        create_type=False,
        values_callable=lambda cls: [e.value for e in cls],
    )


# Fixed role names seeded into the `roles` table by 001_schema.sql. Not a DB
# enum (roles.name is a plain VARCHAR) but kept centralized to avoid typos
# scattered across the codebase.
class RoleName:
    CITIZEN = "citizen"
    FIELD_OFFICER = "field_officer"
    DEPARTMENT_MANAGER = "department_manager"
    GOVERNMENT_ADMIN = "government_admin"
    SUPER_ADMIN = "super_admin"

    ALL = (CITIZEN, FIELD_OFFICER, DEPARTMENT_MANAGER, GOVERNMENT_ADMIN, SUPER_ADMIN)
