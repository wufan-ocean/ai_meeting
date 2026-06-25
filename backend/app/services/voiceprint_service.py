import base64
import json
import subprocess
import tempfile
import os

import httpx

from config.xunfei_voiceprint import (
    XUNFEI_VP_REGISTER_URL,
    XUNFEI_VP_UPDATE_URL,
    XUNFEI_VP_DELETE_URL,
    XUNFEI_APP_ID,
    XUNFEI_ACCESS_KEY_ID,
    XUNFEI_ACCESS_KEY_SECRET,
)
from app.utils.xunfei_auth import build_xunfei_query_params


class VoiceprintService:
    """讯飞声纹模块服务"""

    @staticmethod
    def _ensure_pcm(audio_path: str, time_start: float = None, time_end: float = None) -> bytes:
        """将音频截取并转换为 pcm/wav（16kHz 单声道）"""
        cmd = ["ffmpeg", "-y", "-i", audio_path]
        if time_start is not None and time_end is not None:
            cmd += ["-ss", str(time_start), "-to", str(time_end)]
        cmd += ["-ar", "16000", "-ac", "1", "-f", "wav", "-"]
        result = subprocess.run(cmd, capture_output=True)
        return result.stdout

    @staticmethod
    def _call_xunfei_register(
        audio_data: bytes,
        audio_type: str = "raw",
        uid: str = None,
    ) -> dict:
        """调用讯飞声纹注册接口"""
        params = build_xunfei_query_params(
            XUNFEI_APP_ID,
            XUNFEI_ACCESS_KEY_ID,
            XUNFEI_ACCESS_KEY_SECRET,
        )
        body = {
            "audio_data": base64.b64encode(audio_data).decode("utf-8"),
            "audio_type": audio_type,
        }
        if uid:
            body["uid"] = uid

        resp = httpx.post(
            XUNFEI_VP_REGISTER_URL,
            params=params,
            headers={"Content-Type": "application/json", "signature": params.pop("signature")},
            json=body,
            timeout=30,
        )
        result = resp.json()
        if result.get("code") != "000000":
            raise Exception(f"VP_ERR_REGISTER: {result}")
        return json.loads(result["data"])

    @staticmethod
    def _call_xunfei_update(
        audio_data: bytes,
        feature_id: str,
        audio_type: str = "raw",
    ) -> dict:
        """调用讯飞声纹更新接口"""
        params = build_xunfei_query_params(
            XUNFEI_APP_ID,
            XUNFEI_ACCESS_KEY_ID,
            XUNFEI_ACCESS_KEY_SECRET,
        )
        body = {
            "audio_data": base64.b64encode(audio_data).decode("utf-8"),
            "audio_type": audio_type,
            "feature_id": feature_id,
        }
        resp = httpx.post(
            XUNFEI_VP_UPDATE_URL,
            params=params,
            headers={"Content-Type": "application/json", "signature": params.pop("signature")},
            json=body,
            timeout=30,
        )
        result = resp.json()
        if result.get("code") != "000000":
            raise Exception(f"VP_ERR_UPDATE: {result}")
        return json.loads(result["data"])

    @staticmethod
    def _call_xunfei_delete(feature_ids: list[str]) -> dict:
        """调用讯飞声纹删除接口"""
        params = build_xunfei_query_params(
            XUNFEI_APP_ID,
            XUNFEI_ACCESS_KEY_ID,
            XUNFEI_ACCESS_KEY_SECRET,
        )
        body = {"feature_ids": feature_ids}
        resp = httpx.post(
            XUNFEI_VP_DELETE_URL,
            params=params,
            headers={"Content-Type": "application/json", "signature": params.pop("signature")},
            json=body,
            timeout=30,
        )
        result = resp.json()
        if result.get("code") != "000000":
            raise Exception(f"VP_ERR_DELETE: {result}")
        return result

    @staticmethod
    def register_voiceprint(
        audio_file_path: str,
        speaker_name: str,
        speaker_label: str,
        time_start: float = None,
        time_end: float = None,
        uid: str = None,
    ) -> str:
        """
        注册声纹，返回 xunfei_feature_id
        音频时长需在 [10s, 60s] 之间
        """
        audio_data = VoiceprintService._ensure_pcm(
            audio_file_path, time_start, time_end
        )
        data = VoiceprintService._call_xunfei_register(audio_data, uid=uid)
        return data["feature_id"]
