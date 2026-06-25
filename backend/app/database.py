from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.debug,
    connect_args={"charset": "utf8mb4"},
)


@event.listens_for(engine, "connect")
def _set_utf8mb4(dbapi_connection, connection_record):
    """强制每个连接使用 utf8mb4，确保 4 字节字符可用"""
    cursor = dbapi_connection.cursor()
    cursor.execute("SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci")
    cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db():
    """启动时调用，创建所有表"""
    # 导入所有 model 以确保 Base.metadata 收集到所有表
    from app.models import audio_file, invitation_code, job, meeting_minutes, task, transcription, user, voiceprint, app_version  # noqa: F401
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
