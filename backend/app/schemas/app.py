from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AppVersionCreate(BaseModel):
    version: str = Field(..., max_length=20, description="版本号")
    download_url: str = Field(..., max_length=500, description="下载地址")
    changelog: Optional[str] = Field(None, description="更新日志")
    platform: str = Field("windows", max_length=20, description="平台")
    is_active: bool = Field(True, description="是否当前有效版本")


class AppVersionUpdate(BaseModel):
    version: Optional[str] = Field(None, max_length=20, description="版本号")
    download_url: Optional[str] = Field(None, max_length=500, description="下载地址")
    changelog: Optional[str] = Field(None, description="更新日志")
    platform: Optional[str] = Field(None, max_length=20, description="平台")
    is_active: Optional[bool] = Field(None, description="是否当前有效版本")


class AppVersionResponse(BaseModel):
    id: int
    version: str
    download_url: str
    changelog: Optional[str] = None
    platform: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
