"""Account service: số dư tài khoản, trừ tiền và hoàn tiền."""

from datetime import datetime
from uuid import UUID

from fastapi import Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from services.common.app import create_app
from services.common.db import make_engine
from services.common.errors import ApiError
from services.common.internal import current_user_id

engine = make_engine("account")
app = create_app("account-service", "Quản lý số dư và biến động số dư")


class Account(BaseModel):
    user_id: int
    account_number: str
    balance: int
    updated_at: datetime


class DebitRequest(BaseModel):
    payment_id: UUID
    amount: int = Field(gt=0)
    description: str = Field(max_length=255)


class RefundRequest(BaseModel):
    payment_id: UUID
    description: str = Field(max_length=255)


class EntryResult(BaseModel):
    payment_id: UUID
    entry_type: str
    amount: int
    balance_after: int
    created_at: datetime


def _get_account(conn, user_id: int, for_update: bool = False) -> dict:
    sql = "SELECT user_id, account_number, balance, updated_at FROM accounts WHERE user_id = :u"
    if for_update:
        sql += " FOR UPDATE"
    row = conn.execute(text(sql), {"u": user_id}).mappings().first()
    if row is None:
        raise ApiError(404, "ACCOUNT_NOT_FOUND", "Không tìm thấy tài khoản")
    return dict(row)


def _find_entry(conn, payment_id: UUID, entry_type: str):
    return conn.execute(
        text(
            "SELECT payment_id, entry_type, amount, balance_after, created_at"
            " FROM account_entries WHERE payment_id = :p AND entry_type = :t"
        ),
        {"p": payment_id, "t": entry_type},
    ).mappings().first()


@app.get("/accounts/me", response_model=Account, tags=["accounts"])
def my_account(user_id: int = Depends(current_user_id)):
    with engine.connect() as conn:
        return _get_account(conn, user_id)


@app.get("/internal/accounts/{user_id}", response_model=Account, tags=["internal"])
def get_account(user_id: int):
    with engine.connect() as conn:
        return _get_account(conn, user_id)


@app.post("/internal/accounts/{user_id}/debit", response_model=EntryResult, tags=["internal"])
def debit(user_id: int, body: DebitRequest):
    """Trừ tiền cho một giao dịch thanh toán.

    Khoá dòng tài khoản bằng FOR UPDATE: hai lệnh trừ tiền đồng thời trên cùng tài khoản
    phải xếp hàng, lệnh sau đọc số dư đã bị lệnh trước trừ. Gọi lại với cùng payment_id
    thì trả về bút toán cũ, không trừ lần hai.
    """
    try:
        with engine.begin() as conn:
            acc = _get_account(conn, user_id, for_update=True)
            existing = _find_entry(conn, body.payment_id, "DEBIT")
            if existing:
                return existing
            if acc["balance"] < body.amount:
                raise ApiError(
                    409, "INSUFFICIENT_BALANCE", "Số dư khả dụng không đủ để thanh toán",
                    balance=acc["balance"], amount=body.amount,
                )
            new_balance = acc["balance"] - body.amount
            conn.execute(
                text("UPDATE accounts SET balance = :b, updated_at = now() WHERE user_id = :u"),
                {"b": new_balance, "u": user_id},
            )
            return conn.execute(
                text(
                    "INSERT INTO account_entries"
                    " (user_id, payment_id, entry_type, amount, balance_after, description)"
                    " VALUES (:u, :p, 'DEBIT', :a, :b, :d)"
                    " RETURNING payment_id, entry_type, amount, balance_after, created_at"
                ),
                {"u": user_id, "p": body.payment_id, "a": body.amount,
                 "b": new_balance, "d": body.description},
            ).mappings().one()
    except IntegrityError:
        # Bút toán cùng payment_id đã được ghi bởi một request song song khác.
        with engine.connect() as conn:
            return _find_entry(conn, body.payment_id, "DEBIT")


@app.post("/internal/accounts/{user_id}/refund", response_model=EntryResult, tags=["internal"])
def refund(user_id: int, body: RefundRequest):
    """Bù trừ (compensation) cho bước trừ tiền khi saga thất bại ở bước sau."""
    try:
        with engine.begin() as conn:
            acc = _get_account(conn, user_id, for_update=True)
            existing = _find_entry(conn, body.payment_id, "REFUND")
            if existing:
                return existing
            debit_entry = _find_entry(conn, body.payment_id, "DEBIT")
            if debit_entry is None:
                raise ApiError(404, "DEBIT_NOT_FOUND", "Giao dịch này chưa trừ tiền")
            new_balance = acc["balance"] + debit_entry["amount"]
            conn.execute(
                text("UPDATE accounts SET balance = :b, updated_at = now() WHERE user_id = :u"),
                {"b": new_balance, "u": user_id},
            )
            return conn.execute(
                text(
                    "INSERT INTO account_entries"
                    " (user_id, payment_id, entry_type, amount, balance_after, description)"
                    " VALUES (:u, :p, 'REFUND', :a, :b, :d)"
                    " RETURNING payment_id, entry_type, amount, balance_after, created_at"
                ),
                {"u": user_id, "p": body.payment_id, "a": debit_entry["amount"],
                 "b": new_balance, "d": body.description},
            ).mappings().one()
    except IntegrityError:
        with engine.connect() as conn:
            return _find_entry(conn, body.payment_id, "REFUND")
