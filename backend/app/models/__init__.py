"""
Import every model module here so that:
  1. app.db.base.Base.metadata is fully populated (useful for Alembic
     autogenerate / introspection / tests), and
  2. relationship() string references between models resolve correctly
     regardless of which module is imported first.
"""
from app.models.role import Role  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.department import Department  # noqa: F401
from app.models.user_role import UserRole  # noqa: F401
from app.models.ward import Ward  # noqa: F401
from app.models.officer import Officer  # noqa: F401
from app.models.complaint_category import ComplaintCategory  # noqa: F401
from app.models.complaint import Complaint  # noqa: F401
from app.models.complaint_attachment import ComplaintAttachment  # noqa: F401
from app.models.complaint_assignment import ComplaintAssignment  # noqa: F401
from app.models.complaint_status_history import ComplaintStatusHistory  # noqa: F401
from app.models.ai_analysis import AIAnalysis  # noqa: F401
from app.models.duplicate_match import DuplicateMatch  # noqa: F401
from app.models.ai_recommendation import AIRecommendation  # noqa: F401
from app.models.knowledge_document import KnowledgeDocument  # noqa: F401
from app.models.knowledge_chunk import KnowledgeChunk  # noqa: F401
from app.models.sla_policy import SLAPolicy  # noqa: F401
from app.models.sla_instance import SLAInstance  # noqa: F401
from app.models.resolution_evidence import ResolutionEvidence  # noqa: F401
from app.models.resolution_verification import ResolutionVerification  # noqa: F401
from app.models.citizen_feedback import CitizenFeedback  # noqa: F401
from app.models.notification import Notification  # noqa: F401
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.magic_link import MagicLinkCode  # noqa: F401

__all__ = [
    "Role",
    "User",
    "Department",
    "UserRole",
    "Ward",
    "Officer",
    "ComplaintCategory",
    "Complaint",
    "ComplaintAttachment",
    "ComplaintAssignment",
    "ComplaintStatusHistory",
    "AIAnalysis",
    "DuplicateMatch",
    "AIRecommendation",
    "KnowledgeDocument",
    "KnowledgeChunk",
    "SLAPolicy",
    "SLAInstance",
    "ResolutionEvidence",
    "ResolutionVerification",
    "CitizenFeedback",
    "Notification",
    "AuditLog",
    "MagicLinkCode",
]
