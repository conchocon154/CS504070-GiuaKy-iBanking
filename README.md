# Phân hệ đóng học phí iBanking

Dự án giữa kỳ môn CS504070 (HK1/2026-2027). Nhóm: Lê Minh Đăng – 520K0108, Bùi Quang Huy – 523V0002.

Người dùng đăng nhập, tra cứu học phí theo MSSV, thanh toán toàn bộ khoản học phí bằng số dư
tài khoản, xác thực bằng OTP gửi qua Gmail. Hệ thống gồm 5 service nghiệp vụ và 1 API Gateway
viết bằng FastAPI, mỗi service một database PostgreSQL riêng; giao diện viết bằng React + Vite.

| Tiến trình | Cổng | Database | Việc chính |
|---|---|---|---|
| api-gateway | 8000 | – | Xác thực JWT, định tuyến `/api/*`, phục vụ giao diện |
| identity-service | 8001 | identity_db | Đăng nhập, JWT, hồ sơ người dùng |
| account-service | 8002 | account_db | Số dư, trừ tiền / hoàn tiền có khoá dòng |
| tuition-service | 8003 | tuition_db | Sinh viên, học phí, giữ chỗ khoản phí |
| payment-service | 8004 | payment_db | Tạo giao dịch, OTP, saga, lịch sử |
| notification-service | 8005 | notification_db | Gửi email OTP và email xác nhận |

Báo cáo đầy đủ (phân tích, thiết kế, API, concurrency, ảnh giao diện) nằm ở
`docs/bao-cao/Bao-cao-giua-ky-iBanking.pdf`.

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

## Kiểm thử

```bash
.venv/bin/python -m pytest
```

Bộ test tự dựng cả hệ thống ở cổng 9000-9005 trên database `*_test` và một máy chủ SMTP giả,
không đụng dữ liệu demo. Gồm 16 test luồng nghiệp vụ và 7 test đồng thời (cùng tài khoản nhiều
giao dịch, nhiều người cùng một MSSV, OTP không trùng).

## Demo xử lý đồng thời

```bash
.venv/bin/python -m scripts.demo_dong_thoi       # kịch bản 1-3
.venv/bin/python -m scripts.demo_dong_thoi 4     # bấm xác nhận 5 lần cùng OTP (nhập OTP từ email)
```

Chạy khi hệ thống đang chạy ở cổng 8000. Script bắn request cùng lúc qua gateway, in kết quả
từng request và số dư sau đó, rồi tự dọn dữ liệu. Kịch bản báo cáo và câu hỏi đáp chuẩn bị sẵn ở
`docs/thuyet-trinh/`.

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
docs/thuyet-trinh/  kịch bản demo, chuẩn bị hỏi đáp
```
