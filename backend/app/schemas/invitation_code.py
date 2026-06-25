import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class InvitationCodeCreate(BaseModel):
    max_uses: Optional[int] = None
    expires_at: Optional[datetime] = None


class InvitationCodeResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "邀请码创建成功",
                    "data": {
                        "id": "inv_abc123def456",
                        "code": "ABCD1234EFGH5678",
                        "creator_id": 1,
                        "max_uses": 10,
                        "used_count": 0,
                        "expires_at": "2026-05-20T00:00:00+08:00",
                        "is_active": True,
                        "created_at": "2026-05-13T15:00:00+08:00"
                    },
                    "timestamp": "2026-05-13T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    id: str
    code: str
    creator_id: int
    max_uses: Optional[int] = None
    used_count: int
    expires_at: Optional[datetime] = None
    is_active: bool
    created_at: datetime


class InvitationCodeListItem(BaseModel):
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
                                "id": "inv_abc123def456",
                                "code": "ABCD1234EFGH5678",
                                "max_uses": 10,
                                "used_count": 3,
                                "expires_at": "2026-05-20T00:00:00+08:00",
                                "is_active": True,
                                "created_at": "2026-05-13T15:00:00+08:00"
                            }
                        ],
                        "total": 1,
                        "page": 1,
                        "page_size": 20,
                        "total_pages": 1
                    },
                    "timestamp": "2026-05-13T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    id: str
    code: str
    max_uses: Optional[int] = None
    used_count: int
    expires_at: Optional[datetime] = None
    is_active: bool
    created_at: datetime


class InvitationCodeValidateResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "邀请码有效",
                    "data": {
                        "is_valid": True,
                        "creator_id": 1,
                        "remaining_uses": 7
                    },
                    "timestamp": "2026-05-13T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    is_valid: bool
    creator_id: Optional[int] = None
    remaining_uses: Optional[int] = None