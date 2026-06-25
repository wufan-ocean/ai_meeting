import base64
import hmac
import hashlib
import random
import string
from datetime import datetime, timezone, timedelta
from typing import Optional

from urllib.parse import quote, urlencode


def build_xunfei_signature(access_key_secret: str, params: dict) -> str:
    """
    讯飞通用签名算法（HMAC-SHA1）
    1. 移除 signature 字段
    2. 按参数名进行自然排序（TreeMap规则）
    3. 对每个非空值的 key/value 做 URL 编码后拼接为 baseString
    4. HMAC-SHA1(access_key_secret, baseString) -> Base64
    """
    filtered = {k: v for k, v in params.items() if k != "signature" and v}
    sorted_params = sorted(filtered.items())
    base_string = "&".join(
        f"{k}={quote(str(v), safe='')}"
        for k, v in sorted_params
    )
    signature = hmac.new(
        access_key_secret.encode("utf-8"),
        base_string.encode("utf-8"),
        hashlib.sha1
    ).digest()
    return base64.b64encode(signature).decode("utf-8")


def build_xunfei_query_params(
    app_id: str,
    access_key_id: str,
    access_key_secret: str,
    extra: Optional[dict] = None,
) -> dict:
    """
    构造讯飞 API 所需的完整 Query 参数（含签名）。
    声纹模块和转写模块均调用此函数。
    """
    tz = timezone(timedelta(hours=8))
    date_time = datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S+0800")
    signature_random = "".join(
        random.choices(string.ascii_letters + string.digits, k=16)
    )

    params = {
        "appId": app_id,
        "accessKeyId": access_key_id,
        "dateTime": date_time,
        "signatureRandom": signature_random,
    }

    if extra:
        params.update(extra)

    params["signature"] = build_xunfei_signature(access_key_secret, params)
    return params
