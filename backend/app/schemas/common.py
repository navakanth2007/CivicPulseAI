"""
Shared response envelopes: pagination wrapper and the consistent error
shape returned by main.py's exception handlers.
"""
from typing import Generic, List, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ORMBase(BaseModel):
    """Base for schemas built directly from SQLAlchemy model instances."""

    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    error_code: str
    trace_id: str
