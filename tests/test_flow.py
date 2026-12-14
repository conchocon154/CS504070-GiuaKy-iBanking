"""Luồng nghiệp vụ chính: đăng nhập, tra cứu, thanh toán, OTP."""

import time

import httpx

from conftest import OTP_TTL

A, B, C = "nguyenvana", "lethib", "tranc"


def test_login_sai_mat_khau(api):
    r = api.client.post("/api/auth/login", json={"username": A, "password": "sai"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_api_can_token_hop_le(api):
    assert api.client.get("/api/me").status_code == 401
    r = api.client.get("/api/me", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401


def test_service_noi_bo_tu_choi_khi_thieu_khoa(api):
    r = httpx.get(f"http://127.0.0.1:9002/internal/accounts/1")
    assert r.status_code == 403


def test_thong_tin_nguoi_nop_tien(api):
    me = api.get("/api/me", api.login(A)).json()
    assert me["full_name"] == "Nguyễn Văn A"
    assert me["phone"] == "0901234567"
    assert me["email"] == "nguyenvana@example.com"
    assert me["balance"] == 50_000_000


def test_tra_cuu_mssv(api):
    h = api.login(A)
    r = api.get("/api/tuitions/521h0123", h)
    assert r.status_code == 200
    body = r.json()
    assert body["student"]["full_name"] == "Phạm Thu Hà"
    assert body["fee"]["amount"] == 16_500_000 and body["fee"]["status"] == "UNPAID"

    assert api.get("/api/tuitions/999X9999", h).json()["error"]["code"] == "STUDENT_NOT_FOUND"
    assert api.get("/api/tuitions/abc", h).status_code == 422
    assert api.get("/api/tuitions/520H0321", h).json()["fee"]["status"] == "PAID"


def test_thanh_toan_thanh_cong(api, mailbox):
    h = api.login(A)
    r = api.create(h, "521H0123")
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["status"] == "PENDING_OTP" and p["otp_sent"]

    otp = mailbox.otp_for("nguyenvana@example.com")
    r = api.confirm(h, p["id"], otp)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "SUCCESS"
    assert r.json()["balance_after"] == 50_000_000 - 16_500_000

    assert api.balance(h) == 33_500_000
    fee = api.get("/api/tuitions/521H0123", h).json()["fee"]
    assert fee["status"] == "PAID"
    history = api.get("/api/payments", h).json()
    assert [x["id"] for x in history] == [p["id"]]
    mailbox.wait_for("nguyenvana@example.com", "Thanh toán học phí thành công")


def test_thanh_toan_cho_sinh_vien_da_dong(api):
    r = api.create(api.login(A), "520H0321")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "TUITION_ALREADY_PAID"


def test_chua_dong_y_dieu_khoan(api):
    r = api.post("/api/payments", api.login(A), {"student_id": "521H0123", "accept_terms": False})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "TERMS_NOT_ACCEPTED"


def test_so_du_khong_du(api):
    h = api.login(C)  # 8.000.000 đ
    r = api.create(h, "522H0456")  # 15.200.000 đ
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "INSUFFICIENT_BALANCE"
    assert api.balance(h) == 8_000_000


def test_otp_chi_dung_mot_lan(api, mailbox):
    h = api.login(A)
    p = api.create(h, "521H0123").json()
    otp = mailbox.otp_for("nguyenvana@example.com")
    assert api.confirm(h, p["id"], otp).status_code == 200
    r = api.confirm(h, p["id"], otp)
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "PAYMENT_NOT_PENDING"
    assert api.balance(h) == 50_000_000 - 16_500_000


def test_nhap_sai_otp_qua_so_lan(api, mailbox):
    h = api.login(A)
    p = api.create(h, "521H0123").json()
    otp = mailbox.otp_for("nguyenvana@example.com")
    wrong = "000000" if otp != "000000" else "111111"
    for left in (4, 3, 2, 1):
        r = api.confirm(h, p["id"], wrong)
        assert r.json()["error"] == {"code": "OTP_INVALID", "message": "Mã OTP không đúng",
                                     "attempts_left": left}
    r = api.confirm(h, p["id"], wrong)
    assert r.json()["error"]["code"] == "OTP_ATTEMPTS_EXCEEDED"
    # Mã đúng cũng không dùng được nữa, giao dịch đã huỷ và khoản học phí được nhả ra.
    assert api.confirm(h, p["id"], otp).status_code == 409
    assert api.get(f"/api/payments/{p['id']}", h).json()["status"] == "FAILED"
    assert api.get("/api/tuitions/521H0123", h).json()["fee"]["in_progress"] is False
    assert api.balance(h) == 50_000_000


def test_otp_het_han(api, mailbox):
    h = api.login(A)
    p = api.create(h, "521H0123").json()
    otp = mailbox.otp_for("nguyenvana@example.com")
    time.sleep(OTP_TTL + 0.5)
    r = api.confirm(h, p["id"], otp)
    assert r.status_code in (409, 410)  # 409 nếu sweeper đã kịp chuyển sang EXPIRED
    assert api.get(f"/api/payments/{p['id']}", h).json()["status"] == "EXPIRED"
    assert api.balance(h) == 50_000_000
    # Hết hạn thì khoản học phí được nhả, người khác thanh toán được ngay.
    hb = api.login(B)
    assert api.create(hb, "521H0123").status_code == 201


def test_gui_lai_otp_thu_hoi_ma_cu(api, mailbox):
    h = api.login(A)
    p = api.create(h, "521H0123").json()
    old = mailbox.otp_for("nguyenvana@example.com")
    n = len(mailbox.messages)
    r = api.post(f"/api/payments/{p['id']}/otp/resend", h)
    assert r.status_code == 200 and r.json()["resends_left"] == 2
    new = mailbox.otp_for("nguyenvana@example.com", after=n)
    if old != new:
        assert api.confirm(h, p["id"], old).json()["error"]["code"] == "OTP_INVALID"
    assert api.confirm(h, p["id"], new).json()["status"] == "SUCCESS"


def test_huy_giao_dich(api, mailbox):
    h = api.login(A)
    p = api.create(h, "521H0123").json()
    r = api.post(f"/api/payments/{p['id']}/cancel", h)
    assert r.json()["status"] == "CANCELLED"
    assert api.get("/api/tuitions/521H0123", h).json()["fee"]["in_progress"] is False
    # Huỷ xong thì tạo được giao dịch mới.
    assert api.create(h, "522H0456").status_code == 201


def test_khong_xem_duoc_giao_dich_nguoi_khac(api):
    p = api.create(api.login(A), "521H0123").json()
    r = api.get(f"/api/payments/{p['id']}", api.login(B))
    assert r.status_code == 404


def test_vi_du_dong_hoc_phi_khi_demo(api, mailbox):
    """Ví dụ dùng khi demo: nguyenvana đóng cho Lê Minh Đăng (520K0108), lethib đóng cho
    Bùi Quang Huy (523V0002), rồi nguyenvana đóng tiếp cho Thân Vũ Gia Khiêm (524K0006)."""
    hb = api.login("lethib")
    r = api.create(hb, "524K0006")  # 21.500.000 đ > 20.000.000 đ
    assert r.json()["error"]["code"] == "INSUFFICIENT_BALANCE"
    cases = [
        ("nguyenvana", "520K0108", "Lê Minh Đăng", 18_750_000, 50_000_000),
        ("lethib", "523V0002", "Bùi Quang Huy", 16_800_000, 20_000_000),
        ("nguyenvana", "524K0006", "Thân Vũ Gia Khiêm", 21_500_000, 31_250_000),
    ]
    for user, sid, name, fee, balance in cases:
        h = api.login(user)
        lookup = api.get(f"/api/tuitions/{sid}", h).json()
        assert lookup["student"]["full_name"] == name
        assert lookup["fee"]["amount"] == fee and lookup["fee"]["status"] == "UNPAID"
        n = len(mailbox.messages)
        p = api.create(h, sid).json()
        otp = mailbox.otp_for(f"{user}@example.com", after=n)
        r = api.confirm(h, p["id"], otp).json()
        assert r["status"] == "SUCCESS" and r["balance_after"] == balance - fee
        assert api.get(f"/api/tuitions/{sid}", h).json()["fee"]["status"] == "PAID"
