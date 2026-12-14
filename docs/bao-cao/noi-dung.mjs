/**
 * Nội dung báo cáo dự án giữa kỳ CS504070.
 * Mỗi phần tử là một khối: h1, h2, p, bullets, table, fig, code.
 * Trong đoạn văn: **đậm**, `mã`.
 */

const H = '../so-do/hinh'

export const COVER = {
  school: 'TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG',
  faculty: 'KHOA CÔNG NGHỆ THÔNG TIN',
  kind: 'DỰ ÁN GIỮA KỲ',
  course: 'MÔN CS504070 · HỌC KỲ 1/2026-2027',
  title: ['PHÂN HỆ ĐÓNG HỌC PHÍ', 'CỦA ỨNG DỤNG iBANKING', 'THEO KIẾN TRÚC MICROSERVICES'],
  people: [
    ['Sinh viên thực hiện', 'Lê Minh Đăng – 520K0108'],
    ['', 'Bùi Quang Huy – 523V0002'],
    ['Giảng viên', '[Tên giảng viên]']
  ],
  place: 'TP. Hồ Chí Minh, tháng 10 năm 2026'
}

export const BODY = [
  /* ================================================================ */
  { h1: 'CHƯƠNG 1. GIỚI THIỆU' },

  { h2: '1.1. Đề bài' },
  {
    p: 'Đề bài yêu cầu hiện thực ứng dụng mô phỏng **phân hệ đóng học phí của ứng dụng iBanking**. Người dùng đăng nhập bằng username và password, dùng số dư trong tài khoản để thanh toán toàn bộ khoản học phí của một sinh viên TDTU. Sinh viên đó có thể là chính người dùng hoặc một người khác.'
  },
  {
    p: 'Màn hình thanh toán gồm ba nhóm thông tin. Nhóm người nộp tiền lấy từ tài khoản đang đăng nhập và không cho sửa. Nhóm thông tin học phí được tra cứu tự động khi người dùng nhập MSSV. Nhóm thông tin thanh toán hiển thị số dư khả dụng, số tiền cần thanh toán và điều khoản sử dụng. Giao dịch chỉ được tạo khi khoản học phí tồn tại, chưa thanh toán, và số dư lớn hơn hoặc bằng số tiền phải trả.'
  },
  {
    p: 'Sau khi người dùng xác nhận, hệ thống gửi mã OTP qua email. Mỗi mã gắn với một giao dịch, không trùng với mã đang hiệu lực của giao dịch khác, sống tối đa 5 phút và chỉ dùng thành công một lần. OTP hợp lệ thì hệ thống trừ tiền, đánh dấu học phí đã thanh toán, ghi lịch sử và gửi email xác nhận.'
  },
  {
    p: 'Phần khó nhất của đề nằm ở mục 5: tính nhất quán dữ liệu khi có giao dịch đồng thời. Hệ thống phải chặn được hai tình huống. Thứ nhất, nhiều giao dịch cùng tiêu một số dư của một tài khoản. Thứ hai, hai người cùng thanh toán cho một MSSV. Học phí chỉ được thanh toán thành công một lần.'
  },

  { h2: '1.2. Yêu cầu cần nộp và nơi trình bày trong báo cáo' },
  {
    table: {
      caption: 'Bảng 1.1. Đối chiếu yêu cầu của đề với nội dung báo cáo',
      widths: [600, 4471, 4000],
      head: ['STT', 'Yêu cầu', 'Trình bày tại'],
      align: ['center'],
      rows: [
        ['1', 'Phân tích nghiệp vụ và dữ liệu (Use Case Diagram, ERD)', 'Chương 2'],
        ['2', 'Thiết kế kiến trúc Microservices', 'Chương 3'],
        ['3', 'Thiết kế REST API', 'Chương 4'],
        ['4', 'Thiết kế và hiện thực cơ sở dữ liệu', 'Chương 5'],
        ['5', 'Lập trình các service và API', 'Chương 3, 4 và mã nguồn `services/`'],
        ['6', 'Xử lý transaction và concurrency', 'Chương 6'],
        ['7', 'Giao diện Web Application tích hợp API', 'Chương 7'],
        ['8', 'Tài liệu, hướng dẫn cài đặt và sử dụng', 'Chương 8, 9 và `README.md`']
      ]
    }
  },

  { h2: '1.3. Công nghệ sử dụng' },
  {
    table: {
      caption: 'Bảng 1.2. Công nghệ của từng thành phần',
      widths: [2600, 3000, 3471],
      head: ['Thành phần', 'Công nghệ', 'Lý do chọn'],
      rows: [
        ['Các service và API Gateway', 'Python 3.13, FastAPI, Uvicorn', 'Khớp nội dung môn học, tự sinh tài liệu OpenAPI'],
        ['Truy cập cơ sở dữ liệu', 'SQLAlchemy 2 (Core), psycopg 3', 'Viết SQL tường minh, kiểm soát được khoá dòng'],
        ['Cơ sở dữ liệu', 'PostgreSQL 17', 'Có SELECT ... FOR UPDATE, partial unique index, CHECK'],
        ['Xác thực', 'JWT (HS256), bcrypt', 'Gateway kiểm tra token mà không phải gọi identity-service'],
        ['Gửi email', 'SMTP Gmail (STARTTLS, App Password)', 'Gửi OTP tới hộp thư thật'],
        ['Giao diện', 'React 19, TypeScript, Vite', 'Ứng dụng một trang, quản lý trạng thái OTP gọn'],
        ['Kiểm thử', 'pytest, httpx, aiosmtpd', 'Chạy cả hệ thống thật, bắt email qua SMTP giả']
      ]
    }
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 2. PHÂN TÍCH NGHIỆP VỤ VÀ DỮ LIỆU' },

  { h2: '2.1. Tác nhân' },
  {
    p: 'Phân hệ có hai tác nhân. **Người dùng** là chủ tài khoản iBanking, đóng vai người nộp tiền. Người dùng đăng nhập, tra cứu học phí, tạo và xác nhận giao dịch, xem lịch sử. **Hệ thống email** là tác nhân phụ bên ngoài (Gmail SMTP), nhận yêu cầu gửi mã OTP và email xác nhận giao dịch.'
  },
  {
    p: 'Đề bài không yêu cầu chức năng đăng ký, nên phân hệ không có tác nhân quản trị. Tài khoản, số dư và học phí được nạp sẵn bằng script khởi tạo dữ liệu.'
  },

  { h2: '2.2. Sơ đồ Use Case' },
  { fig: { file: `${H}/01_use_case.png`, caption: 'Hình 2.1. Sơ đồ Use Case của phân hệ đóng học phí' } },
  {
    p: '"Thanh toán học phí" là use case trung tâm. Nó luôn bao gồm (include) "Tra cứu học phí theo MSSV" và "Xác thực giao dịch bằng OTP", vì không có hai bước này thì không có giao dịch. "Gửi lại mã OTP" và "Huỷ giao dịch" là phần mở rộng (extend), chỉ xảy ra khi người dùng chủ động chọn.'
  },

  { h2: '2.3. Đặc tả use case Thanh toán học phí' },
  {
    table: {
      caption: 'Bảng 2.1. Đặc tả use case Thanh toán học phí',
      widths: [2200, 6871],
      head: ['Mục', 'Nội dung'],
      rows: [
        ['Tác nhân', 'Người dùng (chính), Hệ thống email (phụ)'],
        ['Tiền điều kiện', 'Người dùng đã đăng nhập; tài khoản không có giao dịch nào đang dở dang'],
        ['Luồng chính', '1. Người dùng nhập MSSV. 2. Hệ thống tra cứu, hiển thị họ tên sinh viên và khoản học phí chưa đóng. 3. Người dùng đọc và đồng ý điều khoản. 4. Người dùng bấm "Xác nhận giao dịch". 5. Hệ thống kiểm tra học phí và số dư, giữ chỗ khoản học phí, tạo giao dịch, gửi OTP qua email. 6. Người dùng nhập OTP và xác nhận lần cuối. 7. Hệ thống kiểm tra OTP, trừ tiền, đánh dấu học phí đã thanh toán, lưu lịch sử. 8. Hệ thống gửi email xác nhận và hiển thị kết quả.'],
        ['Luồng phụ', '2a. MSSV không tồn tại hoặc học phí đã đóng: báo lỗi, không cho xác nhận. 5a. Số dư không đủ hoặc khoản học phí đang được người khác thanh toán: từ chối tạo giao dịch. 6a. Người dùng bấm "Gửi lại mã": mã cũ bị thu hồi, mã mới được gửi (tối đa 3 lần). 6b. Người dùng huỷ: giao dịch chuyển sang CANCELLED, bỏ giữ chỗ học phí. 7a. Sai OTP: báo số lần còn lại; sai 5 lần thì giao dịch thất bại. 7b. OTP hết hạn: giao dịch chuyển sang EXPIRED.'],
        ['Hậu điều kiện', 'Thành công: số dư giảm đúng số tiền học phí, khoản học phí ở trạng thái PAID, giao dịch SUCCESS trong lịch sử. Thất bại: số dư và trạng thái học phí không đổi.']
      ]
    }
  },

  { h2: '2.4. Quy tắc nghiệp vụ' },
  {
    table: {
      caption: 'Bảng 2.2. Quy tắc nghiệp vụ và nơi hệ thống bảo đảm',
      widths: [800, 4671, 3600],
      head: ['Mã', 'Quy tắc', 'Nơi bảo đảm'],
      align: ['center'],
      rows: [
        ['BR1', 'Chỉ thanh toán toàn bộ khoản học phí, không thanh toán một phần', 'Số tiền lấy từ tuition-service, client không gửi số tiền'],
        ['BR2', 'Thông tin người nộp tiền lấy từ tài khoản đăng nhập, không được sửa', 'Gateway gắn X-User-Id từ JWT'],
        ['BR3', 'Chỉ tạo giao dịch khi học phí tồn tại và chưa thanh toán', 'tuition-service, câu UPDATE có điều kiện'],
        ['BR4', 'Số dư phải lớn hơn hoặc bằng số tiền cần thanh toán', 'Kiểm tra khi tạo GD và kiểm tra lại khi trừ tiền'],
        ['BR5', 'Phải đồng ý điều khoản trước khi thanh toán', 'Trường `accept_terms` bắt buộc là true'],
        ['BR6', 'OTP gắn với một giao dịch, không trùng OTP đang hiệu lực khác', 'Partial unique index trên bảng `otps`'],
        ['BR7', 'OTP hiệu lực tối đa 5 phút và chỉ dùng thành công một lần', 'Cột `expires_at`, trạng thái USED'],
        ['BR8', 'Một tài khoản không được tiêu cùng một số dư cho nhiều giao dịch', 'Một GD dở dang mỗi tài khoản, khoá dòng khi trừ tiền'],
        ['BR9', 'Một khoản học phí chỉ được thanh toán thành công một lần', 'Giữ chỗ có điều kiện, `paid_by_payment` UNIQUE']
      ]
    }
  },

  { h2: '2.5. Vòng đời của một giao dịch' },
  {
    p: 'Một giao dịch đi qua tối đa ba trạng thái trung gian và kết thúc ở một trong bốn trạng thái cuối. Sơ đồ dưới đây dùng đúng tên trạng thái lưu trong cột `payments.status`.'
  },
  { fig: { file: `${H}/05_trang_thai_giao_dich.png`, caption: 'Hình 2.2. Sơ đồ trạng thái của giao dịch thanh toán', width: 560 } },
  {
    p: 'PENDING_OTP là lúc giao dịch đã được tạo, khoản học phí đã được giữ chỗ và người dùng đang chờ nhập mã. PROCESSING bắt đầu ngay khi OTP được chấp nhận. Từ đây giao dịch chỉ có thể đi tới SUCCESS hoặc FAILED. Nếu một service tạm thời không phản hồi, giao dịch đứng ở PROCESSING và được tiến trình nền chạy lại, chứ không bị bỏ dở.'
  },

  { h2: '2.6. Sơ đồ ERD' },
  { fig: { file: `${H}/02_erd.png`, caption: 'Hình 2.3. Sơ đồ ERD, nhóm theo database của từng service', width: 600 } },
  {
    p: 'Mỗi khung nét đứt là một database riêng của một service. Đường nét liền là khoá ngoại thật trong cùng database. Đường nét đứt là tham chiếu logic giữa hai service: cột vẫn chứa khoá của bên kia, nhưng không có ràng buộc FOREIGN KEY vì PostgreSQL không ràng buộc được giữa hai database. Tính đúng đắn của các tham chiếu này do tầng service giữ.'
  },
  {
    table: {
      caption: 'Bảng 2.3. Các thực thể chính',
      widths: [2000, 1700, 5371],
      head: ['Thực thể', 'Database', 'Ý nghĩa'],
      rows: [
        ['USERS', 'identity_db', 'Tài khoản đăng nhập và hồ sơ: họ tên, số điện thoại, email'],
        ['ACCOUNTS', 'account_db', 'Tài khoản thanh toán, số dư khả dụng (BIGINT, đơn vị đồng, CHECK ≥ 0)'],
        ['ACCOUNT_ENTRIES', 'account_db', 'Sổ cái biến động số dư: mỗi giao dịch có tối đa một bút toán DEBIT và một REFUND'],
        ['STUDENTS', 'tuition_db', 'Sinh viên: MSSV, họ tên, khoa, lớp'],
        ['TUITION_FEES', 'tuition_db', 'Khoản học phí theo học kỳ, trạng thái UNPAID/PAID và thông tin giữ chỗ'],
        ['PAYMENTS', 'payment_db', 'Giao dịch thanh toán, lưu kèm tên sinh viên và học kỳ tại thời điểm thanh toán'],
        ['OTPS', 'payment_db', 'Mã OTP đã băm, số lần nhập sai, thời điểm hết hạn, trạng thái'],
        ['NOTIFICATIONS', 'notification_db', 'Nhật ký email đã gửi, không lưu mã OTP']
      ]
    }
  },
  {
    p: 'Bảng PAYMENTS chép lại tên sinh viên, học kỳ và số tiền thay vì chỉ giữ khoá. Lịch sử giao dịch là chứng từ. Nó phải hiển thị đúng những gì người dùng đã thấy lúc thanh toán, kể cả khi tuition-service sau này đổi tên hiển thị hay tạm thời không chạy.'
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 3. THIẾT KẾ KIẾN TRÚC MICROSERVICES' },

  { h2: '3.1. Phân rã service' },
  {
    p: 'Phân hệ được tách theo năng lực nghiệp vụ. Mỗi service sở hữu dữ liệu của mình, service khác muốn đọc hay sửa phải gọi API của nó. payment-service là service duy nhất biết toàn bộ luồng thanh toán. Bốn service còn lại chỉ làm đúng phần việc của mình và không biết nhau.'
  },
  {
    table: {
      caption: 'Bảng 3.1. Các service và trách nhiệm',
      widths: [2300, 4271, 1700, 800],
      head: ['Service', 'Trách nhiệm', 'Database', 'Cổng'],
      align: [null, null, null, 'center'],
      rows: [
        ['api-gateway', 'Điểm vào duy nhất; xác thực JWT; định tuyến /api/*; gộp hồ sơ và số dư cho /api/me; phục vụ giao diện React đã build', 'không có', '8000'],
        ['identity-service', 'Đăng nhập, băm mật khẩu bcrypt, cấp JWT, trả hồ sơ người dùng', 'identity_db', '8001'],
        ['account-service', 'Số dư; trừ tiền và hoàn tiền có khoá dòng, idempotent theo payment_id', 'account_db', '8002'],
        ['tuition-service', 'Tra cứu sinh viên và học phí; giữ chỗ, bỏ giữ chỗ, đánh dấu đã thanh toán', 'tuition_db', '8003'],
        ['payment-service', 'Tạo giao dịch; sinh và kiểm tra OTP; điều phối saga; lịch sử; tiến trình nền dọn GD hết hạn', 'payment_db', '8004'],
        ['notification-service', 'Dựng nội dung email, gửi qua SMTP Gmail, ghi nhật ký gửi', 'notification_db', '8005']
      ]
    }
  },

  { h2: '3.2. Sơ đồ kiến trúc' },
  { fig: { file: `${H}/03_kien_truc.png`, caption: 'Hình 3.1. Sơ đồ kiến trúc Microservices của phân hệ' } },

  { h2: '3.3. Cách các service giao tiếp' },
  {
    p: 'Mọi giao tiếp là REST đồng bộ qua HTTP/JSON. Trình duyệt chỉ nói chuyện với API Gateway. Gateway kiểm tra chữ ký và hạn của JWT, lấy id người dùng trong claim `sub` rồi chuyển request vào service phía sau với hai header: `X-User-Id` và `X-Internal-Key`.'
  },
  {
    p: '`X-Internal-Key` là khoá dùng chung giữa các service. Service nghiệp vụ từ chối mọi request thiếu khoá này với mã 403, kể cả request tới `/health`. Kết quả là client không thể bỏ qua gateway để gọi thẳng `/internal/accounts/{id}/debit`, và cũng không thể tự đặt `X-User-Id` để giả làm người khác. Gateway chỉ mở các đường dẫn công khai; các đường dẫn `/internal/*` không có route tương ứng trên gateway.'
  },
  {
    p: 'Đề tài chọn REST đồng bộ thay vì message broker cho luồng thanh toán. Người dùng đang đứng chờ kết quả trên màn hình, nên lời gọi đồng bộ cho phản hồi ngay và dễ theo dõi. Chỗ duy nhất không cần chờ là email xác nhận sau khi thanh toán xong: payment-service gửi nó trong một luồng nền, lỗi gửi mail không làm hỏng giao dịch đã thành công.'
  },

  { h2: '3.4. Luồng thanh toán và mẫu Saga' },
  { fig: { file: `${H}/04_sequence_thanh_toan.png`, caption: 'Hình 3.2. Sơ đồ tuần tự của luồng thanh toán học phí' } },
  {
    p: 'Một lần thanh toán sửa dữ liệu ở ba database: trừ tiền ở account_db, đổi trạng thái học phí ở tuition_db, đổi trạng thái giao dịch ở payment_db. Không có transaction nào trải được qua ba database. Đề tài dùng mẫu **Saga điều phối** (orchestration): payment-service gọi lần lượt từng bước, mỗi bước là một transaction cục bộ ở service sở hữu dữ liệu. Bước nào thất bại thì các bước đã làm được bù trừ.'
  },
  {
    bullets: [
      '**Bước 1, giữ chỗ lại:** gia hạn giữ chỗ khoản học phí và kiểm tra lần cuối là chưa ai đóng.',
      '**Bước 2, trừ tiền:** account-service khoá dòng tài khoản, kiểm tra lại số dư rồi trừ. Đề yêu cầu kiểm tra lại số dư sau khi xác thực OTP, và đây là chỗ kiểm tra có giá trị nhất vì nó nằm trong khoá.',
      '**Bước 3, đánh dấu đã thanh toán:** tuition-service chỉ đổi trạng thái khi giao dịch này đang giữ chỗ.',
      '**Bù trừ:** bước 3 thất bại thì payment-service gọi `refund` để hoàn tiền rồi bỏ giữ chỗ, giao dịch chuyển sang FAILED.'
    ]
  },
  {
    p: 'Mọi bước bên service khác đều idempotent theo `payment_id`. Gọi trừ tiền hai lần với cùng mã giao dịch chỉ trừ một lần; đánh dấu đã thanh toán hai lần cho cùng giao dịch trả về kết quả cũ. Vì vậy, khi một service không phản hồi giữa chừng, payment-service không cần đoán bước nào đã chạy. Nó giữ giao dịch ở PROCESSING, và tiến trình nền chạy lại cả saga sau 30 giây.'
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 4. THIẾT KẾ REST API' },

  { h2: '4.1. Quy ước chung' },
  {
    p: 'Client gọi API qua gateway với tiền tố `/api`. Trừ API đăng nhập, mọi request phải có header `Authorization: Bearer <access_token>`. Dữ liệu gửi và nhận đều là JSON, số tiền tính bằng đồng (số nguyên), thời gian theo ISO 8601 có múi giờ. Khi có lỗi, mọi service trả về cùng một dạng:'
  },
  {
    code: [
      '{',
      '  "error": {',
      '    "code": "OTP_INVALID",',
      '    "message": "Mã OTP không đúng",',
      '    "attempts_left": 4',
      '  }',
      '}'
    ]
  },
  {
    p: 'Trường `code` cố định để giao diện xử lý theo từng trường hợp; `message` là câu tiếng Việt hiển thị được ngay. Một số lỗi kèm thêm dữ liệu, như `attempts_left` hay `balance`.'
  },
  {
    table: {
      caption: 'Bảng 4.1. Các mã trạng thái HTTP được dùng',
      widths: [1300, 7771],
      head: ['Mã', 'Khi nào'],
      align: ['center'],
      rows: [
        ['200', 'Thành công (đọc dữ liệu, xác nhận, huỷ, gửi lại OTP)'],
        ['201', 'Tạo giao dịch thành công'],
        ['400', 'Sai nghiệp vụ do dữ liệu người dùng: chưa đồng ý điều khoản, OTP sai, sai OTP quá số lần'],
        ['401', 'Thiếu token, token sai hoặc hết hạn; sai tên đăng nhập hoặc mật khẩu'],
        ['403', 'Gọi API nội bộ mà không có X-Internal-Key hợp lệ'],
        ['404', 'Không tìm thấy sinh viên, giao dịch (kể cả giao dịch của người khác)'],
        ['409', 'Xung đột trạng thái: học phí đã đóng, đang được thanh toán, số dư không đủ, đã có GD dở dang, GD không còn chờ OTP'],
        ['410', 'OTP đã hết hạn'],
        ['422', 'Dữ liệu sai định dạng (MSSV không đủ 8 ký tự, OTP không phải 6 chữ số)'],
        ['429', 'Hết số lần gửi lại OTP'],
        ['502 / 503', 'Service phía sau lỗi hoặc không kết nối được; gửi email thất bại']
      ]
    }
  },

  { h2: '4.2. API công khai qua gateway' },
  {
    table: {
      caption: 'Bảng 4.2. Danh sách API công khai',
      widths: [1000, 3471, 2900, 1700],
      head: ['Method', 'URI', 'Chức năng', 'Mã trả về'],
      align: ['center'],
      rows: [
        ['POST', '/api/auth/login', 'Đăng nhập, nhận JWT', '200, 401, 422'],
        ['GET', '/api/me', 'Hồ sơ và số dư người nộp tiền', '200, 401'],
        ['GET', '/api/tuitions/{student_id}', 'Tra cứu sinh viên và học phí', '200, 404, 422'],
        ['POST', '/api/payments', 'Tạo giao dịch, gửi OTP', '201, 400, 409'],
        ['POST', '/api/payments/{id}/otp/resend', 'Gửi lại OTP', '200, 404, 409, 429'],
        ['POST', '/api/payments/{id}/confirm', 'Xác nhận bằng OTP, chạy saga', '200, 400, 404, 409, 410'],
        ['POST', '/api/payments/{id}/cancel', 'Huỷ giao dịch đang chờ OTP', '200, 404, 409'],
        ['GET', '/api/payments', 'Lịch sử giao dịch (mới nhất trước)', '200, 401'],
        ['GET', '/api/payments/{id}', 'Chi tiết một giao dịch', '200, 404'],
        ['GET', '/api/health', 'Kiểm tra trạng thái các service', '200, 503']
      ]
    }
  },

  { h2: '4.3. Request và response của các API chính' },
  { p: '**Đăng nhập.** `POST /api/auth/login`' },
  {
    code: [
      'Request:  {"username": "nguyenvana", "password": "Demo@123"}',
      '',
      'Response 200:',
      '{',
      '  "access_token": "eyJhbGciOiJIUzI1NiIs...",',
      '  "token_type": "Bearer",',
      '  "expires_in": 3600,',
      '  "user": {"id": 1, "username": "nguyenvana", "full_name": "Nguyễn Văn A",',
      '           "phone": "0901234567", "email": "nguyenvana@example.com"}',
      '}'
    ]
  },
  { p: '**Tra cứu học phí.** `GET /api/tuitions/521H0123`' },
  {
    code: [
      'Response 200:',
      '{',
      '  "student": {"student_id": "521H0123", "full_name": "Phạm Thu Hà",',
      '              "faculty": "Công nghệ thông tin", "class_name": "21H50301"},',
      '  "fee": {"id": 2, "semester": "HK1/2026-2027", "amount": 16500000,',
      '          "due_date": "2026-11-30", "status": "UNPAID",',
      '          "in_progress": false, "paid_at": null}',
      '}',
      '',
      'Response 404: {"error": {"code": "STUDENT_NOT_FOUND", "message": "..."}}'
    ]
  },
  {
    p: 'Trường `in_progress` cho biết khoản học phí đang được giữ chỗ bởi một giao dịch khác. Giao diện dùng nó để báo trước và khoá nút xác nhận, nhưng quyết định cuối cùng vẫn do câu lệnh giữ chỗ trong database.'
  },
  { p: '**Tạo giao dịch.** `POST /api/payments`' },
  {
    code: [
      'Request:  {"student_id": "521H0123", "accept_terms": true}',
      '',
      'Response 201:',
      '{',
      '  "id": "2c783995-3af7-4d37-8ea1-d230667d9e24",',
      '  "status": "PENDING_OTP",',
      '  "student_id": "521H0123", "student_name": "Phạm Thu Hà",',
      '  "semester": "HK1/2026-2027", "amount": 16500000,',
      '  "otp_expires_at": "2026-10-18T09:53:08+07:00",',
      '  "otp_attempts_left": 5, "resends_left": 3,',
      '  "otp_sent_to": "ng********@example.com", "otp_sent": true, ...',
      '}',
      '',
      'Response 409 (ví dụ):',
      '  {"error": {"code": "INSUFFICIENT_BALANCE", "message": "Số dư khả dụng không đủ ...",',
      '             "balance": 8000000, "amount": 21000000}}',
      '  {"error": {"code": "TUITION_IN_PROGRESS", ...}}',
      '  {"error": {"code": "PAYMENT_IN_PROGRESS", ...}}'
    ]
  },
  {
    p: 'Request không có trường số tiền. Số tiền luôn lấy từ tuition-service, nên client không thể sửa request để trả thiếu (quy tắc BR1).'
  },
  { p: '**Xác nhận bằng OTP.** `POST /api/payments/{id}/confirm`' },
  {
    code: [
      'Request:  {"otp": "320224"}',
      '',
      'Response 200: {"id": "...", "status": "SUCCESS", "balance_after": 33500000,',
      '               "completed_at": "2026-10-18T09:48:31+07:00", ...}',
      '',
      'Response 400: {"error": {"code": "OTP_INVALID", "attempts_left": 4, ...}}',
      'Response 400: {"error": {"code": "OTP_ATTEMPTS_EXCEEDED", ...}}',
      'Response 410: {"error": {"code": "OTP_EXPIRED", ...}}',
      'Response 409: {"error": {"code": "PAYMENT_NOT_PENDING", "payment_status": "SUCCESS"}}'
    ]
  },
  {
    p: 'Nếu saga gặp service tạm lỗi, response vẫn là 200 nhưng `status` là PROCESSING. Giao diện khi đó hỏi lại `GET /api/payments/{id}` mỗi 2 giây cho tới khi giao dịch về trạng thái cuối.'
  },

  { h2: '4.4. API nội bộ giữa các service' },
  {
    table: {
      caption: 'Bảng 4.3. API nội bộ (bắt buộc header X-Internal-Key)',
      widths: [2000, 3971, 3100],
      head: ['Service', 'Method và URI', 'Chức năng'],
      rows: [
        ['identity', 'GET /internal/users/{id}', 'Lấy họ tên, email người nộp tiền'],
        ['account', 'GET /internal/accounts/{user_id}', 'Đọc số dư'],
        ['account', 'POST /internal/accounts/{user_id}/debit', 'Trừ tiền, idempotent theo payment_id'],
        ['account', 'POST /internal/accounts/{user_id}/refund', 'Hoàn tiền (bù trừ của saga)'],
        ['tuition', 'POST /internal/tuitions/{fee_id}/lock', 'Giữ chỗ hoặc gia hạn giữ chỗ'],
        ['tuition', 'POST /internal/tuitions/{fee_id}/mark-paid', 'Đánh dấu đã thanh toán'],
        ['tuition', 'POST /internal/tuitions/{fee_id}/release', 'Bỏ giữ chỗ'],
        ['notification', 'POST /internal/notifications/otp', 'Gửi email OTP'],
        ['notification', 'POST /internal/notifications/payment-success', 'Gửi email xác nhận']
      ]
    }
  },
  {
    p: 'Mỗi service tự sinh tài liệu OpenAPI tại `/docs`. Tài liệu đầy đủ của gateway xem được tại `http://localhost:8000/docs` khi hệ thống đang chạy.'
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 5. THIẾT KẾ VÀ HIỆN THỰC CƠ SỞ DỮ LIỆU' },

  { h2: '5.1. Một database cho mỗi service' },
  {
    p: 'Năm service nghiệp vụ dùng năm database PostgreSQL riêng trên cùng một máy chủ: `identity_db`, `account_db`, `tuition_db`, `payment_db`, `notification_db`. Không service nào đọc database của service khác. Cách này giữ ranh giới giữa các service: account-service có thể đổi cấu trúc bảng số dư mà không làm vỡ payment-service, miễn là API giữ nguyên.'
  },
  {
    p: 'Đề cho phép dùng SQL hoặc NoSQL. Đề tài chọn SQL cho cả năm database vì dữ liệu ở đây là tiền và trạng thái học phí. Cần transaction ACID, khoá dòng và ràng buộc kiểm tra ngay trong database. Một document store cũng làm được, nhưng sẽ phải tự viết lại phần lớn những gì PostgreSQL có sẵn.'
  },
  {
    p: 'Script tạo bảng nằm trong thư mục `db/`, mỗi service một file. Lệnh `python -m scripts.init_db` tạo database, chạy script và nạp dữ liệu mẫu.'
  },

  { h2: '5.2. Ràng buộc quan trọng trong schema' },
  {
    p: 'Nhiều quy tắc nghiệp vụ được đẩy xuống thành ràng buộc của database. Code ở tầng service có lỗi thì database vẫn chặn được dữ liệu sai.'
  },
  {
    code: [
      '-- account_db: số dư không bao giờ âm',
      'balance BIGINT NOT NULL CHECK (balance >= 0)',
      '-- mỗi giao dịch có tối đa một bút toán trừ tiền và một bút toán hoàn tiền',
      'UNIQUE (payment_id, entry_type)',
      '',
      '-- tuition_db: một khoản học phí chỉ thuộc về một giao dịch đã thanh toán',
      'paid_by_payment UUID UNIQUE,',
      "CHECK ((status = 'PAID') = (paid_by_payment IS NOT NULL))",
      '',
      '-- payment_db: mỗi tài khoản chỉ có một giao dịch dở dang',
      'CREATE UNIQUE INDEX uq_payments_one_active_per_payer',
      "    ON payments (payer_id) WHERE status IN ('PENDING_OTP', 'PROCESSING');",
      '-- hai OTP đang hiệu lực không trùng mã; mỗi giao dịch một OTP đang hiệu lực',
      "CREATE UNIQUE INDEX uq_otps_active_code ON otps (code_hash) WHERE status = 'ACTIVE';",
      "CREATE UNIQUE INDEX uq_otps_active_payment ON otps (payment_id) WHERE status = 'ACTIVE';"
    ]
  },
  {
    p: 'Hai index cuối là **partial unique index**: ràng buộc UNIQUE chỉ áp dụng cho các dòng thoả điều kiện WHERE. Giao dịch đã xong không còn nằm trong index, nên một người dùng có thể có nhiều giao dịch trong lịch sử nhưng tại một thời điểm chỉ có một giao dịch đang chạy.'
  },

  { h2: '5.3. Dữ liệu mẫu' },
  {
    table: {
      caption: 'Bảng 5.1. Tài khoản mẫu (mật khẩu chung Demo@123)',
      widths: [2200, 2600, 2000, 2271],
      head: ['Username', 'Họ tên', 'Số điện thoại', 'Số dư'],
      align: [null, null, null, 'right'],
      rows: [
        ['nguyenvana', 'Nguyễn Văn A', '0901234567', '50.000.000 đ'],
        ['lethib', 'Lê Thị B', '0912345678', '20.000.000 đ'],
        ['tranc', 'Trần C', '0987654321', '8.000.000 đ']
      ]
    }
  },
  {
    table: {
      caption: 'Bảng 5.2. Sinh viên và học phí HK1/2026-2027',
      widths: [1500, 2400, 2900, 2271],
      head: ['MSSV', 'Họ tên', 'Khoa', 'Học phí'],
      align: [null, null, null, 'right'],
      rows: [
        ['520K0108', 'Lê Minh Đăng', 'Công nghệ thông tin', '18.750.000 đ'],
        ['521H0123', 'Phạm Thu Hà', 'Công nghệ thông tin', '16.500.000 đ'],
        ['522H0456', 'Võ Quốc Huy', 'Công nghệ thông tin', '15.200.000 đ'],
        ['523K0789', 'Ngô Bảo Ngọc', 'Tài chính - Ngân hàng', '21.000.000 đ'],
        ['524K0011', 'Huỳnh Mai Anh', 'Ngoại ngữ', '12.900.000 đ'],
        ['521K0999', 'Bùi Thanh Tâm', 'Luật', '7.500.000 đ'],
        ['520H0321', 'Đặng Gia Khang', 'Điện - Điện tử', '17.800.000 đ (đã đóng)'],
        ['523V0002', 'Bùi Quang Huy', 'Công nghệ thông tin', '16.800.000 đ'],
        ['524K0006', 'Thân Vũ Gia Khiêm', 'Công nghệ thông tin', '21.500.000 đ']
      ]
    }
  },
  {
    p: 'Số liệu được chọn để thử đủ các nhánh. Trần C chỉ có 8 triệu, đủ đóng cho 521K0999 nhưng không đủ cho các khoản còn lại. Khoản của 520H0321 đã đóng sẵn để thử trường hợp tra cứu ra học phí đã thanh toán. Ba khoản 520K0108 (Lê Minh Đăng), 523V0002 (Bùi Quang Huy) và 524K0006 (Thân Vũ Gia Khiêm) là ví dụ đóng tiền khi demo; hai sinh viên đầu là thành viên nhóm. Học phí của 524K0006 (21,5 triệu) lớn hơn số dư của Lê Thị B (20 triệu) để thử luôn trường hợp không đủ tiền.'
  },
  {
    p: 'Bộ test và bản chạy demo dùng chung ba tài khoản và chín sinh viên ở hai bảng trên, không thêm người nộp tiền nào khác. Bản chạy demo (`SEED_PROFILE=demo`, mặc định) chỉ thêm học phí học kỳ HK2/2025-2026 của chín sinh viên này và mười giao dịch mẫu viết tay (Bảng 5.3), tổng cộng 3 tài khoản, 9 sinh viên, 18 khoản học phí. Bộ test (`SEED_PROFILE=minimal`) không có lịch sử, để mỗi test bắt đầu từ trạng thái sạch.'
  },
  {
    table: {
      caption: 'Bảng 5.3. Giao dịch mẫu trong bản chạy demo',
      widths: [1300, 1750, 1300, 1800, 2921],
      head: ['Ngày', 'Người nộp', 'MSSV', 'Học kỳ', 'Kết quả'],
      rows: [
        ['15/01/2026', 'Nguyễn Văn A', '520K0108', 'HK2/2025-2026', 'Thành công, trừ 18.000.000 đ'],
        ['22/01/2026', 'Lê Thị B', '523V0002', 'HK2/2025-2026', 'Thành công, trừ 16.500.000 đ'],
        ['05/02/2026', 'Trần C', '521K0999', 'HK2/2025-2026', 'Thành công, trừ 7.250.000 đ'],
        ['20/02/2026', 'Nguyễn Văn A', '521H0123', 'HK2/2025-2026', 'Thất bại: nhập sai OTP quá 5 lần'],
        ['20/02/2026', 'Nguyễn Văn A', '521H0123', 'HK2/2025-2026', 'Thành công ở lần thử sau, trừ 16.250.000 đ'],
        ['25/03/2026', 'Nguyễn Văn A', '520H0321', 'HK2/2025-2026', 'Thất bại sau khi đã trừ tiền: khoản đã được đóng tại quầy, saga hoàn lại 17.500.000 đ'],
        ['15/09/2026', 'Lê Thị B', '520H0321', 'HK1/2026-2027', 'Thành công, trừ 17.800.000 đ'],
        ['20/09/2026', 'Nguyễn Văn A', '524K0011', 'HK1/2026-2027', 'Hết hạn OTP'],
        ['05/10/2026', 'Nguyễn Văn A', '522H0456', 'HK1/2026-2027', 'Người dùng huỷ'],
        ['20/10/2026', 'Lê Thị B', '524K0006', 'HK1/2026-2027', 'Thất bại: số dư không đủ']
      ]
    }
  },
  {
    p: 'Mười giao dịch này phủ đủ các trạng thái mà màn hình lịch sử phải hiển thị. Số dư trong sổ cái được tính ngược từ số dư hiện tại ở Bảng 5.1, nên ACCOUNTS và ACCOUNT_ENTRIES luôn khớp nhau và không lúc nào âm. Các khoản học kỳ trước không có giao dịch thành công được ghi là đã đóng tại quầy.'
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 6. XỬ LÝ TRANSACTION VÀ CONCURRENCY' },

  {
    p: 'PostgreSQL chạy ở mức cô lập mặc định READ COMMITTED. Đề tài không nâng mức cô lập cho toàn hệ thống. Chỗ nào cần chặn ghi đè thì khoá đúng dòng đó bằng `SELECT ... FOR UPDATE`, hoặc viết câu `UPDATE` có điều kiện để kiểm tra và ghi trong cùng một lệnh. Mỗi cơ chế dưới đây đều có test chạy song song chứng minh, kết quả ở mục 6.5.'
  },

  { h2: '6.1. Nhiều giao dịch trên cùng một tài khoản' },
  {
    p: 'Tình huống: người dùng mở hai tab, hoặc bấm nút liên tục, tạo ra nhiều giao dịch cùng lúc. Mỗi giao dịch đều thấy số dư đủ khi kiểm tra riêng lẻ, nhưng cộng lại thì vượt số dư. Hệ thống chặn ở hai lớp.'
  },
  {
    p: '**Lớp 1, khi tạo giao dịch.** Index `uq_payments_one_active_per_payer` chỉ cho mỗi tài khoản một giao dịch ở PENDING_OTP hoặc PROCESSING. Khi hai request INSERT song song cho cùng `payer_id`, PostgreSQL bắt request thứ hai chờ request thứ nhất commit hoặc rollback. Nếu request đầu commit, request sau vi phạm ràng buộc và nhận 409 PAYMENT_IN_PROGRESS. Ở bước này chưa có tiền nào bị giữ hay bị trừ.'
  },
  {
    p: '**Lớp 2, khi trừ tiền.** Đây là lớp quyết định. account-service khoá dòng tài khoản trước khi đọc số dư:'
  },
  {
    code: [
      'with engine.begin() as conn:',
      '    acc = conn.execute(text(',
      '        "SELECT balance FROM accounts WHERE user_id = :u FOR UPDATE"), ...)',
      '    if da_co_but_toan_debit(payment_id):      # gọi lại do retry',
      '        return but_toan_cu',
      '    if acc.balance < amount:',
      '        raise ApiError(409, "INSUFFICIENT_BALANCE", ...)',
      '    conn.execute(text("UPDATE accounts SET balance = :b ..."), ...)',
      '    conn.execute(text("INSERT INTO account_entries ... \'DEBIT\' ..."), ...)'
    ]
  },
  {
    p: 'Hai lệnh trừ tiền trên cùng tài khoản phải xếp hàng chờ khoá. Lệnh sau đọc số dư sau khi lệnh trước đã trừ xong, nên không thể có chuyện cả hai cùng thấy số dư cũ. Ràng buộc CHECK (balance >= 0) là chốt chặn cuối nếu code có sai sót.'
  },

  { h2: '6.2. Nhiều tài khoản cùng thanh toán một khoản học phí' },
  {
    p: 'Tình huống: phụ huynh và sinh viên cùng lúc thanh toán cho một MSSV. Nếu chỉ kiểm tra "status = UNPAID" rồi mới ghi, cả hai có thể cùng thấy UNPAID và cùng bị trừ tiền. Hệ thống giải quyết bằng **giữ chỗ** (reservation) ngay khi tạo giao dịch, viết thành một câu UPDATE có điều kiện:'
  },
  {
    code: [
      'UPDATE tuition_fees',
      'SET locked_by_payment = :payment_id,',
      '    lock_expires_at   = now() + make_interval(secs => :ttl)',
      "WHERE id = :fee_id AND status = 'UNPAID'",
      '  AND (locked_by_payment IS NULL',
      '       OR locked_by_payment = :payment_id',
      '       OR lock_expires_at <= now())',
      'RETURNING id'
    ]
  },
  {
    p: 'PostgreSQL khoá dòng khi thực thi UPDATE. Request thứ hai phải chờ, và khi được chạy, nó đánh giá lại điều kiện WHERE trên dữ liệu mới: `locked_by_payment` đã có giá trị và chưa hết hạn, nên câu lệnh cập nhật 0 dòng. tuition-service trả 409 TUITION_IN_PROGRESS, người thứ hai không tạo được giao dịch và không mất đồng nào.'
  },
  {
    p: 'Giữ chỗ có thời hạn bằng thời gian sống của OTP cộng 60 giây. Người giữ chỗ bỏ ngang thì khoản học phí tự được nhả. Bước đánh dấu đã thanh toán cũng có điều kiện tương tự (`status = UNPAID` và đúng giao dịch đang giữ chỗ). Cột `paid_by_payment` mang ràng buộc UNIQUE, nên kể cả khi hai giao dịch lọt qua được bước giữ chỗ, chỉ một giao dịch đánh dấu được PAID. Giao dịch còn lại rơi vào nhánh bù trừ của saga và được hoàn tiền.'
  },

  { h2: '6.3. OTP: không trùng, 5 phút, dùng một lần' },
  {
    p: 'Mã OTP là 6 chữ số sinh bằng `secrets.randbelow`, nguồn ngẫu nhiên dành cho mục đích bảo mật. Database không lưu mã gốc mà lưu HMAC-SHA256 của mã với một khoá bí mật. Cùng một mã luôn cho cùng một giá trị băm, nên index UNIQUE trên `code_hash` (chỉ với OTP đang ACTIVE) đủ để bảo đảm hai OTP đang hiệu lực không trùng nhau. Khi sinh trùng, câu INSERT trong một SAVEPOINT bị lỗi, hệ thống lùi về SAVEPOINT và sinh mã khác.'
  },
  {
    p: 'Khi xác nhận, payment-service khoá dòng giao dịch bằng `SELECT ... FOR UPDATE`. Hai lần bấm xác nhận cùng lúc sẽ xếp hàng: lần đầu đổi OTP sang USED và giao dịch sang PROCESSING, lần sau thấy giao dịch không còn PENDING_OTP và bị từ chối. So sánh mã dùng `hmac.compare_digest` để thời gian so sánh không lộ thông tin. Mỗi lần sai, cột `attempts` tăng và được commit ngay; sai tới lần thứ 5 thì OTP bị thu hồi và giao dịch FAILED.'
  },
  {
    p: 'Hạn 5 phút được kiểm ở hai nơi. Lúc xác nhận, OTP có `expires_at <= now()` bị coi là hết hạn. Song song đó, một tiến trình nền trong payment-service chạy mỗi 10 giây, chuyển các giao dịch hết hạn OTP sang EXPIRED và nhả giữ chỗ học phí, để người khác không phải chờ người dùng quay lại.'
  },

  { h2: '6.4. Idempotency và khôi phục khi service lỗi' },
  {
    p: 'Saga trải qua nhiều service, nên luôn có khả năng một lời gọi mạng thất bại mà không rõ phía bên kia đã xử lý hay chưa. Đề tài xử lý chuyện này bằng idempotency chứ không bằng phán đoán. Bút toán trừ tiền có UNIQUE (payment_id, entry_type); trừ lại với cùng `payment_id` trả về bút toán cũ. Đánh dấu đã thanh toán lần hai với cùng giao dịch trả về khoản học phí đã PAID. Hoàn tiền cũng tương tự.'
  },
  {
    p: 'Khi gặp lỗi kết nối, payment-service giữ giao dịch ở PROCESSING. Tiến trình nền tìm giao dịch PROCESSING quá 30 giây và chạy lại saga từ đầu. Để hai luồng (request đang chạy và tiến trình nền) không cùng xử lý một giao dịch, saga khoá dòng giao dịch bằng `FOR UPDATE SKIP LOCKED`: luồng đến sau thấy dòng đang bị khoá thì bỏ qua.'
  },
  {
    p: 'Bản đầu tiên dùng `SKIP LOCKED` cả ở request xác nhận và lộ ra một lỗi khi chạy script demo: bấm xác nhận 5 lần cùng lúc với cùng một OTP, lần thắng trả về PROCESSING thay vì SUCCESS. Đúng lúc saga lấy khoá, một lần bấm trùng đang giữ khoá dòng để kiểm tra trạng thái, nên saga bỏ qua và giao dịch phải chờ tiến trình nền 30 giây mới xong. Tiền không bị trừ sai, chỉ chậm. Bản sửa cho request xác nhận chờ khoá (`FOR UPDATE`), còn tiến trình nền giữ `SKIP LOCKED`. Test `test_bam_xac_nhan_nhieu_lan_cung_luc` được thêm vào; vì cửa sổ tranh chấp rất hẹp, test này không tái hiện được lỗi cũ một cách chắc chắn, nên kịch bản 4 của script demo vẫn là cách kiểm tra trực tiếp.'
  },

  { h2: '6.5. Kết quả kiểm thử đồng thời' },
  {
    p: 'Các test dưới đây dùng `threading.Barrier` để các luồng xuất phát cùng một thời điểm, gửi request thật qua HTTP vào hệ thống đang chạy với PostgreSQL thật.'
  },
  {
    table: {
      caption: 'Bảng 6.1. Test đồng thời và kết quả',
      widths: [3300, 3971, 1800],
      head: ['Tình huống', 'Kỳ vọng', 'Kết quả'],
      rows: [
        ['Một tài khoản gửi 5 yêu cầu thanh toán cho 5 sinh viên cùng lúc', '1 yêu cầu được tạo (201), 4 yêu cầu bị từ chối PAYMENT_IN_PROGRESS; chỉ 1 khoản học phí bị giữ chỗ', 'Đạt'],
        ['10 lệnh trừ 3 triệu cùng lúc trên tài khoản 8 triệu', 'Đúng 2 lệnh thành công, 8 lệnh INSUFFICIENT_BALANCE, số dư cuối 2 triệu', 'Đạt'],
        ['8 lệnh trừ tiền trùng payment_id, rồi 4 lệnh hoàn tiền trùng', 'Chỉ trừ 1 lần, chỉ hoàn 1 lần, số dư về đúng ban đầu', 'Đạt'],
        ['2 người cùng thanh toán một MSSV', '1 người tạo được giao dịch, người kia nhận TUITION_IN_PROGRESS; thử lại sau khi đã đóng nhận TUITION_ALREADY_PAID, không mất tiền', 'Đạt'],
        ['10 giao dịch cùng giữ chỗ rồi cùng đánh dấu đã thanh toán một khoản', 'Đúng 1 giao dịch giữ chỗ được và cũng chính nó đánh dấu PAID', 'Đạt'],
        ['Sinh 300 OTP cho 300 giao dịch trên 20 luồng', 'Không có hai OTP đang hiệu lực nào trùng mã', 'Đạt'],
        ['Bấm xác nhận 20 lần cùng lúc với cùng một OTP', 'Đúng 1 lần trả về SUCCESS ngay, 19 lần PAYMENT_NOT_PENDING, chỉ trừ tiền một lần', 'Đạt']
      ]
    }
  },
  {
    p: 'Bộ test được chạy lặp lại nhiều lần liên tiếp để loại trừ trường hợp đạt nhờ may mắn về thứ tự luồng; lần nào cũng đạt toàn bộ.'
  },
  {
    p: 'Để trình diễn các tình huống này trên hệ thống demo, dự án có thêm script `python -m scripts.demo_dong_thoi`. Script bắn request cùng lúc qua API Gateway như nhiều client thật, in mã trạng thái và thời gian của từng request, rồi in số dư và trạng thái học phí sau đó. Mỗi kịch bản tự huỷ giao dịch hoặc hoàn tiền sau khi chạy để dữ liệu demo không đổi. Script chỉ dùng ba tài khoản mẫu: Nguyễn Văn A gửi 5 yêu cầu cho 5 sinh viên cùng lúc, cả ba người cùng đóng cho 521K0999, Trần C nhận 10 lệnh trừ 3 triệu cùng lúc. Kịch bản đầu cần A còn đủ số dư cho 5 khoản, nên khi báo cáo nhóm chạy script trước phần thanh toán thật trên giao diện.'
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 7. GIAO DIỆN NGƯỜI DÙNG' },

  {
    p: 'Giao diện là ứng dụng React một trang, chỉ gọi API qua gateway. Khi chạy thật, gateway phục vụ luôn bản build của giao diện ở cùng địa chỉ `http://localhost:8000`, nên không cần cấu hình CORS. Giao diện hiển thị tốt trên cả máy tính lẫn điện thoại.'
  },
  { fig: { file: `${H}/ui_01_dang_nhap.png`, caption: 'Hình 7.1. Màn hình đăng nhập' } },
  {
    p: 'Sau khi đăng nhập, màn hình thanh toán chia đúng ba nhóm a, b, c như đề. Nhóm người nộp tiền chỉ đọc. Khi MSSV đủ 8 ký tự, giao diện chờ 350 ms sau lần gõ cuối rồi tự tra cứu, không cần bấm nút.'
  },
  { fig: { file: `${H}/ui_03_san_sang.png`, caption: 'Hình 7.2. Màn hình thanh toán sau khi tra cứu MSSV và đồng ý điều khoản', width: 520 } },
  {
    p: 'Nút "Xác nhận giao dịch" chỉ bật khi đủ điều kiện: đã tìm thấy sinh viên, học phí chưa đóng, không có giao dịch khác đang giữ chỗ, số dư đủ và đã tích đồng ý điều khoản. Khi nút còn tắt, dòng chữ bên cạnh cho biết còn thiếu điều kiện nào.'
  },
  { fig: { file: `${H}/ui_10_khong_du_so_du.png`, caption: 'Hình 7.3. Số dư không đủ: nút xác nhận bị khoá và nêu lý do', width: 520 } },
  { fig: { file: `${H}/ui_11_da_thanh_toan.png`, caption: 'Hình 7.4. Tra cứu sinh viên đã đóng học phí', width: 520 } },
  {
    p: 'Màn hình OTP có đồng hồ đếm ngược theo `otp_expires_at` do máy chủ trả về, số lần nhập còn lại, nút gửi lại mã và nút huỷ. Hết giờ thì ô nhập bị khoá.'
  },
  { fig: { file: `${H}/ui_04_nhap_otp.png`, caption: 'Hình 7.5. Màn hình nhập OTP', width: 520 } },
  { fig: { file: `${H}/ui_05_sai_otp.png`, caption: 'Hình 7.6. Nhập sai OTP, hệ thống báo số lần còn lại', width: 520 } },
  { fig: { file: `${H}/ui_08_email_otp.png`, caption: 'Hình 7.7. Email chứa mã OTP', width: 360 } },
  { fig: { file: `${H}/ui_06_thanh_cong.png`, caption: 'Hình 7.8. Kết quả thanh toán thành công', width: 520 } },
  { fig: { file: `${H}/ui_09_email_thanh_cong.png`, caption: 'Hình 7.9. Email xác nhận giao dịch thành công', width: 360 } },
  { fig: { file: `${H}/ui_07_lich_su.png`, caption: 'Hình 7.10. Lịch sử giao dịch', width: 520 } },
  { fig: { file: `${H}/ui_12_swagger.png`, caption: 'Hình 7.11. Tài liệu OpenAPI tự sinh của API Gateway', width: 480 } },

  /* ================================================================ */
  { h1: 'CHƯƠNG 8. KIỂM THỬ' },

  {
    p: 'Bộ test nằm trong thư mục `tests/` và là test tích hợp: mỗi lần chạy, pytest dựng toàn bộ sáu tiến trình trên dải cổng 9000-9005, dùng bộ database riêng có hậu tố `_test`, và một máy chủ SMTP giả (aiosmtpd) để nhận email. Test đọc mã OTP từ chính email đã gửi qua giao thức SMTP, nên đường gửi email cũng được kiểm tra. Thời gian sống của OTP được rút còn 6 giây để test được trường hợp hết hạn. Trước mỗi test, dữ liệu được nạp lại từ đầu.'
  },
  {
    table: {
      caption: 'Bảng 8.1. Test luồng nghiệp vụ',
      widths: [3700, 4371, 1000],
      head: ['Test', 'Nội dung kiểm tra', 'Kết quả'],
      align: [null, null, 'center'],
      rows: [
        ['test_login_sai_mat_khau', 'Sai mật khẩu trả 401 INVALID_CREDENTIALS', 'Đạt'],
        ['test_api_can_token_hop_le', 'Thiếu token hoặc token giả đều bị 401', 'Đạt'],
        ['test_service_noi_bo_tu_choi_khi_thieu_khoa', 'Gọi thẳng account-service không có khoá nội bộ bị 403', 'Đạt'],
        ['test_thong_tin_nguoi_nop_tien', '/api/me trả đủ họ tên, số điện thoại, email, số dư', 'Đạt'],
        ['test_tra_cuu_mssv', 'Tra cứu đúng, MSSV không tồn tại, sai định dạng, đã đóng', 'Đạt'],
        ['test_thanh_toan_thanh_cong', 'Trừ đúng tiền, học phí PAID, có lịch sử, có email xác nhận', 'Đạt'],
        ['test_thanh_toan_cho_sinh_vien_da_dong', 'Trả 409 TUITION_ALREADY_PAID', 'Đạt'],
        ['test_chua_dong_y_dieu_khoan', 'Trả 400 TERMS_NOT_ACCEPTED', 'Đạt'],
        ['test_so_du_khong_du', 'Trả 409 INSUFFICIENT_BALANCE, số dư giữ nguyên', 'Đạt'],
        ['test_otp_chi_dung_mot_lan', 'Dùng lại OTP đã thành công bị từ chối, chỉ trừ tiền một lần', 'Đạt'],
        ['test_nhap_sai_otp_qua_so_lan', 'Đếm ngược 4, 3, 2, 1; lần 5 huỷ GD; mã đúng cũng hết dùng được', 'Đạt'],
        ['test_otp_het_han', 'Quá hạn thì GD EXPIRED, không trừ tiền, người khác thanh toán được ngay', 'Đạt'],
        ['test_gui_lai_otp_thu_hoi_ma_cu', 'Mã cũ hết hiệu lực, mã mới dùng được', 'Đạt'],
        ['test_huy_giao_dich', 'Huỷ thì nhả giữ chỗ và tạo được giao dịch mới', 'Đạt'],
        ['test_khong_xem_duoc_giao_dich_nguoi_khac', 'Xem giao dịch của người khác trả 404', 'Đạt'],
        ['test_vi_du_dong_hoc_phi_khi_demo', 'Ví dụ demo: không đủ tiền cho 524K0006; đóng cho 520K0108, 523V0002, 524K0006, số dư trừ đúng', 'Đạt']
      ]
    }
  },
  {
    p: 'Bảy test đồng thời đã trình bày ở Bảng 6.1. Tổng cộng 23 test, chạy bằng lệnh `pytest`, kết quả 23/23 đạt trong khoảng 22 giây.'
  },
  {
    p: 'Ngoài test tự động, toàn bộ luồng đã được chạy tay trên trình duyệt: đăng nhập, tra cứu, nhập sai rồi nhập đúng OTP, xem lịch sử, và kiểm tra bố cục ở chiều rộng 375 px của điện thoại. Các ảnh ở Chương 7 được chụp tự động bằng script `docs/so-do/src/screenshots.py` từ chính hệ thống đang chạy.'
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 9. HƯỚNG DẪN CÀI ĐẶT, KHỞI CHẠY VÀ SỬ DỤNG' },

  { h2: '9.1. Yêu cầu phần mềm' },
  {
    bullets: [
      'Python 3.11 trở lên (đã chạy với 3.13).',
      'PostgreSQL 15 trở lên (đã chạy với 17).',
      'Node.js 20 trở lên, chỉ cần khi build lại giao diện.',
      'Một tài khoản Gmail đã bật xác minh 2 bước, để tạo App Password gửi OTP.'
    ]
  },

  { h2: '9.2. Cài đặt' },
  { p: 'Trên macOS dùng Homebrew, các hệ điều hành khác cài PostgreSQL theo hướng dẫn của trang chủ. Tạo user và quyền tạo database cho hệ thống:' },
  {
    code: [
      'brew install postgresql@17',
      'brew services start postgresql@17',
      "psql -d postgres -c \"CREATE ROLE ibanking LOGIN PASSWORD 'ibanking' CREATEDB;\""
    ]
  },
  { p: 'Cài thư viện Python, build giao diện và khởi tạo dữ liệu mẫu (chạy trong thư mục dự án):' },
  {
    code: [
      'python3 -m venv .venv',
      '.venv/bin/pip install -r requirements.txt',
      'cp .env.example .env            # rồi sửa các khoá bí mật trong .env',
      'cd frontend && npm install && npm run build && cd ..',
      '.venv/bin/python -m scripts.init_db'
    ]
  },

  { h2: '9.3. Cấu hình Gmail để gửi OTP' },
  {
    p: 'Vào trang `https://myaccount.google.com/apppasswords`, tạo một App Password (16 ký tự). Mở file `.env` và điền:'
  },
  {
    code: [
      'SMTP_USER=ten.ban@gmail.com',
      'SMTP_PASSWORD=abcdefghijklmnop',
      'SEED_EMAIL=ten.ban@gmail.com'
    ]
  },
  {
    p: '`SEED_EMAIL` làm cho ba tài khoản mẫu nhận email ở dạng `ten.ban+nguyenvana@gmail.com`. Gmail bỏ qua phần sau dấu cộng, nên mọi OTP đều về một hộp thư thật. Sau khi sửa `SEED_EMAIL` cần chạy lại `python -m scripts.init_db`. Nếu để trống `SMTP_USER`, notification-service không gửi mail mà in nội dung email (kể cả mã OTP) ra log, tiện cho việc chạy thử.'
  },

  { h2: '9.4. Khởi chạy' },
  {
    code: [
      '.venv/bin/python -m scripts.run_all'
    ]
  },
  {
    p: 'Lệnh này chạy sáu tiến trình, log của mỗi service có màu riêng. Mở `http://localhost:8000` để dùng giao diện, `http://localhost:8000/docs` để xem tài liệu API. Bấm Ctrl+C để dừng tất cả. Khi muốn sửa giao diện và xem thay đổi ngay, chạy thêm `npm run dev` trong thư mục `frontend` rồi mở `http://localhost:5173`; Vite chuyển các request `/api` sang gateway.'
  },
  { p: 'Chạy bộ test (không ảnh hưởng dữ liệu demo):' },
  { code: ['.venv/bin/python -m pytest'] },

  { h2: '9.5. Sử dụng' },
  {
    bullets: [
      'Đăng nhập bằng một tài khoản ở Bảng 5.1.',
      'Nhập MSSV ở nhóm "Thông tin học phí", ví dụ 520K0108 (Lê Minh Đăng) hoặc 523V0002 (Bùi Quang Huy). Thông tin sinh viên và số tiền hiện ra sau chưa tới một giây.',
      'Đọc điều khoản, tích ô đồng ý, bấm "Xác nhận giao dịch".',
      'Mở email, nhập mã 6 số trong vòng 5 phút, bấm "Xác nhận thanh toán".',
      'Xem kết quả, số dư mới ở góc phải và giao dịch trong tab "Lịch sử giao dịch".'
    ]
  },
  {
    p: 'Để thử tình huống hai người cùng thanh toán, mở hai trình duyệt (hoặc một cửa sổ ẩn danh), đăng nhập hai tài khoản khác nhau và cùng tra cứu một MSSV. Người bấm xác nhận trước giữ được khoản học phí; người sau thấy thông báo khoản này đang được thanh toán trong giao dịch khác.'
  },

  { h2: '9.6. Chạy bằng Docker' },
  {
    p: 'Dự án kèm `Dockerfile` và `docker-compose.yml`. Lệnh `docker compose up --build` dựng PostgreSQL, nạp dữ liệu mẫu rồi chạy sáu service; giao diện ở cổng 8000. Cấu hình Gmail vẫn đọc từ file `.env` (file này phải tồn tại, chép từ `.env.example`). Cách này đã chạy thử với Docker 29: cả sáu service lên, đăng nhập, tạo và huỷ giao dịch qua gateway đều hoạt động. Lệnh `docker compose down` để dừng.'
  },

  /* ================================================================ */
  { h1: 'CHƯƠNG 10. KẾT LUẬN' },

  { h2: '10.1. Kết quả đạt được' },
  {
    p: 'Phân hệ chạy được trọn luồng của đề: đăng nhập, tra cứu theo MSSV, thanh toán toàn bộ học phí, OTP qua Gmail với đủ bốn ràng buộc, cập nhật số dư và học phí, lịch sử và email xác nhận. Hệ thống gồm năm service nghiệp vụ và một API Gateway, mỗi service một database PostgreSQL riêng.'
  },
  {
    p: 'Hai tình huống đồng thời của đề được chặn ngay trong database bằng khoá dòng, UPDATE có điều kiện và partial unique index, chứ không dựa vào việc kiểm tra trước ở tầng ứng dụng. Mỗi cơ chế có test chạy song song chứng minh. Saga có bù trừ và các bước idempotent giúp hệ thống không mất tiền hay trừ hai lần khi một service lỗi giữa chừng.'
  },

  { h2: '10.2. Hạn chế' },
  {
    bullets: [
      'Giao tiếp giữa các service là REST đồng bộ. payment-service phụ thuộc trực tiếp vào bốn service còn lại; một service ngừng hẳn thì không tạo được giao dịch mới.',
      'Khoá nội bộ X-Internal-Key là một chuỗi dùng chung. Môi trường thật nên dùng mTLS hoặc token riêng cho từng service.',
      'Chưa có giới hạn số lần đăng nhập sai và chưa có cơ chế làm mới token.',
      'Gmail giới hạn số thư gửi mỗi ngày, chỉ phù hợp cho demo.'
    ]
  },

  { h2: '10.3. Hướng phát triển' },
  {
    p: 'Bước tiếp theo hợp lý là đưa việc gửi email sang hàng đợi (RabbitMQ hoặc Kafka) theo mẫu outbox, để payment-service không phải chờ notification-service. Tiếp đó là thêm service quản trị để nhà trường nạp học phí theo đợt, và tách cấu hình bí mật sang một kho quản lý khoá thay vì file `.env`.'
  },

  { h1: 'TÀI LIỆU THAM KHẢO' },
  {
    refs: [
      'Dương Hữu Phúc, Tài liệu môn CS504070, https://soa.duonghuuphuc.com, truy cập tháng 10/2026.',
      'FastAPI Documentation, https://fastapi.tiangolo.com.',
      'PostgreSQL 17 Documentation, Chương 13 "Concurrency Control" và mục "Partial Indexes", https://www.postgresql.org/docs/17/.',
      'Chris Richardson, Microservices Patterns, Manning, 2018 (Saga, Database per service, API Gateway).',
      'IETF RFC 7519, JSON Web Token (JWT).',
      'IETF RFC 2104, HMAC: Keyed-Hashing for Message Authentication.'
    ]
  }
]
