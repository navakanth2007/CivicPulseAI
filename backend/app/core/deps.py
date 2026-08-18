"""
Shared FastAPI dependencies: DB session, current-user resolution, and
role-based access control.

Role checks always hit the database fresh (require_role queries user_roles
on every request) -- the JWT itself carries no role information, so a role
change takes effect on the user's very next request rather than requiring
re-login.
"""
import uuid
from typing import Iterable

import jwt
from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole


def get_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Missing or malformed Authorization header.")
    return authorization.split(" ", 1)[1].strip()


def get_current_user(
    token: str = Depends(get_bearer_token),
    db: Session = Depends(get_db),
) -> User:
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Session expired, please sign in again.")
    except jwt.PyJWTError:
        raise UnauthorizedError("Invalid authentication token.")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid authentication token.")

    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        raise UnauthorizedError("Invalid authentication token.")

    user = db.get(User, user_uuid)
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive.")
    return user


def get_current_user_optional(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    try:
        return get_current_user(token=token, db=db)
    except UnauthorizedError:
        return None


def get_user_role_names(db: Session, user_id: uuid.UUID) -> set[str]:
    rows = db.execute(
        select(Role.name).join(UserRole, UserRole.role_id == Role.id).where(UserRole.user_id == user_id)
    ).all()
    return {r[0] for r in rows}


def require_role(*role_names: str):
    """
    Dependency factory: require_role("government_admin", "super_admin")
    Raises 403 if the current user holds none of the given roles.
    """
    required: Iterable[str] = role_names

    def _dependency(
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        held = get_user_role_names(db, user.id)
        if not held.intersection(required):
            raise ForbiddenError("You do not have permission to perform this action.")
        return user

    return _dependency
