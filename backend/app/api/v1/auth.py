from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.factory import get_oauth_provider
from app.auth.magic_link import request_magic_link, verify_magic_link
from app.auth.oauth_mock import MockOAuthProvider
from app.core.deps import get_current_user, get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import (
    MagicLinkRequestIn,
    MagicLinkRequestOut,
    MagicLinkVerifyIn,
    OAuthAuthorizeOut,
    OAuthFixture,
    TokenOut,
)
from app.schemas.user import UserOut
from app.services.user_service import get_or_create_oauth_user, get_user_roles

router = APIRouter(prefix="/auth", tags=["auth"])


def _to_user_out(db: Session, user: User) -> UserOut:
    roles = get_user_roles(db, user.id)
    return UserOut.model_validate(user).model_copy(update={"roles": roles})


@router.post("/magic-link/request", response_model=MagicLinkRequestOut)
def magic_link_request(payload: MagicLinkRequestIn, db: Session = Depends(get_db)):
    result = request_magic_link(db, payload.email)
    return MagicLinkRequestOut(**result)


@router.post("/magic-link/verify", response_model=TokenOut)
def magic_link_verify(payload: MagicLinkVerifyIn, db: Session = Depends(get_db)):
    user, token = verify_magic_link(db, payload.email, payload.code)
    return TokenOut(access_token=token, user=_to_user_out(db, user))


@router.get("/oauth/{provider}/start", response_model=OAuthAuthorizeOut)
def oauth_start(provider: str):
    oauth = get_oauth_provider(provider)
    authorize_url = oauth.get_authorize_url()
    fixtures = []
    if isinstance(oauth, MockOAuthProvider):
        fixtures = [OAuthFixture(**fixture) for fixture in oauth.list_fixtures()]
    return OAuthAuthorizeOut(authorize_url=authorize_url, fixtures=fixtures)


@router.get("/oauth/{provider}/callback", response_model=TokenOut)
def oauth_callback(provider: str, code: str = Query(...), db: Session = Depends(get_db)):
    oauth = get_oauth_provider(provider)
    identity = oauth.handle_callback(code)
    user = get_or_create_oauth_user(
        db,
        provider=provider,
        external_id=identity["external_id"],
        email=identity["email"],
        name=identity.get("name"),
    )
    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=_to_user_out(db, user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_user_out(db, user)


@router.post("/logout")
def logout(user: User = Depends(get_current_user)):
    # JWTs are stateless -- there is no server-side session to invalidate.
    # The frontend just discards the token; this endpoint exists so it has
    # a consistent call to make on logout.
    return {"success": True, "message": "Logged out."}
