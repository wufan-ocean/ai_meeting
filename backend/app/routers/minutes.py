import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import get_current_user
from app.models import User, Transcription, TranscriptionStatus, MeetingMinutes, MinutesSection, MinutesStatus
from app.schemas.minutes import MinutesCreate, MinutesSectionUpdate, MinutesSectionBatchUpdate
from app.services.minutes_service import MinutesService
from app.utils.response import success, success_list, error, transcription_not_found, no_permission, transcription_not_completed, llm_error

router = APIRouter()


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "纪要生成成功",
                        "data": {
                            "minutes_id": "min_abc123def456",
                            "transcription_id": "tr_abc123def456",
                            "job_id": "job_abc123def456",
                            "status": "completed",
                            "llm_model": "deepseek-v4-pro",
                            "llm_provider": "anthropic",
                            "created_at": "2026-05-07T15:54:25.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def create_minutes(
    request: MinutesCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transcription = db.query(Transcription).filter(Transcription.id == request.transcription_id).first()
    if not transcription:
        return transcription_not_found()
    if transcription.owner_id != current_user.id:
        return no_permission()
    if transcription.status != TranscriptionStatus.completed:
        return transcription_not_completed()

    minutes_id = f"min_{uuid.uuid4().hex[:12]}"
    job_id = f"job_{uuid.uuid4().hex[:12]}"

    minutes = MeetingMinutes(
        id=minutes_id,
        transcription_id=request.transcription_id,
        file_id=transcription.file_id,
        meeting_title=transcription.audio_file.meeting_title if transcription.audio_file else None,
        meeting_date=transcription.audio_file.meeting_date if transcription.audio_file else None,
        llm_model=request.llm_model,
        llm_provider=request.llm_provider,
        job_id=job_id,
        status=MinutesStatus.pending,
        owner_id=current_user.id,
    )
    db.add(minutes)
    db.commit()

    try:
        sections_data = MinutesService.generate_minutes(
            transcription_text=transcription.full_text or "",
            llm_provider=request.llm_provider,
            llm_model=request.llm_model,
            custom_prompt=request.custom_prompt,
            language=request.language,
        )

        for sec_data in sections_data:
            section = MinutesSection(
                id=f"sec_{uuid.uuid4().hex[:12]}",
                minutes_id=minutes_id,
                title=sec_data["title"],
                content=sec_data["content"],
                sort_order=sec_data["sort_order"],
            )
            db.add(section)

        minutes.status = MinutesStatus.completed
        minutes.completed_at = datetime.now()
        minutes.last_edited_at = datetime.now()
        db.commit()
        db.refresh(minutes)
    except Exception as e:
        minutes.status = MinutesStatus.failed
        minutes.error_message = str(e)
        db.commit()
        return llm_error()

    return success(
        data={
            "minutes_id": minutes_id,
            "transcription_id": request.transcription_id,
            "job_id": job_id,
            "status": "completed",
            "llm_model": request.llm_model,
            "llm_provider": request.llm_provider,
            "created_at": minutes.created_at.isoformat() if minutes.created_at else None,
        },
        message="纪要生成成功",
        code=200,
    )


@router.get(
    "/{minutes_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "minutes_id": "min_abc123def456",
                            "transcription_id": "tr_abc123def456",
                            "file_id": "file_abc123def456",
                            "meeting_title": "产品评审会",
                            "meeting_date": "2026-05-07T10:00:00+08:00",
                            "status": "completed",
                            "llm_model": "deepseek-v4-pro",
                            "llm_provider": "anthropic",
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
                }
            }
        }
    },
)
def get_minutes(
    minutes_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    minutes = db.query(MeetingMinutes).filter(MeetingMinutes.id == minutes_id).first()
    if not minutes:
        return error(404005, "纪要不存在")
    if minutes.owner_id != current_user.id:
        return no_permission()

    sections = db.query(MinutesSection).filter(
        MinutesSection.minutes_id == minutes_id
    ).order_by(MinutesSection.sort_order).all()

    return success(
        data={
            "minutes_id": minutes.id,
            "transcription_id": minutes.transcription_id,
            "file_id": minutes.file_id,
            "meeting_title": minutes.meeting_title,
            "meeting_date": minutes.meeting_date.isoformat() if minutes.meeting_date else None,
            "status": minutes.status.value,
            "llm_model": minutes.llm_model,
            "llm_provider": minutes.llm_provider,
            "sections": [
                {
                    "section_id": s.id,
                    "title": s.title,
                    "order": s.sort_order,
                    "content": s.content,
                }
                for s in sections
            ],
            "created_at": minutes.created_at.isoformat() if minutes.created_at else None,
            "completed_at": minutes.completed_at.isoformat() if minutes.completed_at else None,
            "last_edited_at": minutes.last_edited_at.isoformat() if minutes.last_edited_at else None,
        },
        message="success",
        code=200,
    )


@router.patch(
    "/{minutes_id}/sections/{section_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "分段内容已保存",
                        "data": {
                            "section_id": "sec_abc123",
                            "title": "会议主题",
                            "content": "本次会议主要讨论产品迭代计划，包括Q2季度的功能优先级...",
                            "updated_at": "2026-05-07T16:30:00.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def update_section(
    minutes_id: str,
    section_id: str,
    request: MinutesSectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    minutes = db.query(MeetingMinutes).filter(MeetingMinutes.id == minutes_id).first()
    if not minutes:
        return error(404005, "纪要不存在")
    if minutes.owner_id != current_user.id:
        return no_permission()

    section = db.query(MinutesSection).filter(
        MinutesSection.id == section_id,
        MinutesSection.minutes_id == minutes_id,
    ).first()
    if not section:
        return error(404005, "分段不存在")

    section.content = request.content
    minutes.last_edited_at = datetime.now()
    db.commit()

    return success(
        data={
            "section_id": section.id,
            "title": section.title,
            "content": section.content,
            "updated_at": section.updated_at.isoformat() if section.updated_at else None,
        },
        message="分段内容已保存",
        code=200,
    )


@router.put(
    "/{minutes_id}/sections",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "纪要已全量保存",
                        "data": {
                            "minutes_id": "min_abc123def456",
                            "updated_sections": ["sec_abc123", "sec_def456"],
                            "updated_at": "2026-05-07T16:30:00.531196+08:00"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def batch_update_sections(
    minutes_id: str,
    request: MinutesSectionBatchUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    minutes = db.query(MeetingMinutes).filter(MeetingMinutes.id == minutes_id).first()
    if not minutes:
        return error(404005, "纪要不存在")
    if minutes.owner_id != current_user.id:
        return no_permission()

    updated_ids = []
    for item in request.sections:
        section = db.query(MinutesSection).filter(
            MinutesSection.id == item["section_id"],
            MinutesSection.minutes_id == minutes_id,
        ).first()
        if section:
            section.content = item["content"]
            updated_ids.append(section.id)

    minutes.last_edited_at = datetime.now()
    db.commit()
    return success(
        data={
            "minutes_id": minutes_id,
            "updated_sections": updated_ids,
            "updated_at": minutes.last_edited_at.isoformat() if minutes.last_edited_at else None,
        },
        message="纪要已全量保存",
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
                }
            }
        }
    },
)
def list_minutes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str = None,
    keyword: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(MeetingMinutes).filter(MeetingMinutes.owner_id == current_user.id)
    if status:
        query = query.filter(MeetingMinutes.status == status)
    if keyword:
        query = query.filter(MeetingMinutes.meeting_title.contains(keyword))

    total = query.count()
    items_db = query.order_by(MeetingMinutes.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = [
        {
            "minutes_id": m.id,
            "meeting_title": m.meeting_title,
            "meeting_date": m.meeting_date.isoformat() if m.meeting_date else None,
            "status": m.status.value,
            "llm_model": m.llm_model,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in items_db
    ]
    return success_list(items=items, total=total, page=page, page_size=page_size)


@router.delete(
    "/{minutes_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "纪要已删除",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_minutes(
    minutes_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    minutes = db.query(MeetingMinutes).filter(MeetingMinutes.id == minutes_id).first()
    if not minutes:
        return error(404005, "纪要不存在")
    if minutes.owner_id != current_user.id:
        return no_permission()

    from app.models import Task
    db.query(Task).filter(Task.minutes_id == minutes_id).delete()
    db.query(MinutesSection).filter(MinutesSection.minutes_id == minutes_id).delete()
    db.delete(minutes)
    db.commit()
    return success(data=None, message="纪要已删除", code=200)