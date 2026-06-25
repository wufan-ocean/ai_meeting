from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.main import get_current_user, create_access_token
from app.models import User
from app.schemas.auth import LoginRequest, RefreshRequest
from app.utils.response import success, error, auth_failed, token_invalid, no_permission, token_expired

router = APIRouter()
settings = get_settings()


@router.post(
    "/login",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                            "token_type": "Bearer",
                            "expires_in": 86400,
                            "user": {
                                "id": 1,
                                "username": "admin",
                                "role": "admin",
                                "display_name": "管理员"
                            }
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == request.username).first()
    if not user or user.password != request.password:
        return auth_failed()
    if not user.is_active:
        return error(403001, "用户已被禁用")

    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username, "role": user.role.value}
    )
    return success(
        data={
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": settings.jwt_expire_minutes * 60,
            "user": {
                "id": user.id,
                "username": user.username,
                "role": user.role.value,
                "display_name": user.display_name,
            }
        },
        message="success",
        code=200,
    )


@router.post(
    "/refresh",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "success",
                        "data": {
                            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                            "expires_in": 86400
                        },
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def refresh(request: RefreshRequest, db: Session = Depends(get_db)):
    from jose import jwt, JWTError

    try:
        payload = jwt.decode(
            request.access_token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_sub": False},
        )
        user_id_str = payload.get("sub")
        if user_id_str is None:
            return token_invalid()
    except JWTError:
        return token_invalid()

    try:
        user_id = int(user_id_str)
    except (TypeError, ValueError):
        return token_invalid()

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        return error(401001, "用户不存在或已禁用")

    new_token = create_access_token(
        data={"sub": str(user.id), "username": user.username, "role": user.role.value}
    )
    return success(
        data={
            "access_token": new_token,
            "expires_in": settings.jwt_expire_minutes * 60,
        },
        message="success",
        code=200,
    )


@router.post(
    "/logout",
    responses={
        200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "code": 200,
                        "message": "已退出登录",
                        "data": None,
                        "timestamp": "2026-05-07T15:54:25.531196+08:00",
                        "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                    }
                }
            }
        }
    },
)
def logout(current_user: User = Depends(get_current_user)):
    return success(data=None, message="已退出登录", code=200)