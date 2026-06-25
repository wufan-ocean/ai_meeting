import enum

from sqlalchemy import Column, String, Integer, Date, DateTime, Text, Enum as SQLEnum, ForeignKey, JSON, func
from sqlalchemy import text as sql_text
from sqlalchemy.orm import relationship

from app.database import Base


class TaskPriority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskStatus(str, enum.Enum):
    pending = "pending"
    in_progress = "in_progress"
    done = "done"
    cancelled = "cancelled"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String(64), primary_key=True, comment="任务ID，格式：task_xxx")
    minutes_id = Column(String(64), ForeignKey("meeting_minutes.id"), nullable=False, comment="来源纪要ID")
    title = Column(String(500), nullable=False, comment="任务名称")
    description = Column(Text, nullable=True, comment="任务描述")
    assignee_name = Column(String(100), nullable=True, comment="执行负责人（RACI-R）")
    accountable = Column(String(100), nullable=True, comment="最终负责人（RACI-A）")
    informed = Column(JSON, nullable=True, comment="知会人员列表（RACI-I）")
    consulted = Column(JSON, nullable=True, comment="咨询人员列表（RACI-C）")
    department = Column(String(100), nullable=True, comment="所属部门")
    deliverable = Column(Text, nullable=True, comment="交付物描述")
    tags = Column(JSON, nullable=True, comment="标签列表")
    planned_start = Column(Date, nullable=True, comment="计划开始日期")
    due_date = Column(Date, nullable=True, comment="计划截止日期")
    priority = Column(SQLEnum(TaskPriority), nullable=False, default=TaskPriority.medium)
    status = Column(SQLEnum(TaskStatus), nullable=False, default=TaskStatus.pending)
    source_section = Column(String(200), nullable=True, comment="来源纪要分段标题")
    notes = Column(Text, nullable=True, comment="内部备注（不导出）")
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    minutes = relationship("MeetingMinutes", back_populates="tasks")
    owner = relationship("User", back_populates="tasks")
