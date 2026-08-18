"""
Magic-link email authentication. Real and fully working. When SMTP_HOST/
SMTP_USERNAME/SMTP_PASSWORD are configured (settings.email_enabled), the
code is actually emailed via app.auth.email_sender; otherwise (or if the
send fails) the APP_ENV=development gate below is how the code reaches
whoever's testing this.

The primary store is a fast in-memory dict keyed by email. A best-effort
durable copy is also written to the `magic_link_codes` table (see
backend/db/init/002_magic_link.sql) purely for audit/history; it is never
read back for verification, so a backend restart invalidates any
outstanding codes (acceptable for a demo pass -- users just request a new
one).
"""
import random
import string
from datetime import datetime, timedelta, timezone
from threading import Lock

from sqlalchemy.orm import Session

from app.auth.email_sender import send_magic_link_email
from app.core.config import settings
from app.core.exceptions import UnauthorizedError
from app.core.logging import get_logger
from app.core.security import create_access_token
from app.models.enums import RoleName
from app.models.magic_link import MagicLinkCode
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole

logger = get_logger(__name__)

CODE_LENGTH = 6
MAX_VERIFY_ATTEMPTS = 5

_lock = Lock()
_store: dict[str, dict] = {}  # email -> {"code": str, "expires_at": datetime, "attempts": int}


def _generate_code() -> str:
    return "".join(random.choices(string.digits, k=CODE_LENGTH))


def request_magic_link(db: Session, email: str) -> dict:
    email = email.strip().lower()
    code = _generate_code()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.MAGIC_LINK_EXPIRE_MINUTES)

    with _lock:
        _store[email] = {"code": code, "expires_at": expires_at, "attempts": 0}

    logger.info("Issued a magic-link code for %s (expires %s).", email, expires_at.isoformat())

    try:
        db.add(MagicLinkCode(email=email, code=code, expires_at=expires_at))
        db.commit()
    except Exception:
        logger.exception("Failed to persist magic-link audit row (non-fatal, in-memory store is authoritative).")
        db.rollback()

    emailed = False
    if settings.email_enabled:
        emailed = send_magic_link_email(email, code, settings.MAGIC_LINK_EXPIRE_MINUTES)

    result: dict = {"email": email, "expires_in_minutes": settings.MAGIC_LINK_EXPIRE_MINUTES}
    if settings.is_development and not emailed:
        # NEVER do this on a real production deployment -- the whole point
        # of a magic link is that the code only ever reaches the user's
        # inbox. Gated strictly behind APP_ENV=development, and only used
        # as a fallback when no SMTP is configured (or the send failed) --
        # once real email delivery succeeds, the code stays out of the
        # response like it would in production.
        result["code"] = code
    return result


def verify_magic_link(db: Session, email: str, code: str) -> tuple[User, str]:
    email = email.strip().lower()
    code = (code or "").strip()

    with _lock:
        entry = _store.get(email)
        if entry is None:
            raise UnauthorizedError("No magic link was requested for this email, or it was already used.")

        if datetime.now(timezone.utc) > entry["expires_at"]:
            del _store[email]
            raise UnauthorizedError("This code has expired. Please request a new magic link.")

        entry["attempts"] += 1
        if entry["attempts"] > MAX_VERIFY_ATTEMPTS:
            del _store[email]
            raise UnauthorizedError("Too many incorrect attempts. Please request a new magic link.")

        if entry["code"] != code:
            raise UnauthorizedError("Incorrect code.")

        del _store[email]  # one-time use

    _mark_audit_row_consumed(db, email, code)

    user = _get_or_create_citizen(db, email)
    token = create_access_token(user.id)
    return user, token


def _mark_audit_row_consumed(db: Session, email: str, code: str) -> None:
    try:
        record = (
            db.query(MagicLinkCode)
            .filter(MagicLinkCode.email == email, MagicLinkCode.code == code, MagicLinkCode.consumed.is_(False))
            .order_by(MagicLinkCode.created_at.desc())
            .first()
        )
        if record is not None:
            record.consumed = True
            db.commit()
    except Exception:
        logger.exception("Failed to mark magic-link audit row consumed (non-fatal).")
        db.rollback()


def _get_or_create_citizen(db: Session, email: str) -> User:
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is not None:
        return user

    user = User(email=email, full_name=email.split("@")[0].replace(".", " ").replace("_", " ").title())
    db.add(user)
    db.flush()

    citizen_role = db.query(Role).filter(Role.name == RoleName.CITIZEN).one_or_none()
    if citizen_role is not None:
        db.add(UserRole(user_id=user.id, role_id=citizen_role.id))

    db.commit()
    db.refresh(user)
    return user
