"""
Application-level exceptions and the consistent error envelope used by
main.py's exception handlers.

Every unhandled error surfaced to a client looks like:

    {
        "success": false,
        "message": "...",
        "error_code": "...",
        "trace_id": "..."
    }

Stack traces are never included in the response body -- they are logged
server-side only (see main.py).
"""
from typing import Any, Optional


class AppError(Exception):
    """Base class for application errors that map to a clean HTTP response."""

    status_code: int = 400
    error_code: str = "app_error"

    def __init__(self, message: str, *, status_code: Optional[int] = None,
                 error_code: Optional[str] = None, details: Optional[Any] = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details


class NotFoundError(AppError):
    status_code = 404
    error_code = "not_found"


class ValidationAppError(AppError):
    status_code = 422
    error_code = "validation_error"


class UnauthorizedError(AppError):
    status_code = 401
    error_code = "unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    error_code = "forbidden"


class ConflictError(AppError):
    status_code = 409
    error_code = "conflict"


class BadRequestError(AppError):
    status_code = 400
    error_code = "bad_request"
