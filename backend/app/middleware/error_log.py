"""异常日志中间件 — 记录服务端未处理异常"""

import traceback

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse

from app.utils.logger import get_api_error_logger

logger = get_api_error_logger()


class ErrorLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            response: Response = await call_next(request)
            return response
        except Exception as exc:
            tb = traceback.format_exc()
            logger.error(
                f"Unhandled 500 | {request.method} {request.url.path} | "
                f"{type(exc).__name__}: {exc}\n{tb}"
            )
            return JSONResponse(
                status_code=500,
                content={
                    "code": 500000,
                    "message": "服务器内部错误",
                    "data": None,
                },
            )
