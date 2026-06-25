from datetime import date, datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict


class TaskGenerateRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "minutes_id": "min_abc123def456",
                    "llm_provider": "deepseek",
                    "llm_model": "deepseek-v4-pro"
                }
            ]
        }
    )

    minutes_id: str
    llm_provider: str = "deepseek"
    llm_model: str = "deepseek-v4-pro"


class TaskResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "task_id": "task_abc123def456",
                        "minutes_id": "min_abc123def456",
                        "title": "完成需求文档",
                        "description": "根据会议讨论，完成产品需求文档的编写",
                        "assignee_name": "张三",
                        "accountable": "李四",
                        "informed": ["王五"],
                        "consulted": ["赵六"],
                        "department": None,
                        "deliverable": "需求文档v1.0，包含功能列表和优先级",
                        "tags": None,
                        "planned_start": "2026-05-10",
                        "due_date": "2026-05-15",
                        "priority": "high",
                        "status": "pending",
                        "created_at": "2026-05-07T15:54:25.531196+08:00"
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    task_id: str
    minutes_id: str
    title: str
    description: Optional[str] = None
    assignee_name: Optional[str] = None
    accountable: Optional[str] = None
    informed: Optional[List[str]] = None
    consulted: Optional[List[str]] = None
    department: Optional[str] = None
    deliverable: Optional[str] = None
    tags: Optional[List[str]] = None
    planned_start: Optional[date] = None
    due_date: Optional[date] = None
    priority: str
    status: str
    created_at: datetime


class TaskListItem(BaseModel):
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
                                "task_id": "task_abc123def456",
                                "minutes_id": "min_abc123def456",
                                "meeting_title": "产品评审会",
                                "title": "完成需求文档",
                                "description": "根据会议讨论，完成产品需求文档的编写",
                                "assignee_name": "张三",
                                "accountable": "李四",
                                "due_date": "2026-05-15",
                                "priority": "high",
                                "status": "pending",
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

    task_id: str
    minutes_id: str
    meeting_title: Optional[str] = None
    title: str
    description: Optional[str] = None
    assignee_name: Optional[str] = None
    accountable: Optional[str] = None
    due_date: Optional[date] = None
    priority: str
    status: str
    created_at: datetime


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee_name: Optional[str] = None
    accountable: Optional[str] = None
    informed: Optional[List[str]] = None
    consulted: Optional[List[str]] = None
    department: Optional[str] = None
    deliverable: Optional[str] = None
    tags: Optional[List[str]] = None
    planned_start: Optional[date] = None
    due_date: Optional[date] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class TaskGenerateResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "待办任务生成成功",
                    "data": {
                        "generated_count": 3,
                        "tasks": [
                            {
                                "task_id": "task_abc123def456",
                                "minutes_id": "min_abc123def456",
                                "title": "完成需求文档",
                                "description": "根据会议讨论，完成产品需求文档的编写",
                                "assignee_name": "张三",
                                "accountable": "李四",
                                "informed": ["王五"],
                                "consulted": ["赵六"],
                                "department": None,
                                "deliverable": "需求文档v1.0，包含功能列表和优先级",
                                "tags": None,
                                "planned_start": "2026-05-10",
                                "due_date": "2026-05-15",
                                "priority": "high",
                                "status": "pending",
                                "created_at": "2026-05-07T15:54:25.531196+08:00"
                            }
                        ]
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    generated_count: int
    tasks: List[TaskResponse]


class TaskExportResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "export_format": "json",
                        "exported_at": "2026-05-07T15:54:25.531196+08:00",
                        "total": 3,
                        "tasks": [
                            {
                                "task_name": "完成需求文档",
                                "planned_start": "2026-05-10",
                                "planned_end": "2026-05-15",
                                "tags": None,
                                "description": "根据会议讨论，完成产品需求文档的编写。来源会议：产品评审会。",
                                "accountable": "李四",
                                "responsible": "张三",
                                "department": None,
                                "informed": ["王五"],
                                "consulted": ["赵六"],
                                "deliverable": "需求文档v1.0"
                            }
                        ]
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    export_format: str
    exported_at: datetime
    total: int
    tasks: List[dict]
