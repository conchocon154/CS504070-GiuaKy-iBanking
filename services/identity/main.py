"""Identity service: đăng nhập, cấp JWT, hồ sơ người dùng."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends
from pydantic import BaseModel, Field
from sqlalchemy import text

from services.common.app import create_app
from services.common.config import get_settings
from services.common.db import make_engine
from services.common.errors import ApiError
from services.common.internal import current_user_id

settings = get_settings()
engine = make_engine("identity")
app = create_app("identity-service", "Xác thực người dùng và quản lý hồ sơ")

# Hash giả để so sánh khi username không tồn tại, tránh lộ qua thời gian phản hồi.
_DUMMY_HASH = bcrypt.hashpw(b"dummy", bcrypt.gensalt(rounds=10))


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class UserProfile(BaseModel):
    id: int
    username: str
    full_name: str
    phone: str
    email: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: UserProfile


def _get_user(user_id: int) -> UserProfile:
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT id, username, full_name, phone, email FROM users WHERE id = :id"),
            {"id": user_id},
        ).mappings().first()
    if row is None:
        raise ApiError(404, "USER_NOT_FOUND", "Không tìm thấy người dùng")
    return UserProfile(**row)


@app.post("/auth/login", response_model=LoginResponse, tags=["auth"])
def login(body: LoginRequest):
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT id, password_hash FROM users WHERE username = :u"),
            {"u": body.username},
        ).first()
    stored = row.password_hash.encode() if row else _DUMMY_HASH
    if not bcrypt.checkpw(body.password.encode(), stored) or row is None:
        raise ApiError(401, "INVALID_CREDENTIALS", "Sai tên đăng nhập hoặc mật khẩu")

    ttl = settings.jwt_expire_minutes * 60
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(row.id), "iat": now, "exp": now + timedelta(seconds=ttl)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    return LoginResponse(access_token=token, expires_in=ttl, user=_get_user(row.id))


@app.get("/users/me", response_model=UserProfile, tags=["users"])
def me(user_id: int = Depends(current_user_id)):
    return _get_user(user_id)


@app.get("/internal/users/{user_id}", response_model=UserProfile, tags=["internal"])
def get_user(user_id: int):
    return _get_user(user_id)
