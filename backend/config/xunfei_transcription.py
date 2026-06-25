"""
讯飞转写模块配置
对应文档第13章
"""
from app.config import get_settings

settings = get_settings()

# 转写接口基础地址
XUNFEI_TRANS_BASE_URL = "https://office-api-ist-dx.iflyaisol.com"
XUNFEI_TRANS_UPLOAD_URL = f"{XUNFEI_TRANS_BASE_URL}/v2/upload"
XUNFEI_TRANS_RESULT_URL = f"{XUNFEI_TRANS_BASE_URL}/v2/getResult"

# 轮询配置
XUNFEI_TRANS_POLL_INTERVAL = 30   # 轮询间隔（秒）
XUNFEI_TRANS_POLL_TIMEOUT = 21600  # 最大等待时间（6小时）

# 声纹角色分离模式
ROLE_TYPE_NONE = 0     # 不开启角色分离
ROLE_TYPE_GENERAL = 1  # 通用角色分离（无声纹）
ROLE_TYPE_VOICEPRINT = 3  # 声纹角色分离（需传 featureIds）

# 从环境变量获取
XUNFEI_APP_ID = settings.xunfei_trans_app_id
XUNFEI_ACCESS_KEY_ID = settings.xunfei_trans_access_key_id
XUNFEI_ACCESS_KEY_SECRET = settings.xunfei_trans_access_key_secret
