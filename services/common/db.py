from sqlalchemy import Engine, create_engine

from .config import get_settings


def make_engine(service: str) -> Engine:
    # READ COMMITTED là mặc định của PostgreSQL; chỗ nào cần chặn ghi đè thì
    # dùng SELECT ... FOR UPDATE hoặc UPDATE có điều kiện, không nâng mức cô lập toàn cục.
    return create_engine(
        get_settings().database_url(service),
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
    )
