import enum

from sqlalchemy import Column, String, Integer, DateTime, Text, Enum as SQLEnum, ForeignKey, JSON, func
from sqlalchemy import text as sql_text
from sqlalchemy.orm import relationship

from app.database import Base


class JobType(str, enum.Enum):
    transcription = "transcription"
    minutes_generation = "minutes_generation"
    task_extraction = "task_extraction"


class JobStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Job(Base):
    __tablename__ = "jobs"

    id = Column(String(64), primary_key=True, comment="任务ID，格式：job_xxx")
    job_type = Column(SQLEnum(JobType), nullable=False, comment="任务类型")
    status = Column(SQLEnum(JobStatus), nullable=False, default=JobStatus.pending)
    progress = Column(Integer, default=0, nullable=False, comment="进度0-100")
    message = Column(String(500), nullable=True, comment="状态描述")
    related_id = Column(String(64), nullable=True, comment="关联业务对象ID")
    result = Column(JSON, nullable=True, comment="完成结果")
    error_message = Column(Text, nullable=True)
    estimated_seconds_remaining = Column(Integer, nullable=True, comment="预计剩余秒数")
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    owner = relationship("User", back_populates="jobs")
