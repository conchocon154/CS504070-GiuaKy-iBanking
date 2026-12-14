"""Tạo lại schema và dữ liệu mẫu cho cả 5 database.

    python -m scripts.init_db              # tạo lại schema + dữ liệu mẫu
    python -m scripts.init_db --truncate   # giữ schema, chỉ xoá dữ liệu rồi nạp lại mẫu
    DB_SUFFIX=_test python -m scripts.init_db   # database cho bộ test

Lệnh này XOÁ SẠCH dữ liệu cũ trong các database của dự án.
--truncate dùng được khi các service đang chạy (không đổi cấu trúc bảng).
"""

import sys
import uuid
from datetime import date, datetime, timedelta

import bcrypt
import psycopg

from scripts import demo_data
from services.common.config import ROOT, get_settings

SERVICES = ["identity", "account", "tuition", "payment", "notification"]
DEMO_PASSWORD = "Demo@123"

USERS = [
    # username, họ tên, số điện thoại, số tài khoản, số dư (VND)
    ("nguyenvana", "Nguyễn Văn A", "0901234567", "1903456789012", 50_000_000),
    ("lethib", "Lê Thị B", "0912345678", "1903456789013", 20_000_000),
    ("tranc", "Trần C", "0987654321", "1903456789014", 8_000_000),
]

STUDENTS = [
    # MSSV, họ tên, khoa, lớp, học phí HK1/2026-2027, đã đóng chưa
    ("520K0108", "Lê Minh Đăng", "Công nghệ thông tin", "20K50201", 18_750_000, False),
    ("521H0123", "Phạm Thu Hà", "Công nghệ thông tin", "21H50301", 16_500_000, False),
    ("522H0456", "Võ Quốc Huy", "Công nghệ thông tin", "22H50201", 15_200_000, False),
    ("523K0789", "Ngô Bảo Ngọc", "Tài chính - Ngân hàng", "23K30101", 21_000_000, False),
    ("524K0011", "Huỳnh Mai Anh", "Ngoại ngữ", "24K70102", 12_900_000, False),
    ("521K0999", "Bùi Thanh Tâm", "Luật", "21K80201", 7_500_000, False),
    ("520H0321", "Đặng Gia Khang", "Điện - Điện tử", "20H40101", 17_800_000, True),
    ("523V0002", "Bùi Quang Huy", "Công nghệ thông tin", "23V50201", 16_800_000, False),
    ("524K0006", "Thân Vũ Gia Khiêm", "Công nghệ thông tin", "24K50201", 21_500_000, False),
]
SEMESTER = "HK1/2026-2027"
DUE_DATE = date(2026, 11, 30)


def seed_email(username: str) -> str:
    base = get_settings().seed_email.strip()
    if not base:
        return f"{username}@example.com"
    local, domain = base.split("@", 1)
    return f"{local}+{username}@{domain}"


def conninfo(dbname: str) -> str:
    s = get_settings()
    return f"host={s.pg_host} port={s.pg_port} user={s.pg_user} password={s.pg_password} dbname={dbname}"


def ensure_databases(suffix: str) -> None:
    with psycopg.connect(conninfo("postgres"), autocommit=True) as conn:
        existing = {r[0] for r in conn.execute("SELECT datname FROM pg_database")}
        for svc in SERVICES:
            name = f"{svc}_db{suffix}"
            if name not in existing:
                conn.execute(f'CREATE DATABASE "{name}"')


TRUNCATE_SQL = {
    "identity": "TRUNCATE users RESTART IDENTITY CASCADE",
    "account": "TRUNCATE accounts, account_entries RESTART IDENTITY CASCADE",
    "tuition": "TRUNCATE students, tuition_fees RESTART IDENTITY CASCADE",
    "payment": "TRUNCATE payments, otps RESTART IDENTITY CASCADE",
    "notification": "TRUNCATE notifications RESTART IDENTITY",
}


def reset_schema(svc: str, suffix: str, truncate: bool = False) -> psycopg.Connection:
    conn = psycopg.connect(conninfo(f"{svc}_db{suffix}"))
    if truncate:
        conn.execute(TRUNCATE_SQL[svc])
    else:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        conn.execute((ROOT / "db" / f"{svc}.sql").read_text())
    return conn


def main(truncate: bool = False) -> None:
    settings = get_settings()
    suffix = settings.db_suffix
    if not truncate:
        ensure_databases(suffix)
    pw_hash = bcrypt.hashpw(DEMO_PASSWORD.encode(), bcrypt.gensalt(rounds=10)).decode()

    if settings.seed_profile == "demo":
        users, students, fees, payments = demo_data.build(USERS, STUDENTS)
    else:
        users, payments = USERS, []
        students = [s[:4] for s in STUDENTS]
        fees = [demo_data.Fee(sid, SEMESTER, amount, DUE_DATE,
                              uuid.uuid4() if paid else None,
                              datetime(2026, 9, 15, 10, tzinfo=demo_data.VN) if paid else None)
                for sid, _, _, _, amount, paid in STUDENTS]

    with reset_schema("identity", suffix, truncate) as conn:
        for username, name, phone, _, _ in users:
            conn.execute(
                "INSERT INTO users (username, password_hash, full_name, phone, email)"
                " VALUES (%s, %s, %s, %s, %s)",
                (username, pw_hash, name, phone, seed_email(username)),
            )
        user_id = dict(conn.execute("SELECT username, id FROM users").fetchall())

    entries = demo_data.ledger(users, payments)
    with reset_schema("account", suffix, truncate) as conn:
        for username, _, _, acc_no, balance in users:
            conn.execute(
                "INSERT INTO accounts (user_id, account_number, balance) VALUES (%s, %s, %s)",
                (user_id[username], acc_no, balance),
            )
            for pid, etype, amount, after, desc, at in entries[username]:
                conn.execute(
                    "INSERT INTO account_entries (user_id, payment_id, entry_type, amount,"
                    " balance_after, description, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (user_id[username], pid, etype, amount, after, desc, at),
                )

    with reset_schema("tuition", suffix, truncate) as conn:
        for student in students:
            conn.execute("INSERT INTO students VALUES (%s, %s, %s, %s)", student)
        for f in fees:
            conn.execute(
                "INSERT INTO tuition_fees (student_id, semester, amount, due_date, status,"
                " paid_by_payment, paid_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (f.student_id, f.semester, f.amount, f.due,
                 "PAID" if f.paid_by else "UNPAID", f.paid_by, f.paid_at),
            )
        fee_id = {(r[0], r[1]): r[2] for r in conn.execute(
            "SELECT student_id, semester, id FROM tuition_fees")}

    after_of = {pid: after for rows in entries.values()
                for pid, etype, _, after, _, _ in rows if etype == "DEBIT"}
    otp_status = {"SUCCESS": "USED", "FAILED": "REVOKED", "EXPIRED": "EXPIRED",
                  "CANCELLED": "REVOKED"}
    with reset_schema("payment", suffix, truncate) as conn:
        for p in payments:
            conn.execute(
                "INSERT INTO payments (id, payer_id, student_id, student_name, tuition_fee_id,"
                " semester, amount, status, failure_reason, balance_after, created_at,"
                " updated_at, completed_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (p.id, user_id[p.payer], p.student_id, p.student_name, fee_id[p.fee_key],
                 p.semester, p.amount, p.status, p.failure_reason,
                 after_of.get(p.id) if p.status == "SUCCESS" else None,
                 p.created_at, p.completed_at, p.completed_at),
            )
            conn.execute(
                "INSERT INTO otps (payment_id, code_hash, status, attempts, expires_at,"
                " created_at, used_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (p.id, demo_data.fake_otp_hash(p.id), otp_status[p.status],
                 5 if "OTP quá" in (p.failure_reason or "") else 0,
                 p.created_at + timedelta(minutes=5), p.created_at,
                 p.completed_at if p.status == "SUCCESS" else None),
            )

    with reset_schema("notification", suffix, truncate):
        pass

    print(f"Đã khởi tạo {len(SERVICES)} database (hậu tố '{suffix}', dữ liệu '{settings.seed_profile}').")
    print(f"{len(users)} tài khoản, {len(students)} sinh viên, {len(fees)} khoản học phí,"
          f" {len(payments)} giao dịch mẫu.")
    print(f"Tài khoản mẫu (mật khẩu {DEMO_PASSWORD}):")
    for username, name, _, _, balance in users:
        print(f"  {username:<14} {name:<17} {balance:>12,} đ  {seed_email(username)}")


if __name__ == "__main__":
    main(truncate="--truncate" in sys.argv)
