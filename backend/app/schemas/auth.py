from typing import List, Optional

from pydantic import BaseModel, EmailStr

from app.schemas.user import UserOut


class MagicLinkRequestIn(BaseModel):
    email: EmailStr


class MagicLinkRequestOut(BaseModel):
    email: str
    expires_in_minutes: int
    code: Optional[str] = None  # only ever populated when APP_ENV=development


class MagicLinkVerifyIn(BaseModel):
    email: EmailStr
    code: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class OAuthFixture(BaseModel):
    code: str
    email: str
    name: str


class OAuthAuthorizeOut(BaseModel):
    authorize_url: str
    # Populated only when AUTH_PROVIDER=mock, so the frontend can render an
    # "pick a demo account" chooser instead of a real consent screen.
    fixtures: List[OAuthFixture] = []
