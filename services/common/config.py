from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    pg_host: str = "localhost"
    pg_port: int = 5432
    pg_user: str = "ibanking"
    pg_password: str = "ibanking"
    # Hậu tố tên database, bộ test đặt "_test" để không đụng dữ liệu demo.
    db_suffix: str = ""

    jwt_secret: str = "dev-jwt-secret"
    jwt_expire_minutes: int = 60
    internal_api_key: str = "dev-internal-key"
    otp_secret: str = "dev-otp-secret"
    otp_ttl_seconds: int = 300
    otp_max_attempts: int = 5
    otp_max_resends: int = 3

    # auto: gửi SMTP khi có SMTP_USER, ngược lại chỉ ghi log. smtp: luôn gửi (không đăng nhập
    # nếu thiếu SMTP_USER, dùng cho máy chủ mail thử nghiệm). log: không gửi.
    email_mode: str = "auto"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_starttls: bool = True
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "iBanking TDTU"
    smtp_from: str = ""

    seed_email: str = ""
    # demo: nhiều tài khoản, sinh viên, lịch sử giao dịch; minimal: bộ dữ liệu nhỏ cho test.
    seed_profile: str = "demo"

    identity_url: str = "http://127.0.0.1:8001"
    account_url: str = "http://127.0.0.1:8002"
    tuition_url: str = "http://127.0.0.1:8003"
    payment_url: str = "http://127.0.0.1:8004"
    notification_url: str = "http://127.0.0.1:8005"

    def database_url(self, name: str) -> str:
        return (
            f"postgresql+psycopg://{self.pg_user}:{self.pg_password}"
            f"@{self.pg_host}:{self.pg_port}/{name}_db{self.db_suffix}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
