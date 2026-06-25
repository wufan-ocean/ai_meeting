"""
转写模块 Debug - 通过 API 测试获取讯飞原始返回
"""
import json
import os
import sys
import requests
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_URL = "http://localhost:8000/api/v1"

def main():
    print("=" * 60)
    print("转写模块 Debug - 通过 API 测试")
    print("=" * 60)

    # Step 1: Login
    print("\n[STEP 1] Login...")
    resp = requests.post(f"{BASE_URL}/auth/login", json={"username": "admin", "password": "admin123"})
    data = resp.json()
    if data.get("code") != 200:
        print(f"[ERROR] Login failed: {data}")
        return
    token = data["data"]["access_token"]
    print(f"[OK] Logged in, token: {token[:30]}...")

    headers = {"Authorization": f"Bearer {token}"}

    # Step 2: Get files to find meeting.wav
    print("\n[STEP 2] Getting file list...")
    resp = requests.get(f"{BASE_URL}/files/audio?page=1&page_size=20", headers=headers)
    data = resp.json()
    if data.get("code") != 200:
        print(f"[ERROR] Get files failed: {data}")
        return

    files = data["data"]["items"]
    meeting_file = None
    for f in files:
        title = f.get("meeting_title", "")
        if "转写" in title or "meeting" in title.lower() or "会议" in title:
            meeting_file = f
            break

    if not meeting_file and files:
        meeting_file = files[0]

    if not meeting_file:
        print(f"[ERROR] No meeting file found in files list")
        print(f"  Available files: {[f.get('meeting_title') for f in files]}")
        return

    print(f"[OK] Found meeting file: {meeting_file['file_id']} - {meeting_file.get('meeting_title')}")

    # Step 3: Upload new meeting.wav if needed
    if not meeting_file:
        print("\n[STEP 3] Uploading meeting.wav...")
        with open("tests/meeting.wav", "rb") as f:
            files_data = {"file": ("meeting.wav", f, "audio/wav")}
            data_form = {
                "meeting_title": "Debug转写测试",
                "meeting_date": "2026-05-07T10:00:00",
                "description": "Debug用"
            }
            resp = requests.post(f"{BASE_URL}/files/audio", files=files_data, data=data_form, headers=headers)
            upload_data = resp.json()
            if upload_data.get("code") != 200:
                print(f"[ERROR] Upload failed: {upload_data}")
                return
            meeting_file_id = upload_data["data"]["file_id"]
            print(f"[OK] Uploaded, file_id: {meeting_file_id}")
    else:
        meeting_file_id = meeting_file["file_id"]

    # Step 4: Use known voiceprint
    print("\n[STEP 4] Using known voiceprint...")
    voiceprint_ids = ["vp_49ea07fc8aa0"]  # 秦佳军（主持人）
    print(f"[OK] Using voiceprint: {voiceprint_ids[0]}")

    # Step 5: Create transcription with voiceprint (to trigger Xunfei)
    print("\n[STEP 5] Creating transcription...")
    trans_data = {
        "file_id": meeting_file_id,
        "enable_speaker_diarization": True,
        "language": "autodialect"
    }
    if voiceprint_ids:
        trans_data["voiceprint_ids"] = voiceprint_ids

    print(f"  Request: {json.dumps(trans_data, ensure_ascii=False)}")
    resp = requests.post(f"{BASE_URL}/transcriptions", json=trans_data, headers=headers)
    data = resp.json()
    print(f"  Response: {json.dumps(data, ensure_ascii=False, indent=2)}")

    if data.get("code") != 200:
        print(f"[ERROR] Transcription creation failed")
        return

    transcription_id = data["data"]["transcription_id"]
    job_id = data["data"]["job_id"]
    print(f"[OK] Transcription created: {transcription_id}, job: {job_id}")

    # Step 6: Poll for completion (up to 5 minutes)
    print("\n[STEP 6] Polling for transcription completion...")
    max_retries = 60  # 5 minutes
    retry_interval = 5

    for i in range(max_retries):
        resp = requests.get(f"{BASE_URL}/transcriptions/{transcription_id}", headers=headers)
        data = resp.json()
        if data.get("code") == 200:
            status = data["data"].get("status")
            progress = data["data"].get("progress")
            print(f"  [{i+1}/{max_retries}] Status: {status}, Progress: {progress}")

            if status == "completed":
                print("\n[OK] Transcription completed!")
                break
            elif status == "failed":
                print(f"\n[ERROR] Transcription failed: {data['data'].get('error_message')}")
                break
        else:
            print(f"[ERROR] Get transcription failed: {data}")

        time.sleep(retry_interval)
    else:
        print(f"\n[WARN] Transcription timeout after {max_retries * retry_interval}s")

    # Step 7: Get detailed result with segments
    print("\n[STEP 7] Getting transcription details...")
    resp = requests.get(f"{BASE_URL}/transcriptions/{transcription_id}", headers=headers)
    data = resp.json()

    output_path = "tests/debug_transcription_result.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[OK] Saved to {output_path}")

    # Step 8: Analyze speakers
    if data.get("code") == 200:
        segments = data["data"].get("segments", [])
        full_text = data["data"].get("full_text", "")

        print(f"\n[STEP 8] Analysis:")
        print(f"  Segments count: {len(segments)}")
        print(f"  Full text length: {len(full_text)}")

        # Speaker distribution
        speaker_counts = {}
        for seg in segments:
            speaker = seg.get("speaker_label", "unknown")
            speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1
        print(f"  Speaker distribution: {speaker_counts}")

        # Check if speakers are distinguished
        unique_speakers = len(speaker_counts)
        if unique_speakers <= 1:
            print(f"\n[PROBLEM] Only {unique_speakers} speaker(s) found - speakers NOT distinguished!")
        else:
            print(f"\n[OK] {unique_speakers} speakers distinguished")

        print(f"\n  Full text preview (first 500 chars):")
        print(f"  {full_text[:500]}")

        # Detailed segment analysis
        print(f"\n  First 5 segments:")
        for i, seg in enumerate(segments[:5]):
            print(f"    [{i+1}] {seg.get('speaker_label', 'N/A')}: {seg.get('text', '')[:50]}...")

    print("\n" + "=" * 60)
    print("Debug complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
