import os
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, Query, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.main import get_current_user
from app.models import User, AudioFile
from app.routers.invitation_codes import validate_invitation_code, consume_invitation_code
from app.utils.response import success, success_list, error, file_not_found, no_permission, unsupported_format, file_too_large

router = APIRouter()
settings = get_settings()

ALLOWED_FORMATS = {"mp3", "wav", "m4a", "ogg", "flac", "aac", "opus", "amr", "wma"}
MAX_FILE_SIZE = 1024 * 1024 * 1024  # 1GB


@router.post(
    "/audio",
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "文件上传成功",
                        "data": {
                            "file_id": "file_abc123def456",
                            "original_name": "meeting.wav",
                            "storage_path": "/uploads/audio/2026/05/file_abc123def456.wav",
                            "file_size": 1048576,
                            "duration_seconds": None,
                            "format": "wav",
                            "meeting_title": "产品评审会",
                            "meeting_date": "2026-05-07T10:00:00+08:00",
                            "owner_id": 1,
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
async def upload_audio(
    file: UploadFile = File(...),
    meeting_title: str = Form(...),
    meeting_date: Optional[datetime] = Form(None),
    description: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if file.size and file.size > MAX_FILE_SIZE:
        return file_too_large()

    ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_FORMATS:
        return unsupported_format()

    file_id = f"file_{uuid.uuid4().hex[:12]}"
    storage_dir = os.path.join(settings.storage_audio_path, datetime.now().strftime("%Y/%m"))
    os.makedirs(storage_dir, exist_ok=True)
    storage_path = os.path.join(storage_dir, f"{file_id}.{ext}")

    with open(storage_path, "wb") as f:
        content = await file.read()
        f.write(content)

    file_size = len(content)

    audio_file = AudioFile(
        id=file_id,
        original_name=file.filename,
        storage_path=storage_path,
        file_size=file_size,
        format=ext,
        meeting_title=meeting_title,
        meeting_date=meeting_date,
        description=description,
        owner_id=current_user.id,
    )
    db.add(audio_file)
    db.commit()
    db.refresh(audio_file)

    return success(
        data={
            "file_id": audio_file.id,
            "original_name": audio_file.original_name,
            "storage_path": audio_file.storage_path,
            "file_size": audio_file.file_size,
            "duration_seconds": audio_file.duration_seconds,
            "format": audio_file.format,
            "meeting_title": audio_file.meeting_title,
            "meeting_date": audio_file.meeting_date.isoformat() if audio_file.meeting_date else None,
            "owner_id": audio_file.owner_id,
            "created_at": audio_file.created_at.isoformat() if audio_file.created_at else None,
        },
        message="文件上传成功",
        code=200,
    )


@router.post(
    "/audio/invite",
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "文件上传成功",
                        "data": {
                            "file_id": "file_abc123def456",
                            "original_name": "meeting.wav",
                            "storage_path": "/uploads/audio/2026/05/file_abc123def456.wav",
                            "file_size": 1048576,
                            "duration_seconds": None,
                            "format": "wav",
                            "meeting_title": "产品评审会",
                            "meeting_date": "2026-05-07T10:00:00+08:00",
                            "owner_id": 1,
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
async def upload_audio_invite(
    invitation_code: str = Form(...),
    file: UploadFile = File(...),
    meeting_title: str = Form(...),
    meeting_date: Optional[datetime] = Form(None),
    description: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    inv = validate_invitation_code(db, invitation_code)
    if not inv:
        return error(401001, "邀请码无效或已过期")

    if file.size and file.size > MAX_FILE_SIZE:
        return file_too_large()

    ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_FORMATS:
        return unsupported_format()

    file_id = f"file_{uuid.uuid4().hex[:12]}"
    storage_dir = os.path.join(settings.storage_audio_path, datetime.now().strftime("%Y/%m"))
    os.makedirs(storage_dir, exist_ok=True)
    storage_path = os.path.join(storage_dir, f"{file_id}.{ext}")

    with open(storage_path, "wb") as f:
        content = await file.read()
        f.write(content)

    file_size = len(content)

    audio_file = AudioFile(
        id=file_id,
        original_name=file.filename,
        storage_path=storage_path,
        file_size=file_size,
        format=ext,
        meeting_title=meeting_title,
        meeting_date=meeting_date,
        description=description,
        owner_id=inv.creator_id,
    )
    db.add(audio_file)
    consume_invitation_code(db, inv)
    db.refresh(audio_file)

    return success(
        data={
            "file_id": audio_file.id,
            "original_name": audio_file.original_name,
            "storage_path": audio_file.storage_path,
            "file_size": audio_file.file_size,
            "duration_seconds": audio_file.duration_seconds,
            "format": audio_file.format,
            "meeting_title": audio_file.meeting_title,
            "meeting_date": audio_file.meeting_date.isoformat() if audio_file.meeting_date else None,
            "owner_id": audio_file.owner_id,
            "created_at": audio_file.created_at.isoformat() if audio_file.created_at else None,
        },
        message="文件上传成功",
        code=200,
    )


@router.get(
    "/audio",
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
                                    "file_id": "file_abc123def456",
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
                }
            }
        }
    },
)
def list_audio_files(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(AudioFile).filter(AudioFile.owner_id == current_user.id)
    if keyword:
        query = query.filter(AudioFile.meeting_title.contains(keyword))
    if start_date:
        query = query.filter(AudioFile.meeting_date >= start_date)
    if end_date:
        query = query.filter(AudioFile.meeting_date <= end_date)

    total = query.count()
    files = query.order_by(AudioFile.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for f in files:
        items.append({
            "file_id": f.id,
            "original_name": f.original_name,
            "file_size": f.file_size,
            "duration_seconds": f.duration_seconds,
            "meeting_title": f.meeting_title,
            "meeting_date": f.meeting_date.isoformat() if f.meeting_date else None,
            "transcription_status": f.transcription.status.value if f.transcription else None,
            "created_at": f.created_at.isoformat() if f.created_at else None,
        })

    return success_list(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/audio/{file_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "file_id": "file_abc123def456",
                            "original_name": "meeting.wav",
                            "storage_path": "/uploads/audio/2026/05/file_abc123def456.wav",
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
                }
            }
        }
    },
)
def get_audio_file(
    file_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    audio_file = db.query(AudioFile).filter(AudioFile.id == file_id).first()
    if not audio_file:
        return file_not_found()

    if audio_file.owner_id != current_user.id and current_user.role.value != "admin":
        return no_permission()

    transcription_id = None
    transcription_status = None
    minutes_id = None

    if audio_file.transcription:
        transcription_id = audio_file.transcription.id
        transcription_status = audio_file.transcription.status.value
    if audio_file.meeting_minutes:
        minutes_id = audio_file.meeting_minutes.id

    return success(
        data={
            "file_id": audio_file.id,
            "original_name": audio_file.original_name,
            "storage_path": audio_file.storage_path,
            "file_size": audio_file.file_size,
            "duration_seconds": audio_file.duration_seconds,
            "format": audio_file.format,
            "meeting_title": audio_file.meeting_title,
            "meeting_date": audio_file.meeting_date.isoformat() if audio_file.meeting_date else None,
            "owner_id": audio_file.owner_id,
            "transcription_status": transcription_status,
            "transcription_id": transcription_id,
            "minutes_id": minutes_id,
            "created_at": audio_file.created_at.isoformat() if audio_file.created_at else None,
        },
        message="success",
        code=200,
    )


@router.delete(
    "/audio/{file_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "文件已删除",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_audio_file(
    file_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    audio_file = db.query(AudioFile).filter(AudioFile.id == file_id).first()
    if not audio_file:
        return file_not_found()

    if audio_file.owner_id != current_user.id and current_user.role.value != "admin":
        return no_permission()

    if audio_file.storage_path and os.path.exists(audio_file.storage_path):
        os.remove(audio_file.storage_path)

    db.delete(audio_file)
    db.commit()
    return success(data=None, message="文件已删除", code=200)