from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai import rag_service
from app.core.deps import get_current_user, get_db, require_role
from app.models.enums import RoleName
from app.models.user import User
from app.schemas.rag import CivicAIAskIn, CivicAIAskOut, IngestOut
from app.services import knowledge_service

router = APIRouter(tags=["civicai"])


@router.post("/civicai/ask", response_model=CivicAIAskOut)
def civicai_ask(payload: CivicAIAskIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    result = rag_service.ask(db, payload.question)
    return CivicAIAskOut(**result)


@router.post("/rag/query", response_model=CivicAIAskOut)
def rag_query(payload: CivicAIAskIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Alias of /civicai/ask, kept for API-naming-convention compatibility."""
    result = rag_service.ask(db, payload.question)
    return CivicAIAskOut(**result)


@router.post("/rag/ingest", response_model=IngestOut)
def rag_ingest(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)),
):
    result = knowledge_service.ingest_knowledge_base(db)
    return IngestOut(**result)
