from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import get_current_admin
from app.models import AppVersion
from app.schemas.app import AppVersionCreate, AppVersionUpdate
from app.utils.response import success, success_list, error

router = APIRouter()


@router.get("/version")
def get_latest_version(
    platform: str = Query("windows", description="平台"),
    db: Session = Depends(get_db),
):
    app_version = (
        db.query(AppVersion)
        .filter(AppVersion.platform == platform, AppVersion.is_active == True)
        .order_by(AppVersion.created_at.desc())
        .first()
    )
    if not app_version:
        return error(404005, "未找到版本信息")

    return success(
        data={
            "version": app_version.version,
            "download_url": app_version.download_url,
            "changelog": app_version.changelog,
            "platform": app_version.platform,
            "created_at": app_version.created_at.isoformat() if app_version.created_at else None,
        }
    )


@router.get("/versions")
def list_versions(
    platform: str = Query(None, description="平台筛选"),
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
):
    query = db.query(AppVersion)
    if platform:
        query = query.filter(AppVersion.platform == platform)

    items_db = query.order_by(AppVersion.created_at.desc()).all()
    items = [
        {
            "id": v.id,
            "version": v.version,
            "download_url": v.download_url,
            "changelog": v.changelog,
            "platform": v.platform,
            "is_active": v.is_active,
            "created_at": v.created_at.isoformat() if v.created_at else None,
            "updated_at": v.updated_at.isoformat() if v.updated_at else None,
        }
        for v in items_db
    ]
    return success(data={"items": items}, message="success")


@router.post("/versions")
def create_version(
    request: AppVersionCreate,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
):
    existing = db.query(AppVersion).filter(AppVersion.version == request.version).first()
    if existing:
        return error(400003, "该版本号已存在")

    app_version = AppVersion(
        version=request.version,
        download_url=request.download_url,
        changelog=request.changelog,
        platform=request.platform,
        is_active=request.is_active,
    )
    db.add(app_version)
    db.commit()
    db.refresh(app_version)

    return success(
        data={
            "id": app_version.id,
            "version": app_version.version,
            "download_url": app_version.download_url,
            "changelog": app_version.changelog,
            "platform": app_version.platform,
            "is_active": app_version.is_active,
            "created_at": app_version.created_at.isoformat() if app_version.created_at else None,
        },
        message="版本创建成功",
    )


@router.put("/versions/{version_id}")
def update_version(
    version_id: int,
    request: AppVersionUpdate,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
):
    app_version = db.query(AppVersion).filter(AppVersion.id == version_id).first()
    if not app_version:
        return error(404005, "版本不存在")

    update_data = request.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(app_version, key, value)

    db.commit()
    db.refresh(app_version)

    return success(
        data={
            "id": app_version.id,
            "version": app_version.version,
            "download_url": app_version.download_url,
            "changelog": app_version.changelog,
            "platform": app_version.platform,
            "is_active": app_version.is_active,
            "updated_at": app_version.updated_at.isoformat() if app_version.updated_at else None,
        },
        message="版本更新成功",
    )


@router.delete("/versions/{version_id}")
def delete_version(
    version_id: int,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
):
    app_version = db.query(AppVersion).filter(AppVersion.id == version_id).first()
    if not app_version:
        return error(404005, "版本不存在")

    db.delete(app_version)
    db.commit()

    return success(message="版本删除成功")
