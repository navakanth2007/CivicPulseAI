"""
SMTP delivery for magic-link login codes. Only active when SMTP_HOST,
SMTP_USERNAME and SMTP_PASSWORD are all set (settings.email_enabled) --
otherwise the mock/dev flow in magic_link.py (code shown on-screen) is the
only delivery path, same as before this module existed.
"""
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def send_magic_link_email(to_email: str, code: str, expires_in_minutes: int) -> bool:
    """Best-effort send. Returns True on success, False on any failure --
    callers must not treat failure as fatal, since the on-screen dev code
    (or a retry) remains the fallback."""
    message = EmailMessage()
    message["Subject"] = f"Your CivicPulse AI login code: {code}"
    message["From"] = settings.smtp_from_address
    message["To"] = to_email
    message.set_content(
        f"Your CivicPulse AI login code is {code}.\n\n"
        f"It expires in {expires_in_minutes} minutes. If you didn't request this, you can ignore this email."
    )
    message.add_alternative(
        f"""\
<html>
  <body style="font-family: sans-serif;">
    <p>Your CivicPulse AI login code is:</p>
    <p style="font-size: 28px; font-weight: bold; letter-spacing: 4px;">{code}</p>
    <p>It expires in {expires_in_minutes} minutes. If you didn't request this, you can ignore this email.</p>
  </body>
</html>
""",
        subtype="html",
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(message)
        logger.info("Sent magic-link email to %s.", to_email)
        return True
    except Exception:
        logger.exception("Failed to send magic-link email to %s.", to_email)
        return False
