from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import get_current_user
from app.models import User, Job
from app.utils.response import success, success_list, error, no_permission

router = APIRouter()


@router.get(
    "/{job_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "job_id": "job_abc123def456",
                            "job_type": "transcription",
                            "status": "completed",
                            "progress": 100,
                            "message": "转写完成",
                            "related_id": "tr_abc123def456",
                            "result": None,
                            "created_at": "2026-05-07T15:54:25.531196+08:00",
                            "updated_at": "2026-05-07T16:00:00.531196+08:00",
                            "completed_at": "2026-05-07T16:00:00.531196+08:00",
                            "estimated_seconds_remaining": None
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        return error(404005, "任务进度不存在")
    if job.owner_id != current_user.id:
        return no_permission()

    return success(
        data={
            "job_id": job.id,
            "job_type": job.job_type.value,
            "status": job.status.value,
            "progress": job.progress,
            "message": job.message,
            "related_id": job.related_id,
            "result": job.result,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "updated_at": job.updated_at.isoformat() if job.updated_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "estimated_seconds_remaining": job.estimated_seconds_remaining,
        },
        message="success",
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
                                    "job_id": "job_abc123def456",
                                    "job_type": "transcription",
                                    "status": "completed",
                                    "progress": 100,
                                    "message": "转写完成",
                                    "related_id": "tr_abc123def456",
                                    "created_at": "2026-05-07T15:54:25.531196+08:00"
                                }
                            ],
                            "total": 1
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def list_jobs(
    status: Optional[str] = Query(None),
    job_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Job).filter(Job.owner_id == current_user.id)
    if status:
        query = query.filter(Job.status == status)
    if job_type:
        query = query.filter(Job.job_type == job_type)

    jobs = query.order_by(Job.created_at.desc()).all()
    items = [
        {
            "job_id": j.id,
            "job_type": j.job_type.value,
            "status": j.status.value,
            "progress": j.progress,
            "message": j.message,
            "related_id": j.related_id,
            "created_at": j.created_at.isoformat() if j.created_at else None,
        }
        for j in jobs
    ]
    return success(
        data={
            "items": items,
            "total": len(items),
        },
        message="success",
        code=200,
    )


@router.delete(
    "/{job_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "任务进度已删除",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        return error(404005, "任务进度不存在")
    if job.owner_id != current_user.id:
        return no_permission()

    db.delete(job)
    db.commit()
    return success(data=None, message="任务进度已删除", code=200)