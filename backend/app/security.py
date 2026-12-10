import hashlib
import secrets
from collections import OrderedDict, deque
from datetime import timedelta
from threading import Lock
from time import monotonic

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import HTTPException, Request, Response
from sqlalchemy import delete, select

from .database import Session, User, now

COOKIE = "pilot_session"
HASHER = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=2)
DUMMY_HASH = HASHER.hash(secrets.token_urlsafe(32))


def password_matches(stored: str | None, candidate: str) -> bool:
    try:
        return HASHER.verify(stored or DUMMY_HASH, candidate) and stored is not None
    except (InvalidHashError, VerificationError):
        return False


def token_hash(token: str):
    return hashlib.sha256(token.encode()).hexdigest()


def set_session(db, response: Response, request: Request, user: User):
    settings = request.app.state.config
    expiry = now() + timedelta(hours=settings.session_hours)
    token = secrets.token_urlsafe(32)
    db.execute(delete(Session).where(Session.expires_at <= now()))
    if previous := request.cookies.get(COOKIE):
        db.execute(delete(Session).where(Session.token_hash == token_hash(previous)))
    db.add(Session(token_hash=token_hash(token), user_id=user.id, expires_at=expiry))
    db.commit()
    response.set_cookie(
        COOKIE, token, httponly=True, secure=settings.secure_cookies,
        samesite="none" if settings.cross_site_cookies else "lax",
        max_age=settings.session_hours * 3600, path="/",
    )


def current_user(db, request: Request, required=True):
    token = "" if request.app.state.config.guest_only else request.cookies.get(COOKIE, "")
    user = None
    if token:
        user = db.scalar(select(User).join(Session).where(Session.token_hash == token_hash(token), Session.expires_at > now()))
    if required and user is None:
        raise HTTPException(401, "Sign in to access your account.")
    return user


class RateLimiter:
    def __init__(self):
        self.buckets = OrderedDict()
        self.lock = Lock()

    def hit(self, address, group, maximum, window=60):
        key = (address, group)
        timestamp = monotonic()
        with self.lock:
            events = self.buckets.setdefault(key, deque())
            self.buckets.move_to_end(key)
            if len(self.buckets) > 4096:
                self.buckets.popitem(last=False)
            while events and events[0] <= timestamp - window:
                events.popleft()
            if len(events) >= maximum:
                raise HTTPException(429, "Too many requests. Try again shortly.", {"Retry-After": str(window)})
            events.append(timestamp)
