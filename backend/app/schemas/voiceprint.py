from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class VoiceprintCreate(BaseModel):
    file_id: str
    speaker_name: str
    speaker_label: Optional[str] = None
    engine: str = "local"  # 引擎类型: xunfei / local
    time_start: Optional[float] = None
    time_end: Optional[float] = None


class VoiceprintUpdate(BaseModel):
    speaker_name: Optional[str] = None
    speaker_label: Optional[str] = None


class VoiceprintResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "voiceprint_id": "vp_abc123def456",
                        "speaker_name": "张三",
                        "speaker_label": "speaker_001",
                        "file_id": "audio_abc123def456",
                        "xunfei_feature_id": "xf_vp_xxx",
                        "engine": "xunfei",
                        "status": "active",
                        "created_at": "2026-05-07T15:54:25.531196+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    voiceprint_id: str
    speaker_name: str
    speaker_label: str
    file_id: str
    xunfei_feature_id: Optional[str] = None
    engine: Optional[str] = None
    status: str
    created_at: datetime


class VoiceprintListItem(BaseModel):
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
                                "voiceprint_id": "vp_abc123def456",
                                "speaker_name": "张三",
                                "speaker_label": "speaker_001",
                                "xunfei_feature_id": "xf_vp_xxx",
                                "engine": "xunfei",
                                "status": "active",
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

    voiceprint_id: str
    speaker_name: str
    speaker_label: str
    xunfei_feature_id: Optional[str] = None
    engine: Optional[str] = None
    status: str
    created_at: datetime
