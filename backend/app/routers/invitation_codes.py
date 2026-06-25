import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import get_current_user, get_current_admin
from app.models import User, InvitationCode
from app.schemas.invitation_code import InvitationCodeCreate, InvitationCodeResponse
from app.utils.response import success, success_list, error, no_permission

router = APIRouter()


def generate_code() -> str:
    import secrets
    return secrets.token_hex(3).upper()[:6]  # 6位邀请码


def validate_invitation_code(db: Session, code: str) -> Optional[InvitationCode]:
    inv = db.query(InvitationCode).filter(InvitationCode.code == code).first()
    if not inv:
        return None
    if not inv.is_valid:
        return None
    return inv


def consume_invitation_code(db: Session, inv: InvitationCode):
    inv.used_count += 1
    if inv.max_uses is not None and inv.used_count >= inv.max_uses:
        inv.is_active = False
    db.commit()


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
                }
            }
        }
    },
)
def create_invitation_code(
    request: InvitationCodeCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    code = generate_code()
    inv_id = f"inv_{uuid.uuid4().hex[:12]}"

    inv = InvitationCode(
        id=inv_id,
        code=code,
        creator_id=admin.id,
        max_uses=request.max_uses,
        used_count=0,
        expires_at=request.expires_at,
        is_active=True,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)

    return success(
        data={
            "id": inv.id,
            "code": inv.code,
            "creator_id": inv.creator_id,
            "max_uses": inv.max_uses,
            "used_count": inv.used_count,
            "expires_at": inv.expires_at.isoformat() if inv.expires_at else None,
            "is_active": inv.is_active,
            "created_at": inv.created_at.isoformat() if inv.created_at else None,
        },
        message="邀请码创建成功",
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
                }
            }
        }
    },
)
def list_invitation_codes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    query = db.query(InvitationCode).filter(InvitationCode.creator_id == admin.id)
    total = query.count()
    items_db = query.order_by(InvitationCode.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = [
        {
            "id": inv.id,
            "code": inv.code,
            "max_uses": inv.max_uses,
            "used_count": inv.used_count,
            "expires_at": inv.expires_at.isoformat() if inv.expires_at else None,
            "is_active": inv.is_active,
            "created_at": inv.created_at.isoformat() if inv.created_at else None,
        }
        for inv in items_db
    ]
    return success_list(items=items, total=total, page=page, page_size=page_size)


@router.delete(
    "/{inv_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "邀请码已删除",
                        "data": None,
                        "timestamp": "2026-05-13T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_invitation_code(
    inv_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    inv = db.query(InvitationCode).filter(InvitationCode.id == inv_id).first()
    if not inv:
        return error(404001, "邀请码不存在")

    if inv.creator_id != admin.id:
        return no_permission()

    db.delete(inv)
    db.commit()
    return success(data=None, message="邀请码已删除", code=200)