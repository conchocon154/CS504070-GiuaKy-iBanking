"""Dữ liệu mẫu cho buổi demo: vẫn chỉ 3 người nộp tiền và 9 sinh viên của bộ dữ liệu gốc, thêm học
phí học kỳ trước và một lịch sử giao dịch ngắn, viết tay, đủ các trạng thái để màn hình Lịch sử
có nội dung.

Số dư hiện tại của mỗi tài khoản giữ đúng giá trị khai báo; số dư trong sổ cái được tính ngược
từ đó, nên ACCOUNTS và ACCOUNT_ENTRIES luôn khớp nhau.
"""

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

VN = ZoneInfo("Asia/Ho_Chi_Minh")

PREV_SEMESTER = "HK2/2025-2026"
PREV_DUE = date(2026, 3, 31)
CUR_SEMESTER = "HK1/2026-2027"
CUR_DUE = date(2026, 11, 30)

# Học phí học kỳ trước của 9 sinh viên; tất cả đã đóng (qua iBanking hoặc tại quầy).
PREV_FEES = {
    "520K0108": 18_000_000,
    "521H0123": 16_250_000,
    "522H0456": 14_800_000,
    "523K0789": 20_500_000,
    "524K0011": 12_600_000,
    "521K0999": 7_250_000,
    "520H0321": 17_500_000,
    "523V0002": 16_500_000,
    "524K0006": 21_000_000,
}

# Lịch sử giao dịch: (người nộp, MSSV, học kỳ, trạng thái, lý do, thời điểm tạo).
# SUCCESS trừ tiền và đánh dấu khoản học phí đã đóng; các trạng thái khác không đổi số dư,
# trừ REFUNDED: đã trừ rồi được hoàn vì người khác đóng trước (bù trừ của saga).
HISTORY = [
    ("nguyenvana", "520K0108", PREV_SEMESTER, "SUCCESS", None, datetime(2026, 1, 15, 9, 12, 40)),
    ("lethib", "523V0002", PREV_SEMESTER, "SUCCESS", None, datetime(2026, 1, 22, 20, 5, 11)),
    ("tranc", "521K0999", PREV_SEMESTER, "SUCCESS", None, datetime(2026, 2, 5, 14, 30, 2)),
    ("nguyenvana", "521H0123", PREV_SEMESTER, "FAILED",
     "Nhập sai OTP quá số lần cho phép", datetime(2026, 2, 20, 10, 2, 15)),
    ("nguyenvana", "521H0123", PREV_SEMESTER, "SUCCESS", None, datetime(2026, 2, 20, 10, 9, 48)),
    ("nguyenvana", "520H0321", PREV_SEMESTER, "REFUNDED",
     "Khoản học phí này đã được thanh toán", datetime(2026, 3, 25, 16, 44, 20)),
    ("lethib", "520H0321", CUR_SEMESTER, "SUCCESS", None, datetime(2026, 9, 15, 10, 0, 0)),
    ("nguyenvana", "524K0011", CUR_SEMESTER, "EXPIRED",
     "OTP hết hạn, giao dịch bị huỷ", datetime(2026, 9, 20, 8, 15, 33)),
    ("nguyenvana", "522H0456", CUR_SEMESTER, "CANCELLED",
     "Người dùng huỷ giao dịch", datetime(2026, 10, 5, 19, 40, 7)),
    ("lethib", "524K0006", CUR_SEMESTER, "FAILED",
     "Số dư khả dụng không đủ để thanh toán", datetime(2026, 10, 20, 21, 3, 54)),
]


@dataclass
class Fee:
    student_id: str
    semester: str
    amount: int
    due: date
    paid_by: uuid.UUID | None = None
    paid_at: datetime | None = None


@dataclass
class Payment:
    id: uuid.UUID
    payer: str  # username
    student_id: str
    student_name: str
    fee_key: tuple[str, str]  # (student_id, semester)
    semester: str
    amount: int
    status: str
    created_at: datetime
    completed_at: datetime | None
    failure_reason: str | None = None
    entries: list = field(default_factory=list)  # (type, amount, created_at)


def _id(n: int) -> uuid.UUID:
    """UUID cố định để chạy lại init_db ra cùng mã giao dịch."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"ibanking-demo-{n}")


def build(base_users: list[tuple], base_students: list[tuple]):
    """Trả về (users, students, fees, payments) từ bộ dữ liệu gốc.

    Học phí học kỳ hiện tại tạo trước (id 1..9 theo thứ tự base_students) để bộ test và demo khớp.
    """
    users = list(base_users)
    students = [s[:4] for s in base_students]
    name_of = {s[0]: s[1] for s in base_students}

    fees: dict[tuple[str, str], Fee] = {}
    for sid, _, _, _, amount, _ in base_students:
        fees[(sid, CUR_SEMESTER)] = Fee(sid, CUR_SEMESTER, amount, CUR_DUE)
    for sid, *_ in base_students:
        fees[(sid, PREV_SEMESTER)] = Fee(sid, PREV_SEMESTER, PREV_FEES[sid], PREV_DUE)

    payments: list[Payment] = []
    for n, (payer, sid, sem, status, reason, created) in enumerate(HISTORY, 1):
        fee = fees[(sid, sem)]
        created = created.replace(tzinfo=VN)
        done = created + timedelta(seconds=40 + 7 * n)
        p = Payment(_id(n), payer, sid, name_of[sid], (sid, sem), sem, fee.amount,
                    "FAILED" if status == "REFUNDED" else status, created, done, reason)
        if status == "SUCCESS":
            fee.paid_by, fee.paid_at = p.id, done
            p.entries.append(("DEBIT", fee.amount, done))
        elif status == "REFUNDED":
            p.entries = [("DEBIT", fee.amount, done - timedelta(seconds=2)),
                         ("REFUND", fee.amount, done)]
        payments.append(p)

    # Khoản nào được tạo là đã đóng mà chưa có giao dịch SUCCESS thì coi như đóng tại quầy.
    # 520H0321 học kỳ trước được đóng tại quầy ngay trước giao dịch REFUNDED ở trên.
    counter = {(sid, PREV_SEMESTER) for sid in PREV_FEES}
    for key in counter:
        fee = fees[key]
        if fee.paid_by is None:
            fee.paid_by = _id(100 + list(PREV_FEES).index(key[0]))
            fee.paid_at = (datetime(2026, 3, 25, 16, 44, 30, tzinfo=VN) if key[0] == "520H0321"
                           else datetime(2026, 3, 18, 9, 0, tzinfo=VN))

    payments.sort(key=lambda p: p.created_at)
    return users, students, list(fees.values()), payments


def ledger(users: list[tuple], payments: list[Payment]) -> dict[str, list[tuple]]:
    """Bút toán theo từng người, có balance_after tính ngược từ số dư hiện tại."""
    balance_now = {u[0]: u[4] for u in users}
    rows: dict[str, list] = {u[0]: [] for u in users}
    for p in payments:
        for etype, amount, at in p.entries:
            rows[p.payer].append((p.id, etype, amount, at, p.student_id, p.semester))
    out = {}
    for user, entries in rows.items():
        entries.sort(key=lambda e: e[3])
        delta = sum(-e[2] if e[1] == "DEBIT" else e[2] for e in entries)
        bal = balance_now[user] - delta
        res = []
        for pid, etype, amount, at, sid, sem in entries:
            bal += -amount if etype == "DEBIT" else amount
            desc = (f"Thanh toán học phí {sid} {sem}" if etype == "DEBIT"
                    else f"Hoàn tiền giao dịch {str(pid)[:8].upper()}")
            res.append((pid, etype, amount, bal, desc, at))
        out[user] = res
    return out


def fake_otp_hash(pid: uuid.UUID) -> str:
    return hashlib.sha256(f"seed-{pid}".encode()).hexdigest()
