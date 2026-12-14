"""Sinh, lưu và kiểm tra mã OTP.

Mã gốc chỉ tồn tại trong bộ nhớ và trong email; database lưu HMAC-SHA256 của mã.
Vì cùng một mã luôn cho cùng một HMAC, index UNIQUE trên code_hash (lọc status = 'ACTIVE')
bảo đảm hai OTP đang hiệu lực không bao giờ trùng nhau, kể cả khi sinh đồng thời.
"""

import hashlib
import hmac
import secrets
from uuid import UUID

from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from services.common.config import get_settings

settings = get_settings()


def hash_code(code: str) -> str:
    return hmac.new(settings.otp_secret.encode(), code.encode(), hashlib.sha256).hexdigest()


def matches(code: str, code_hash: str) -> bool:
    return hmac.compare_digest(hash_code(code), code_hash)


def expire_stale(conn: Connection) -> None:
    conn.execute(text("UPDATE otps SET status = 'EXPIRED'"
                      " WHERE status = 'ACTIVE' AND expires_at <= now()"))


def issue(conn: Connection, payment_id: UUID) -> tuple[str, object]:
    """Thu hồi OTP cũ của giao dịch (nếu có) rồi cấp mã mới. Trả về (mã, expires_at)."""
    expire_stale(conn)
    conn.execute(
        text("UPDATE otps SET status = 'REVOKED' WHERE payment_id = :p AND status = 'ACTIVE'"),
        {"p": payment_id},
    )
    for _ in range(20):
        code = f"{secrets.randbelow(1_000_000):06d}"
        try:
            with conn.begin_nested():  # SAVEPOINT: trùng mã thì chỉ lùi lại lần chèn này
                row = conn.execute(
                    text(
                        "INSERT INTO otps (payment_id, code_hash, status, expires_at)"
                        " VALUES (:p, :h, 'ACTIVE', now() + make_interval(secs => :ttl))"
                        " RETURNING expires_at"
                    ),
                    {"p": payment_id, "h": hash_code(code), "ttl": settings.otp_ttl_seconds},
                ).one()
            return code, row.expires_at
        except IntegrityError:
            continue
    raise RuntimeError("Không sinh được OTP không trùng sau 20 lần thử")
