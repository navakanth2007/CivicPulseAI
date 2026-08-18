"""
JWT helpers. Tokens are intentionally minimal: they carry only the user id
(as `sub`) and standard expiry claims. Roles are NEVER embedded in the token
-- they are looked up fresh from `user_roles` on every request that needs
them (see app.core.deps.require_role) so that role changes take effect
immediately without needing the user to re-authenticate.

No password hashing lives here: the schema has no password column. Auth is
magic-link (email) or mocked/real OAuth only.
"""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

import jwt

from app.core.config import settings

ALGORITHM = settings.JWT_ALGORITHM


def create_access_token(user_id: uuid.UUID | str, expires_minutes: int | None = None) -> str:
    expire_minutes = expires_minutes if expires_minutes is not None else settings.JWT_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
        "type": "access",
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Raises jwt.PyJWTError subclasses on failure -- callers should catch and
    translate to a 401."""
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
