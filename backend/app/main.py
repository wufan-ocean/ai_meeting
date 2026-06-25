import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.responses import JSONResponse
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db

settings = get_settings()
security = HTTPBearer(auto_error=False)


# JWT 验证依赖
class AuthException(Exception):
    """认证失败异常"""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    from app.models import User

    if credentials is None:
        raise AuthException(401001, "Token未提供")

    token = credentials.credentials
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_sub": False},
        )
        user_id: int = payload.get("sub")
        if user_id is None:
            raise AuthException(401003, "Token无效")
    except JWTError:
        raise AuthException(401002, "Token已过期或无效")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise AuthException(401001, "用户不存在")
    return user


def get_current_admin(current_user=Depends(get_current_user)):
    from app.models import UserRole

    if current_user.role != UserRole.admin:
        raise AuthException(403001, "需要管理员权限")
    return current_user


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


app = FastAPI(
    title="会议转写与AI纪要系统",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.on_event("startup")
def startup_event():
    """Startup: pre-load local ASR/voiceprint models, recover orphaned tasks."""
    import logging as _logging
    from app.utils.logger import set_default_level, get_system_logger

    settings = get_settings()
    level = getattr(_logging, settings.log_level.upper(), _logging.INFO)
    set_default_level(level)

    logger = get_system_logger()
    logger.info("Server starting | local_engine=%s | log_level=%s",
                settings.local_engine_enabled, settings.log_level)

    if settings.local_engine_enabled:
        logger.info("Loading local ASR + voiceprint engines (device=%s)...", settings.local_engine_device)
        from app.engines import init as engine_init
        engine_init(device=settings.local_engine_device, threshold=settings.local_engine_vp_threshold, ncpu=settings.local_engine_ncpu)
        logger.info("Local engines loaded.")

    # Recover orphaned local transcriptions (daemon threads don't survive restart)
    from app.database import SessionLocal
    from app.models import Transcription, TranscriptionStatus, Job, JobStatus
    db = SessionLocal()
    try:
        orphans = db.query(Transcription).filter(
            Transcription.status == TranscriptionStatus.processing,
            Transcription.engine == "local",
        ).all()
        if orphans:
            orphan_ids = [t.id for t in orphans]
            for t in orphans:
                t.status = TranscriptionStatus.failed
                t.error_message = "服务重启，转写中断"
                job = db.query(Job).filter(Job.id == t.job_id).first()
                if job:
                    job.status = JobStatus.failed
                    job.message = "服务重启，转写中断"
            db.commit()
            logger.warning("Orphan recovery: %d transcription(s) marked failed | ids=%s",
                           len(orphans), orphan_ids)
    finally:
        db.close()

    logger.info("Server startup complete.")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求日志中间件
from app.middleware.request_log import RequestLogMiddleware
from app.middleware.error_log import ErrorLogMiddleware

app.add_middleware(RequestLogMiddleware)
app.add_middleware(ErrorLogMiddleware)

# 注册路由
from app.routers import auth, users, files, voiceprints, transcriptions, minutes, tasks, jobs, invitation_codes, callbacks, app_versions

app.include_router(auth.router, prefix=f"{settings.api_v1_prefix}/auth", tags=["认证"])
app.include_router(users.router, prefix=f"{settings.api_v1_prefix}/users", tags=["用户"])
app.include_router(files.router, prefix=f"{settings.api_v1_prefix}/files", tags=["文件"])
app.include_router(voiceprints.router, prefix=f"{settings.api_v1_prefix}/voiceprints", tags=["声纹"])
app.include_router(transcriptions.router, prefix=f"{settings.api_v1_prefix}/transcriptions", tags=["转写"])
app.include_router(minutes.router, prefix=f"{settings.api_v1_prefix}/minutes", tags=["纪要"])
app.include_router(tasks.router, prefix=f"{settings.api_v1_prefix}/tasks", tags=["任务"])
app.include_router(jobs.router, prefix=f"{settings.api_v1_prefix}/jobs", tags=["任务进度"])
app.include_router(invitation_codes.router, prefix=f"{settings.api_v1_prefix}/invitation-codes", tags=["邀请码"])
app.include_router(callbacks.router, prefix=f"{settings.api_v1_prefix}/callbacks", tags=["回调"])
app.include_router(app_versions.router, prefix=f"{settings.api_v1_prefix}/app", tags=["应用"])


@app.exception_handler(AuthException)
async def auth_exception_handler(request: Request, exc: AuthException):
    """认证异常处理器：转换为标准错误响应格式"""
    return JSONResponse(
        status_code=200,
        content={
            "code": exc.code,
            "message": exc.message,
            "data": None,
            "timestamp": datetime.now(timezone(timedelta(hours=8))).isoformat(),
            "request_id": request.headers.get("x-request-id", str(uuid.uuid4())),
        },
    )


@app.get("/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.get("/")
def root():
    return {"message": "会议转写与AI纪要系统 API", "version": "1.0.0"}
