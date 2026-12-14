from html import escape


def vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " ₫"


def _layout(title: str, body_html: str) -> str:
    return f"""<!doctype html>
<html lang="vi"><body style="margin:0;background:#f3f5f9;font-family:Arial,Helvetica,sans-serif;color:#1c2333">
<table width="100%" cellpadding="0" cellspacing="0" style="padding:24px 0"><tr><td align="center">
<table width="520" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:12px;overflow:hidden">
<tr><td style="background:#0b3c8c;color:#fff;padding:18px 28px;font-size:18px;font-weight:bold">iBanking · Thanh toán học phí</td></tr>
<tr><td style="padding:28px">
<h2 style="margin:0 0 16px;font-size:20px">{escape(title)}</h2>
{body_html}
</td></tr>
<tr><td style="padding:16px 28px;background:#f7f8fb;color:#6b7385;font-size:12px">
Email tự động từ hệ thống iBanking (đồ án môn CS504070). Vui lòng không trả lời email này.
</td></tr></table></td></tr></table></body></html>"""


def _rows(rows: list[tuple[str, str]]) -> str:
    cells = "".join(
        f'<tr><td style="padding:6px 0;color:#6b7385">{escape(k)}</td>'
        f'<td style="padding:6px 0;text-align:right;font-weight:bold">{escape(v)}</td></tr>'
        for k, v in rows
    )
    return f'<table width="100%" style="border-collapse:collapse;font-size:14px">{cells}</table>'


def otp(m) -> tuple[str, str, str]:
    subject = f"Mã OTP xác thực thanh toán học phí {m.student_id}"
    rows = [
        ("MSSV", m.student_id),
        ("Sinh viên", m.student_name),
        ("Số tiền", vnd(m.amount)),
        ("Mã giao dịch", str(m.payment_id)[:8].upper()),
    ]
    text = (
        f"Xin chào {m.full_name},\n\n"
        f"Mã OTP của bạn là: {m.otp}\n"
        f"Mã có hiệu lực trong {m.ttl_minutes} phút và chỉ dùng được một lần.\n\n"
        + "\n".join(f"{k}: {v}" for k, v in rows)
        + "\n\nKhông chia sẻ mã này cho bất kỳ ai. Nếu bạn không thực hiện giao dịch, hãy bỏ qua email."
    )
    html = _layout(
        "Mã OTP xác thực giao dịch",
        f"<p>Xin chào <b>{escape(m.full_name)}</b>,</p>"
        f"<p>Bạn đang thanh toán học phí. Nhập mã sau để xác nhận giao dịch:</p>"
        f'<p style="font-size:34px;letter-spacing:10px;font-weight:bold;color:#0b3c8c;'
        f'text-align:center;margin:20px 0">{escape(m.otp)}</p>'
        f'<p style="text-align:center;color:#6b7385;margin-top:0">Hiệu lực {m.ttl_minutes} phút, '
        f"chỉ dùng một lần</p>"
        + _rows(rows)
        + '<p style="color:#b42318;font-size:13px;margin-top:20px">Không chia sẻ mã OTP cho bất kỳ ai, '
        "kể cả nhân viên ngân hàng.</p>",
    )
    return subject, text, html


def payment_success(m) -> tuple[str, str, str]:
    subject = f"Thanh toán học phí thành công - {m.student_id}"
    rows = [
        ("Mã giao dịch", str(m.payment_id)[:8].upper()),
        ("Thời gian", m.completed_at),
        ("MSSV", m.student_id),
        ("Sinh viên", m.student_name),
        ("Học kỳ", m.semester),
        ("Số tiền", vnd(m.amount)),
        ("Số dư còn lại", vnd(m.balance_after)),
    ]
    text = (
        f"Xin chào {m.full_name},\n\nGiao dịch thanh toán học phí đã hoàn tất.\n\n"
        + "\n".join(f"{k}: {v}" for k, v in rows)
    )
    html = _layout(
        "Thanh toán học phí thành công",
        f"<p>Xin chào <b>{escape(m.full_name)}</b>,</p>"
        "<p>Giao dịch thanh toán học phí của bạn đã hoàn tất.</p>" + _rows(rows),
    )
    return subject, text, html
