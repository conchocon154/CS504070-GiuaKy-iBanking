"""Tuition service: tra cứu sinh viên, khoản học phí, giữ chỗ và ghi nhận đã thanh toán."""

from datetime import date, datetime
from uuid import UUID

from fastapi import Path
from pydantic import BaseModel, Field
from sqlalchemy import text

from services.common.app import create_app
from services.common.db import make_engine
from services.common.errors import ApiError

engine = make_engine("tuition")
app = create_app("tuition-service", "Tra cứu và cập nhật khoản học phí sinh viên")

MSSV_PATTERN = r"^\s*[0-9A-Za-z]{8}\s*$"


class Student(BaseModel):
    student_id: str
    full_name: str
    faculty: str
    class_name: str


class TuitionFee(BaseModel):
    id: int
    semester: str
    amount: int
    due_date: date
    status: str
    # Đang có giao dịch khác giữ chỗ (chờ OTP) hay không.
    in_progress: bool
    paid_at: datetime | None


class TuitionLookup(BaseModel):
    student: Student
    fee: TuitionFee | None


class LockRequest(BaseModel):
    payment_id: UUID
    ttl_seconds: int = Field(default=300, ge=10, le=900)


class PaymentRef(BaseModel):
    payment_id: UUID


FEE_COLUMNS = """
    id, student_id, semester, amount, due_date, status, paid_at, locked_by_payment, lock_expires_at,
    paid_by_payment,
    (status = 'UNPAID' AND locked_by_payment IS NOT NULL AND lock_expires_at > now()) AS in_progress
"""


def _fee(conn, fee_id: int) -> dict:
    row = conn.execute(
        text(f"SELECT {FEE_COLUMNS} FROM tuition_fees WHERE id = :id"), {"id": fee_id}
    ).mappings().first()
    if row is None:
        raise ApiError(404, "TUITION_NOT_FOUND", "Không tìm thấy khoản học phí")
    return dict(row)


@app.get("/tuitions/{student_id}", response_model=TuitionLookup, tags=["tuitions"])
def lookup(student_id: str = Path(pattern=MSSV_PATTERN)):
    """Tra cứu theo MSSV. Trả về khoản học phí chưa đóng sớm nhất; nếu đã đóng hết thì
    trả về khoản gần nhất (status PAID) để giao diện báo 'đã thanh toán'."""
    sid = student_id.strip().upper()
    with engine.connect() as conn:
        student = conn.execute(
            text("SELECT student_id, full_name, faculty, class_name FROM students"
                 " WHERE student_id = :s"),
            {"s": sid},
        ).mappings().first()
        if student is None:
            raise ApiError(404, "STUDENT_NOT_FOUND", f"Không tìm thấy sinh viên có MSSV {sid}")
        fee = conn.execute(
            text(f"SELECT {FEE_COLUMNS} FROM tuition_fees WHERE student_id = :s"
                 " ORDER BY (status = 'UNPAID') DESC,"
                 " CASE WHEN status = 'UNPAID' THEN due_date END ASC,"
                 " due_date DESC LIMIT 1"),
            {"s": sid},
        ).mappings().first()
    return {"student": student, "fee": fee}


@app.post("/internal/tuitions/{fee_id}/lock", response_model=TuitionFee, tags=["internal"])
def lock(fee_id: int, body: LockRequest):
    """Giữ chỗ khoản học phí cho một giao dịch.

    Một câu UPDATE có điều kiện là đủ: PostgreSQL khoá dòng khi cập nhật, nên trong hai
    giao dịch giữ chỗ cùng lúc chỉ một câu khớp điều kiện, câu còn lại cập nhật 0 dòng.
    Gọi lại với cùng payment_id thì gia hạn giữ chỗ.
    """
    with engine.begin() as conn:
        row = conn.execute(
            text(
                "UPDATE tuition_fees"
                " SET locked_by_payment = :p, lock_expires_at = now() + make_interval(secs => :ttl)"
                " WHERE id = :id AND status = 'UNPAID'"
                "   AND (locked_by_payment IS NULL OR locked_by_payment = :p"
                "        OR lock_expires_at <= now())"
                " RETURNING id"
            ),
            {"id": fee_id, "p": body.payment_id, "ttl": body.ttl_seconds},
        ).first()
        fee = _fee(conn, fee_id)
    if row is None:
        if fee["status"] == "PAID":
            raise ApiError(409, "TUITION_ALREADY_PAID", "Khoản học phí này đã được thanh toán")
        raise ApiError(
            409, "TUITION_IN_PROGRESS",
            "Khoản học phí đang được thanh toán trong một giao dịch khác, vui lòng thử lại sau",
        )
    return fee


@app.post("/internal/tuitions/{fee_id}/mark-paid", response_model=TuitionFee, tags=["internal"])
def mark_paid(fee_id: int, body: PaymentRef):
    """Đánh dấu đã thanh toán. Chỉ giao dịch đang giữ chỗ mới được đánh dấu, và nếu giữ chỗ
    đã hết hạn thì vẫn cho phép miễn là chưa có giao dịch nào khác giữ chỗ hay thanh toán."""
    with engine.begin() as conn:
        row = conn.execute(
            text(
                "UPDATE tuition_fees"
                " SET status = 'PAID', paid_by_payment = :p, paid_at = now(),"
                "     locked_by_payment = NULL, lock_expires_at = NULL"
                " WHERE id = :id AND status = 'UNPAID'"
                "   AND (locked_by_payment = :p OR locked_by_payment IS NULL"
                "        OR lock_expires_at <= now())"
                " RETURNING id"
            ),
            {"id": fee_id, "p": body.payment_id},
        ).first()
        fee = _fee(conn, fee_id)
    if row is None:
        if fee["paid_by_payment"] == body.payment_id:
            return fee  # đã đánh dấu ở lần gọi trước
        if fee["status"] == "PAID":
            raise ApiError(409, "TUITION_ALREADY_PAID", "Khoản học phí này đã được thanh toán")
        raise ApiError(409, "TUITION_IN_PROGRESS",
                       "Khoản học phí đang được giữ cho giao dịch khác")
    return fee


@app.post("/internal/tuitions/{fee_id}/release", response_model=TuitionFee, tags=["internal"])
def release(fee_id: int, body: PaymentRef):
    """Bỏ giữ chỗ khi giao dịch bị huỷ, hết hạn hoặc thất bại."""
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE tuition_fees SET locked_by_payment = NULL, lock_expires_at = NULL"
                 " WHERE id = :id AND locked_by_payment = :p"),
            {"id": fee_id, "p": body.payment_id},
        )
        return _fee(conn, fee_id)
