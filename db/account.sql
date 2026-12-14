-- account_db: số dư và sổ cái biến động số dư
CREATE TABLE accounts (
    user_id        INTEGER PRIMARY KEY,          -- trùng users.id bên identity_db
    account_number VARCHAR(20) NOT NULL UNIQUE,
    balance        BIGINT      NOT NULL CHECK (balance >= 0),  -- VND
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Mỗi giao dịch thanh toán chỉ có tối đa một bút toán DEBIT và một REFUND.
-- Ràng buộc UNIQUE này làm cho debit/refund lặp lại (do retry) không trừ tiền hai lần.
CREATE TABLE account_entries (
    id            BIGSERIAL PRIMARY KEY,
    user_id       INTEGER     NOT NULL REFERENCES accounts(user_id),
    payment_id    UUID        NOT NULL,
    entry_type    VARCHAR(10) NOT NULL CHECK (entry_type IN ('DEBIT', 'REFUND')),
    amount        BIGINT      NOT NULL CHECK (amount > 0),
    balance_after BIGINT      NOT NULL,
    description   VARCHAR(255) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (payment_id, entry_type)
);
CREATE INDEX idx_entries_user ON account_entries (user_id, created_at DESC);
