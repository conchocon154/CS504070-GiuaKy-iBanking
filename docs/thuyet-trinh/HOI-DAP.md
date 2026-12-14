# Chuẩn bị hỏi đáp

## Mở mã nguồn ở đâu

| Thầy hỏi về | Mở file | Chỗ cần chỉ |
|---|---|---|
| Khoá dòng khi trừ tiền | `services/account/main.py` | hàm `debit` (dòng 79), `_get_account(..., for_update=True)` |
| Hoàn tiền (bù trừ) | `services/account/main.py` | hàm `refund` (dòng 119) |
| Giữ chỗ học phí | `services/tuition/main.py` | hàm `lock` (dòng 92), câu `UPDATE ... WHERE ... RETURNING id` |
| Đánh dấu đã thanh toán | `services/tuition/main.py` | hàm `mark_paid` (dòng 123) |
| Tạo giao dịch | `services/payment/main.py` | hàm `create_payment` (dòng 173) |
| Xác nhận OTP | `services/payment/main.py` | hàm `confirm` (dòng 257) |
| Saga | `services/payment/main.py` | hàm `_process` (dòng 316) |
| Tiến trình nền | `services/payment/main.py` | hàm `_sweeper` (dòng 448) |
| Sinh và băm OTP | `services/payment/otp.py` | `hash_code`, `issue` (dòng 34) |
| Kiểm tra JWT | `services/gateway/main.py` | `authenticated_user` (dòng 56) |
| Chặn gọi thẳng service | `services/common/internal.py` | `require_internal` (dòng 12) |
| Ràng buộc trong CSDL | `db/payment.sql` dòng 23, 37, 39; `db/account.sql` dòng 5, 20; `db/tuition.sql` dòng 20–23 |
| Test đồng thời | `tests/test_concurrency.py` |

Swagger của gateway: <http://localhost:8000/docs>.

## Câu hỏi hay gặp

### Kiến trúc

**Vì sao chia thành 5 service như vậy?**
Chia theo dữ liệu mà mỗi bên sở hữu. Tiền nằm ở account, học phí ở tuition, giao dịch và OTP
ở payment, tài khoản đăng nhập ở identity, email ở notification. Chỉ service sở hữu dữ liệu mới
được sửa nó; muốn trừ tiền thì phải gọi account-service.

**Mỗi service một database nhưng vẫn chạy chung một PostgreSQL, vậy có đúng
database-per-service không?**
Đúng về mặt logic: 5 database riêng, không service nào kết nối vào database của service khác,
không có khoá ngoại xuyên database. Chạy chung một máy chủ PostgreSQL chỉ để tiết kiệm tài nguyên
khi demo; tách ra nhiều máy chủ thì chỉ đổi chuỗi kết nối, không đổi code.

**Vì sao dùng REST đồng bộ mà không dùng message queue?**
Người dùng đứng chờ kết quả thanh toán trên màn hình, gọi đồng bộ cho phản hồi ngay và dễ theo
dõi lỗi. Chỗ không cần chờ là email xác nhận thì đã gửi ở luồng nền. Hạn chế là payment-service
phụ thuộc trực tiếp các service khác; hướng phát triển là đưa email sang hàng đợi theo mẫu
outbox.

**Gateway có gọi identity-service để kiểm tra token không?**
Không. JWT ký bằng HS256, gateway giữ cùng khoá nên tự kiểm chữ ký và hạn (60 phút). Đánh đổi
là không thu hồi token trước hạn được.

**Client tự đặt header X-User-Id để giả làm người khác thì sao?**
Không gọi được service nghiệp vụ mà thiếu `X-Internal-Key`, sẽ nhận 403. Mọi request từ ngoài
phải qua gateway, và gateway luôn ghi đè `X-User-Id` bằng id lấy từ JWT.

### Transaction và đồng thời

**Một lần thanh toán sửa ba database, làm sao bảo đảm nhất quán?**
Saga điều phối ở payment-service: giữ chỗ học phí → trừ tiền → đánh dấu đã thanh toán, mỗi bước
là một transaction cục bộ của service sở hữu dữ liệu. Bước đánh dấu thất bại thì gọi `refund`
hoàn tiền rồi nhả giữ chỗ.

**Sao không dùng two-phase commit (2PC)?**
2PC khoá tài nguyên ở cả ba database trong suốt lúc chờ, và cần một bộ điều phối giao dịch phân
tán. Microservice thường tránh vì nó gắn chặt các service lại với nhau. Saga chấp nhận trạng thái
trung gian (PROCESSING) trong thời gian ngắn nhưng các service độc lập.

**account-service chết giữa saga thì sao?**
payment-service nhận lỗi kết nối, không biết lệnh trừ tiền đã chạy chưa. Nó giữ giao dịch ở
PROCESSING. Tiến trình nền tìm giao dịch PROCESSING quá 30 giây và chạy lại cả saga. Vì mọi bước
idempotent theo `payment_id` (ràng buộc `UNIQUE (payment_id, entry_type)`), chạy lại không trừ
tiền hai lần.

**Vì sao dùng `SELECT ... FOR UPDATE` mà không nâng mức cô lập lên SERIALIZABLE?**
SERIALIZABLE áp cho mọi transaction và làm transaction bị huỷ khi xung đột, phải có code thử lại
ở khắp nơi. Ở đây chỉ hai chỗ thực sự cần chặn ghi đè (số dư, trạng thái học phí), nên khoá đúng
dòng đó là đủ, phần còn lại chạy READ COMMITTED mặc định.

**Khoá bi quan (FOR UPDATE) hay lạc quan (cột version)?**
Số dư dùng khoá bi quan: tranh chấp trên một tài khoản là chuyện có thể xảy ra, và người thua
phải nhận kết quả chắc chắn (đủ hay không đủ tiền) chứ không phải "thử lại". Giữ chỗ học phí thì
câu `UPDATE ... WHERE locked_by_payment IS NULL` thực chất là kiểm tra lạc quan gói trong một
lệnh: ai cập nhật được dòng thì thắng.

**Hai người bấm cùng lúc thì ai thắng?**
Người có câu `UPDATE` giữ chỗ được PostgreSQL cấp khoá dòng trước. Người sau chờ, rồi đánh giá
lại điều kiện `WHERE` trên dữ liệu mới, cập nhật 0 dòng, nhận 409 `TUITION_IN_PROGRESS`.

**Giữ chỗ hết hạn đúng lúc người dùng nhập OTP ở giây cuối?**
Giữ chỗ dài hơn OTP 60 giây. Khi OTP hợp lệ, bước đầu của saga gia hạn giữ chỗ thêm 120 giây.
Bước đánh dấu PAID vẫn chấp nhận giữ chỗ đã hết hạn, miễn là chưa ai khác giữ chỗ hay thanh toán.

**Tiến trình nền chạy ở nhiều bản payment-service cùng lúc có sao không?**
Không. Saga lấy dòng giao dịch bằng `FOR UPDATE SKIP LOCKED`: bản nào đang xử lý thì giữ khoá,
bản khác bỏ qua dòng đó.

**Đã gặp lỗi đồng thời nào chưa?**
Có, và đây là câu trả lời thật. Lúc viết script demo, em bắn 5 lần xác nhận cùng một OTP: đúng
một lần thành công nhưng trả về PROCESSING, chưa trừ tiền. Lý do: request xác nhận chạy saga
bằng `FOR UPDATE SKIP LOCKED`; đúng lúc đó một lần bấm trùng đang giữ khoá dòng để kiểm tra trạng
thái, nên saga bỏ qua và giao dịch phải chờ tiến trình nền 30 giây. Tiền không sai, chỉ chậm. Em
sửa cho request xác nhận chờ khoá (`FOR UPDATE`), tiến trình nền giữ `SKIP LOCKED`, và thêm test
`test_bam_xac_nhan_nhieu_lan_cung_luc`. Test này không tái hiện được lỗi cũ một cách chắc chắn
vì cửa sổ tranh chấp rất hẹp; script demo kịch bản 4 là nơi đã bắt được lỗi.

### OTP và bảo mật

**OTP lưu thế nào? Sao không băm bằng bcrypt như mật khẩu?**
Lưu HMAC-SHA256 của mã với khoá bí mật, không lưu mã gốc. Cần một hàm băm tất định (cùng mã ra
cùng giá trị) để index UNIQUE trên `code_hash` bảo đảm hai OTP đang hiệu lực không trùng. bcrypt
có salt ngẫu nhiên nên không làm được việc đó.

**OTP 6 số có bị dò được không?**
Mỗi giao dịch chỉ được sai 5 lần, xác suất đoán trúng khoảng 5 trên 1 triệu. Mã sinh bằng
`secrets.randbelow` (nguồn ngẫu nhiên dành cho bảo mật), so sánh bằng `hmac.compare_digest`.

**Đăng nhập sai username và sai mật khẩu có trả lỗi khác nhau không?**
Không, cùng một lỗi `INVALID_CREDENTIALS`. Username không tồn tại vẫn so với một hash giả để
thời gian phản hồi không lộ username nào có thật.

**Người dùng sửa request để trả thiếu tiền được không?**
Không. Request tạo giao dịch không có trường số tiền; số tiền lấy từ tuition-service.

**Gửi email thất bại thì sao?**
Email OTP: giao dịch vẫn được tạo, giao diện báo lỗi và cho bấm "Gửi lại mã". Email xác nhận:
gửi ở luồng nền, lỗi chỉ ghi log, giao dịch đã thành công vẫn thành công.

### Dữ liệu

**Vì sao PAYMENTS lưu lại tên sinh viên, học kỳ, số tiền?**
Lịch sử giao dịch là chứng từ, phải hiện đúng cái người dùng đã thấy lúc thanh toán, kể cả khi
tuition-service đổi dữ liệu hay đang tắt.

**Số tiền lưu kiểu gì?**
`BIGINT`, đơn vị đồng. Không dùng số thực vì sai số làm tròn.

**Partial unique index là gì?**
Ràng buộc UNIQUE chỉ áp cho các dòng thoả điều kiện `WHERE`. Ví dụ
`uq_payments_one_active_per_payer` chỉ xét giao dịch PENDING_OTP hoặc PROCESSING, nên một người
có nhiều giao dịch trong lịch sử nhưng tại một thời điểm chỉ có một giao dịch đang chạy.

### Kiểm thử

**Test thế nào?**
23 test tích hợp trong `tests/`. pytest tự dựng cả 6 tiến trình ở cổng 9000–9005 trên database
`*_test`, cùng một máy chủ SMTP giả để đọc mã OTP từ chính email đã gửi. Test đồng thời dùng
`threading.Barrier` cho các luồng xuất phát cùng lúc. Chạy: `.venv/bin/python -m pytest`.
