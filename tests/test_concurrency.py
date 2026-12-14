"""Các tình huống đồng thời trong mục 5 của đề và tính duy nhất của OTP."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg

from conftest import TEST_ENV

A, B, C = "nguyenvana", "lethib", "tranc"


def run_parallel(n, fn):
    """Chạy fn(i) trên n luồng, cùng xuất phát nhờ Barrier."""
    barrier = Barrier(n)

    def task(i):
        barrier.wait()
        return fn(i)

    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(task, range(n)))


def db(name):
    return psycopg.connect(f"host=localhost user=ibanking password=ibanking dbname={name}_db_test")


def test_nhieu_giao_dich_cung_tai_khoan_chi_mot_duoc_tao(api):
    """Cùng một tài khoản gửi 5 yêu cầu thanh toán cho 5 sinh viên khác nhau cùng lúc."""
    h = api.login(A)
    students = ["520K0108", "521H0123", "522H0456", "523K0789", "524K0011"]
    results = run_parallel(5, lambda i: api.create(h, students[i]))
    codes = sorted(r.status_code for r in results)
    assert codes == [201, 409, 409, 409, 409]
    rejected = [r.json()["error"]["code"] for r in results if r.status_code == 409]
    assert set(rejected) == {"PAYMENT_IN_PROGRESS"}
    # Bốn khoản học phí không được tạo giao dịch thì cũng không bị giữ chỗ.
    locked = [api.get(f"/api/tuitions/{s}", h).json()["fee"]["in_progress"] for s in students]
    assert locked.count(True) == 1


def test_tru_tien_dong_thoi_khong_vuot_so_du(api):
    """Gọi thẳng account-service: 10 lệnh trừ 3.000.000 đ cùng lúc trên tài khoản 8.000.000 đ.
    Chỉ được 2 lệnh thành công, số dư cuối 2.000.000 đ, không bao giờ âm."""
    acc = api.internal(2)
    user_id = 3  # tranc

    def debit(_):
        return acc.post(f"/internal/accounts/{user_id}/debit", json={
            "payment_id": str(uuid.uuid4()), "amount": 3_000_000, "description": "test"})

    results = run_parallel(10, debit)
    ok = [r for r in results if r.status_code == 200]
    assert len(ok) == 2
    assert all(r.json()["error"]["code"] == "INSUFFICIENT_BALANCE"
               for r in results if r.status_code != 200)
    assert acc.get(f"/internal/accounts/{user_id}").json()["balance"] == 2_000_000
    assert sorted(r.json()["balance_after"] for r in ok) == [2_000_000, 5_000_000]


def test_tru_tien_lap_lai_cung_payment_id_chi_tru_mot_lan(api):
    """Saga có thể gọi lại bước trừ tiền khi retry; cùng payment_id không được trừ hai lần."""
    acc = api.internal(2)
    pid = str(uuid.uuid4())
    body = {"payment_id": pid, "amount": 1_000_000, "description": "test"}
    results = run_parallel(8, lambda _: acc.post("/internal/accounts/1/debit", json=body))
    assert all(r.status_code == 200 for r in results)
    assert acc.get("/internal/accounts/1").json()["balance"] == 49_000_000
    # Hoàn tiền (bù trừ) cũng chỉ một lần.
    refund = {"payment_id": pid, "description": "hoàn"}
    run_parallel(4, lambda _: acc.post("/internal/accounts/1/refund", json=refund))
    assert acc.get("/internal/accounts/1").json()["balance"] == 50_000_000


def test_hai_nguoi_cung_thanh_toan_mot_mssv(api, mailbox):
    """A và B cùng lúc thanh toán học phí cho 520K0108. Chỉ một người tạo được giao dịch,
    và khoản học phí chỉ được thanh toán một lần."""
    ha, hb = api.login(A), api.login(B)
    results = run_parallel(2, lambda i: api.create([ha, hb][i], "520K0108"))
    codes = sorted(r.status_code for r in results)
    assert codes == [201, 409]
    loser = next(r for r in results if r.status_code == 409)
    assert loser.json()["error"]["code"] == "TUITION_IN_PROGRESS"

    winner_idx = next(i for i, r in enumerate(results) if r.status_code == 201)
    winner_h = [ha, hb][winner_idx]
    winner_email = ["nguyenvana", "lethib"][winner_idx] + "@example.com"
    p = results[winner_idx].json()
    assert api.confirm(winner_h, p["id"], mailbox.otp_for(winner_email)).json()["status"] \
        == "SUCCESS"

    # Người còn lại thử lại sau khi đã thanh toán xong: bị từ chối, không mất tiền.
    loser_h = [ha, hb][1 - winner_idx]
    before = api.balance(loser_h)
    r = api.create(loser_h, "520K0108")
    assert r.json()["error"]["code"] == "TUITION_ALREADY_PAID"
    assert api.balance(loser_h) == before


def test_giu_cho_hoc_phi_dong_thoi(api):
    """Gọi thẳng tuition-service: 10 giao dịch cùng giữ chỗ một khoản học phí, chỉ 1 thắng;
    sau đó 10 giao dịch cùng đánh dấu đã thanh toán, chỉ giao dịch giữ chỗ thành công."""
    tu = api.internal(3)
    pids = [str(uuid.uuid4()) for _ in range(10)]
    locks = run_parallel(10, lambda i: tu.post("/internal/tuitions/4/lock",
                                               json={"payment_id": pids[i]}))
    winners = [i for i, r in enumerate(locks) if r.status_code == 200]
    assert len(winners) == 1
    marks = run_parallel(10, lambda i: tu.post("/internal/tuitions/4/mark-paid",
                                               json={"payment_id": pids[i]}))
    assert [i for i, r in enumerate(marks) if r.status_code == 200] == winners
    with db("tuition") as conn:
        status, paid_by = conn.execute(
            "SELECT status, paid_by_payment FROM tuition_fees WHERE id = 4").fetchone()
    assert status == "PAID" and str(paid_by) == pids[winners[0]]


def test_otp_dang_hieu_luc_khong_trung_nhau(api):
    """Sinh 300 OTP cho 300 giao dịch song song, không có hai mã đang hiệu lực nào trùng."""
    import os
    os.environ.update(TEST_ENV)
    from sqlalchemy import create_engine, text

    from services.payment import otp

    engine = create_engine(
        "postgresql+psycopg://ibanking:ibanking@localhost/payment_db_test", pool_size=20)
    pids = [uuid.uuid4() for _ in range(300)]
    with engine.begin() as conn:
        for i, pid in enumerate(pids):
            conn.execute(text(
                "INSERT INTO payments (id, payer_id, student_id, student_name, tuition_fee_id,"
                " semester, amount, status) VALUES (:id, :u, 'X', 'X', 1, 'X', 1, 'PENDING_OTP')"),
                {"id": pid, "u": 1000 + i})

    def issue(i):
        with engine.begin() as conn:
            return otp.issue(conn, pids[i])[0]

    with ThreadPoolExecutor(20) as pool:
        codes = list(pool.map(issue, range(300)))
    assert len(set(codes)) == 300
    with engine.connect() as conn:
        dup = conn.execute(text("SELECT count(*) - count(DISTINCT code_hash) FROM otps"
                                " WHERE status = 'ACTIVE'")).scalar()
    assert dup == 0
    engine.dispose()


def test_bam_xac_nhan_nhieu_lan_cung_luc(api, mailbox):
    """Bấm "Xác nhận thanh toán" 20 lần cùng lúc với cùng OTP: đúng một lần thành công ngay
    (không treo ở PROCESSING chờ tiến trình nền), các lần còn lại bị từ chối, chỉ trừ tiền một lần."""
    h = api.login(A)
    p = api.create(h, "521H0123").json()
    otp = mailbox.otp_for("nguyenvana@example.com")
    results = run_parallel(20, lambda _: api.confirm(h, p["id"], otp))
    ok = [r for r in results if r.status_code == 200]
    assert len(ok) == 1 and ok[0].json()["status"] == "SUCCESS"
    assert all(r.json()["error"]["code"] == "PAYMENT_NOT_PENDING"
               for r in results if r.status_code != 200)
    assert api.balance(h) == 50_000_000 - 16_500_000
