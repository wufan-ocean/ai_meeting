from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, func
from sqlalchemy import text as sql_text

from app.database import Base


class AppVersion(Base):
    __tablename__ = "app_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version = Column(String(20), unique=True, nullable=False, comment="版本号")
    download_url = Column(String(500), nullable=False, comment="下载地址")
    changelog = Column(Text, nullable=True, comment="更新日志")
    platform = Column(String(20), nullable=False, default="windows", comment="平台")
    is_active = Column(Boolean, nullable=False, default=True, comment="是否当前有效版本")
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )
