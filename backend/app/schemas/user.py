from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    username: str
    password: str
    display_name: str
    role: str  # admin / member
    email: Optional[str] = None


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None


class UserResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "id": 1,
                        "username": "admin",
                        "display_name": "管理员",
                        "role": "admin",
                        "email": "admin@example.com",
                        "created_at": "2026-05-07T10:00:00+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    id: int
    username: str
    display_name: str
    role: str
    email: Optional[str] = None
    created_at: datetime


class UserListItem(BaseModel):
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
                                "id": 1,
                                "username": "admin",
                                "display_name": "管理员",
                                "role": "admin",
                                "created_at": "2026-05-07T10:00:00+08:00"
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

    id: int
    username: str
    display_name: str
    role: str
    created_at: datetime


class CurrentUserResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "id": 1,
                        "username": "admin",
                        "display_name": "管理员",
                        "role": "admin",
                        "email": "admin@example.com",
                        "created_at": "2026-05-07T10:00:00+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    id: int
    username: str
    display_name: str
    role: str
    email: Optional[str] = None
    created_at: datetime
