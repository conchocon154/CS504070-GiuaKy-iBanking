-- notification_db: nhật ký email đã gửi (không lưu mã OTP)
CREATE TABLE notifications (
    id         BIGSERIAL PRIMARY KEY,
    kind       VARCHAR(20)  NOT NULL CHECK (kind IN ('OTP', 'PAYMENT_SUCCESS')),
    recipient  VARCHAR(255) NOT NULL,
    subject    VARCHAR(255) NOT NULL,
    payment_id UUID,
    status     VARCHAR(10)  NOT NULL CHECK (status IN ('SENT', 'FAILED', 'LOGGED')),
    error      TEXT,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);
