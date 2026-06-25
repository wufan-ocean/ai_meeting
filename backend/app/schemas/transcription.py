from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field


class TranscriptionCreate(BaseModel):
    file_id: str
    engine: str = "local"  # 引擎类型: xunfei / local
    enable_speaker_diarization: bool = True
    voiceprint_ids: Optional[List[str]] = None
    language: str = "autodialect"
    callback_url: Optional[str] = None


class TranscriptionExternalCreate(BaseModel):
    xunfei_order_id: str = Field(..., description="讯飞转写订单ID")
    original_name: str = Field(..., description="原始文件名")
    file_size: int = Field(..., description="文件大小（字节）")
    duration_seconds: Optional[int] = Field(None, description="音频时长（秒）")
    format: str = Field("wav", description="音频格式")
    meeting_title: str = Field(..., description="会议标题")
    meeting_date: Optional[datetime] = Field(None, description="会议日期")
    feature_ids: Optional[List[str]] = Field(None, description="声纹特征ID列表")
    language: str = Field("autodialect", description="识别语言")
    enable_speaker_diarization: bool = Field(True, description="是否启用说话人分离")


class TranscriptionSegment(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "segment_id": "seg_abc123",
                    "speaker_label": "speaker_001",
                    "speaker_name": "张三",
                    "matched_voiceprint_id": "vp_abc123def456",
                    "time_start": 0.0,
                    "time_end": 10.5,
                    "text": "好的，那我们开始今天的会议。",
                    "confidence": 0.95
                }
            ]
        }
    )

    segment_id: str
    speaker_label: Optional[str] = None
    speaker_name: Optional[str] = None
    matched_voiceprint_id: Optional[str] = None
    time_start: float
    time_end: float
    text: str
    confidence: Optional[float] = None


class TranscriptionResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "transcription_id": "tr_abc123def456",
                        "file_id": "audio_abc123def456",
                        "status": "completed",
                        "progress": 100,
                        "engine": "xunfei",
                        "job_id": "job_abc123",
                        "created_at": "2026-05-07T15:54:25.531196+08:00",
                        "updated_at": "2026-05-07T16:00:00.531196+08:00",
                        "segments": [
                            {
                                "segment_id": "seg_abc123",
                                "speaker_label": "speaker_001",
                                "speaker_name": "张三",
                                "time_start": 0.0,
                                "time_end": 10.5,
                                "text": "好的，那我们开始今天的会议。",
                                "confidence": 0.95
                            }
                        ],
                        "full_text": "好的，那我们开始今天的会议。...",
                        "duration_seconds": 3600,
                        "completed_at": "2026-05-07T16:00:00.531196+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    transcription_id: str
    file_id: str
    status: str
    progress: int
    engine: str = ""
    job_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    segments: Optional[List[TranscriptionSegment]] = None
    full_text: Optional[str] = None
    duration_seconds: Optional[int] = None
    completed_at: Optional[datetime] = None


class TranscriptionListItem(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "items": [
                            {
                                "transcription_id": "tr_abc123def456",
                                "file_id": "audio_abc123def456",
                                "meeting_title": "产品评审会",
                                "status": "completed",
                                "progress": 100,
                                "engine": "xunfei",
                                "created_at": "2026-05-07T15:54:25.531196+08:00",
                                "completed_at": "2026-05-07T16:00:00.531196+08:00"
                            }
                        ],
                        "total": 1,
                        "page": 1,
                        "page_size": 20,
                        "total_pages": 1
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    transcription_id: str
    file_id: str
    meeting_title: Optional[str] = None
    status: str
    progress: int
    engine: str = ""
    created_at: datetime
    completed_at: Optional[datetime] = None


class TranscriptionSegmentUpdate(BaseModel):
    text: Optional[str] = None
    speaker_name: Optional[str] = None
    speaker_label: Optional[str] = None
