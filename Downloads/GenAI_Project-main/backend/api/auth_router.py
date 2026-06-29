"""JWT auth endpoints: /api/auth/register, /api/auth/login, /api/auth/me"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Header, HTTPException
from passlib.context import CryptContext
from pydantic import BaseModel

from .storage import create_user, get_user_by_email, get_user_by_id

router = APIRouter(prefix="/api/auth")

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


_ALGO = "HS256"
_EXPIRE_DAYS = 30


# ── helpers ───────────────────────────────────────────────────────────────────

def _jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET", "").strip()
    if len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="Authentication is unavailable because JWT_SECRET is not securely configured",
        )
    return secret


def _make_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(days=_EXPIRE_DAYS),
    }
    return jwt.encode(payload, _jwt_secret(), algorithm=_ALGO)


def _decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, _jwt_secret(), algorithms=[_ALGO])
    except HTTPException:
        raise
    except Exception:
        return None


def _user_from_header(authorization: str | None) -> dict:
    """Decode Bearer token and return user dict, or raise 401."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = _decode_token(authorization[7:])
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# ── schemas ───────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str


class LoginRequest(BaseModel):
    email: str
    password: str


# ── endpoints ─────────────────────────────────────────────────────────────────

@router.post("/register", status_code=201)
async def register(req: RegisterRequest):
    if get_user_by_email(req.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    user = create_user(req.email.strip().lower(), req.name.strip(), _pwd.hash(req.password))
    token = _make_token(user["id"], user["email"])
    return {"access_token": token, "user": {"id": user["id"], "email": user["email"], "name": user["name"]}}


@router.post("/login")
async def login(req: LoginRequest):
    user = get_user_by_email(req.email.strip().lower())
    if not user or not _pwd.verify(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = _make_token(user["id"], user["email"])
    return {"access_token": token, "user": {"id": user["id"], "email": user["email"], "name": user["name"]}}


@router.get("/me")
async def me(authorization: str | None = Header(default=None)):
    user = _user_from_header(authorization)
    return {"id": user["id"], "email": user["email"], "name": user["name"]}
