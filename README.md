# Phân hệ đóng học phí iBanking

Dự án giữa kỳ môn CS504070 (HK1/2026-2027), mã nhóm 26-6. Nhóm: Lê Minh Đăng – 520K0108, Bùi Quang Huy – 523V0002.

Người dùng đăng nhập, tra cứu học phí theo MSSV, rồi đóng toàn bộ khoản học phí bằng số dư
tài khoản. Mỗi lần thanh toán phải xác thực bằng mã OTP gửi qua Gmail. Hệ thống gồm 5 service
nghiệp vụ và 1 API Gateway viết bằng FastAPI. Mỗi service có một database PostgreSQL riêng,
giao diện viết bằng React + Vite.

![Màn hình thanh toán thành công](docs/so-do/hinh/ui_06_thanh_cong.png)

| Tài liệu | Đường dẫn |
|---|---|
| Báo cáo (phân tích, thiết kế, API, concurrency, ảnh giao diện) | [docs/bao-cao/Bao-cao-giua-ky-iBanking.pdf](docs/bao-cao/Bao-cao-giua-ky-iBanking.pdf) |
| Slide thuyết trình | [docs/thuyet-trinh/pptx/iBanking-BaoCao-GiuaKy.pdf](docs/thuyet-trinh/pptx/iBanking-BaoCao-GiuaKy.pdf) |
| Hướng dẫn chạy bản in | [docs/thuyet-trinh/pdf/HuongDanChay.pdf](docs/thuyet-trinh/pdf/HuongDanChay.pdf) |
| Kịch bản demo | [docs/thuyet-trinh/KICH-BAN-DEMO.md](docs/thuyet-trinh/KICH-BAN-DEMO.md) |

## Kiến trúc

![Sơ đồ kiến trúc microservices](docs/so-do/hinh/03_kien_truc.png)

Trình duyệt chỉ nói chuyện với API Gateway. Gateway kiểm tra JWT một lần rồi chuyển tiếp yêu cầu
kèm mã người dùng. Các service gọi nhau bằng REST đồng bộ và phải kèm khoá nội bộ
`X-Internal-Key`, nên client không tự gọi thẳng vào service được. payment-service là nơi điều
phối: nó gọi tuition để giữ chỗ khoản học phí, account để trừ tiền, notification để gửi email.

| Tiến trình | Cổng | Database | Việc chính |
|---|---|---|---|
| api-gateway | 8000 | – | Xác thực JWT, định tuyến `/api/*`, phục vụ giao diện |
| identity-service | 8001 | identity_db | Đăng nhập, JWT, hồ sơ người dùng |
| account-service | 8002 | account_db | Số dư, trừ tiền / hoàn tiền có khoá dòng |
| tuition-service | 8003 | tuition_db | Sinh viên, học phí, giữ chỗ khoản phí |
| payment-service | 8004 | payment_db | Tạo giao dịch, OTP, saga, lịch sử |
| notification-service | 8005 | notification_db | Gửi email OTP và email xác nhận |

## Luồng thanh toán

Một lần đóng học phí đi qua hai bước.

1. **Tạo giao dịch.** Người dùng tra cứu MSSV và bấm thanh toán. Hệ thống kiểm tra số dư, giữ chỗ
   khoản học phí để người khác không đóng chen vào, sinh OTP và gửi email.
2. **Xác nhận OTP.** OTP đúng thì saga chạy ba bước: giữ chỗ lại, trừ tiền, đánh dấu khoản học phí
   đã đóng. Bước cuối lỗi thì tiền được hoàn ngay. Nếu một service tạm thời không trả lời, giao dịch
   đứng ở `PROCESSING` và tiến trình nền chạy lại sau 30 giây. Mọi bước đều idempotent theo mã giao
   dịch, nên chạy lại không trừ tiền hai lần.

Giao dịch luôn kết thúc ở một trong bốn trạng thái: `SUCCESS`, `FAILED`, `EXPIRED` (OTP quá 5 phút)
hoặc `CANCELLED` (người dùng huỷ). Sơ đồ tuần tự và sơ đồ trạng thái nằm trong
[docs/so-do/hinh/](docs/so-do/hinh/).

## API chính

Tất cả đi qua gateway ở cổng 8000. Trừ đăng nhập, mọi API cần header `Authorization: Bearer <token>`.
Danh sách đầy đủ có ở <http://localhost:8000/docs> khi hệ thống đang chạy.

| Method | URI | Việc làm |
|---|---|---|
| POST | `/api/auth/login` | Đăng nhập, trả về JWT |
| GET | `/api/me` | Thông tin người nộp tiền và số dư |
| GET | `/api/tuitions/{mssv}` | Tra cứu sinh viên và khoản học phí |
| POST | `/api/payments` | Tạo giao dịch, gửi OTP |
| POST | `/api/payments/{id}/otp/resend` | Gửi lại OTP, tối đa 3 lần |
| POST | `/api/payments/{id}/confirm` | Xác nhận OTP và trừ tiền |
| POST | `/api/payments/{id}/cancel` | Huỷ giao dịch đang chờ OTP |
| GET | `/api/payments` | Lịch sử giao dịch |
| GET | `/api/payments/{id}` | Chi tiết một giao dịch |

Lỗi trả về cùng một dạng `{"error": {"code": ..., "message": ...}}`, ví dụ `409 TUITION_IN_PROGRESS`
khi khoản học phí đang được người khác thanh toán.

## Chặn thanh toán trùng

Đề bài yêu cầu xử lý hai tình huống đồng thời: một tài khoản chạy nhiều giao dịch cùng lúc, và
nhiều người cùng đóng một khoản học phí. Nhóm đặt chốt chặn ở cả bốn bước của giao dịch. Chốt nào
cũng do PostgreSQL giữ, nên không phụ thuộc vào việc code có kiểm tra trước hay không.

| Bước | Chặn trường hợp | Cách chặn | Nằm ở |
|---|---|---|---|
| Tạo giao dịch | Một người mở giao dịch thứ hai khi giao dịch trước chưa xong | Index UNIQUE trên `payer_id` cho giao dịch đang dở | `db/payment.sql` |
| Giữ chỗ học phí | Hai người cùng đóng một khoản | Một câu `UPDATE ... WHERE locked_by_payment IS NULL`, người đến sau cập nhật 0 dòng | `services/tuition/main.py` |
| Xác nhận OTP | Bấm xác nhận hai lần, hoặc người khác dùng mã giao dịch của mình | `SELECT ... FOR UPDATE` trên dòng giao dịch, OTP chuyển sang `USED` | `services/payment/main.py` |
| Trừ tiền | Saga chạy lại trừ thêm lần nữa | UNIQUE `(payment_id, entry_type)` trên sổ cái, khoá dòng tài khoản khi trừ | `db/account.sql` |

Ngoài ra cột `paid_by_payment` của khoản học phí có ràng buộc UNIQUE, nên một khoản chỉ ghi
đã đóng được một lần.

## OTP

Mã OTP gồm 6 số, sinh bằng `secrets`. Database không lưu mã gốc mà lưu HMAC-SHA256 của mã, khoá
lấy từ `OTP_SECRET` trong `.env`. Mã chỉ có một triệu khả năng, băm thường thì ai lấy được
database cũng dò ra trong vài giây. Có khoá bí mật thì không dò được.

Bảng `otps` trong `payment_db` giữ mã băm, số lần nhập sai, hạn dùng và trạng thái (`ACTIVE`,
`USED`, `EXPIRED`, `REVOKED`). Hai index UNIQUE bảo đảm mỗi giao dịch chỉ có một mã đang hiệu
lực và hai mã đang hiệu lực không trùng nhau. Mã hết hạn sau 5 phút, dùng xong là vô hiệu, nhập
sai 5 lần thì giao dịch bị huỷ, gửi lại thì mã cũ bị thu hồi.

## Cài đặt

Cần Python 3.11+, PostgreSQL 15+, Node.js 20+ (chỉ để build giao diện).

```bash
brew install postgresql@17
brew services start postgresql@17
psql -d postgres -c "CREATE ROLE ibanking LOGIN PASSWORD 'ibanking' CREATEDB;"
```

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
cd frontend && npm install && npm run build && cd ..
.venv/bin/python -m scripts.init_db
```

`init_db` tạo 5 database, bảng và dữ liệu mẫu: 3 tài khoản (Nguyễn Văn A, Lê Thị B, Trần C),
9 sinh viên, 18 khoản học phí và 10 giao dịch mẫu. Chạy lại lệnh này bất cứ lúc nào để đưa dữ liệu về ban đầu; thêm `--truncate`
thì chạy được cả khi hệ thống đang chạy.

### Gmail

Tạo App Password tại <https://myaccount.google.com/apppasswords> (tài khoản phải bật xác minh
2 bước), rồi điền vào `.env`:

```
SMTP_USER=ten.ban@gmail.com
SMTP_PASSWORD=mat-khau-ung-dung-16-ky-tu
SEED_EMAIL=ten.ban@gmail.com
```

Với `SEED_EMAIL`, tài khoản mẫu nhận email ở `ten.ban+<username>@gmail.com`, tức là mọi OTP về
cùng một hộp thư. Sửa `SEED_EMAIL` xong thì chạy lại `init_db`.

Để trống `SMTP_USER` thì không gửi mail, nội dung email (kể cả mã OTP) được in ra log của
notification-service. Cách này tiện để chạy thử.

## Khởi chạy

```bash
.venv/bin/python -m scripts.run_all
```

- Giao diện: <http://localhost:8000>
- Tài liệu API: <http://localhost:8000/docs>

Sửa giao diện thì chạy thêm `npm run dev` trong `frontend/` và mở <http://localhost:5173>.

Muốn cho máy khác vào cùng lúc khi demo, mở đường hầm bằng `ngrok http 8000`. Giao diện gọi API
bằng đường dẫn tương đối nên không phải sửa gì.

## Tài khoản mẫu

Mật khẩu chung `Demo@123`.

| Username | Họ tên | Số dư |
|---|---|---|
| nguyenvana | Nguyễn Văn A | 50.000.000 đ |
| lethib | Lê Thị B | 20.000.000 đ |
| tranc | Trần C | 8.000.000 đ |

MSSV có học phí chưa đóng: 520K0108 (Lê Minh Đăng), 523V0002 (Bùi Quang Huy), 524K0006 (Thân Vũ
Gia Khiêm), 521H0123, 522H0456, 523K0789, 524K0011, 521K0999. Ba MSSV đầu dùng làm ví dụ đóng tiền
khi demo; hai MSSV đầu là thành viên nhóm.
520H0321 đã đóng sẵn.

## Giao diện

| Tra cứu học phí | Nhập OTP | Email OTP |
|---|---|---|
| ![Tra cứu học phí](docs/so-do/hinh/ui_02_tra_cuu.png) | ![Nhập OTP](docs/so-do/hinh/ui_04_nhap_otp.png) | ![Email OTP](docs/so-do/hinh/ui_08_email_otp.png) |
| **Không đủ số dư** | **Khoản đã thanh toán** | **Lịch sử giao dịch** |
| ![Không đủ số dư](docs/so-do/hinh/ui_10_khong_du_so_du.png) | ![Khoản đã thanh toán](docs/so-do/hinh/ui_11_da_thanh_toan.png) | ![Lịch sử giao dịch](docs/so-do/hinh/ui_07_lich_su.png) |

## Kiểm thử

```bash
.venv/bin/python -m pytest
```

Bộ test tự dựng cả hệ thống ở cổng 9000-9005 trên database `*_test` và một máy chủ SMTP giả,
không đụng dữ liệu demo. Gồm 16 test luồng nghiệp vụ và 7 test đồng thời (cùng tài khoản nhiều
giao dịch, nhiều người cùng một MSSV, OTP không trùng).

Các test đồng thời bắn yêu cầu song song vào PostgreSQL thật:

| Bắn cùng lúc | Kết quả |
|---|---|
| 1 tài khoản, 5 yêu cầu tạo giao dịch | 1 được tạo |
| 10 lệnh giữ chỗ, 1 MSSV | 1 giữ được |
| 10 lệnh trừ 3 triệu, số dư 8 triệu | 2 thành công |
| 20 lần bấm xác nhận, cùng OTP | Trừ tiền 1 lần |

## Demo xử lý đồng thời

```bash
.venv/bin/python -m scripts.demo_dong_thoi       # kịch bản 1-3
.venv/bin/python -m scripts.demo_dong_thoi 4     # bấm xác nhận 5 lần cùng OTP (nhập OTP từ email)
```

Chạy khi hệ thống đang chạy ở cổng 8000 và trước khi thanh toán trên giao diện, vì kịch bản 1 cần
Nguyễn Văn A còn đủ 50 triệu. Script bắn request cùng lúc qua gateway, in kết quả từng request và
số dư sau đó, rồi tự dọn dữ liệu. Kịch bản báo cáo và câu hỏi đáp chuẩn bị sẵn ở `docs/thuyet-trinh/`.

## Docker

```bash
docker compose up --build
```

Đã chạy thử với Docker 29. Cần có file `.env` (chép từ `.env.example`). Dừng bằng `docker compose down`.

## Cấu trúc thư mục

```
services/      mã nguồn 6 tiến trình và phần dùng chung (common/)
db/            script tạo bảng của từng database
scripts/       init_db.py + demo_data.py (dữ liệu mẫu), run_all.py (chạy cả hệ thống),
               demo_dong_thoi.py (demo request đồng thời)
frontend/      giao diện React + Vite
tests/         test tích hợp
docs/so-do/    script vẽ sơ đồ, chụp màn hình, và ảnh xuất ra
docs/bao-cao/  nội dung và script dựng báo cáo Word/PDF
docs/thuyet-trinh/  slide, kịch bản demo, kịch bản nói, chuẩn bị hỏi đáp
```
