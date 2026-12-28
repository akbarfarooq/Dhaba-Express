from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.database import SessionDep
from app.models import RefreshSession, User, utcnow
from app.schemas import Token, UserCreate, UserPublic
from app.security import CurrentUser, authenticate, create_access_token, hasher, invalid_credentials

router = APIRouter(prefix="/auth", tags=["auth"])
COOKIE = "dhaba_refresh"


def digest(raw: str) -> str:
    return sha256(raw.encode()).hexdigest()


def issue_session(session: SessionDep, response: Response, user: User) -> Token:
    settings = get_settings()
    lifetime = timedelta(days=settings.refresh_days)
    raw = token_urlsafe(32)
    session.execute(delete(RefreshSession).where(
        RefreshSession.user_id == user.id, RefreshSession.expires_at <= utcnow()
    ))
    session.add(RefreshSession(digest=digest(raw), user_id=user.id, expires_at=utcnow() + lifetime))
    session.commit()
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        COOKIE, raw, max_age=int(lifetime.total_seconds()), path="/auth", httponly=True,
        secure=settings.secure_cookies, samesite="lax",
    )
    return Token(access_token=create_access_token(user.username))


def check_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    if origin is not None and origin not in [own_origin, *get_settings().origins]:
        raise HTTPException(403, "Origin is not allowed")


@router.post("/register", status_code=201)
def register(body: UserCreate, session: SessionDep) -> UserPublic:
    user = User(username=body.username, password_hash=hasher.hash(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        raise HTTPException(409, "Username already taken") from error
    return UserPublic.model_validate(user)


@router.post("/token")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    request: Request,
    response: Response,
) -> Token:
    check_origin(request)
    user = authenticate(session, form.username, form.password)
    if user is None:
        raise invalid_credentials()
    return issue_session(session, response, user)


@router.get("/me")
def me(user: CurrentUser) -> UserPublic:
    return UserPublic.model_validate(user)


@router.post("/refresh")
def refresh(request: Request, response: Response, session: SessionDep) -> Token:
    check_origin(request)
    raw = request.cookies.get(COOKIE)
    if not raw:
        raise invalid_credentials()
    user_id = session.execute(
        delete(RefreshSession)
        .where(RefreshSession.digest == digest(raw), RefreshSession.expires_at > utcnow())
        .returning(RefreshSession.user_id)
    ).scalar_one_or_none()
    user = session.get(User, user_id) if user_id is not None else None
    if user is None:
        raise invalid_credentials()
    return issue_session(session, response, user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, session: SessionDep) -> None:
    check_origin(request)
    raw = request.cookies.get(COOKIE)
    if raw:
        session.execute(delete(RefreshSession).where(RefreshSession.digest == digest(raw)))
        session.commit()
    response.delete_cookie(COOKIE, path="/auth", secure=get_settings().secure_cookies, httponly=True, samesite="lax")
