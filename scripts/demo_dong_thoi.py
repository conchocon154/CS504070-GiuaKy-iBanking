"""Demo các tình huống đồng thời ở mục 5 của đề, chạy trên hệ thống đang chạy (cổng 8000).

    python -m scripts.demo_dong_thoi          # chạy kịch bản 1, 2, 3
    python -m scripts.demo_dong_thoi 4        # kịch bản bấm xác nhận OTP nhiều lần (cần nhập OTP)

Dữ liệu mẫu chỉ có 3 người nộp tiền (nguyenvana, lethib, tranc). Kịch bản 1 cần Nguyễn Văn A còn
đủ số dư cho 5 khoản học phí, nên chạy script TRƯỚC khi thanh toán thật trên giao diện.

Các request được bắn cùng lúc nhờ threading.Barrier, đi qua API Gateway như client thật.
Kịch bản xong thì huỷ giao dịch / hoàn tiền để dữ liệu demo trở lại như cũ (trừ kịch bản 4,
vì thanh toán ở đó là thật).
"""

import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import httpx
import psycopg

from services.common.config import get_settings

S = get_settings()
GW = "http://127.0.0.1:8000"
PASSWORD = "Demo@123"

B, DIM, OK, BAD, WARN, END = "\033[1m", "\033[2m", "\033[32m", "\033[31m", "\033[33m", "\033[0m"


def title(text):
    print(f"\n{B}{'━' * 78}\n{text}\n{'━' * 78}{END}")


def vnd(n):
    return f"{n:,}".replace(",", ".") + " đ"


def db(name):
    return psycopg.connect(f"host={S.pg_host} port={S.pg_port} user={S.pg_user} "
                           f"password={S.pg_password} dbname={name}_db{S.db_suffix}")


class User:
    def __init__(self, username):
        self.username = username
        self.http = httpx.Client(base_url=GW, timeout=30)
        r = self.http.post("/api/auth/login", json={"username": username, "password": PASSWORD})
        r.raise_for_status()
        self.http.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
        me = self.me()
        self.id, self.name = me["id"], me["full_name"]

    def me(self):
        return self.http.get("/api/me").json()

    def cancel_open(self):
        for p in self.http.get("/api/payments").json():
            if p["status"] == "PENDING_OTP":
                self.http.post(f"/api/payments/{p['id']}/cancel")


def parallel(n, fn):
    barrier = Barrier(n)

    def run(i):
        barrier.wait()
        t0 = time.perf_counter()
        r = fn(i)
        return r, (time.perf_counter() - t0) * 1000

    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(run, range(n)))


def show(rows):
    for label, resp, ms in rows:
        body = resp.json()
        if resp.status_code < 300 and "balance_after" in body and "status" not in body:
            detail = f"{OK}{resp.status_code} đã trừ, còn {vnd(body['balance_after'])}{END}"
        elif resp.status_code < 300:
            detail = f"{OK}{resp.status_code} {body.get('status', 'OK')}{END}"
        else:
            detail = f"{BAD}{resp.status_code} {body['error']['code']}{END}"
        print(f"  {label:<44} {ms:5.0f} ms   {detail}")


def unpaid_fees(max_amount, limit):
    with db("tuition") as conn:
        return conn.execute(
            "SELECT f.student_id, s.full_name, f.amount FROM tuition_fees f"
            " JOIN students s USING (student_id)"
            " WHERE f.status = 'UNPAID' AND f.amount <= %s"
            "   AND (f.locked_by_payment IS NULL OR f.lock_expires_at <= now())"
            " ORDER BY f.amount LIMIT %s", (max_amount, limit)).fetchall()


def fee_state(student_id):
    with db("tuition") as conn:
        return conn.execute(
            "SELECT status, locked_by_payment IS NOT NULL AND lock_expires_at > now()"
            " FROM tuition_fees WHERE student_id = %s ORDER BY due_date DESC LIMIT 1",
            (student_id,)).fetchone()


def scenario_1():
    title("Kịch bản 1. Một tài khoản gửi 5 yêu cầu thanh toán cùng lúc (5 sinh viên khác nhau)")
    u = User("nguyenvana")
    u.cancel_open()
    before = u.me()["balance"]
    fees = unpaid_fees(before, 5)
    if len(fees) < 2:
        print(f"  {WARN}{u.name} chỉ còn {vnd(before)}, không đủ cho nhiều khoản học phí."
              f" Chạy init_db --truncate rồi chạy lại script trước phần thanh toán.{END}")
        return
    print(f"  Người nộp: {u.name}, số dư {vnd(before)}")
    print(f"  Mỗi khoản đều nhỏ hơn số dư, nên nếu kiểm tra riêng lẻ thì cả 5 đều 'hợp lệ'.\n")
    res = parallel(len(fees), lambda i: u.http.post("/api/payments", json={
        "student_id": fees[i][0], "accept_terms": True}))
    show([(f"{f[0]} {f[1]} ({vnd(f[2])})", r, ms) for f, (r, ms) in zip(fees, res)])
    with db("payment") as conn:
        active = conn.execute("SELECT count(*) FROM payments WHERE payer_id = %s"
                              " AND status IN ('PENDING_OTP','PROCESSING')", (u.id,)).fetchone()[0]
    print(f"\n  → Giao dịch đang dở dang của tài khoản: {B}{active}{END}"
          f" (index uq_payments_one_active_per_payer chặn {len(fees) - 1} yêu cầu còn lại)")
    print(f"  → Số dư sau: {vnd(u.me()['balance'])} (chưa trừ đồng nào trước khi nhập OTP)")
    u.cancel_open()
    print(f"  {DIM}Đã huỷ giao dịch vừa tạo để dữ liệu demo giữ nguyên.{END}")


def scenario_2():
    title("Kịch bản 2. Ba người cùng lúc thanh toán học phí cho MỘT sinh viên")
    users = [User(n) for n in ["nguyenvana", "lethib", "tranc"]]
    for u in users:
        u.cancel_open()
    sid, name, amount = unpaid_fees(min(u.me()["balance"] for u in users), 1)[0]
    print(f"  Sinh viên {sid} {name}, học phí {vnd(amount)}. Cả 3 người đều đủ số dư.\n")
    res = parallel(3, lambda i: users[i].http.post("/api/payments", json={
        "student_id": sid, "accept_terms": True}))
    show([(u.name, r, ms) for u, (r, ms) in zip(users, res)])
    status, locked = fee_state(sid)
    print(f"\n  → Khoản học phí: {status}, đang giữ chỗ: {locked}."
          f" Chỉ một giao dịch giữ được chỗ (UPDATE ... WHERE locked_by_payment IS NULL).")
    winner = next(u for u, (r, _) in zip(users, res) if r.status_code == 201)
    print(f"  → Người thắng: {B}{winner.name}{END}. Hai người còn lại không mất tiền:")
    for u in users:
        print(f"     {u.name:<18} số dư {vnd(u.me()['balance'])}")
    winner.cancel_open()
    print(f"  {DIM}Đã huỷ giao dịch của người thắng, khoản học phí được nhả.{END}")


def scenario_3():
    title("Kịch bản 3. Mười lệnh trừ tiền cùng lúc trên một tài khoản (gọi thẳng account-service)")
    acc = httpx.Client(base_url=S.account_url, headers={"X-Internal-Key": S.internal_api_key})
    u = User("tranc")
    before = u.me()["balance"]
    amount = 3_000_000
    print(f"  {u.name}: số dư {vnd(before)}. Mười lệnh, mỗi lệnh trừ {vnd(amount)}.")
    print(f"  Không khoá dòng thì cả 10 lệnh có thể cùng đọc số dư {vnd(before)} và cùng trừ.\n")
    pids = [str(uuid.uuid4()) for _ in range(10)]
    res = parallel(10, lambda i: acc.post(f"/internal/accounts/{u.id}/debit", json={
        "payment_id": pids[i], "amount": amount, "description": "Demo đồng thời"}))
    show([(f"Lệnh {i + 1}", r, ms) for i, (r, ms) in enumerate(res)])
    after = u.me()["balance"]
    print(f"\n  → Số dư cuối: {B}{vnd(after)}{END}. SELECT ... FOR UPDATE buộc các lệnh xếp hàng,"
          f" lệnh sau đọc số dư đã bị trừ.")
    for pid, (r, _) in zip(pids, res):
        if r.status_code == 200:
            acc.post(f"/internal/accounts/{u.id}/refund", json={"payment_id": pid,
                                                                  "description": "Hoàn demo"})
    print(f"  {DIM}Đã hoàn tiền các lệnh demo, số dư trở về {vnd(u.me()['balance'])}.{END}")


def scenario_4():
    title("Kịch bản 4. Bấm 'Xác nhận thanh toán' 5 lần cùng lúc với cùng một OTP")
    u = User("tranc")
    u.cancel_open()
    sid, name, amount = unpaid_fees(u.me()["balance"], 1)[0]
    before = u.me()["balance"]
    p = u.http.post("/api/payments", json={"student_id": sid, "accept_terms": True}).json()
    print(f"  {u.name} thanh toán {sid} {name}, {vnd(amount)}. Số dư trước: {vnd(before)}.")
    print(f"  OTP đã gửi tới {p['otp_sent_to']}.")
    otp = input(f"  {WARN}Nhập mã OTP vừa nhận: {END}").strip()
    res = parallel(5, lambda i: u.http.post(f"/api/payments/{p['id']}/confirm", json={"otp": otp}))
    show([(f"Lần bấm {i + 1}", r, ms) for i, (r, ms) in enumerate(res)])
    after = u.me()["balance"]
    print(f"\n  → Số dư sau: {B}{vnd(after)}{END} (trừ đúng một lần {vnd(before - after)}).")
    print(f"  → Khoản học phí {sid}: {fee_state(sid)[0]}")


SCENARIOS = {"1": scenario_1, "2": scenario_2, "3": scenario_3, "4": scenario_4}

if __name__ == "__main__":
    picks = sys.argv[1:] or ["1", "2", "3"]
    for k in picks:
        SCENARIOS[k]()
    print()
