"""Chạy demo đóng học phí cho 3 sinh viên ví dụ qua giao diện thật và chụp ảnh cho slide.

Dùng chung hạ tầng với screenshots.py: hệ thống riêng ở cổng 9100-9105 (database _shot),
email đi qua máy chủ SMTP giả trên máy, Chrome headless điều khiển qua DevTools Protocol.
Hai tab là hai phiên đăng nhập riêng (sessionStorage tách theo tab).

    .venv/bin/python docs/so-do/src/demo_3sv.py
"""

import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screenshots as sc  # noqa: E402  (đặt biến môi trường cho hệ thống _shot)

import httpx  # noqa: E402
import psycopg  # noqa: E402

sc.OUT = sc.ROOT / "docs" / "so-do" / "hinh-demo"
sc.OUT.mkdir(parents=True, exist_ok=True)
APP = sc.APP


def login(page, username):
    page.size(1280, 800)
    page.go(APP)
    page.js("sessionStorage.clear()")
    page.go(APP)
    page.type("input[autocomplete=username]", username)
    page.type("input[type=password]", "Demo@123")
    page.click_text("Đăng nhập")
    page.wait("document.querySelector('.pay-grid')")


def lookup(page, sid, agree=True):
    page.type("input[placeholder^='VD']", sid)
    page.wait("document.querySelector('.amount-row') || document.querySelector('.alert')")
    time.sleep(0.4)
    if agree:
        # Trang vừa vẽ lại có thể bỏ mất cú bấm đầu: bấm lại cho tới khi ô thật sự được tích.
        for _ in range(10):
            if page.js("document.querySelector('.check input').checked"):
                break
            page.js("document.querySelector('.check input').click()")
            time.sleep(0.3)


def pay(page, box, sid, wrong_first=False):
    """Tạo giao dịch, đọc OTP từ hộp thư giả, xác nhận. Trả về danh sách ảnh trung gian."""
    n = len(box.msgs)
    page.click_text("Xác nhận giao dịch")
    page.wait("document.querySelector('.otp-input')")
    otp, _ = sc.otp_from(box, n)
    time.sleep(0.8)
    if wrong_first:
        page.type(".otp-input", "000000" if otp != "000000" else "111111")
        page.click_text("Xác nhận thanh toán")
        page.wait("document.querySelector('.alert.bad')")
    page.type(".otp-input", otp)
    page.click_text("Xác nhận thanh toán")
    page.wait("document.querySelector('.receipt')")
    time.sleep(0.5)


def shot_el(page, selector, name, pad=16):
    """Chụp riêng một khung trên trang (ảnh 2x), gọn hơn để đặt vào slide."""
    import base64, json
    r = page.js(f"""(() => {{ const e = document.querySelector({json.dumps(selector)});
        const b = e.getBoundingClientRect();
        return [b.left + scrollX, b.top + scrollY, b.width, b.height]; }})()""")
    clip = {"x": max(r[0] - pad, 0), "y": max(r[1] - pad, 0), "width": r[2] + 2 * pad,
            "height": r[3] + 2 * pad, "scale": 1}
    data = page.call("Page.captureScreenshot", format="png", clip=clip,
                     captureBeyondViewport=True)["data"]
    (sc.OUT / f"{name}.png").write_bytes(base64.b64decode(data))
    print(name)


def new_tab():
    t = httpx.put("http://127.0.0.1:9333/json/new?about:blank").json()
    return sc.Page(t["webSocketDebuggerUrl"])


def front(page):
    page.call("Page.bringToFront")


def summary():
    s = sc.get_settings() if hasattr(sc, "get_settings") else None  # noqa: F841
    conn = lambda d: psycopg.connect(  # noqa: E731
        f"host=localhost user=ibanking password=ibanking dbname={d}_db_shot")
    with conn("tuition") as t, conn("account") as a, conn("identity") as i:
        fees = t.execute(
            "SELECT s.student_id, s.full_name, f.amount, f.status FROM tuition_fees f"
            " JOIN students s USING (student_id) WHERE s.student_id IN"
            " ('520K0108','523V0002','524K0006') AND f.semester = 'HK1/2026-2027' ORDER BY 1"
        ).fetchall()
        users = dict(i.execute("SELECT id, full_name FROM users WHERE username IN"
                               " ('nguyenvana','lethib')").fetchall())
        bal = a.execute("SELECT user_id, balance FROM accounts WHERE user_id = ANY(%s)",
                        (list(users),)).fetchall()
    print("\nKết quả trong database:")
    for sid, name, amount, status in fees:
        print(f"  {sid}  {name:<18} {amount:>12,} đ  {status}")
    for uid, b in bal:
        print(f"  {users[uid]:<18} số dư {b:>12,} đ")


def main():
    subprocess.run([sys.executable, "-m", "scripts.init_db"], cwd=sc.ROOT, check=True,
                   capture_output=True)
    box = sc.Box()
    smtp = sc.Controller(box, hostname="127.0.0.1", port=sc.SMTP_PORT)
    smtp.start()
    procs = sc.run_all.start(sc.PORT_BASE, quiet=True)
    tmp = tempfile.mkdtemp()
    chrome = subprocess.Popen([sc.CHROME, "--headless", "--disable-gpu", "--no-first-run",
                               "--hide-scrollbars", f"--user-data-dir={tmp}",
                               "--remote-debugging-port=9333", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                if httpx.get(f"{APP}/api/health").status_code == 200:
                    tabs = httpx.get("http://127.0.0.1:9333/json").json()
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.2)
        a = sc.Page(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"])
        b = new_tab()

        # Ví dụ 1: Nguyễn Văn A đóng cho Lê Minh Đăng (520K0108), có nhập sai OTP trước.
        front(a); login(a, "nguyenvana")
        lookup(a, "520K0108")
        shot_el(a, ".pay-grid > section:nth-child(2)", "demo_1a_tra_cuu")
        pay(a, box, "520K0108", wrong_first=True)
        shot_el(a, ".receipt", "demo_1b_thanh_cong")

        # Ví dụ 2: hai người cùng đóng cho Bùi Quang Huy (523V0002).
        front(b); login(b, "lethib"); lookup(b, "523V0002")
        front(a); a.click_text("Thanh toán khoản khác"); lookup(a, "523V0002")
        a.click_text("Xác nhận giao dịch")
        a.wait("document.querySelector('.otp-input')")
        front(b)
        b.click_text("Xác nhận giao dịch")
        b.wait("document.querySelector('.alert.bad') && document.querySelector('.alert.warn')")
        time.sleep(0.4)
        shot_el(b, ".pay-grid > section:nth-child(2)", "demo_2a_bi_chan")
        front(a); a.click_text("Huỷ giao dịch"); a.wait("document.querySelector('.receipt')")
        front(b)
        b.wait("!document.querySelector('.alert.warn')", timeout=15)
        time.sleep(0.4)
        pay(b, box, "523V0002")
        shot_el(b, ".receipt", "demo_2b_thanh_cong")

        # Ví dụ 3: Lê Thị B không đủ tiền cho Thân Vũ Gia Khiêm (524K0006), Nguyễn Văn A đóng.
        b.click_text("Thanh toán khoản khác"); lookup(b, "524K0006")
        shot_el(b, ".pay-grid > section:nth-child(3)", "demo_3a_khong_du")
        front(a); a.click_text("Thanh toán khoản khác"); lookup(a, "524K0006")
        pay(a, box, "524K0006")
        shot_el(a, ".receipt", "demo_3b_thanh_cong")

        a.click_text("Lịch sử giao dịch")
        a.wait("document.querySelector('.table')")
        shot_el(a, ".card", "demo_4_lich_su")
        summary()
    finally:
        chrome.terminate()
        sc.run_all.stop(procs)
        smtp.stop()


if __name__ == "__main__":
    main()
