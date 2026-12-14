"""Payment service: điều phối giao dịch thanh toán học phí (saga) và xác thực OTP."""

import logging
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from services.common.app import create_app
from services.common.config import get_settings
from services.common.db import make_engine
from services.common.errors import ApiError
from services.common.internal import ServiceClient, ServiceUnavailable, current_user_id

from . import otp

log = logging.getLogger("payment")
logging.basicConfig(level=logging.INFO)

settings = get_settings()
engine = make_engine("payment")
identity = ServiceClient(settings.identity_url, "identity-service")
accounts = ServiceClient(settings.account_url, "account-service")
tuitions = ServiceClient(settings.tuition_url, "tuition-service")
notifier = ServiceClient(settings.notification_url, "notification-service", timeout=20)

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
# Giữ chỗ học phí lâu hơn OTP một chút để kịp xử lý khi người dùng nhập mã ở giây cuối.
LOCK_GRACE_SECONDS = 60
SWEEP_INTERVAL = 10
PROCESSING_RETRY_AFTER = 30


@asynccontextmanager
async def lifespan(_app):
    stop = threading.Event()
    worker = threading.Thread(target=_sweeper, args=(stop,), daemon=True)
    worker.start()
    yield
    stop.set()


app = create_app("payment-service", "Điều phối giao dịch thanh toán học phí và OTP",
                 lifespan=lifespan)


class CreatePaymentRequest(BaseModel):
    student_id: str = Field(pattern=r"^\s*[0-9A-Za-z]{8}\s*$")
    accept_terms: bool


class ConfirmRequest(BaseModel):
    otp: str = Field(pattern=r"^\d{6}$")


class Payment(BaseModel):
    id: UUID
    status: str
    student_id: str
    student_name: str
    semester: str
    amount: int
    failure_reason: str | None
    balance_after: int | None
    created_at: datetime
    completed_at: datetime | None
    otp_expires_at: datetime | None = None
    otp_attempts_left: int | None = None
    resends_left: int | None = None


class CreatePaymentResponse(Payment):
    otp_sent_to: str
    otp_sent: bool


PAYMENT_SELECT = """
    SELECT p.id, p.payer_id, p.status, p.student_id, p.student_name, p.tuition_fee_id, p.semester,
           p.amount, p.failure_reason, p.balance_after, p.resend_count, p.created_at,
           p.completed_at, o.expires_at AS otp_expires_at, o.attempts AS otp_attempts
    FROM payments p
    LEFT JOIN otps o ON o.payment_id = p.id AND o.status = 'ACTIVE'
"""


def _to_model(row) -> dict:
    data = dict(row)
    if data["status"] == "PENDING_OTP" and data["otp_expires_at"] is not None:
        data["otp_attempts_left"] = settings.otp_max_attempts - data["otp_attempts"]
        data["resends_left"] = settings.otp_max_resends - data["resend_count"]
    else:
        data["otp_expires_at"] = None
    return data


def _load(conn: Connection, payment_id: UUID, payer_id: int | None = None,
          for_update: bool = False):
    sql = PAYMENT_SELECT + " WHERE p.id = :id"
    if for_update:
        sql += " FOR UPDATE OF p"
    row = conn.execute(text(sql), {"id": payment_id}).mappings().first()
    if row is None or (payer_id is not None and row["payer_id"] != payer_id):
        raise ApiError(404, "PAYMENT_NOT_FOUND", "Không tìm thấy giao dịch")
    return row


def _release(fee_id: int, payment_id: UUID) -> None:
    try:
        tuitions.call("POST", f"/internal/tuitions/{fee_id}/release",
                      json={"payment_id": str(payment_id)})
    except ApiError as exc:
        # Không bỏ được giữ chỗ thì giữ chỗ vẫn tự hết hạn theo lock_expires_at.
        log.warning("Không bỏ giữ chỗ học phí %s: %s", fee_id, exc.message)


def _mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    shown = local[:2] if len(local) > 3 else local[:1]
    return f"{shown}{'*' * max(len(local) - len(shown), 3)}@{domain}"


def _send_otp(payment: dict, code: str, payer: dict) -> bool:
    try:
        notifier.call("POST", "/internal/notifications/otp", json={
            "to": payer["email"],
            "payment_id": str(payment["id"]),
            "full_name": payer["full_name"],
            "otp": code,
            "ttl_minutes": settings.otp_ttl_seconds // 60,
            "student_id": payment["student_id"],
            "student_name": payment["student_name"],
            "amount": payment["amount"],
        })
        return True
    except ApiError as exc:
        log.error("Gửi OTP cho giao dịch %s thất bại: %s", payment["id"], exc.message)
        return False


def _expire_pending(payer_id: int | None = None) -> None:
    """Chuyển các giao dịch chờ OTP mà OTP đã hết hạn sang EXPIRED và bỏ giữ chỗ học phí."""
    params: dict = {}
    payer_filter = ""
    if payer_id is not None:
        payer_filter = " AND p.payer_id = :payer"
        params["payer"] = payer_id
    with engine.begin() as conn:
        otp.expire_stale(conn)
        rows = conn.execute(
            text(
                "UPDATE payments p SET status = 'EXPIRED', updated_at = now(),"
                " failure_reason = 'OTP hết hạn, giao dịch bị huỷ'"
                " WHERE p.status = 'PENDING_OTP'" + payer_filter +
                " AND NOT EXISTS (SELECT 1 FROM otps o WHERE o.payment_id = p.id"
                "                 AND o.status = 'ACTIVE')"
                " RETURNING p.id, p.tuition_fee_id"
            ),
            params,
        ).all()
    for r in rows:
        _release(r.tuition_fee_id, r.id)


@app.post("/payments", response_model=CreatePaymentResponse, status_code=201,
          tags=["payments"])
def create_payment(body: CreatePaymentRequest, payer_id: int = Depends(current_user_id)):
    """Tạo giao dịch: kiểm tra học phí và số dư, giữ chỗ khoản học phí, gửi OTP qua email."""
    if not body.accept_terms:
        raise ApiError(400, "TERMS_NOT_ACCEPTED",
                       "Bạn cần đồng ý với điều khoản trước khi thanh toán")
    student_id = body.student_id.strip().upper()

    lookup = tuitions.call("GET", f"/tuitions/{student_id}")
    fee = lookup["fee"]
    if fee is None or fee["status"] == "PAID":
        raise ApiError(409, "TUITION_ALREADY_PAID", "Sinh viên này không còn học phí cần thanh toán")
    if fee["in_progress"]:
        raise ApiError(409, "TUITION_IN_PROGRESS",
                       "Khoản học phí đang được thanh toán trong một giao dịch khác")

    payer = identity.call("GET", f"/internal/users/{payer_id}")
    account = accounts.call("GET", f"/internal/accounts/{payer_id}")
    if account["balance"] < fee["amount"]:
        raise ApiError(409, "INSUFFICIENT_BALANCE", "Số dư khả dụng không đủ để thanh toán",
                       balance=account["balance"], amount=fee["amount"])

    _expire_pending(payer_id)
    payment_id = uuid.uuid4()
    locked = False
    try:
        with engine.begin() as conn:
            try:
                # Index uq_payments_one_active_per_payer: nếu cùng tài khoản đang có giao dịch
                # dở dang (kể cả request song song chưa commit), câu INSERT này bị chặn/lỗi.
                with conn.begin_nested():
                    conn.execute(
                        text(
                            "INSERT INTO payments (id, payer_id, student_id, student_name,"
                            " tuition_fee_id, semester, amount, status)"
                            " VALUES (:id, :payer, :sid, :sname, :fee, :sem, :amt, 'PENDING_OTP')"
                        ),
                        {"id": payment_id, "payer": payer_id, "sid": student_id,
                         "sname": lookup["student"]["full_name"], "fee": fee["id"],
                         "sem": fee["semester"], "amt": fee["amount"]},
                    )
            except IntegrityError:
                raise ApiError(409, "PAYMENT_IN_PROGRESS",
                               "Tài khoản đang có một giao dịch chưa hoàn tất. Hãy hoàn tất "
                               "hoặc huỷ giao dịch đó trước.")
            tuitions.call("POST", f"/internal/tuitions/{fee['id']}/lock", json={
                "payment_id": str(payment_id),
                "ttl_seconds": settings.otp_ttl_seconds + LOCK_GRACE_SECONDS,
            })
            locked = True
            code, _ = otp.issue(conn, payment_id)
            payment = dict(_load(conn, payment_id))
    except Exception:
        if locked:
            _release(fee["id"], payment_id)
        raise

    sent = _send_otp(payment, code, payer)
    return {**_to_model(payment), "otp_sent_to": _mask_email(payer["email"]), "otp_sent": sent}


@app.post("/payments/{payment_id}/otp/resend", response_model=CreatePaymentResponse,
          tags=["payments"])
def resend_otp(payment_id: UUID, payer_id: int = Depends(current_user_id)):
    _expire_pending(payer_id)
    with engine.begin() as conn:
        p = _load(conn, payment_id, payer_id, for_update=True)
        if p["status"] != "PENDING_OTP":
            raise ApiError(409, "PAYMENT_NOT_PENDING", "Giao dịch không còn chờ xác thực OTP")
        if p["resend_count"] >= settings.otp_max_resends:
            raise ApiError(429, "OTP_RESEND_LIMIT", "Đã hết số lần gửi lại OTP cho giao dịch này")
        tuitions.call("POST", f"/internal/tuitions/{p['tuition_fee_id']}/lock", json={
            "payment_id": str(payment_id),
            "ttl_seconds": settings.otp_ttl_seconds + LOCK_GRACE_SECONDS,
        })
        code, _ = otp.issue(conn, payment_id)
        conn.execute(text("UPDATE payments SET resend_count = resend_count + 1,"
                          " updated_at = now() WHERE id = :id"), {"id": payment_id})
        payment = dict(_load(conn, payment_id))
    payer = identity.call("GET", f"/internal/users/{payer_id}")
    sent = _send_otp(payment, code, payer)
    return {**_to_model(payment), "otp_sent_to": _mask_email(payer["email"]), "otp_sent": sent}


@app.post("/payments/{payment_id}/confirm", response_model=Payment, tags=["payments"])
def confirm(payment_id: UUID, body: ConfirmRequest, payer_id: int = Depends(current_user_id)):
    """Xác nhận lần cuối bằng OTP rồi chạy saga trừ tiền và cập nhật học phí."""
    error: ApiError | None = None
    release_fee: int | None = None
    with engine.begin() as conn:
        # FOR UPDATE trên dòng payment: hai lần bấm xác nhận cùng lúc sẽ xếp hàng,
        # lần sau thấy OTP đã USED / giao dịch đã PROCESSING và bị từ chối.
        p = _load(conn, payment_id, payer_id, for_update=True)
        if p["status"] != "PENDING_OTP":
            raise ApiError(409, "PAYMENT_NOT_PENDING", "Giao dịch không còn chờ xác thực OTP",
                           payment_status=p["status"])
        o = conn.execute(
            text("SELECT id, code_hash, attempts, expires_at <= now() AS expired FROM otps"
                 " WHERE payment_id = :p AND status = 'ACTIVE' FOR UPDATE"),
            {"p": payment_id},
        ).first()

        if o is None or o.expired:
            if o is not None:
                conn.execute(text("UPDATE otps SET status = 'EXPIRED' WHERE id = :id"),
                             {"id": o.id})
            conn.execute(text("UPDATE payments SET status = 'EXPIRED', updated_at = now(),"
                              " failure_reason = 'OTP hết hạn, giao dịch bị huỷ'"
                              " WHERE id = :id"), {"id": payment_id})
            release_fee = p["tuition_fee_id"]
            error = ApiError(410, "OTP_EXPIRED", "Mã OTP đã hết hạn, giao dịch bị huỷ")
        elif not otp.matches(body.otp, o.code_hash):
            attempts = o.attempts + 1
            if attempts >= settings.otp_max_attempts:
                conn.execute(text("UPDATE otps SET status = 'REVOKED', attempts = :a"
                                  " WHERE id = :id"), {"a": attempts, "id": o.id})
                conn.execute(text("UPDATE payments SET status = 'FAILED', updated_at = now(),"
                                  " failure_reason = 'Nhập sai OTP quá số lần cho phép'"
                                  " WHERE id = :id"), {"id": payment_id})
                release_fee = p["tuition_fee_id"]
                error = ApiError(400, "OTP_ATTEMPTS_EXCEEDED",
                                 "Nhập sai OTP quá số lần cho phép, giao dịch bị huỷ")
            else:
                conn.execute(text("UPDATE otps SET attempts = :a WHERE id = :id"),
                             {"a": attempts, "id": o.id})
                error = ApiError(400, "OTP_INVALID", "Mã OTP không đúng",
                                 attempts_left=settings.otp_max_attempts - attempts)
        else:
            conn.execute(text("UPDATE otps SET status = 'USED', used_at = now() WHERE id = :id"),
                         {"id": o.id})
            conn.execute(text("UPDATE payments SET status = 'PROCESSING', updated_at = now()"
                              " WHERE id = :id"), {"id": payment_id})

    # Ra khỏi khối with thì thay đổi (số lần nhập sai, trạng thái) đã được commit.
    if release_fee is not None:
        _release(release_fee, payment_id)
    if error:
        raise error

    _process(payment_id, wait=True)
    with engine.connect() as conn:
        return _to_model(_load(conn, payment_id))


def _process(payment_id: UUID, wait: bool = False) -> None:
    """Saga xử lý giao dịch sau khi OTP hợp lệ. Mọi bước bên service khác đều idempotent
    theo payment_id nên chạy lại (khi service tạm lỗi) không trừ tiền hay ghi nhận hai lần.

    1. Gia hạn giữ chỗ, kiểm tra học phí vẫn chưa ai đóng.
    2. account-service trừ tiền (khoá dòng tài khoản, kiểm tra lại số dư).
    3. tuition-service đánh dấu đã thanh toán.
    Bước 3 thất bại thì bù trừ: hoàn tiền bước 2, bỏ giữ chỗ.
    """
    with engine.begin() as conn:
        # Request xác nhận (wait=True) chờ khoá: dòng có thể đang bị một lần bấm xác nhận
        # trùng giữ trong tích tắc để kiểm tra trạng thái. Sweeper thì SKIP LOCKED, gặp dòng
        # đang bị luồng khác xử lý là bỏ qua. Chờ xong mà trạng thái đã khác PROCESSING
        # (luồng kia làm xong rồi) thì câu SELECT không trả dòng nào.
        lock = "FOR UPDATE" if wait else "FOR UPDATE SKIP LOCKED"
        p = conn.execute(
            text(f"SELECT * FROM payments WHERE id = :id AND status = 'PROCESSING' {lock}"),
            {"id": payment_id},
        ).mappings().first()
        if p is None:
            return
        ref = {"payment_id": str(payment_id)}
        try:
            try:
                tuitions.call("POST", f"/internal/tuitions/{p['tuition_fee_id']}/lock",
                              json={**ref, "ttl_seconds": 120})
            except ApiError as exc:
                # ALREADY_PAID có thể là do chính giao dịch này đánh dấu ở lần chạy trước;
                # bước mark-paid bên dưới sẽ phân biệt.
                if exc.code != "TUITION_ALREADY_PAID" or isinstance(exc, ServiceUnavailable):
                    raise
            entry = accounts.call("POST", f"/internal/accounts/{p['payer_id']}/debit", json={
                **ref, "amount": p["amount"],
                "description": f"Thanh toán học phí {p['student_id']} {p['semester']}",
            })
            tuitions.call("POST", f"/internal/tuitions/{p['tuition_fee_id']}/mark-paid",
                          json=ref)
        except ServiceUnavailable as exc:
            # Chưa rõ bước nào đã chạy: giữ PROCESSING, sweeper sẽ chạy lại saga.
            log.warning("Giao dịch %s tạm dừng: %s", payment_id, exc.detail)
            conn.execute(text("UPDATE payments SET updated_at = now() WHERE id = :id"),
                         {"id": payment_id})
            return
        except ApiError as exc:
            try:
                accounts.call("POST", f"/internal/accounts/{p['payer_id']}/refund", json={
                    **ref, "description": f"Hoàn tiền giao dịch {str(payment_id)[:8].upper()}",
                })
            except ServiceUnavailable:
                log.warning("Chưa hoàn tiền được cho %s, sẽ thử lại", payment_id)
                conn.execute(text("UPDATE payments SET updated_at = now() WHERE id = :id"),
                             {"id": payment_id})
                return
            except ApiError as refund_exc:
                if refund_exc.code != "DEBIT_NOT_FOUND":
                    raise
            conn.execute(text("UPDATE payments SET status = 'FAILED', failure_reason = :r,"
                              " updated_at = now(), completed_at = now() WHERE id = :id"),
                         {"r": exc.message, "id": payment_id})
            if exc.code != "TUITION_ALREADY_PAID":
                _release(p["tuition_fee_id"], payment_id)
            return

        row = conn.execute(
            text("UPDATE payments SET status = 'SUCCESS', balance_after = :b,"
                 " failure_reason = NULL, updated_at = now(), completed_at = now()"
                 " WHERE id = :id RETURNING completed_at"),
            {"b": entry["balance_after"], "id": payment_id},
        ).one()

    threading.Thread(
        target=_send_success_email,
        args=(dict(p), entry["balance_after"], row.completed_at),
        daemon=True,
    ).start()


def _send_success_email(p: dict, balance_after: int, completed_at: datetime) -> None:
    try:
        payer = identity.call("GET", f"/internal/users/{p['payer_id']}")
        notifier.call("POST", "/internal/notifications/payment-success", json={
            "to": payer["email"],
            "payment_id": str(p["id"]),
            "full_name": payer["full_name"],
            "student_id": p["student_id"],
            "student_name": p["student_name"],
            "semester": p["semester"],
            "amount": p["amount"],
            "balance_after": balance_after,
            "completed_at": completed_at.astimezone(VN_TZ).strftime("%H:%M:%S %d/%m/%Y"),
        })
    except ApiError as exc:
        # Giao dịch đã thành công, lỗi gửi email không làm thay đổi kết quả.
        log.error("Không gửi được email xác nhận cho %s: %s", p["id"], exc.message)


@app.post("/payments/{payment_id}/cancel", response_model=Payment, tags=["payments"])
def cancel(payment_id: UUID, payer_id: int = Depends(current_user_id)):
    with engine.begin() as conn:
        p = _load(conn, payment_id, payer_id, for_update=True)
        if p["status"] != "PENDING_OTP":
            raise ApiError(409, "PAYMENT_NOT_PENDING", "Chỉ huỷ được giao dịch đang chờ OTP")
        conn.execute(text("UPDATE otps SET status = 'REVOKED'"
                          " WHERE payment_id = :id AND status = 'ACTIVE'"), {"id": payment_id})
        conn.execute(text("UPDATE payments SET status = 'CANCELLED', updated_at = now(),"
                          " completed_at = now(), failure_reason = 'Người dùng huỷ giao dịch'"
                          " WHERE id = :id"), {"id": payment_id})
    _release(p["tuition_fee_id"], payment_id)
    with engine.connect() as conn:
        return _to_model(_load(conn, payment_id))


@app.get("/payments", response_model=list[Payment], tags=["payments"])
def history(payer_id: int = Depends(current_user_id),
            limit: int = Query(default=50, ge=1, le=200)):
    """Lịch sử giao dịch của người dùng, mới nhất trước."""
    _expire_pending(payer_id)
    with engine.connect() as conn:
        rows = conn.execute(
            text(PAYMENT_SELECT + " WHERE p.payer_id = :u ORDER BY p.created_at DESC LIMIT :n"),
            {"u": payer_id, "n": limit},
        ).mappings().all()
    return [_to_model(r) for r in rows]


@app.get("/payments/{payment_id}", response_model=Payment, tags=["payments"])
def get_payment(payment_id: UUID, payer_id: int = Depends(current_user_id)):
    _expire_pending(payer_id)
    with engine.connect() as conn:
        return _to_model(_load(conn, payment_id, payer_id))


def _sweeper(stop: threading.Event) -> None:
    """Chạy nền: huỷ giao dịch hết hạn OTP, chạy lại saga bị gián đoạn."""
    while not stop.wait(SWEEP_INTERVAL):
        try:
            _expire_pending()
            with engine.connect() as conn:
                stuck = conn.execute(
                    text("SELECT id FROM payments WHERE status = 'PROCESSING'"
                         " AND updated_at < now() - make_interval(secs => :s)"),
                    {"s": PROCESSING_RETRY_AFTER},
                ).scalars().all()
            for pid in stuck:
                log.info("Chạy lại saga cho giao dịch %s", pid)
                _process(pid)
        except Exception:
            log.exception("Sweeper lỗi")
