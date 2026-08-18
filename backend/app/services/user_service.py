"""
Shared find-or-create-user logic used by both the OAuth callback route and
(indirectly) magic-link auth. Every new user is seeded with the `citizen`
role -- staff/officer/admin roles are granted later by an admin via
`POST /users/{id}/roles`.
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.enums import AuthProvider, RoleName
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole

logger = get_logger(__name__)


def get_or_create_oauth_user(
    db: Session,
    provider: str,
    external_id: str,
    email: str,
    name: Optional[str] = None,
) -> User:
    email = (email or "").strip().lower()
    try:
        auth_provider = AuthProvider(provider)
    except ValueError:
        auth_provider = AuthProvider.email

    user = db.query(User).filter(User.email == email).one_or_none()
    if user is not None:
        # Keep external id / provider in sync in case this account was
        # first created via magic link and is now also linked to OAuth.
        if not user.external_auth_id:
            user.external_auth_id = external_id
            user.auth_provider = auth_provider
            db.commit()
            db.refresh(user)
        return user

    user = User(
        email=email,
        full_name=name or email.split("@")[0].replace(".", " ").title(),
        auth_provider=auth_provider,
        external_auth_id=external_id,
    )
    db.add(user)
    db.flush()

    citizen_role = db.query(Role).filter(Role.name == RoleName.CITIZEN).one_or_none()
    if citizen_role is not None:
        db.add(UserRole(user_id=user.id, role_id=citizen_role.id))

    db.commit()
    db.refresh(user)
    logger.info("Created new user %s via %s OAuth.", user.email, provider)
    return user


def get_user_roles(db: Session, user_id) -> list[str]:
    rows = (
        db.query(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user_id)
        .all()
    )
    return [r[0] for r in rows]
