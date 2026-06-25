"""
讯飞声纹模块配置
对应文档第12章
"""
from app.config import get_settings

settings = get_settings()

# 声纹注册端点
XUNFEI_VP_REGISTER_URL = "https://office-api-personal-dx.iflyaisol.com/res/feature/v1/register"
# 声纹更新端点
XUNFEI_VP_UPDATE_URL = "https://office-api-personal-dx.iflyaisol.com/res/feature/v1/update"
# 声纹删除端点
XUNFEI_VP_DELETE_URL = "https://office-api-personal-dx.iflyaisol.com/res/feature/v1/delete"

# 从环境变量获取
XUNFEI_APP_ID = settings.xunfei_vp_app_id
XUNFEI_ACCESS_KEY_ID = settings.xunfei_vp_access_key_id
XUNFEI_ACCESS_KEY_SECRET = settings.xunfei_vp_access_key_secret
