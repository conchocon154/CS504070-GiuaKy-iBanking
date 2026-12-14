-- tuition_db: sinh viên và khoản học phí
CREATE TABLE students (
    student_id VARCHAR(10)  PRIMARY KEY,   -- MSSV
    full_name  VARCHAR(100) NOT NULL,
    faculty    VARCHAR(100) NOT NULL,
    class_name VARCHAR(20)  NOT NULL
);

CREATE TABLE tuition_fees (
    id               SERIAL PRIMARY KEY,
    student_id       VARCHAR(10) NOT NULL REFERENCES students(student_id),
    semester         VARCHAR(20) NOT NULL,
    amount           BIGINT      NOT NULL CHECK (amount > 0),
    due_date         DATE        NOT NULL,
    status           VARCHAR(10) NOT NULL DEFAULT 'UNPAID' CHECK (status IN ('UNPAID', 'PAID')),
    -- Giữ chỗ: khi một giao dịch đang chờ OTP, khoản học phí bị khoá cho giao dịch đó
    -- đến lock_expires_at. Người khác tra cứu vẫn thấy nhưng không tạo giao dịch được.
    locked_by_payment UUID,
    lock_expires_at   TIMESTAMPTZ,
    paid_by_payment   UUID UNIQUE,
    paid_at           TIMESTAMPTZ,
    UNIQUE (student_id, semester),
    CHECK ((status = 'PAID') = (paid_by_payment IS NOT NULL))
);
