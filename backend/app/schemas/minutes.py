from datetime import datetime
from typing import Optional, List, Literal

from pydantic import BaseModel, ConfigDict


class MinutesCreate(BaseModel):
    transcription_id: str
    llm_model: str
    llm_provider: Literal["minimax", "deepseek"]
    custom_prompt: Optional[str] = None
    language: str = "zh_cn"


class MinutesSectionResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "section_id": "sec_abc123",
                    "title": "会议主题",
                    "content": "本次会议主要讨论产品迭代计划...",
                    "order": 1
                }
            ]
        }
    )

    section_id: str
    title: str
    content: Optional[str] = None
    order: int


class MinutesResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "minutes_id": "min_abc123def456",
                        "transcription_id": "tr_abc123def456",
                        "file_id": "audio_abc123def456",
                        "meeting_title": "产品评审会",
                        "meeting_date": "2026-05-07T10:00:00+08:00",
                        "status": "completed",
                        "llm_model": "deepseek-v4-pro",
                        "llm_provider": "deepseek",
                        "sections": [
                            {
                                "section_id": "sec_abc123",
                                "title": "会议主题",
                                "content": "本次会议主要讨论产品迭代计划...",
                                "order": 1
                            }
                        ],
                        "created_at": "2026-05-07T15:54:25.531196+08:00",
                        "completed_at": "2026-05-07T16:00:00.531196+08:00",
                        "last_edited_at": "2026-05-07T16:30:00.531196+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    minutes_id: str
    transcription_id: str
    file_id: str
    meeting_title: Optional[str] = None
    meeting_date: Optional[datetime] = None
    status: str
    llm_model: str
    llm_provider: str
    sections: Optional[List[MinutesSectionResponse]] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    last_edited_at: Optional[datetime] = None


class MinutesListItem(BaseModel):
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
                                "minutes_id": "min_abc123def456",
                                "meeting_title": "产品评审会",
                                "meeting_date": "2026-05-07T10:00:00+08:00",
                                "status": "completed",
                                "llm_model": "deepseek-v4-pro",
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

    minutes_id: str
    meeting_title: Optional[str] = None
    meeting_date: Optional[datetime] = None
    status: str
    llm_model: str
    created_at: datetime


class MinutesSectionUpdate(BaseModel):
    content: str


class MinutesSectionBatchUpdate(BaseModel):
    sections: List[dict]  # [{"section_id": "sec_xxx", "content": "..."}]
