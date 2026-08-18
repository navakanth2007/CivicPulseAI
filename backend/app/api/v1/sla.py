import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_role
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.complaint import Complaint
from app.models.enums import RoleName
from app.models.sla_instance import SLAInstance
from app.models.sla_policy import SLAPolicy
from app.models.user import User
from app.schemas.sla import SLAAtRiskItem, SLAInstanceOut, SLAPolicyOut
from app.services import complaint_service, sla_service

router = APIRouter(tags=["sla"])


@router.get("/sla/policies", response_model=List[SLAPolicyOut])
def list_policies(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.execute(select(SLAPolicy)).scalars().all()


@router.get("/complaints/{complaint_id}/sla", response_model=SLAInstanceOut)
def get_complaint_sla(complaint_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    if not complaint_service.user_can_access_complaint(db, user, complaint):
        raise ForbiddenError("You do not have access to this complaint.")

    instance = db.execute(
        select(SLAInstance).where(SLAInstance.complaint_id == complaint.id)
    ).scalar_one_or_none()
    if instance is None:
        raise NotFoundError("No SLA instance exists yet for this complaint (it has no department assigned).")

    policy = db.get(SLAPolicy, instance.sla_policy_id)
    live_status = sla_service.effective_status(instance, policy, complaint.status)
    return SLAInstanceOut.model_validate(instance).model_copy(update={"status": live_status})


@router.get("/sla/at-risk", response_model=List[SLAAtRiskItem])
def sla_at_risk(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(RoleName.DEPARTMENT_MANAGER, RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)),
):
    rows = sla_service.list_at_risk(db)
    return [SLAAtRiskItem(**row) for row in rows]
