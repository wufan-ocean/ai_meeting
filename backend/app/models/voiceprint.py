import enum

from sqlalchemy import Column, String, Integer, DateTime, Text, Enum as SQLEnum, ForeignKey, func
from sqlalchemy import text as sql_text
from sqlalchemy.orm import relationship

from app.database import Base


class VoiceprintStatus(str, enum.Enum):
    pending = "pending"
    registered = "registered"
    failed = "failed"


class Voiceprint(Base):
    __tablename__ = "voiceprints"

    id = Column(String(64), primary_key=True, comment="声纹ID，格式：vp_xxx")
    speaker_name = Column(String(100), nullable=False, comment="说话人姓名")
    speaker_label = Column(String(100), nullable=False, comment="说话人标识符")
    file_id = Column(String(64), ForeignKey("audio_files.id"), nullable=False, comment="来源音频文件ID")
    xunfei_feature_id = Column(String(200), nullable=True, comment="讯飞平台返回的声纹特征ID")
    embedding = Column(Text, nullable=True, comment="本地声纹向量(JSON数组, 192维)")
    status = Column(
        SQLEnum(VoiceprintStatus),
        nullable=False,
        default=VoiceprintStatus.pending,
        comment="状态：pending/registered/failed",
    )
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="所属用户ID")
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )

    audio_file = relationship("AudioFile", back_populates="voiceprints")
    owner = relationship("User", back_populates="voiceprints")
