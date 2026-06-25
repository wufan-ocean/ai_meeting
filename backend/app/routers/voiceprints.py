import json
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import get_current_user
from app.models import User, AudioFile, Voiceprint, VoiceprintStatus
from app.routers.invitation_codes import validate_invitation_code, consume_invitation_code
from app.schemas.voiceprint import VoiceprintCreate, VoiceprintUpdate
from app.services.voiceprint_service import VoiceprintService
from app.utils.response import success, success_list, error, file_not_found, no_permission, xunfei_api_error

router = APIRouter()


def _derive_engine(vp: Voiceprint) -> str:
    if vp.embedding:
        return "local"
    if vp.xunfei_feature_id:
        return "xunfei"
    return "unknown"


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
                        "message": "声纹注册成功",
                        "data": {
                            "voiceprint_id": "vp_abc123def456",
                            "speaker_name": "张三",
                            "speaker_label": "speaker_001",
                            "file_id": "file_abc123def456",
                            "xunfei_feature_id": "xf_vp_xxx",
                            "status": "registered",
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
def register_voiceprint(
    request: VoiceprintCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    audio_file = db.query(AudioFile).filter(AudioFile.id == request.file_id).first()
    if not audio_file:
        return file_not_found()

    if audio_file.owner_id != current_user.id:
        return no_permission()

    voiceprint_id = f"vp_{uuid.uuid4().hex[:12]}"
    speaker_label = request.speaker_label or f"speaker_{uuid.uuid4().hex[:6]}"

    voiceprint = Voiceprint(
        id=voiceprint_id,
        speaker_name=request.speaker_name,
        speaker_label=speaker_label,
        file_id=request.file_id,
        status=VoiceprintStatus.pending,
        owner_id=current_user.id,
    )
    db.add(voiceprint)
    db.commit()

    if request.engine == "local":
        try:
            from app.engines import init as engine_init, register_voiceprint as local_register
            engine_init()
            embedding = local_register(request.speaker_name, audio_file.storage_path)
            voiceprint.embedding = json.dumps(embedding)
            voiceprint.status = VoiceprintStatus.registered
            db.commit()
            db.refresh(voiceprint)
        except Exception as e:
            voiceprint.status = VoiceprintStatus.failed
            db.commit()
            return error(500001, f"本地声纹注册失败: {str(e)}")

        return success(
            data={
                "voiceprint_id": voiceprint.id,
                "speaker_name": voiceprint.speaker_name,
                "speaker_label": voiceprint.speaker_label,
                "file_id": voiceprint.file_id,
                "engine": "local",
                "status": voiceprint.status.value,
                "created_at": voiceprint.created_at.isoformat() if voiceprint.created_at else None,
            },
            message="本地声纹注册成功",
            code=200,
        )

    try:
        feature_id = VoiceprintService.register_voiceprint(
            audio_file_path=audio_file.storage_path,
            speaker_name=request.speaker_name,
            speaker_label=speaker_label,
            time_start=request.time_start,
            time_end=request.time_end,
        )
        voiceprint.xunfei_feature_id = feature_id
        voiceprint.status = VoiceprintStatus.registered
        db.commit()
        db.refresh(voiceprint)
    except Exception as e:
        voiceprint.status = VoiceprintStatus.failed
        db.commit()
        return error(500001, f"声纹注册失败: {str(e)}")

    return success(
        data={
            "voiceprint_id": voiceprint.id,
            "speaker_name": voiceprint.speaker_name,
            "speaker_label": voiceprint.speaker_label,
            "file_id": voiceprint.file_id,
            "xunfei_feature_id": voiceprint.xunfei_feature_id,
            "engine": "xunfei",
            "status": voiceprint.status.value,
            "created_at": voiceprint.created_at.isoformat() if voiceprint.created_at else None,
        },
        message="声纹注册成功",
        code=200,
    )


@router.post(
    "/invite",
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "声纹注册成功",
                        "data": {
                            "voiceprint_id": "vp_abc123def456",
                            "speaker_name": "张三",
                            "speaker_label": "speaker_001",
                            "file_id": "file_abc123def456",
                            "xunfei_feature_id": "xf_vp_xxx",
                            "status": "registered",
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
def register_voiceprint_invite(
    invitation_code: str,
    file_id: str,
    speaker_name: str,
    speaker_label: str = None,
    engine: str = "local",
    time_start: float = None,
    time_end: float = None,
    db: Session = Depends(get_db),
):
    inv = validate_invitation_code(db, invitation_code)
    if not inv:
        return error(401001, "邀请码无效或已过期")

    audio_file = db.query(AudioFile).filter(AudioFile.id == file_id).first()
    if not audio_file:
        return file_not_found()

    voiceprint_id = f"vp_{uuid.uuid4().hex[:12]}"
    speaker_label = speaker_label or f"speaker_{uuid.uuid4().hex[:6]}"

    voiceprint = Voiceprint(
        id=voiceprint_id,
        speaker_name=speaker_name,
        speaker_label=speaker_label,
        file_id=file_id,
        status=VoiceprintStatus.pending,
        owner_id=inv.creator_id,
    )
    db.add(voiceprint)
    consume_invitation_code(db, inv)
    db.commit()

    if engine == "local":
        try:
            from app.engines import init as engine_init, register_voiceprint as local_register
            engine_init()
            embedding = local_register(speaker_name, audio_file.storage_path)
            voiceprint.embedding = json.dumps(embedding)
            voiceprint.status = VoiceprintStatus.registered
            db.commit()
            db.refresh(voiceprint)
        except Exception as e:
            voiceprint.status = VoiceprintStatus.failed
            db.commit()
            return error(500001, f"本地声纹注册失败: {str(e)}")

        return success(
            data={
                "voiceprint_id": voiceprint.id,
                "speaker_name": voiceprint.speaker_name,
                "speaker_label": voiceprint.speaker_label,
                "file_id": voiceprint.file_id,
                "engine": "local",
                "status": voiceprint.status.value,
                "created_at": voiceprint.created_at.isoformat() if voiceprint.created_at else None,
            },
            message="本地声纹注册成功",
            code=200,
        )

    try:
        feature_id = VoiceprintService.register_voiceprint(
            audio_file_path=audio_file.storage_path,
            speaker_name=speaker_name,
            speaker_label=speaker_label,
            time_start=time_start,
            time_end=time_end,
        )
        voiceprint.xunfei_feature_id = feature_id
        voiceprint.status = VoiceprintStatus.registered
        db.commit()
        db.refresh(voiceprint)
    except Exception as e:
        voiceprint.status = VoiceprintStatus.failed
        db.commit()
        return error(500001, f"声纹注册失败: {str(e)}")

    return success(
        data={
            "voiceprint_id": voiceprint.id,
            "speaker_name": voiceprint.speaker_name,
            "speaker_label": voiceprint.speaker_label,
            "file_id": voiceprint.file_id,
            "xunfei_feature_id": voiceprint.xunfei_feature_id,
            "engine": "xunfei",
            "status": voiceprint.status.value,
            "created_at": voiceprint.created_at.isoformat() if voiceprint.created_at else None,
        },
        message="声纹注册成功",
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
                                    "voiceprint_id": "vp_abc123def456",
                                    "speaker_name": "张三",
                                    "speaker_label": "speaker_001",
                                    "xunfei_feature_id": "xf_vp_xxx",
                                    "status": "registered",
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
def list_voiceprints(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    name_keyword: Optional[str] = Query(None, description="按说话人姓名模糊搜索"),
    label_keyword: Optional[str] = Query(None, description="按工号/label模糊搜索"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Voiceprint).filter(Voiceprint.owner_id == current_user.id)
    if name_keyword:
        query = query.filter(Voiceprint.speaker_name.contains(name_keyword))
    if label_keyword:
        query = query.filter(Voiceprint.speaker_label.contains(label_keyword))

    total = query.count()
    items_db = query.offset((page - 1) * page_size).limit(page_size).all()

    items = [
        {
            "voiceprint_id": v.id,
            "speaker_name": v.speaker_name,
            "speaker_label": v.speaker_label,
            "xunfei_feature_id": v.xunfei_feature_id,
            "engine": _derive_engine(v),
            "status": v.status.value,
            "created_at": v.created_at.isoformat() if v.created_at else None,
        }
        for v in items_db
    ]
    return success_list(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/{voiceprint_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "voiceprint_id": "vp_abc123def456",
                            "speaker_name": "张三",
                            "speaker_label": "speaker_001",
                            "file_id": "file_abc123def456",
                            "xunfei_feature_id": "xf_vp_xxx",
                            "status": "registered",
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
def get_voiceprint(
    voiceprint_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    voiceprint = db.query(Voiceprint).filter(Voiceprint.id == voiceprint_id).first()
    if not voiceprint:
        return error(404003, "声纹不存在")
    if voiceprint.owner_id != current_user.id:
        return no_permission()

    return success(
        data={
            "voiceprint_id": voiceprint.id,
            "speaker_name": voiceprint.speaker_name,
            "speaker_label": voiceprint.speaker_label,
            "file_id": voiceprint.file_id,
            "xunfei_feature_id": voiceprint.xunfei_feature_id,
            "engine": _derive_engine(voiceprint),
            "status": voiceprint.status.value,
            "created_at": voiceprint.created_at.isoformat() if voiceprint.created_at else None,
        },
        message="success",
        code=200,
    )


@router.patch(
    "/{voiceprint_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "声纹信息已更新",
                        "data": {
                            "voiceprint_id": "vp_abc123def456",
                            "speaker_name": "张三",
                            "speaker_label": "speaker_002"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def update_voiceprint(
    voiceprint_id: str,
    request: VoiceprintUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    voiceprint = db.query(Voiceprint).filter(Voiceprint.id == voiceprint_id).first()
    if not voiceprint:
        return error(404003, "声纹不存在")
    if voiceprint.owner_id != current_user.id:
        return no_permission()

    if request.speaker_name is not None:
        voiceprint.speaker_name = request.speaker_name
    if request.speaker_label is not None:
        voiceprint.speaker_label = request.speaker_label

    db.commit()
    return success(
        data={
            "voiceprint_id": voiceprint.id,
            "speaker_name": voiceprint.speaker_name,
            "speaker_label": voiceprint.speaker_label,
        },
        message="声纹信息已更新",
        code=200,
    )


@router.delete(
    "/{voiceprint_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "声纹已删除",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_voiceprint(
    voiceprint_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    voiceprint = db.query(Voiceprint).filter(Voiceprint.id == voiceprint_id).first()
    if not voiceprint:
        return error(404003, "声纹不存在")
    if voiceprint.owner_id != current_user.id:
        return no_permission()

    if voiceprint.xunfei_feature_id:
        try:
            VoiceprintService._call_xunfei_delete([voiceprint.xunfei_feature_id])
        except Exception:
            pass

    db.delete(voiceprint)
    db.commit()
    return success(data=None, message="声纹已删除", code=200)