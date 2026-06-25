import base64
import json
import time
import os

import httpx

from config.xunfei_transcription import (
    XUNFEI_TRANS_UPLOAD_URL,
    XUNFEI_TRANS_RESULT_URL,
    XUNFEI_APP_ID,
    XUNFEI_ACCESS_KEY_ID,
    XUNFEI_ACCESS_KEY_SECRET,
    XUNFEI_TRANS_POLL_INTERVAL,
    XUNFEI_TRANS_POLL_TIMEOUT,
    ROLE_TYPE_NONE,
    ROLE_TYPE_GENERAL,
    ROLE_TYPE_VOICEPRINT,
)
from app.utils.xunfei_auth import build_xunfei_query_params


class TranscriptionService:
    """讯飞转写模块服务"""

    @staticmethod
    def upload_audio(
        file_path: str,
        file_name: str,
        duration_ms: int,
        role_type: int = ROLE_TYPE_VOICEPRINT,
        feature_ids: list[str] = None,
        callback_url: str = None,
    ) -> str:
        """
        上传音频文件到讯飞，返回 orderId
        """
        file_size = os.path.getsize(file_path)
        extra = {
            "fileSize": str(file_size),
            "fileName": file_name,
            "language": "autodialect",
            "roleType": str(role_type),
            "roleNum": "0",  # 始终自动盲分，让讯飞自动检测说话人数
            "pd": "com",
            "durationCheckDisable": "true",  # 关闭讯飞时长校验，避免音频时长与实际不符导致失败
        }
        if feature_ids:
            extra["featureIds"] = ",".join(feature_ids)
        if callback_url:
            extra["callbackUrl"] = callback_url

        params = build_xunfei_query_params(
            XUNFEI_APP_ID,
            XUNFEI_ACCESS_KEY_ID,
            XUNFEI_ACCESS_KEY_SECRET,
            extra,
        )
        signature = params.pop("signature")

        with open(file_path, "rb") as f:
            audio_data = f.read()

        resp = httpx.post(
            XUNFEI_TRANS_UPLOAD_URL,
            params=params,
            headers={
                "Content-Type": "application/octet-stream",
                "signature": signature,
            },
            data=audio_data,
            timeout=600,
        )
        result = resp.json()
        if result.get("code") != "000000":
            raise Exception(f"TRANS_ERR_UPLOAD: {result}")
        return result["content"]["orderId"]

    @staticmethod
    def query_result(order_id: str) -> dict:
        """查询转写结果，返回完整 content 对象"""
        params = build_xunfei_query_params(
            XUNFEI_APP_ID,
            XUNFEI_ACCESS_KEY_ID,
            XUNFEI_ACCESS_KEY_SECRET,
            {"orderId": order_id, "resultType": "transfer"},
        )
        signature = params.pop("signature")
        resp = httpx.post(
            XUNFEI_TRANS_RESULT_URL,
            params=params,
            headers={
                "Content-Type": "application/json",
                "signature": signature,
            },
            json={},
            timeout=300,
        )
        result = resp.json()
        if result.get("code") != "000000":
            raise Exception(f"TRANS_ERR_QUERY: {result}")
        return result["content"]

    @staticmethod
    def parse_result(content: dict) -> list[dict]:
        """
        解析讯飞转写结果，返回片段列表
        每个片段: {speaker_label, time_start, time_end, text, confidence}
        """
        order_result = json.loads(content["orderResult"])
        lattice = order_result.get("lattice", [])

        segments = []
        for item in lattice:
            json_1best = json.loads(item["json_1best"])
            st = json_1best["st"]
            bg_ms = int(st["bg"])
            ed_ms = int(st["ed"])
            role_num = st.get("rl", "0")
            score = float(st.get("score", 0.9))
            text = "".join(
                cw["w"]
                for w in st["rt"]
                for ws_item in w["ws"]
                for cw in ws_item["cw"]
                if cw.get("wp") not in ("s", "p", "g")
            )
            segments.append({
                "speaker_label": f"speaker_{role_num}",
                "time_start": bg_ms / 1000.0,
                "time_end": ed_ms / 1000.0,
                "text": text,
                "confidence": score,
            })

        import pathlib
        debug_log_path = pathlib.Path("docs/debug_transcription_output.txt")
        with open(debug_log_path, "a", encoding="utf-8") as f:
            f.write("\n\n## Debug Output\n")
            f.write(f"lattice count: {len(lattice)}\n")
            f.write(f"\n--- lattice 前2条（原始）---\n")
            for item in lattice[:2]:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
            f.write(f"\n--- segments（解析后）---\n")
            f.write(json.dumps(segments, ensure_ascii=False, indent=2) + "\n")

        return segments

    @staticmethod
    def poll_and_parse(order_id: str) -> list[dict]:
        """
        轮询转写结果并解析，返回片段列表
        """
        start_time = time.time()
        while True:
            if time.time() - start_time > XUNFEI_TRANS_POLL_TIMEOUT:
                raise Exception("TRANS_ERR_TIMEOUT: 转写超时")

            content = TranscriptionService.query_result(order_id)
            order_info = content.get("orderInfo", {})
            status = order_info.get("status")

            if status == 4:
                break
            if status == -1:
                fail_type = order_info.get("failType", "unknown")
                raise Exception(f"TRANS_ERR_FAILED: failType={fail_type}")

            time.sleep(XUNFEI_TRANS_POLL_INTERVAL)

        return TranscriptionService.parse_result(content)

    @staticmethod
    def map_speaker_names(
        segments: list[dict],
        feature_ids: list[str],
        voiceprint_map: dict,
    ) -> list[dict]:
        """
        将讯飞返回的 rl 映射到本地说话人姓名。
        voiceprint 模式：rl 直接是 feature_id 字符串（如 "20260519090300217YPILML58pDeiuj97"）
        general 模式：rl 是数字索引 "1".."N"，减1后当数组下标
        voiceprint_map 的 value 可以是 Voiceprint ORM 对象或 dict
        """
        feature_id_set = set(feature_ids)

        for seg in segments:
            role_num_str = seg["speaker_label"].replace("speaker_", "")

            # voiceprint 模式：rl 直接是 feature_id，直接匹配
            if role_num_str in feature_id_set:
                voiceprint = voiceprint_map.get(role_num_str)
                if voiceprint:
                    # 支持 ORM 对象属性访问和 dict key 访问
                    if isinstance(voiceprint, dict):
                        seg["speaker_name"] = voiceprint.get("speaker_name")
                        seg["matched_voiceprint_id"] = voiceprint.get("id")
                    else:
                        seg["speaker_name"] = voiceprint.speaker_name
                        seg["matched_voiceprint_id"] = voiceprint.id
                else:
                    seg["speaker_name"] = f"未知说话人_{role_num_str}"
                    seg["matched_voiceprint_id"] = None
                continue

            # voiceprint 模式下未知说话人（rl 是数字但不在 feature_ids 中）
            if feature_ids:
                seg["speaker_name"] = f"未知说话人_{role_num_str}"
                seg["matched_voiceprint_id"] = None
                continue

            # general 模式：rl 是数字索引 "1".."N"，减1后当数组下标
            try:
                role_index = int(role_num_str) - 1
            except ValueError:
                seg["speaker_name"] = f"未知说话人_{role_num_str}"
                seg["matched_voiceprint_id"] = None
                continue

            if 0 <= role_index < len(feature_ids):
                feature_id = feature_ids[role_index]
                voiceprint = voiceprint_map.get(feature_id)
                if voiceprint:
                    if isinstance(voiceprint, dict):
                        seg["speaker_name"] = voiceprint.get("speaker_name")
                        seg["matched_voiceprint_id"] = voiceprint.get("id")
                    else:
                        seg["speaker_name"] = voiceprint.speaker_name
                        seg["matched_voiceprint_id"] = voiceprint.id
                else:
                    seg["speaker_name"] = f"未知说话人_{role_num_str}"
                    seg["matched_voiceprint_id"] = None
            else:
                seg["speaker_name"] = f"未知说话人_{role_num_str}"
                seg["matched_voiceprint_id"] = None

        return segments
