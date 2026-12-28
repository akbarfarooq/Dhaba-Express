from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.config import get_settings
from app.database import SQLITE, SessionDep, engine
from app.models import User, utcnow

hasher = PasswordHash.recommended()
DUMMY_HASH = hasher.hash("dummy-account-password")
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token")


def invalid_credentials() -> HTTPException:
    return HTTPException(401, "Incorrect username or password", headers={"WWW-Authenticate": "Bearer"})


def create_access_token(username: str, minutes: int | None = None) -> str:
    settings = get_settings()
    lifetime = settings.token_minutes if minutes is None else minutes
    return jwt.encode(
        {"sub": username, "exp": datetime.now(UTC) + timedelta(minutes=lifetime)},
        settings.secret_key,
        algorithm="HS256",
    )


def user_for_token(session: Session, token: str) -> User:
    try:
        claims = jwt.decode(token, get_settings().secret_key, algorithms=["HS256"], options={"require": ["sub", "exp"]})
    except jwt.InvalidTokenError as error:
        raise invalid_credentials() from error
    user = session.exec(select(User).where(User.username == claims["sub"])).first()
    if user is None:
        raise invalid_credentials()
    return user


def get_current_user(session: SessionDep, token: Annotated[str, Depends(oauth2)]) -> User:
    return user_for_token(session, token)


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_staff(user: CurrentUser) -> User:
    if user.role != "staff":
        raise HTTPException(403, "Staff access required")
    return user


StaffUser = Annotated[User, Depends(require_staff)]


def authenticate(session: Session, username: str, password: str) -> User | None:
    if SQLITE:
        session.execute(text("BEGIN IMMEDIATE"))
    query = select(User).where(User.username == username.strip().lower()).with_for_update()
    user = session.exec(query).first()
    verified = hasher.verify(password, user.password_hash if user else DUMMY_HASH)
    if user is None:
        return None
    now = utcnow()
    if user.locked_until and now < user.locked_until:
        return None
    if user.locked_until:
        user.failed_attempts = 0
        user.locked_until = None
    if verified:
        user.failed_attempts = 0
    else:
        user.failed_attempts += 1
        if user.failed_attempts >= 5:
            user.locked_until = now + timedelta(minutes=1)
    session.add(user)
    session.commit()
    return user if verified else None


def ensure_staff_account() -> None:
    settings = get_settings()
    username = settings.staff_username.strip().lower()
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == username)).first()
        if user is None:
            session.add(User(
                username=username, password_hash=hasher.hash(settings.staff_password.get_secret_value()), role="staff"
            ))
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                user = session.exec(select(User).where(User.username == username)).one()
        if user is not None and user.role != "staff":
            raise RuntimeError("Configured staff username belongs to an existing customer")
