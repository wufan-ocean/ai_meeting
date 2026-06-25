"""请求日志中间件 — 记录每次 API 调用的方法、路径、耗时、用户、状态码"""

import json
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.utils.logger import get_api_logger, get_api_error_logger

api_logger = get_api_logger()
api_error_logger = get_api_error_logger()

SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json", "/"}


def _extract_extra_context(request: Request) -> str:
    """Extract business-significant parameters from the request."""
    parts = []

    # Engine parameter (for transcriptions / voiceprints)
    if "/transcriptions" in request.url.path or "/voiceprints" in request.url.path:
        engine = None
        # Try from query params
        engine = request.query_params.get("engine")
        # Try reading body (only for POST/PATCH/PUT with JSON content type)
        if engine is None and request.method in ("POST", "PATCH", "PUT"):
            try:
                content_type = request.headers.get("content-type", "")
                if "application/json" in content_type:
                    # Read body via receive (must re-attach for downstream)
                    pass  # We'll handle this differently
            except Exception:
                pass

    return " ".join(parts) if parts else ""


class RequestLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path in SKIP_PATHS:
            return await call_next(request)

        start = time.time()
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))

        # Extract user info from token (no DB dependency)
        user_id = "anonymous"
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                from jose import jwt
                from app.config import get_settings
                payload = jwt.decode(
                    auth_header[7:],
                    get_settings().jwt_secret_key,
                    algorithms=["HS256"],
                    options={"verify_sub": False},
                )
                user_id = str(payload.get("sub", "anonymous"))
            except Exception:
                pass

        # Attempt to extract engine / file-size context from query or path
        engine = request.query_params.get("engine", "")

        # Read body for engine parameter on mutation endpoints
        body_context = ""
        if engine == "" and request.method in ("POST", "PATCH", "PUT"):
            try:
                content_type = request.headers.get("content-type", "")
                if "application/json" in content_type:
                    raw_body = await request.body()
                    body = json.loads(raw_body)
                    engine = body.get("engine", "")
                    file_id = body.get("file_id", "")
                    if file_id:
                        body_context += f" file={file_id}"
                    # Reconstruct request body for downstream consumers
                    request._body = raw_body
            except Exception:
                pass

        response: Response = await call_next(request)
        elapsed = round((time.time() - start) * 1000, 2)

        # Extract business code from JSON response
        business_code = response.status_code
        if hasattr(response, "body") and response.media_type == "application/json":
            try:
                body = json.loads(response.body.decode("utf-8"))
                business_code = body.get("code", response.status_code)
            except Exception:
                pass

        extra = f"engine={engine}" if engine else ""
        if body_context:
            extra = f"{extra} {body_context.strip()}" if extra else body_context.strip()

        log_line = (
            f"{request.method} {request.url.path}"
            f" | user={user_id}"
            f"{' | ' + extra if extra else ''}"
            f" | status={response.status_code}"
            f" | code={business_code}"
            f" | {elapsed}ms"
            f" | req_id={request_id}"
        )

        # 4xx/5xx → error log as well
        if isinstance(business_code, int) and business_code >= 400:
            api_error_logger.warning(log_line)
        elif response.status_code >= 400:
            api_error_logger.warning(log_line)

        api_logger.info(log_line)
        return response
