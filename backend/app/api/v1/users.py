import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_role
from app.core.exceptions import BadRequestError, NotFoundError
from app.models.enums import RoleName
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole
from app.schemas.common import PaginatedResponse
from app.schemas.user import RoleAssignRequest, UserOut, UserUpdate
from app.services.user_service import get_user_roles

router = APIRouter(tags=["users"])


def _to_user_out(db: Session, user: User) -> UserOut:
    roles = get_user_roles(db, user.id)
    return UserOut.model_validate(user).model_copy(update={"roles": roles})


@router.get("/users/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_user_out(db, user)


@router.patch("/users/me", response_model=UserOut)
def update_me(payload: UserUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language
    db.commit()
    db.refresh(user)
    return _to_user_out(db, user)


@router.get("/users", response_model=PaginatedResponse[UserOut])
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)),
):
    total = db.execute(select(func.count()).select_from(User)).scalar_one()
    rows = db.execute(
        select(User).order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).scalars().all()
    items = [_to_user_out(db, u) for u in rows]
    return PaginatedResponse[UserOut](items=items, total=total, page=page, page_size=page_size)


@router.post("/users/{user_id}/roles", response_model=UserOut)
def assign_role(
    user_id: uuid.UUID,
    payload: RoleAssignRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)),
):
    target_user = db.get(User, user_id)
    if target_user is None:
        raise NotFoundError("User not found.")

    role = db.query(Role).filter(Role.name == payload.role_name).one_or_none()
    if role is None:
        raise BadRequestError(f"Unknown role: {payload.role_name!r}")

    existing = (
        db.query(UserRole)
        .filter(
            UserRole.user_id == target_user.id,
            UserRole.role_id == role.id,
            UserRole.department_id == payload.department_id,
        )
        .one_or_none()
    )
    if existing is None:
        db.add(UserRole(user_id=target_user.id, role_id=role.id, department_id=payload.department_id))
        db.commit()

    return _to_user_out(db, target_user)
