"""Dựng toàn bộ hệ thống cho bộ test.

- Database riêng có hậu tố _test, tạo lại sạch trước mỗi test.
- Các service chạy ở cổng 9000-9005 để không đụng bản demo ở 8000.
- Máy chủ SMTP giả (aiosmtpd) nhận email thật qua giao thức SMTP; test đọc mã OTP từ đó.
"""

import email
import os
import re
import subprocess
import sys
import time
from email import policy

import httpx
import pytest
from aiosmtpd.controller import Controller

PORT_BASE = 9000
SMTP_PORT = 2525
OTP_TTL = 6  # giây; ngắn để test được trường hợp hết hạn

TEST_ENV = {
    "DB_SUFFIX": "_test",
    "EMAIL_MODE": "smtp",
    "SMTP_HOST": "127.0.0.1",
    "SMTP_PORT": str(SMTP_PORT),
    "SMTP_STARTTLS": "false",
    "SMTP_USER": "",
    "SMTP_PASSWORD": "",
    "SEED_EMAIL": "",
    "SEED_PROFILE": "minimal",
    "OTP_TTL_SECONDS": str(OTP_TTL),
    "JWT_SECRET": "test-jwt",
    "INTERNAL_API_KEY": "test-internal",
    "OTP_SECRET": "test-otp",
}
os.environ.update(TEST_ENV)

from scripts import run_all  # noqa: E402  (phải đặt env trước khi import settings)


class Mailbox:
    def __init__(self):
        self.messages: list[email.message.EmailMessage] = []

    async def handle_DATA(self, server, session, envelope):
        self.messages.append(email.message_from_bytes(envelope.content, policy=policy.default))
        return "250 OK"

    def wait_for(self, to: str, subject_part: str, after: int = 0, timeout: float = 5):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for msg in self.messages[after:]:
                if msg["To"] == to and subject_part in msg["Subject"]:
                    return msg
            time.sleep(0.05)
        raise AssertionError(f"Không thấy email '{subject_part}' gửi tới {to}")

    def otp_for(self, to: str, after: int = 0) -> str:
        msg = self.wait_for(to, "Mã OTP", after)
        body = msg.get_body(preferencelist=("plain",)).get_content()
        return re.search(r"Mã OTP của bạn là: (\d{6})", body).group(1)


@pytest.fixture(scope="session")
def mailbox():
    box = Mailbox()
    ctrl = Controller(box, hostname="127.0.0.1", port=SMTP_PORT)
    ctrl.start()
    yield box
    ctrl.stop()


@pytest.fixture(scope="session")
def stack(mailbox):
    reset_db(truncate=False)
    procs = run_all.start(PORT_BASE, quiet=True)
    gw = f"http://127.0.0.1:{PORT_BASE}"
    for _ in range(100):
        try:
            if httpx.get(f"{gw}/api/health").status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    else:
        run_all.stop(procs)
        raise RuntimeError("Hệ thống không khởi động được")
    yield gw
    run_all.stop(procs)


def reset_db(truncate: bool = True):
    args = [sys.executable, "-m", "scripts.init_db"] + (["--truncate"] if truncate else [])
    subprocess.run(args, check=True, capture_output=True, env={**os.environ, **TEST_ENV})


@pytest.fixture
def api(stack, mailbox):
    """Mỗi test bắt đầu với dữ liệu mẫu nguyên vẹn."""
    reset_db()
    mailbox.messages.clear()
    return Api(stack)


class Api:
    def __init__(self, base: str):
        self.base = base
        self.client = httpx.Client(base_url=base, timeout=30)

    def login(self, username: str) -> dict:
        r = self.client.post("/api/auth/login", json={"username": username, "password": "Demo@123"})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    def get(self, path, headers, **kw):
        return self.client.get(path, headers=headers, **kw)

    def post(self, path, headers, json=None):
        return self.client.post(path, headers=headers, json=json)

    def create(self, headers, student_id):
        return self.post("/api/payments", headers,
                         {"student_id": student_id, "accept_terms": True})

    def confirm(self, headers, payment_id, otp):
        return self.post(f"/api/payments/{payment_id}/confirm", headers, {"otp": otp})

    def balance(self, headers) -> int:
        return self.get("/api/me", headers).json()["balance"]

    def internal(self, port_offset: int) -> httpx.Client:
        return httpx.Client(base_url=f"http://127.0.0.1:{PORT_BASE + port_offset}",
                            headers={"X-Internal-Key": TEST_ENV["INTERNAL_API_KEY"]})
