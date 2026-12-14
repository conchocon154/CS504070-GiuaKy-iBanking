"""Chụp màn hình giao diện cho báo cáo.

Dựng một bản hệ thống riêng (database hậu tố _shot, cổng 9100-9105) cùng hộp thư SMTP giả,
điều khiển Chrome headless qua DevTools Protocol để đi hết luồng thanh toán.

    .venv/bin/python docs/so-do/src/screenshots.py
"""

import base64
import email
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from email import policy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs" / "so-do" / "hinh"
sys.path.insert(0, str(ROOT))

PORT_BASE = 9100
SMTP_PORT = 2526
os.environ.update({
    "DB_SUFFIX": "_shot", "EMAIL_MODE": "smtp", "SMTP_HOST": "127.0.0.1",
    "SMTP_PORT": str(SMTP_PORT), "SMTP_STARTTLS": "false", "SMTP_USER": "", "SEED_EMAIL": "",
})

import httpx  # noqa: E402
import websocket  # noqa: E402
from aiosmtpd.controller import Controller  # noqa: E402

from scripts import run_all  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
APP = f"http://127.0.0.1:{PORT_BASE}"


class Box:
    def __init__(self):
        self.msgs = []

    async def handle_DATA(self, server, session, envelope):
        self.msgs.append(email.message_from_bytes(envelope.content, policy=policy.default))
        return "250 OK"


class Page:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, suppress_origin=True)
        self.n = 0
        self.call("Page.enable")
        self.call("Runtime.enable")

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    def js(self, expr):
        r = self.call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        return r.get("result", {}).get("value")

    def size(self, w, h):
        self.call("Emulation.setDeviceMetricsOverride", width=w, height=h,
                  deviceScaleFactor=2, mobile=False)

    def go(self, url):
        self.call("Page.navigate", url=url)
        self.wait("document.readyState === 'complete'")
        time.sleep(0.8)

    def wait(self, cond, timeout=10):
        end = time.time() + timeout
        while time.time() < end:
            if self.js(f"Boolean({cond})"):
                return
            time.sleep(0.1)
        raise TimeoutError(cond)

    def type(self, selector, text):
        # Input của React cần setter gốc + sự kiện input thì state mới cập nhật.
        self.js(f"""(() => {{
            const el = document.querySelector({json.dumps(selector)});
            const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
            set.call(el, {json.dumps(text)});
            el.dispatchEvent(new Event('input', {{bubbles: true}}));
        }})()""")

    def click_text(self, text):
        ok = self.js(f"""(() => {{
            const b = [...document.querySelectorAll('button, label')]
              .find(e => e.textContent.trim().startsWith({json.dumps(text)}));
            if (!b) return false; b.click(); return true;
        }})()""")
        assert ok, text

    def shot(self, name, full=False):
        params = {"format": "png"}
        if full:
            h = self.js("document.documentElement.scrollHeight")
            w = self.js("document.documentElement.clientWidth")
            params["clip"] = {"x": 0, "y": 0, "width": w, "height": h, "scale": 1}
            params["captureBeyondViewport"] = True
        data = self.call("Page.captureScreenshot", **params)["data"]
        (OUT / f"{name}.png").write_bytes(base64.b64decode(data))
        print(name)


def otp_from(box, after):
    end = time.time() + 5
    while time.time() < end:
        for m in box.msgs[after:]:
            if "Mã OTP" in m["Subject"]:
                body = m.get_body(preferencelist=("plain",)).get_content()
                return re.search(r"là: (\d{6})", body).group(1), m
        time.sleep(0.1)
    raise TimeoutError("OTP")


def main():
    subprocess.run([sys.executable, "-m", "scripts.init_db"], cwd=ROOT, check=True,
                   capture_output=True)
    box = Box()
    smtp = Controller(box, hostname="127.0.0.1", port=SMTP_PORT)
    smtp.start()
    procs = run_all.start(PORT_BASE, quiet=True)
    tmp = tempfile.mkdtemp()
    chrome = subprocess.Popen([CHROME, "--headless", "--disable-gpu", "--no-first-run",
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
        page = Page(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"])
        page.size(1280, 800)

        page.go(APP)
        page.shot("ui_01_dang_nhap")

        page.type("input[autocomplete=username]", "nguyenvana")
        page.type("input[type=password]", "Demo@123")
        page.click_text("Đăng nhập")
        page.wait("document.querySelector('.pay-grid')")
        page.type("input[placeholder^='VD']", "520K0108")
        page.wait("document.querySelector('.amount-row')")
        page.shot("ui_02_tra_cuu", full=True)

        page.js("document.querySelector('.check input').click()")
        time.sleep(0.3)
        page.shot("ui_03_san_sang", full=True)

        n = len(box.msgs)
        page.click_text("Xác nhận giao dịch")
        page.wait("document.querySelector('.otp-input')")
        otp, mail = otp_from(box, n)
        time.sleep(1.2)
        page.shot("ui_04_nhap_otp")

        wrong = "000000" if otp != "000000" else "111111"
        page.type(".otp-input", wrong)
        page.click_text("Xác nhận thanh toán")
        page.wait("document.querySelector('.alert.bad')")
        page.shot("ui_05_sai_otp")

        page.type(".otp-input", otp)
        page.click_text("Xác nhận thanh toán")
        page.wait("document.querySelector('.receipt')")
        time.sleep(0.5)
        page.shot("ui_06_thanh_cong")

        page.click_text("Lịch sử giao dịch")
        page.wait("document.querySelector('.table')")
        page.shot("ui_07_lich_su")

        # Email OTP và email xác nhận, dựng từ đúng nội dung HTML đã gửi qua SMTP.
        ok_mail = next(m for m in box.msgs if "thành công" in m["Subject"])
        page.size(640, 760)
        for name, m in [("ui_08_email_otp", mail), ("ui_09_email_thanh_cong", ok_mail)]:
            html = m.get_body(preferencelist=("html",)).get_content()
            f = Path(tmp) / f"{name}.html"
            f.write_text(html, encoding="utf-8")
            page.go(f.as_uri())
            page.shot(name, full=True)

        # Số dư không đủ: tranc (8 triệu) tra cứu khoản 21 triệu.
        page.size(1280, 800)
        page.go(APP)
        page.click_text("Đăng xuất")
        page.wait("document.querySelector('.login')")
        page.type("input[autocomplete=username]", "tranc")
        page.type("input[type=password]", "Demo@123")
        page.click_text("Đăng nhập")
        page.wait("document.querySelector('.pay-grid')")
        page.type("input[placeholder^='VD']", "523K0789")
        page.wait("document.querySelector('.amount-row')")
        page.js("document.querySelector('.check input').click()")
        time.sleep(0.3)
        page.shot("ui_10_khong_du_so_du", full=True)

        page.type("input[placeholder^='VD']", "520H0321")
        page.wait("document.querySelector('.badge.ok')")
        page.shot("ui_11_da_thanh_toan", full=True)

        page.go(f"{APP}/docs")
        page.wait("document.querySelector('.opblock')")
        time.sleep(0.5)
        page.shot("ui_12_swagger", full=True)
    finally:
        chrome.terminate()
        run_all.stop(procs)
        smtp.stop()


if __name__ == "__main__":
    main()
