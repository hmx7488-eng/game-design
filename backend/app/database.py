"""
SQLite 数据库连接 + 表创建
"""
from sqlmodel import SQLModel, create_engine, Session

from .config import settings

engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False},
)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
