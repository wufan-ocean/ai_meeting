from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AudioFileUploadResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "file_id": "audio_abc123def456",
                        "original_name": "meeting.wav",
                        "storage_path": "/uploads/audio_abc123def456.wav",
                        "file_size": 1048576,
                        "duration_seconds": 3600,
                        "format": "wav",
                        "meeting_title": "产品评审会",
                        "meeting_date": "2026-05-07T10:00:00+08:00",
                        "owner_id": 1,
                        "created_at": "2026-05-07T15:54:25.531196+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    file_id: str
    original_name: str
    storage_path: str
    file_size: int
    duration_seconds: Optional[int] = None
    format: Optional[str] = None
    meeting_title: str
    meeting_date: Optional[datetime] = None
    owner_id: int
    created_at: datetime


class AudioFileListItem(BaseModel):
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
                                "file_id": "audio_abc123def456",
                                "original_name": "meeting.wav",
                                "file_size": 1048576,
                                "duration_seconds": 3600,
                                "meeting_title": "产品评审会",
                                "meeting_date": "2026-05-07T10:00:00+08:00",
                                "transcription_status": "completed",
                                "created_at": "2026-05-07T15:54:25.531196+08:00"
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

    file_id: str
    original_name: str
    file_size: int
    duration_seconds: Optional[int] = None
    meeting_title: str
    meeting_date: Optional[datetime] = None
    transcription_status: Optional[str] = None
    created_at: datetime


class AudioFileDetail(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "file_id": "audio_abc123def456",
                        "original_name": "meeting.wav",
                        "storage_path": "/uploads/audio_abc123def456.wav",
                        "file_size": 1048576,
                        "duration_seconds": 3600,
                        "format": "wav",
                        "meeting_title": "产品评审会",
                        "meeting_date": "2026-05-07T10:00:00+08:00",
                        "owner_id": 1,
                        "transcription_status": "completed",
                        "transcription_id": "tr_abc123def456",
                        "minutes_id": None,
                        "created_at": "2026-05-07T15:54:25.531196+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    file_id: str
    original_name: str
    storage_path: str
    file_size: int
    duration_seconds: Optional[int] = None
    format: Optional[str] = None
    meeting_title: str
    meeting_date: Optional[datetime] = None
    owner_id: int
    transcription_status: Optional[str] = None
    transcription_id: Optional[str] = None
    minutes_id: Optional[str] = None
    created_at: datetime
