"""Notification service: gửi email OTP và email xác nhận giao dịch qua SMTP."""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from uuid import UUID

from pydantic import BaseModel, EmailStr
from sqlalchemy import text

from services.common.app import create_app
from services.common.config import get_settings
from services.common.db import make_engine
from services.common.errors import ApiError

from . import templates

log = logging.getLogger("notification")
logging.basicConfig(level=logging.INFO)

settings = get_settings()
engine = make_engine("notification")
app = create_app("notification-service", "Gửi email OTP và email xác nhận giao dịch")


class OtpEmail(BaseModel):
    to: EmailStr
    payment_id: UUID
    full_name: str
    otp: str
    ttl_minutes: int
    student_id: str
    student_name: str
    amount: int


class PaymentSuccessEmail(BaseModel):
    to: EmailStr
    payment_id: UUID
    full_name: str
    student_id: str
    student_name: str
    semester: str
    amount: int
    balance_after: int
    completed_at: str


class SendResult(BaseModel):
    status: str


def _mode() -> str:
    if settings.email_mode == "auto":
        return "smtp" if settings.smtp_user else "log"
    return settings.email_mode


def _send(msg: EmailMessage) -> None:
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        if settings.smtp_starttls:
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)


def _deliver(kind: str, to: str, subject: str, text_body: str, html_body: str,
             payment_id: UUID, log_text: str) -> str:
    sender = settings.smtp_from or settings.smtp_user or "no-reply@ibanking.local"
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((settings.smtp_from_name, sender))
    msg["To"] = to
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    status, error = "LOGGED", None
    if _mode() == "smtp":
        try:
            _send(msg)
            status = "SENT"
        except (smtplib.SMTPException, OSError) as exc:
            status, error = "FAILED", str(exc)
            log.error("Gửi email %s tới %s thất bại: %s", kind, to, exc)
    else:
        # Chế độ log: in nội dung ra console để chạy thử khi chưa cấu hình Gmail.
        log.info("[EMAIL %s] to=%s subject=%s\n%s", kind, to, subject, log_text)

    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO notifications (kind, recipient, subject, payment_id, status, error)"
                 " VALUES (:k, :r, :s, :p, :st, :e)"),
            {"k": kind, "r": to, "s": subject, "p": payment_id, "st": status, "e": error},
        )
    if status == "FAILED":
        raise ApiError(502, "EMAIL_SEND_FAILED", "Không gửi được email, vui lòng thử lại")
    return status


@app.post("/internal/notifications/otp", response_model=SendResult, tags=["internal"])
def send_otp(body: OtpEmail):
    subject, text_body, html_body = templates.otp(body)
    status = _deliver("OTP", body.to, subject, text_body, html_body, body.payment_id,
                      log_text=text_body)
    return {"status": status}


@app.post("/internal/notifications/payment-success", response_model=SendResult,
          tags=["internal"])
def send_payment_success(body: PaymentSuccessEmail):
    subject, text_body, html_body = templates.payment_success(body)
    status = _deliver("PAYMENT_SUCCESS", body.to, subject, text_body, html_body,
                      body.payment_id, log_text=text_body)
    return {"status": status}
