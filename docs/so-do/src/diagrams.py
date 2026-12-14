"""Vẽ các sơ đồ của báo cáo thành SVG trong ../hinh. Chạy render.py để xuất PNG."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from svgkit import *  # noqa: E402,F401,F403

OUT = os.path.join(os.path.dirname(__file__), '..', 'hinh')
os.makedirs(OUT, exist_ok=True)

DB_FILL = '#f3f7fc'


def save(s, name):
    with open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf-8') as f:
        f.write(s.svg())


def use_case():
    s = SVG(1040, 700)
    s.rect(190, 20, 650, 660, rx=6, fill='#fbfdff', sw=1.4)
    s.text(515, 44, 'Phân hệ thanh toán học phí iBanking', 14, weight='bold')
    actor(s, 85, 300, 'Người dùng\n(người nộp tiền)')
    actor(s, 945, 470, 'Hệ thống email\n(Gmail SMTP)')

    RX, RY = 100, 30
    U = {
        'login': (330, 110, 'Đăng nhập'),
        'info': (330, 200, 'Xem thông tin\ntài khoản'),
        'history': (330, 290, 'Xem lịch sử\ngiao dịch'),
        'lookup': (330, 410, 'Tra cứu học phí\ntheo MSSV'),
        'cancel': (330, 560, 'Huỷ giao dịch'),
        'pay': (680, 410, 'Thanh toán\nhọc phí'),
        'otp': (680, 530, 'Xác thực giao dịch\nbằng OTP'),
        'resend': (680, 630, 'Gửi lại mã OTP'),
    }
    for x, y, t in U.values():
        s.ellipse(x, y, RX, RY)
        s.text(x, y, t, 12.5)

    def ep(k, tx, ty):
        x, y, _ = U[k]
        return ell_pt(x, y, RX, RY, tx, ty)

    user = (105, 282)
    for k in ['login', 'info', 'history', 'lookup', 'pay']:
        s.line([user, ep(k, *user)])
    mail = (925, 452)
    for k in ['pay', 'otp']:
        s.line([mail, ep(k, *mail)])

    def dep(k1, k2, kind, off=(0, -10)):
        x1, y1, _ = U[k1]
        x2, y2, _ = U[k2]
        p1, p2 = ep(k1, x2, y2), ep(k2, x1, y1)
        s.line([p1, p2], end='open', dash=True)
        s.label((p1[0] + p2[0]) / 2 + off[0], (p1[1] + p2[1]) / 2 + off[1], f'«{kind}»', 11)

    dep('pay', 'lookup', 'include', (0, -12))
    dep('pay', 'otp', 'include', (36, 0))
    dep('resend', 'otp', 'extend', (34, 0))
    dep('cancel', 'pay', 'extend', (0, 4))
    s.text(515, 668, 'Các use case trừ "Đăng nhập" đều yêu cầu người dùng đã đăng nhập.',
           11.5, italic=True)
    save(s, '01_use_case')


def erd():
    s = SVG(1460, 790)

    def group(x, y, w, h, name):
        s.rect(x, y, w, h, rx=8, fill=DB_FILL, sw=1.2, dash='6 4')
        s.text(x + 12, y + 16, name, 12.5, anchor='start', weight='bold', fill='#0b3c8c')

    group(20, 20, 300, 210, 'identity_db')
    group(20, 270, 300, 440, 'account_db')
    group(370, 20, 340, 680, 'payment_db')
    group(760, 20, 330, 470, 'tuition_db')
    group(1140, 20, 300, 230, 'notification_db')

    W = 270
    users = cls(s, 35, 45, W, 'USERS', [
        'PK  id : SERIAL', 'username : VARCHAR(50) UQ', 'password_hash : VARCHAR(100)',
        'full_name : VARCHAR(100)', 'phone : VARCHAR(15)', 'email : VARCHAR(255)',
        'created_at : TIMESTAMPTZ'])
    accounts = cls(s, 35, 295, W, 'ACCOUNTS', [
        'PK  user_id : INTEGER', 'account_number : VARCHAR(20) UQ',
        'balance : BIGINT  CHECK ≥ 0', 'updated_at : TIMESTAMPTZ'])
    entries = cls(s, 35, 470, W, 'ACCOUNT_ENTRIES', [
        'PK  id : BIGSERIAL', 'FK  user_id : INTEGER', 'payment_id : UUID',
        'entry_type : DEBIT | REFUND', 'amount : BIGINT', 'balance_after : BIGINT',
        'description : VARCHAR(255)', 'created_at : TIMESTAMPTZ'])
    payments = cls(s, 385, 45, 310, 'PAYMENTS', [
        'PK  id : UUID', 'payer_id : INTEGER', 'student_id : VARCHAR(10)',
        'student_name : VARCHAR(100)', 'tuition_fee_id : INTEGER', 'semester : VARCHAR(20)',
        'amount : BIGINT', 'status : VARCHAR(12)', 'failure_reason : VARCHAR(255)',
        'balance_after : BIGINT', 'resend_count : INTEGER', 'created_at : TIMESTAMPTZ',
        'updated_at : TIMESTAMPTZ', 'completed_at : TIMESTAMPTZ'])
    otps = cls(s, 385, 470, 310, 'OTPS', [
        'PK  id : BIGSERIAL', 'FK  payment_id : UUID', 'code_hash : CHAR(64)',
        'status : ACTIVE | USED | EXPIRED | REVOKED', 'attempts : INTEGER',
        'expires_at : TIMESTAMPTZ', 'created_at : TIMESTAMPTZ', 'used_at : TIMESTAMPTZ'])
    fees = cls(s, 775, 45, 300, 'TUITION_FEES', [
        'PK  id : SERIAL', 'FK  student_id : VARCHAR(10)', 'semester : VARCHAR(20)',
        'amount : BIGINT', 'due_date : DATE', 'status : UNPAID | PAID',
        'locked_by_payment : UUID', 'lock_expires_at : TIMESTAMPTZ',
        'paid_by_payment : UUID UQ', 'paid_at : TIMESTAMPTZ'])
    students = cls(s, 775, 340, 300, 'STUDENTS', [
        'PK  student_id : VARCHAR(10)', 'full_name : VARCHAR(100)',
        'faculty : VARCHAR(100)', 'class_name : VARCHAR(20)'])
    notes = cls(s, 1155, 45, 270, 'NOTIFICATIONS', [
        'PK  id : BIGSERIAL', 'kind : OTP | PAYMENT_SUCCESS', 'recipient : VARCHAR(255)',
        'subject : VARCHAR(255)', 'payment_id : UUID', 'status : SENT | FAILED | LOGGED',
        'error : TEXT', 'created_at : TIMESTAMPTZ'])

    # Khoá ngoại thật (nét liền) trong cùng database.
    assoc(s, [accounts.b(), entries.t()], '1', '0..N', s1=1, s2=1)
    assoc(s, [payments.b(), otps.t()], '1', '1..N', s1=1, s2=1)
    assoc(s, [students.t(), fees.b()], '1', '1..N', s1=1, s2=1)
    # Tham chiếu logic giữa các service (nét đứt, không có FK vì khác database).
    assoc(s, [users.b(), accounts.t()], '1', '1', s1=1, s2=1, dash=True,
          name='user_id', name_side=-1)
    y = users.cy
    assoc(s, [users.r(), (payments.x, y)], '1', '0..N', s1=1, s2=-1, dash=True,
          name='payer_id', name_side=-1, name_off=26)
    assoc(s, [(fees.x, 150), (payments.right, 150)], '1', '0..N', s1=-1, s2=1, dash=True,
          name='tuition_fee_id', name_side=1)
    yy = entries.y + 60
    assoc(s, [entries.r(-entries.h / 2 + 60), (345, yy), (345, 260), (payments.x, 260)],
          '0..2', '1', s1=-1, s2=1, dash=True, name='payment_id', name_seg=1, name_side=1)
    assoc(s, [notes.b(), (notes.cx, 530), (735, 530), (735, 300), (payments.right, 300)],
          '0..N', '1', s1=1, s2=1, dash=True, name='payment_id', name_seg=1, name_side=1)

    s.line([(40, 740), (90, 740)])
    s.text(100, 740, 'Khoá ngoại trong cùng database', 12, anchor='start')
    s.line([(40, 766), (90, 766)], dash=True)
    s.text(100, 766, 'Tham chiếu logic giữa hai service (khác database, không có ràng buộc FK)',
           12, anchor='start')
    save(s, '02_erd')


def architecture():
    s = SVG(1300, 760)
    br = s.rect(470, 20, 300, 70, rx=10, fill='#ffffff', sw=1.4)
    s.text(br.cx, 44, 'Trình duyệt người dùng', 13.5, weight='bold')
    s.text(br.cx, 66, 'React + Vite (SPA)', 12, italic=True)

    gw = s.rect(400, 150, 440, 86, rx=10, fill='#dfe9f8', sw=1.6)
    s.text(gw.cx, 172, 'API Gateway  :8000', 14, weight='bold')
    s.text(gw.cx, 196, 'Xác thực JWT · gắn X-User-Id, X-Internal-Key', 12)
    s.text(gw.cx, 216, 'Định tuyến /api/* · gộp /api/me · phục vụ giao diện', 12)
    s.line([br.b(), gw.t()], end='filled')
    s.label(br.cx + 120, 120, 'HTTPS / JSON + Bearer JWT', 11.5)

    gm = s.rect(1050, 150, 220, 86, rx=10, fill=SOFT, sw=1.4, dash='6 4')
    s.text(gm.cx, 180, 'Gmail SMTP', 13.5, weight='bold')
    s.text(gm.cx, 204, 'smtp.gmail.com:587', 12)
    s.text(gm.cx, 222, '(hệ thống bên ngoài)', 11.5, italic=True)

    names = [
        ('identity-service', ':8001', 'Đăng nhập, JWT,\nhồ sơ người dùng', 'identity_db'),
        ('account-service', ':8002', 'Số dư, trừ tiền,\nhoàn tiền', 'account_db'),
        ('tuition-service', ':8003', 'Sinh viên, học phí,\ngiữ chỗ khoản phí', 'tuition_db'),
        ('payment-service', ':8004', 'Điều phối saga,\nOTP, lịch sử GD', 'payment_db'),
        ('notification-service', ':8005', 'Gửi email OTP\nvà email xác nhận', 'notification_db'),
    ]
    boxes = []
    for i, (n, port, desc, db) in enumerate(names):
        x = 30 + i * 250
        b = s.rect(x, 330, 220, 110, rx=10, fill=FILL if n != 'payment-service' else '#e3f1e8',
                   sw=1.4)
        s.text(b.cx, 352, f'{n} {port}', 12.8, weight='bold')
        s.text(b.cx, 395, desc, 12)
        cyl = cylinder(s, b.cx, 560, 150, 80, db)
        s.line([b.b(), (b.cx, 560)], start=None, end='filled')
        boxes.append(b)
    s.label(boxes[0].cx + 52, 520, 'SQL', 11)

    # Gateway gọi 4 service phục vụ client.
    for b in boxes[:4]:
        s.line([(gw.cx + (b.cx - gw.cx) * 0.25, gw.bottom), (b.cx, b.y)], end='filled')
    s.label(150, 290, 'REST nội bộ (HTTP/JSON)', 11.5)

    # payment-service gọi các service khác.
    p = boxes[3]
    for b, yline, dx in [(boxes[0], 500, -30), (boxes[1], 485, 0), (boxes[2], 470, 30)]:
        s.line([(p.x + 30 + (2 - boxes.index(b)) * 25, p.bottom), (p.x + 30 + (2 - boxes.index(b)) * 25, yline),
                (b.cx + 60, yline), (b.cx + 60, b.bottom)], end='filled', color='#2f7d4f')
    s.line([(p.right, p.cy), (boxes[4].x, boxes[4].cy)], end='filled', color='#2f7d4f')
    s.label((p.right + boxes[4].x) / 2, p.y - 14, 'gửi email', 11)
    s.label(560, 512, 'payment-service gọi nội bộ (X-Internal-Key)', 11.5)
    n = boxes[4]
    s.line([(n.cx, n.y), (n.cx, 280), (gm.cx, 280), (gm.cx, gm.bottom)], end='filled')
    s.label(gm.cx, 296, 'SMTP + STARTTLS', 11)

    s.rect(30, 680, 1240, 60, rx=8, fill='#ffffff', sw=1, dash='4 4')
    s.text(650, 700, 'Mỗi service có database PostgreSQL riêng (database-per-service). '
           'Service nghiệp vụ chỉ nhận request có X-Internal-Key,', 12)
    s.text(650, 720, 'nên client không gọi thẳng được; mọi request từ ngoài đều đi qua API Gateway.',
           12)
    save(s, '03_kien_truc')


def sequence():
    X = {'u': 80, 'gw': 330, 'pay': 560, 'tu': 800, 'acc': 1010, 'id': 1200, 'no': 1390}
    names = {'u': 'Người dùng', 'gw': 'API Gateway', 'pay': 'payment-service',
             'tu': 'tuition-service', 'acc': 'account-service', 'id': 'identity-service',
             'no': 'notification-service'}
    H = 1250
    s = SVG(1560, H)

    # Nhãn có nền trắng để không bị nét lifeline cắt ngang.
    def msg(s, x1, x2, y, t, ret=False):
        s.line([(x1, y), (x2, y)], end='open' if ret else 'filled', dash=ret)
        s.label((x1 + x2) / 2, y - 10, t, 11.8)

    def self_msg(s, x, y, t, w=34, h=22):
        s.line([(x, y), (x + w, y), (x + w, y + h), (x + 2, y + h)], end='filled')
        s.label(x + w + 6, y + h / 2, t, 11.8, anchor='start')

    for k, x in X.items():
        top = lifeline_box(s, x, 20, names[k], w=150 if k != 'u' else 120)
        s.line([(x, top), (x, H - 20)], dash=True, sw=1)

    y = 90
    s.text(20, y, 'Giai đoạn 1: tạo giao dịch', 13, anchor='start', weight='bold', fill='#0b3c8c')
    y += 30
    steps1 = [
        ('u', 'gw', 'POST /api/payments {student_id, accept_terms}'),
        ('gw', 'pay', 'POST /payments  (X-User-Id)'),
        ('pay', 'tu', 'GET /tuitions/{mssv}'),
        ('pay', 'id', 'GET /internal/users/{id}'),
        ('pay', 'acc', 'GET /internal/accounts/{id}  (kiểm tra số dư)'),
    ]
    for a, b, t in steps1:
        msg(s, X[a], X[b], y, t)
        y += 38
    self_msg(s, X['pay'], y - 8, 'INSERT payment PENDING_OTP (mỗi tài khoản 1 GD dở dang)')
    y += 40
    msg(s, X['pay'], X['tu'], y, 'POST /internal/tuitions/{id}/lock')
    y += 38
    self_msg(s, X['pay'], y - 8, 'Sinh OTP 6 số, lưu HMAC (không trùng OTP đang hiệu lực)')
    y += 40
    msg(s, X['pay'], X['no'], y, 'POST /internal/notifications/otp')
    y += 32
    self_msg(s, X['no'], y - 6, 'SMTP → Gmail')
    y += 36
    msg(s, X['pay'], X['gw'], y, '201 {id, otp_expires_at}', ret=True)
    y += 30
    msg(s, X['gw'], X['u'], y, '201 Created', ret=True)
    y += 50

    s.text(20, y, 'Giai đoạn 2: xác nhận bằng OTP (saga)', 13, anchor='start', weight='bold',
           fill='#0b3c8c')
    y += 30
    msg(s, X['u'], X['gw'], y, 'POST /api/payments/{id}/confirm {otp}')
    y += 38
    msg(s, X['gw'], X['pay'], y, 'POST /payments/{id}/confirm')
    y += 34
    self_msg(s, X['pay'], y - 8, 'SELECT ... FOR UPDATE; kiểm tra OTP; OTP → USED; GD → PROCESSING')
    y += 46
    msg(s, X['pay'], X['tu'], y, '① lock (gia hạn, kiểm tra chưa thanh toán)')
    y += 38
    msg(s, X['pay'], X['acc'], y, '② POST /debit {payment_id, amount}')
    y += 30
    self_msg(s, X['acc'], y - 6, 'FOR UPDATE, kiểm tra số dư, trừ tiền')
    y += 44
    msg(s, X['acc'], X['pay'], y, '200 {balance_after}', ret=True)
    y += 36
    msg(s, X['pay'], X['tu'], y, '③ POST /mark-paid {payment_id}')
    y += 34
    alt_top = y
    y += 44
    msg(s, X['pay'], X['acc'], y, 'POST /refund {payment_id}  (bù trừ)')
    y += 36
    msg(s, X['pay'], X['tu'], y, 'POST /release')
    y += 30
    self_msg(s, X['pay'], y - 8, 'GD → FAILED')
    y += 34
    else_y = y
    y += 40
    self_msg(s, X['pay'], y - 8, 'GD → SUCCESS, lưu số dư sau GD')
    y += 40
    msg(s, X['pay'], X['no'], y, 'POST /notifications/payment-success (luồng nền)')
    y += 24
    frame(s, X['pay'] - 60, alt_top, X['no'] + 140, y, 'alt', '[③ thất bại]',
          else_y=else_y, else_guard='[③ thành công]')
    y += 36
    msg(s, X['pay'], X['gw'], y, '200 {status, balance_after}', ret=True)
    y += 30
    msg(s, X['gw'], X['u'], y, '200 OK', ret=True)
    save(s, '04_sequence_thanh_toan')


def state_machine():
    s = SVG(1120, 700)

    def st(cx, cy, t, w=160, h=50, fill=FILL):
        s.rect(cx - w / 2, cy - h / 2, w, h, rx=18, fill=fill)
        s.text(cx, cy, t, 13, weight='bold')
        return Box(cx - w / 2, cy - h / 2, w, h)

    st0 = start(s, 60, 260)
    pend = st(260, 260, 'PENDING_OTP')
    proc = st(620, 260, 'PROCESSING', fill='#e3f1e8')
    succ = st(940, 130, 'SUCCESS', fill='#dff3e7')
    fail = st(940, 440, 'FAILED', fill='#fbe3e1')
    canc = st(130, 560, 'CANCELLED', fill='#eef0f3')
    expd = st(330, 560, 'EXPIRED', fill='#eef0f3')

    flow(s, [st0.r(), pend.l()])
    s.label(120, 236, 'tạo GD,\ngửi OTP', 11.5)
    flow(s, [(pend.right, pend.cy - 10), (proc.x, proc.cy - 10)])
    s.label(440, 232, 'OTP đúng, còn hạn', 11.5)
    flow(s, [(proc.right, proc.cy - 12), (succ.x + 20, succ.bottom)])
    s.label(806, 236, 'trừ tiền và cập nhật\nhọc phí xong', 11.5, anchor='start')
    flow(s, [(proc.right, proc.cy + 12), (fail.cx - 30, fail.y)])
    s.label(820, 330, 'số dư không đủ / học phí đã\nthanh toán (hoàn tiền nếu đã trừ)', 11.5,
            anchor='start')
    flow(s, [(pend.right, pend.cy + 12), (390, pend.cy + 12), (390, fail.cy), fail.l()])
    s.label(620, fail.cy - 14, 'nhập sai OTP 5 lần', 11.5)
    flow(s, [(pend.x + 40, pend.bottom), canc.t()])
    s.label(150, 400, 'người dùng huỷ', 11.5, anchor='end')
    flow(s, [(pend.cx + 20, pend.bottom), expd.t()])
    s.label(320, 400, 'OTP hết hạn', 11.5, anchor='end')

    s.line([(pend.cx - 40, pend.y), (pend.cx - 40, pend.y - 44), (pend.cx + 40, pend.y - 44),
            (pend.cx + 40, pend.y)], end='filled')
    s.label(pend.cx, pend.y - 66, 'nhập sai (< 5 lần) / gửi lại OTP', 11.5)
    s.line([(proc.cx - 40, proc.y), (proc.cx - 40, proc.y - 44), (proc.cx + 40, proc.y - 44),
            (proc.cx + 40, proc.y)], end='filled')
    s.label(proc.cx, proc.y - 66, 'service tạm lỗi: sweeper chạy lại saga', 11.5)

    for b in (succ, fail):
        e = end(s, b.right + 60, b.cy)
        s.line([b.r(), e.l()], end='filled')
    for b in (canc, expd):
        e = end(s, b.cx, b.bottom + 50)
        s.line([b.b(), e.t()], end='filled')
    save(s, '05_trang_thai_giao_dich')


if __name__ == '__main__':
    use_case()
    erd()
    architecture()
    sequence()
    state_machine()
    print('ok')
