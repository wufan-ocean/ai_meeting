import enum

from sqlalchemy import Column, String, Integer, DateTime, Text, Enum as SQLEnum, ForeignKey, func
from sqlalchemy import text as sql_text
from sqlalchemy.orm import relationship

from app.database import Base


class MinutesStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class MeetingMinutes(Base):
    __tablename__ = "meeting_minutes"

    id = Column(String(64), primary_key=True, comment="纪要ID，格式：min_xxx")
    transcription_id = Column(String(64), ForeignKey("transcriptions.id"), nullable=False, comment="来源转写ID")
    file_id = Column(String(64), ForeignKey("audio_files.id"), nullable=False, comment="来源音频文件ID")
    meeting_title = Column(String(200), nullable=True, comment="会议标题")
    meeting_date = Column(DateTime, nullable=True, comment="会议时间")
    llm_model = Column(String(100), nullable=False, comment="生成使用的LLM模型")
    llm_provider = Column(String(50), nullable=False, comment="LLM提供商")
    job_id = Column(String(64), nullable=True, comment="关联的异步任务ID")
    status = Column(
        SQLEnum(MinutesStatus),
        nullable=False,
        default=MinutesStatus.pending,
        comment="状态",
    )
    error_message = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    completed_at = Column(DateTime, nullable=True)
    last_edited_at = Column(DateTime, nullable=True)
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    transcription = relationship("Transcription", back_populates="meeting_minutes")
    audio_file = relationship("AudioFile", back_populates="meeting_minutes")
    owner = relationship("User", back_populates="meeting_minutes")
    sections = relationship("MinutesSection", back_populates="minutes", order_by="MinutesSection.sort_order")
    tasks = relationship("Task", back_populates="minutes")


class MinutesSection(Base):
    __tablename__ = "minutes_sections"

    id = Column(String(64), primary_key=True, comment="分段ID，格式：sec_xxx")
    minutes_id = Column(String(64), ForeignKey("meeting_minutes.id"), nullable=False)
    title = Column(String(200), nullable=False, comment="分段标题（固定格式）")
    content = Column(Text, nullable=True, comment="分段内容，可编辑覆盖")
    sort_order = Column(Integer, default=0, nullable=False, comment="展示顺序")
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    minutes = relationship("MeetingMinutes", back_populates="sections")
