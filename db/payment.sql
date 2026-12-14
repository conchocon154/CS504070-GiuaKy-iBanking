-- payment_db: giao dịch thanh toán học phí và mã OTP
CREATE TABLE payments (
    id              UUID PRIMARY KEY,
    payer_id        INTEGER     NOT NULL,         -- users.id bên identity_db
    student_id      VARCHAR(10) NOT NULL,
    student_name    VARCHAR(100) NOT NULL,
    tuition_fee_id  INTEGER     NOT NULL,         -- tuition_fees.id bên tuition_db
    semester        VARCHAR(20) NOT NULL,
    amount          BIGINT      NOT NULL CHECK (amount > 0),
    status          VARCHAR(12) NOT NULL CHECK (status IN
                        ('PENDING_OTP', 'PROCESSING', 'SUCCESS', 'FAILED', 'CANCELLED', 'EXPIRED')),
    failure_reason  VARCHAR(255),
    balance_after   BIGINT,
    resend_count    INTEGER     NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at    TIMESTAMPTZ
);
CREATE INDEX idx_payments_payer ON payments (payer_id, created_at DESC);

-- Mỗi người nộp tiền chỉ có một giao dịch đang dở dang tại một thời điểm.
-- Hai yêu cầu tạo giao dịch song song từ cùng tài khoản: yêu cầu thứ hai vi phạm index này.
CREATE UNIQUE INDEX uq_payments_one_active_per_payer
    ON payments (payer_id) WHERE status IN ('PENDING_OTP', 'PROCESSING');

CREATE TABLE otps (
    id         BIGSERIAL PRIMARY KEY,
    payment_id UUID        NOT NULL REFERENCES payments(id),
    code_hash  CHAR(64)    NOT NULL,              -- HMAC-SHA256 của mã, không lưu mã gốc
    status     VARCHAR(10) NOT NULL CHECK (status IN ('ACTIVE', 'USED', 'EXPIRED', 'REVOKED')),
    attempts   INTEGER     NOT NULL DEFAULT 0,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    used_at    TIMESTAMPTZ
);
-- Hai OTP đang hiệu lực không được trùng mã, kể cả khi thuộc hai giao dịch khác nhau.
CREATE UNIQUE INDEX uq_otps_active_code ON otps (code_hash) WHERE status = 'ACTIVE';
-- Mỗi giao dịch chỉ có một OTP đang hiệu lực.
CREATE UNIQUE INDEX uq_otps_active_payment ON otps (payment_id) WHERE status = 'ACTIVE';
