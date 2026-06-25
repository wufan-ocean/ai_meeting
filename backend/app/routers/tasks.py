import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import get_current_user
from app.models import User, Transcription, MeetingMinutes, MinutesStatus, MinutesSection, Task, TaskPriority, TaskStatus
from app.schemas.task import TaskGenerateRequest, TaskUpdate
from app.services.task_service import TaskService
from app.utils.response import success, success_list, error, minutes_not_found, no_permission, minutes_not_completed

router = APIRouter()


@router.post(
    "/generate",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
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
                }
            }
        }
    },
)
def generate_tasks(
    request: TaskGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    minutes = db.query(MeetingMinutes).filter(MeetingMinutes.id == request.minutes_id).first()
    if not minutes:
        return minutes_not_found()
    if minutes.owner_id != current_user.id:
        return no_permission()
    if minutes.status != MinutesStatus.completed:
        return minutes_not_completed()

    sections = db.query(MinutesSection).filter(
        MinutesSection.minutes_id == request.minutes_id
    ).order_by(MinutesSection.sort_order).all()

    transcription = db.query(Transcription).filter(
        Transcription.id == minutes.transcription_id
    ).first()

    sections_data = [
        {"title": s.title, "content": s.content or ""}
        for s in sections
    ]

    tasks_data = TaskService.extract_tasks_from_minutes(
        minutes_sections=sections_data,
        transcription_text=transcription.full_text or "" if transcription else "",
        llm_provider=request.llm_provider,
        llm_model=request.llm_model,
    )

    created_tasks = []
    for t_data in tasks_data:
        task_id = f"task_{uuid.uuid4().hex[:12]}"
        task = Task(
            id=task_id,
            minutes_id=request.minutes_id,
            title=t_data.get("title"),
            description=t_data.get("description"),
            assignee_name=t_data.get("assignee_name"),
            accountable=t_data.get("accountable"),
            informed=t_data.get("informed"),
            consulted=t_data.get("consulted"),
            department=t_data.get("department"),
            deliverable=t_data.get("deliverable"),
            tags=t_data.get("tags"),
            priority=TaskPriority(t_data.get("priority", "medium")),
            status=TaskStatus.pending,
            owner_id=current_user.id,
        )
        if t_data.get("due_date"):
            try:
                task.due_date = datetime.strptime(t_data["due_date"], "%Y-%m-%d").date()
            except ValueError:
                pass
        if t_data.get("planned_start"):
            try:
                task.planned_start = datetime.strptime(t_data["planned_start"], "%Y-%m-%d").date()
            except ValueError:
                pass
        db.add(task)
        created_tasks.append(task)

    db.commit()
    return success(
        data={
            "generated_count": len(created_tasks),
            "tasks": [
                {
                    "task_id": t.id,
                    "minutes_id": t.minutes_id,
                    "title": t.title,
                    "description": t.description,
                    "assignee_name": t.assignee_name,
                    "accountable": t.accountable,
                    "informed": t.informed,
                    "consulted": t.consulted,
                    "department": t.department,
                    "deliverable": t.deliverable,
                    "tags": t.tags,
                    "planned_start": t.planned_start.isoformat() if t.planned_start else None,
                    "due_date": t.due_date.isoformat() if t.due_date else None,
                    "priority": t.priority.value,
                    "status": t.status.value,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in created_tasks
            ]
        },
        message="待办任务生成成功",
        code=200,
    )


@router.get(
    "/",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "items": [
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
                            ],
                            "total": 1,
                            "page": 1,
                            "page_size": 20,
                            "total_pages": 1
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    minutes_id: str = None,
    status: str = None,
    assignee_name: str = None,
    priority: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Task).filter(Task.owner_id == current_user.id)
    if minutes_id:
        query = query.filter(Task.minutes_id == minutes_id)
    if status:
        query = query.filter(Task.status == status)
    if assignee_name:
        query = query.filter(Task.assignee_name.contains(assignee_name))
    if priority:
        query = query.filter(Task.priority == priority)

    total = query.count()
    items_db = query.order_by(Task.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for t in items_db:
        items.append({
            "task_id": t.id,
            "minutes_id": t.minutes_id,
            "title": t.title,
            "description": t.description,
            "assignee_name": t.assignee_name,
            "accountable": t.accountable,
            "informed": t.informed,
            "consulted": t.consulted,
            "department": t.department,
            "deliverable": t.deliverable,
            "tags": t.tags,
            "planned_start": t.planned_start.isoformat() if t.planned_start else None,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "priority": t.priority.value,
            "status": t.status.value,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        })

    return success_list(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/export",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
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
                }
            }
        }
    },
)
def export_tasks(
    minutes_id: str = None,
    format: str = Query("json", regex="^(json|csv)$"),
    status: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Task).filter(Task.owner_id == current_user.id)
    if minutes_id:
        query = query.filter(Task.minutes_id == minutes_id)
    if status:
        query = query.filter(Task.status == status)

    tasks = query.all()

    exported = []
    for t in tasks:
        meeting_title = t.minutes.meeting_title if t.minutes else ""
        desc_with_source = f"{t.description or ''}。来源会议：{meeting_title}。" if meeting_title else (t.description or "")

        exported.append({
            "task_name": t.title,
            "planned_start": t.planned_start.isoformat() if t.planned_start else None,
            "planned_end": t.due_date.isoformat() if t.due_date else None,
            "tags": t.tags,
            "description": desc_with_source,
            "accountable": t.accountable,
            "responsible": t.assignee_name,
            "department": t.department,
            "informed": t.informed or [],
            "consulted": t.consulted or [],
            "deliverable": t.deliverable,
        })

    return success(
        data={
            "export_format": format,
            "exported_at": datetime.now().isoformat(),
            "total": len(exported),
            "tasks": exported,
        },
        message="success",
        code=200,
    )


@router.get(
    "/{task_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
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
                            "deliverable": "需求文档v1.0",
                            "tags": None,
                            "planned_start": "2026-05-10",
                            "due_date": "2026-05-15",
                            "priority": "high",
                            "status": "pending",
                            "notes": None,
                            "created_at": "2026-05-07T15:54:25.531196+08:00",
                            "updated_at": "2026-05-07T16:00:00.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return error(404006, "任务不存在")
    if task.owner_id != current_user.id:
        return no_permission()

    return success(
        data={
            "task_id": task.id,
            "minutes_id": task.minutes_id,
            "title": task.title,
            "description": task.description,
            "assignee_name": task.assignee_name,
            "accountable": task.accountable,
            "informed": task.informed,
            "consulted": task.consulted,
            "department": task.department,
            "deliverable": task.deliverable,
            "tags": task.tags,
            "planned_start": task.planned_start.isoformat() if task.planned_start else None,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "priority": task.priority.value,
            "status": task.status.value,
            "notes": task.notes,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        },
        message="success",
        code=200,
    )


@router.patch(
    "/{task_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "任务已更新",
                        "data": {
                            "task_id": "task_abc123def456",
                            "status": "in_progress",
                            "updated_at": "2026-05-07T16:00:00.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def update_task(
    task_id: str,
    request: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return error(404006, "任务不存在")
    if task.owner_id != current_user.id:
        return no_permission()

    if request.title is not None:
        task.title = request.title
    if request.description is not None:
        task.description = request.description
    if request.assignee_name is not None:
        task.assignee_name = request.assignee_name
    if request.accountable is not None:
        task.accountable = request.accountable
    if request.informed is not None:
        task.informed = request.informed
    if request.consulted is not None:
        task.consulted = request.consulted
    if request.department is not None:
        task.department = request.department
    if request.deliverable is not None:
        task.deliverable = request.deliverable
    if request.tags is not None:
        task.tags = request.tags
    if request.planned_start is not None:
        task.planned_start = request.planned_start
    if request.due_date is not None:
        task.due_date = request.due_date
    if request.priority is not None:
        task.priority = TaskPriority(request.priority)
    if request.status is not None:
        task.status = TaskStatus(request.status)
    if request.notes is not None:
        task.notes = request.notes

    db.commit()
    return success(
        data={
            "task_id": task.id,
            "status": task.status.value,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        },
        message="任务已更新",
        code=200,
    )


@router.delete(
    "/{task_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "任务已删除",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return error(404006, "任务不存在")
    if task.owner_id != current_user.id:
        return no_permission()

    db.delete(task)
    db.commit()
    return success(data=None, message="任务已删除", code=200)