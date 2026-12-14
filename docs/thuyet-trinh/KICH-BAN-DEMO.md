# Kịch bản báo cáo giữa kỳ

Tổng 15–20 phút: trình bày 5 phút (slide), demo 5 phút, hỏi đáp 5 phút. Lời nói cho từng slide
nằm trong phần ghi chú người nói của bộ slide.

## 1. Chuẩn bị trước giờ báo cáo (làm trước ít nhất 30 phút)

**Lần đầu tiên, làm một lần:** điền Gmail vào `.env` (App Password tạo ở
<https://myaccount.google.com/apppasswords>):

```
SMTP_USER=ten.ban@gmail.com
SMTP_PASSWORD=<16 ký tự App Password>
SEED_EMAIL=ten.ban@gmail.com
```

**Trước mỗi buổi:**

```bash
cd ~/CS504070/GiuaKy/ibanking-hoc-phi
/opt/homebrew/opt/postgresql@17/bin/pg_ctl -D /opt/homebrew/var/postgresql@17 -l /opt/homebrew/var/log/postgresql@17.log start
.venv/bin/python -m scripts.init_db
.venv/bin/python -m scripts.run_all
```

Lệnh `pg_ctl` chỉ cần khi máy vừa khởi động lại (báo "another server might be running" thì bỏ
qua). `init_db` đưa dữ liệu về ban đầu: 3 tài khoản (Nguyễn Văn A, Lê Thị B,
Trần C), 9 sinh viên, 18 khoản học phí, 10 giao dịch mẫu. Mở terminal thứ hai cho script đồng thời.

Gửi thử một email trước giờ báo cáo: đăng nhập `tranc`, thanh toán `521K0999`, xem OTP
có về Gmail không. Xong thì chạy lại `.venv/bin/python -m scripts.init_db --truncate` (không
cần tắt hệ thống) để trả dữ liệu.

**Mở sẵn trên màn hình:**

| Cửa sổ | Nội dung |
|---|---|
| Chrome, tab thường | <http://localhost:8000>, đăng nhập `nguyenvana` |
| Chrome, cửa sổ ẩn danh | <http://localhost:8000>, đăng nhập `lethib` |
| Gmail | Hộp thư nhận OTP (tab riêng) |
| Terminal 2 | Đứng ở thư mục dự án, gõ sẵn `.venv/bin/python -m scripts.demo_dong_thoi` |
| VS Code | Mở thư mục dự án, để sẵn `services/payment/main.py` |
| Slide | Chế độ trình chiếu |

Mật khẩu mọi tài khoản: `Demo@123`. Bật webcam trước khi chia sẻ màn hình.

## 2. Demo (5 phút)

### Bước 1. Tra cứu và các điều kiện (khoảng 1 phút)

1. Tab `nguyenvana`: chỉ vào nhóm **a. Người nộp tiền**, nói thông tin lấy từ tài khoản và
   không sửa được.
2. Gõ MSSV `520H0321`. Hệ thống tự tra, báo **Đã thanh toán**, nút xác nhận bị khoá.
3. Sang cửa sổ ẩn danh `lethib` (số dư 20 triệu), gõ `524K0006` (Thân Vũ Gia Khiêm, học phí 21,5 triệu). Số dư
   sau giao dịch hiện màu đỏ, nút khoá kèm dòng "Số dư khả dụng không đủ để thanh toán".

### Bước 2. Script bắn request đồng thời (khoảng 1 phút)

Chạy script **trước** khi thanh toán thật: kịch bản 1 cần Nguyễn Văn A còn đủ 50 triệu cho 5
khoản học phí. Terminal 2:

```bash
.venv/bin/python -m scripts.demo_dong_thoi
```

Script chỉ dùng ba tài khoản mẫu, chạy 3 kịch bản, mỗi kịch bản tự dọn dữ liệu sau khi chạy:

1. Nguyễn Văn A gửi 5 yêu cầu thanh toán cho 5 sinh viên cùng lúc → 1 được tạo, 4 nhận
   `PAYMENT_IN_PROGRESS`, số dư chưa bị trừ.
2. Cả ba người cùng thanh toán `521K0999` (7.500.000 đ, ai cũng đủ tiền) → 1 giữ được chỗ, 2 nhận
   `TUITION_IN_PROGRESS`, số dư của cả ba không đổi.
3. Mười lệnh trừ 3 triệu cùng lúc trên tài khoản Trần C (8 triệu) → đúng 2 lệnh qua, số dư còn
   2 triệu, rồi script hoàn lại.

### Bước 3. Thanh toán với OTP qua Gmail (khoảng 2 phút)

1. Tab `nguyenvana`: gõ `520K0108` (Lê Minh Đăng, 18.750.000 đ). Tích ô đồng ý điều khoản,
   bấm **Xác nhận giao dịch**.
2. Màn hình OTP: chỉ đồng hồ đếm ngược 5 phút và số lần nhập còn lại.
3. Sang Gmail, mở email OTP. Quay lại, cố ý nhập sai `000000` → "Mã OTP không đúng. Còn 4 lần".
4. Nhập mã đúng → **Thanh toán thành công**, số dư góc phải giảm từ 50.000.000 xuống
   31.250.000 đ.
5. Gmail: email "Thanh toán học phí thành công".
6. Tab **Lịch sử giao dịch**: giao dịch mới nằm đầu, bên dưới là các giao dịch mẫu đủ trạng
   thái (thành công, thất bại, hết hạn, đã huỷ, một giao dịch đã hoàn tiền).

### Bước 4. Hai trình duyệt, một MSSV (khoảng 1 phút)

1. Cả hai cửa sổ cùng gõ `523V0002` (Bùi Quang Huy, 16.800.000 đ), cùng tích đồng ý. Cả hai đều
   thấy nút xác nhận đang bật.
2. Bấm **Xác nhận giao dịch** ở tab `nguyenvana` trước → vào màn hình OTP. Không nhập.
3. Bấm **Xác nhận giao dịch** ở cửa sổ `lethib` → báo "Khoản học phí đang được thanh toán
   trong một giao dịch khác", ô học phí chuyển sang cảnh báo vàng, nút khoá lại.
4. Quay lại tab `nguyenvana`, bấm **Huỷ giao dịch**. Sang `lethib` và chờ: trong vòng 5
   giây giao diện tự tra cứu lại, cảnh báo biến mất, nút xác nhận bật lại (không cần gõ lại MSSV).
5. `lethib` bấm xác nhận, nhập OTP → thành công, số dư còn 3.200.000 đ.

### Bước 4b. Đóng cho sinh viên thứ ba (khoảng 30 giây)

1. Tab `nguyenvana`: gõ `524K0006` (Thân Vũ Gia Khiêm, 21.500.000 đ), tích đồng ý, xác nhận,
   nhập OTP → thành công, số dư còn 9.750.000 đ.

Còn thời gian thì chạy thêm kịch bản 4 của script: Trần C đóng thật cho `521K0999` và bấm xác
nhận 5 lần cùng lúc với cùng một OTP, tiền chỉ bị trừ một lần. Cần mở Gmail lấy mã gửi tới
`tranc`:

```bash
.venv/bin/python -m scripts.demo_dong_thoi 4
```

## 3. Nếu có sự cố

| Sự cố | Xử lý |
|---|---|
| OTP không về Gmail sau 30 giây | Bấm **Gửi lại mã**. Vẫn không có: xem cửa sổ chạy `run_all`, dòng `notification` báo lỗi gì. Phương án cuối: xoá `SMTP_USER` trong `.env`, khởi động lại `run_all`, OTP sẽ in ra log của notification-service |
| `run_all` báo một service dừng | Thường do PostgreSQL chưa chạy: chạy lệnh `pg_ctl ... start` ở trên rồi chạy lại `run_all` |
| Cổng 8000 bận | `lsof -i :8000` tìm tiến trình cũ, tắt đi |
| Dữ liệu lộn xộn sau khi tập | `.venv/bin/python -m scripts.init_db --truncate` |
| Lỡ tay để giao dịch treo ở màn hình OTP | Bấm **Huỷ giao dịch**, hoặc chờ 5 phút hệ thống tự huỷ |

## 4. Sau buổi báo cáo

```bash
.venv/bin/python -m scripts.init_db --truncate
```
