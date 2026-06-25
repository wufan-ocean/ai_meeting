from sqlalchemy import Column, Integer, String, BigInteger, DateTime, Text, ForeignKey, func
from sqlalchemy import text as sql_text
from sqlalchemy.orm import relationship

from app.database import Base


class AudioFile(Base):
    __tablename__ = "audio_files"

    id = Column(String(64), primary_key=True, comment="文件ID，格式：file_xxx")
    original_name = Column(String(255), nullable=False, comment="原始文件名")
    storage_path = Column(String(500), nullable=True, comment="服务器存储路径")
    file_size = Column(BigInteger, nullable=False, comment="文件大小（字节）")
    duration_seconds = Column(Integer, nullable=True, comment="音频时长（秒）")
    format = Column(String(20), nullable=True, comment="音频格式：mp3/wav/m4a等")
    meeting_title = Column(String(200), nullable=False, comment="会议标题")
    meeting_date = Column(DateTime, nullable=True, comment="会议时间")
    description = Column(Text, nullable=True, comment="备注")
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="上传用户ID")
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    owner = relationship("User", back_populates="audio_files")
    voiceprints = relationship("Voiceprint", back_populates="audio_file")
    transcription = relationship("Transcription", back_populates="audio_file", uselist=False)
    meeting_minutes = relationship("MeetingMinutes", back_populates="audio_file", uselist=False)
