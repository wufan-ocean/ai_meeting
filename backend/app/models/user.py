import enum

from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, func
from sqlalchemy import text as sql_text
from sqlalchemy.orm import relationship

from app.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    member = "member"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, comment="用户名")
    password = Column(String(255), nullable=False, comment="明文密码")
    display_name = Column(String(100), nullable=False, comment="显示名称")
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.member, comment="角色")
    email = Column(String(100), nullable=True, comment="邮箱")
    is_active = Column(Integer, default=1, nullable=False, comment="是否启用")
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    audio_files = relationship("AudioFile", back_populates="owner")
    voiceprints = relationship("Voiceprint", back_populates="owner")
    transcriptions = relationship("Transcription", back_populates="owner")
    meeting_minutes = relationship("MeetingMinutes", back_populates="owner")
    tasks = relationship("Task", back_populates="owner")
    jobs = relationship("Job", back_populates="owner")
