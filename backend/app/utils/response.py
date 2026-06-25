"""
统一响应工具函数
严格按照 meeting_system_api_docs.md 第 1.2 节定义：
{
  "code": 200,
  "message": "success",
  "data": { },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "uuid-v4"
}
"""
import uuid
from datetime import datetime, timezone, timedelta

# 北京时间时区
TZ_BEIJING = timezone(timedelta(hours=8))


def _now_iso() -> str:
    """返回当前北京时间 ISO 格式字符串"""
    return datetime.now(TZ_BEIJING).isoformat()


def success(data=None, message: str = "success", code: int = 200) -> dict:
    """
    成功响应
    - data: 实际返回数据，默认为 None
    - message: 简短描述
    - code: 业务状态码，默认 200
    """
    return {
        "code": code,
        "message": message,
        "data": data,
        "timestamp": _now_iso(),
        "request_id": str(uuid.uuid4()),
    }


def success_data(data: dict, message: str = "success") -> dict:
    """返回 data 为 dict 类型的成功响应（兼容原有写法）"""
    return success(data=data, message=message, code=200)


def success_list(items: list, total: int, page: int, page_size: int) -> dict:
    """分页列表响应"""
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
    return success(
        data={
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        },
        message="success",
        code=200,
    )


def error(code: int, message: str, data=None) -> dict:
    """
    错误响应
    - code: 业务错误码（见 meeting_system_api_docs.md 第 11 节）
    - message: 错误描述
    - data: 错误详情，默认为 None
    """
    return {
        "code": code,
        "message": message,
        "data": data,
        "timestamp": _now_iso(),
        "request_id": str(uuid.uuid4()),
    }


# 常用错误码快捷函数
def param_missing(message: str = "参数缺失"):
    return error(400001, message)


def param_format_error(message: str = "参数格式错误"):
    return error(400002, message)


def token_not_provided():
    return error(401001, "Token未提供")


def token_expired():
    return error(401002, "Token已过期")


def token_invalid():
    return error(401003, "Token无效")


def auth_failed():
    return error(401004, "用户名或密码错误")


def no_permission():
    return error(403001, "无权访问该资源")


def user_not_found():
    return error(404001, "用户不存在")


def file_not_found():
    return error(404002, "文件不存在")


def voiceprint_not_found():
    return error(404003, "声纹不存在")


def transcription_not_found():
    return error(404004, "转写任务不存在")


def minutes_not_found():
    return error(404005, "纪要不存在")


def task_not_found():
    return error(404006, "任务不存在")


def user_conflict():
    return error(409001, "用户名已存在")


def file_processing_conflict():
    return error(409002, "文件正在处理中，不可重复提交")


def unsupported_format():
    return error(422001, "文件格式不支持")


def file_too_large():
    return error(422002, "文件大小超出限制")


def transcription_not_completed():
    return error(422003, "转写任务尚未完成，无法生成纪要")


def minutes_not_completed():
    return error(422004, "纪要尚未完成，无法提取任务")


def xunfei_api_error():
    return error(500001, "讯飞API调用失败")


def llm_error():
    return error(500002, "LLM调用失败")


def db_error():
    return error(500003, "数据库操作失败")