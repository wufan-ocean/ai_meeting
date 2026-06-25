"""
转写模块 Debug 脚本
获取讯飞原始返回，分析 speaker 分离问题
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.xunfei_transcription import (
    XUNFEI_TRANS_UPLOAD_URL,
    XUNFEI_TRANS_RESULT_URL,
    XUNFEI_APP_ID,
    XUNFEI_ACCESS_KEY_ID,
    XUNFEI_ACCESS_KEY_SECRET,
    XUNFEI_TRANS_POLL_INTERVAL,
    ROLE_TYPE_VOICEPRINT,
)
from app.utils.xunfei_auth import build_xunfei_query_params
import httpx

def upload_audio(file_path: str, file_name: str, role_type: int = ROLE_TYPE_VOICEPRINT, feature_ids: list = None):
    """上传音频到讯飞"""
    file_size = os.path.getsize(file_path)
    extra = {
        "fileSize": str(file_size),
        "fileName": file_name,
        "language": "autodialect",
        "roleType": str(role_type),
        "roleNum": "0",
        "pd": "com",
        "durationCheckDisable": "true",
    }
    if feature_ids:
        extra["featureIds"] = ",".join(feature_ids)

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
        timeout=60,
    )
    result = resp.json()
    print(f"[UPLOAD] Response: {json.dumps(result, ensure_ascii=False, indent=2)}")
    if result.get("code") != "000000":
        raise Exception(f"Upload failed: {result}")
    return result["content"]["orderId"]


def query_result(order_id: str) -> dict:
    """查询转写结果"""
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
        timeout=30,
    )
    result = resp.json()
    if result.get("code") != "000000":
        raise Exception(f"Query failed: {result}")
    return result["content"]


def poll_and_extract(order_id: str) -> dict:
    """轮询并提取原始 lattice 数据"""
    print(f"[POLL] Starting poll for order: {order_id}")

    while True:
        content = query_result(order_id)
        order_info = content.get("orderInfo", {})
        status = order_info.get("status")
        print(f"[POLL] Status: {status}")

        if status == 4:
            break
        if status == -1:
            fail_type = order_info.get("failType", "unknown")
            raise Exception(f"Transcription failed: failType={fail_type}")

        time.sleep(XUNFEI_TRANS_POLL_INTERVAL)

    order_result = json.loads(content["orderResult"])
    lattice = order_result.get("lattice", [])

    return {
        "order_id": order_id,
        "order_info": order_info,
        "lattice_count": len(lattice),
        "lattice_sample": lattice[:3] if lattice else [],
        "all_lattice": lattice,
        "parsed_segments": []
    }


def parse_lattice(lattice: list) -> list:
    """解析 lattice 为片段"""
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
            "raw_rl": role_num,
        })
    return segments


def main():
    print("=" * 60)
    print("转写模块 Debug - 获取讯飞原始返回")
    print("=" * 60)

    audio_path = "tests/meeting.wav"
    if not os.path.exists(audio_path):
        print(f"[ERROR] Audio file not found: {audio_path}")
        return

    output_path = "tests/debug_xunfei_raw_output.json"

    try:
        # Step 1: 上传音频
        print(f"\n[STEP 1] Uploading audio: {audio_path}")
        order_id = upload_audio(
            file_path=audio_path,
            file_name="meeting.wav",
            role_type=ROLE_TYPE_VOICEPRINT,
            feature_ids=None  # 先测试不带声纹
        )
        print(f"[STEP 1] Uploaded, order_id: {order_id}")

        # Step 2: 轮询结果
        print(f"\n[STEP 2] Polling for result...")
        result = poll_and_extract(order_id)

        # Step 3: 解析 lattice
        print(f"\n[STEP 3] Parsing {result['lattice_count']} lattice entries...")
        segments = parse_lattice(result["all_lattice"])
        result["parsed_segments"] = segments

        # Step 4: 分析 speaker 分布
        print(f"\n[STEP 4] Speaker analysis:")
        speaker_counts = {}
        for seg in segments:
            rl = seg["raw_rl"]
            speaker_counts[rl] = speaker_counts.get(rl, 0) + 1
        print(f"  Role distribution: {speaker_counts}")

        # Step 5: 保存完整结果
        print(f"\n[STEP 5] Saving to {output_path}")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"  Saved!")

        # Step 6: 输出 full_text 预览
        print(f"\n[STEP 6] Full text preview:")
        current_speaker = None
        full_text_lines = []
        for seg in sorted(segments, key=lambda s: s["time_start"]):
            speaker = seg["speaker_label"]
            text = seg["text"]
            if speaker != current_speaker:
                full_text_lines.append(f"{speaker}：{text}")
                current_speaker = speaker
            else:
                full_text_lines[-1] += text

        full_text = "\n".join(full_text_lines)
        print(f"  Length: {len(full_text)} chars")
        print(f"  Preview (first 500 chars):")
        print(f"  {full_text[:500]}")

        print("\n" + "=" * 60)
        print("Debug complete!")
        print(f"Full output saved to: {output_path}")
        print("=" * 60)

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
