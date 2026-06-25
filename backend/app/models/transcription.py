import enum

from sqlalchemy import Column, String, Integer, Float, Text, DateTime, Enum as SQLEnum, ForeignKey, func
from sqlalchemy import text as sql_text
from sqlalchemy.orm import relationship

from app.database import Base
from sqlalchemy.dialects.mysql import MEDIUMTEXT


class TranscriptionStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(String(64), primary_key=True, comment="转写ID，格式：trans_xxx")
    file_id = Column(String(64), ForeignKey("audio_files.id"), nullable=False, comment="音频文件ID")
    job_id = Column(String(64), nullable=True, comment="关联的异步任务ID")
    status = Column(
        SQLEnum(TranscriptionStatus),
        nullable=False,
        default=TranscriptionStatus.pending,
        comment="状态",
    )
    progress = Column(Integer, nullable=False, default=0, comment="进度0-100")
    enable_speaker_diarization = Column(Integer, default=1, nullable=False)
    language = Column(String(20), nullable=False, default="autodialect", comment="识别语言")
    full_text = Column(Text().with_variant(MEDIUMTEXT, 'mysql'), nullable=True, comment="完整转写文本")
    xunfei_task_id = Column(String(200), nullable=True, comment="讯飞平台任务ID")
    engine = Column(String(20), nullable=False, default="xunfei", comment="引擎类型: xunfei / local")
    feature_ids = Column(Text, nullable=True, comment="声纹特征ID列表(JSON数组)")
    error_message = Column(Text, nullable=True, comment="失败原因")
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    audio_file = relationship("AudioFile", back_populates="transcription")
    owner = relationship("User", back_populates="transcriptions")
    segments = relationship("TranscriptionSegment", back_populates="transcription", order_by="TranscriptionSegment.time_start")
    meeting_minutes = relationship("MeetingMinutes", back_populates="transcription", uselist=False)


class TranscriptionSegment(Base):
    __tablename__ = "transcription_segments"

    id = Column(String(64), primary_key=True, comment="片段ID，格式：seg_xxx")
    transcription_id = Column(String(64), ForeignKey("transcriptions.id"), nullable=False)
    speaker_label = Column(String(100), nullable=True, comment="说话人标识")
    speaker_name = Column(String(100), nullable=True, comment="说话人姓名（声纹匹配后填充）")
    matched_voiceprint_id = Column(String(64), nullable=True, comment="匹配的声纹ID")
    time_start = Column(Float, nullable=False, comment="片段起始秒数")
    time_end = Column(Float, nullable=False, comment="片段结束秒数")
    text = Column(Text, nullable=False, comment="转写文本")
    confidence = Column(Float, nullable=True, comment="识别置信度")
    sort_order = Column(Integer, default=0, nullable=False, comment="排序")
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    transcription = relationship("Transcription", back_populates="segments")
