from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import get_current_user, get_current_admin
from app.models import User, UserRole
from app.schemas.user import UserCreate, UserUpdate
from app.utils.response import success, success_list, error, user_not_found, no_permission, user_conflict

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
                        "message": "用户创建成功",
                        "data": {
                            "id": 2,
                            "username": "testuser",
                            "display_name": "测试用户",
                            "role": "member",
                            "email": "test@example.com",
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
def create_user(
    request: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    existing = db.query(User).filter(User.username == request.username).first()
    if existing:
        return user_conflict()

    user = User(
        username=request.username,
        password=request.password,
        display_name=request.display_name,
        role=UserRole(request.role),
        email=request.email,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return success(
        data={
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "role": user.role.value,
            "email": user.email,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        },
        message="用户创建成功",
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
                }
            }
        }
    },
)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    query = db.query(User)
    if keyword:
        query = query.filter(
            or_(
                User.username.contains(keyword),
                User.display_name.contains(keyword),
            )
        )
    total = query.count()
    users = query.offset((page - 1) * page_size).limit(page_size).all()
    items = [
        {
            "id": u.id,
            "username": u.username,
            "display_name": u.display_name,
            "role": u.role.value,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]
    return success_list(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/me",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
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
                }
            }
        }
    },
)
def get_me(current_user: User = Depends(get_current_user)):
    return success(
        data={
            "id": current_user.id,
            "username": current_user.username,
            "display_name": current_user.display_name,
            "role": current_user.role.value,
            "email": current_user.email,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        message="success",
        code=200,
    )


@router.patch(
    "/{user_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "用户信息已更新",
                        "data": {
                            "id": 1,
                            "username": "admin",
                            "display_name": "新名称",
                            "email": "newemail@example.com"
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def update_user(
    user_id: int,
    request: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return user_not_found()

    if current_user.role != UserRole.admin and current_user.id != user_id:
        return no_permission()

    if request.display_name is not None:
        user.display_name = request.display_name
    if request.email is not None:
        user.email = request.email
    if request.password is not None:
        user.password = request.password

    db.commit()
    return success(
        data={
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "email": user.email,
        },
        message="用户信息已更新",
        code=200,
    )


@router.delete(
    "/{user_id}",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "用户已删除",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return user_not_found()

    db.delete(user)
    db.commit()
    return success(data=None, message="用户已删除", code=200)