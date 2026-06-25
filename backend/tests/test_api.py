"""
会议系统 API 测试脚本
运行前请确保：
1. FastAPI 服务已启动 (uvicorn app.main:app --reload)
2. 数据库已初始化
3. .env 配置正确（特别是数据库连接）

测试顺序：按依赖关系排列，先注册/登录，再测试其他API
生成报告：tests/test_report_YYYYMMDD_HHMMSS.md
"""
import requests
import json
import time
import os
from datetime import datetime
from typing import Optional, Dict, Any, List

# ============== 配置 ==============
BASE_URL = "http://localhost:8000/api/v1"
HEADERS = {"Content-Type": "application/json"}
API_DOCS_PATH = "meeting_system_api_docs.md"

# 测试数据
TEST_ADMIN = {"username": "admin", "password": "admin123"}
TEST_MEMBER = {"username": "testmember", "password": "testpass123"}

# 全局 token 存储
admin_token = None
member_token = None
admin_user_id = None
member_user_id = None

# 文件/声纹/转写/纪要/任务 ID（贯穿全程）
vp_audio_file_id = None       # 声纹注册用的音频文件
meeting_audio_file_id = None  # 转写用的会议音频文件
test_voiceprint_id = None
test_transcription_id = None
test_minutes_id = None
test_task_id = None

# 报告内容
report_lines: List[str] = []
report_start_time = None

# ============== 报告工具 ==============
def init_report():
    global report_start_time, report_lines
    report_start_time = datetime.now()
    report_lines.append(f"# API 测试报告")
    report_lines.append(f"")
    report_lines.append(f"**生成时间：** {report_start_time.isoformat()}")
    report_lines.append(f"**API地址：** {BASE_URL}")
    report_lines.append(f"**测试人员：** 自动测试")
    report_lines.append(f"")
    report_lines.append(f"---")
    report_lines.append(f"")

def add_report(line: str = ""):
    report_lines.append(line)

def add_section(title: str):
    add_report(f"## {title}")
    add_report(f"")

def add_api_test(api_name: str, method: str, url: str, request_data: Any = None, description: str = ""):
    add_report(f"### {api_name}")
    add_report(f"")
    add_report(f"| 项目 | 内容 |")
    add_report(f"|------|------|")
    add_report(f"| 方法 | {method} |")
    add_report(f"| URL | `{url}` |")
    if description:
        add_report(f"| 说明 | {description} |")
    add_report(f"")

    if request_data is not None:
        add_report(f"**请求数据：**")
        add_report(f"```json")
        if isinstance(request_data, dict):
            add_report(json.dumps(request_data, ensure_ascii=False, indent=2))
        elif isinstance(request_data, str):
            add_report(request_data)
        else:
            add_report(str(request_data))
        add_report(f"```")
        add_report(f"")

def add_response(response: requests.Response, expected_fields: List[str] = None):
    add_report(f"**响应结果：**")
    add_report(f"| 项目 | 内容 |")
    add_report(f"|------|------|")

    status_code = response.status_code
    add_report(f"| 状态码 | {status_code} |")

    try:
        data = response.json()
        add_report(f"| 业务code | {data.get('code')} |")
        add_report(f"| message | {data.get('message')} |")
        add_report(f"")

        add_report(f"```json")
        add_report(json.dumps(data, ensure_ascii=False, indent=2))
        add_report(f"```")
        add_report(f"")

        # 简单的一致性检查（检查 data["data"] 内的字段）
        # 只验证嵌套对象字段，不验证顶层字段（code/message/data 顶层已由业务code/message列证明存在）
        if expected_fields:
            data_body = data.get("data", {})
            if isinstance(data_body, dict):
                missing_fields = []
                for field in expected_fields:
                    if field not in data_body:
                        missing_fields.append(field)
                if missing_fields:
                    add_report(f"**⚠️ 字段缺失：** {', '.join(missing_fields)}")
                    add_report(f"")
                else:
                    add_report(f"**✅ 字段完整**")
                    add_report(f"")

        return data
    except:
        add_report(f"| 响应(原始) | {response.text[:200]}... |")
        add_report(f"")
        return None

def add_expectation(label: str, expected: str, actual: str = None):
    status = "✅" if (actual is None or expected.lower() in str(actual).lower()) else "⚠️"
    add_report(f"| {label} | {status} 预期: `{expected}` |")
    if actual and expected.lower() not in str(actual).lower():
        add_report(f"| 实际 | `{actual}` |")
    add_report(f"")

def add_note(note: str, is_warning: bool = False):
    prefix = "⚠️" if is_warning else "📝"
    add_report(f"{prefix} {note}")
    add_report(f"")

def save_report():
    """保存报告到文件"""
    timestamp = report_start_time.strftime("%Y%m%d_%H%M%S")
    filename = f"tests/test_report_{timestamp}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    print(f"\n[报告已生成] {filename}")
    return filename

# ============== 工具函数 ==============
def print_msg(msg: str):
    print(f"  {msg}")

def ok(msg: str = ""):
    print(f"  [OK] {msg}" if msg else "  [OK]")

def warn(msg: str = ""):
    print(f"  [WARN] {msg}" if msg else "  [WARN]")

def fail(msg: str = ""):
    print(f"  [FAIL] {msg}" if msg else "  [FAIL]")


def _upload_audio(file_path: str, meeting_title: str, description: str) -> Optional[str]:
    """上传音频文件，返回 file_id"""
    if not os.path.exists(file_path):
        return None
    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f, "audio/wav")}
        data_form = {
            "meeting_title": meeting_title,
            "meeting_date": "2026-05-07T10:00:00",
            "description": description
        }
        resp = requests.post(
            f"{BASE_URL}/files/audio",
            files=files,
            data=data_form,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        resp_data = resp.json()
        if resp_data and resp_data.get("code") == 200:
            return resp_data["data"].get("file_id")
    return None


# ============== Phase 1: 认证模块 ==============
def test_auth():
    global admin_token, member_token
    result = True

    add_section("Phase 1: 认证模块 `/auth`")

    # 1.1 登录 - admin
    add_api_test("1.1 用户登录 (admin)", "POST", f"{BASE_URL}/auth/login",
                 TEST_ADMIN, "登录获取token")

    resp = requests.post(f"{BASE_URL}/auth/login", json=TEST_ADMIN, headers=HEADERS)
    data = add_response(resp, ["code", "message", "data", "access_token"])

    if data and data.get("code") == 200:
        admin_token = data["data"]["access_token"]
        ok(f"admin登录成功")
        add_note(f"admin token: {admin_token[:50]}...")
    else:
        fail("admin登录失败")
        add_note("admin登录失败，尝试创建用户", is_warning=True)
        result = False

    # 1.2 登录 - member
    add_api_test("1.2 用户登录 (member)", "POST", f"{BASE_URL}/auth/login",
                 TEST_MEMBER, "member用户登录")

    resp = requests.post(f"{BASE_URL}/auth/login", json=TEST_MEMBER, headers=HEADERS)
    data = add_response(resp, ["code", "message", "data", "access_token"])

    if data and data.get("code") == 200:
        member_token = data["data"]["access_token"]
        ok(f"member登录成功")
        add_note(f"member token: {member_token[:50]}...")
    else:
        warn("member登录失败（用户可能不存在）")

    # 1.3 刷新 token
    if admin_token:
        add_api_test("1.3 刷新Token", "POST", f"{BASE_URL}/auth/refresh",
                     {"access_token": admin_token}, "刷新过期token")

        resp = requests.post(f"{BASE_URL}/auth/refresh", json={"access_token": admin_token}, headers=HEADERS)
        data = add_response(resp, ["code", "message", "access_token"])

        if data and data.get("code") == 200:
            ok("token刷新成功")
        else:
            warn("token刷新失败")

    # 1.4 登出
    if admin_token:
        add_api_test("1.4 登出", "POST", f"{BASE_URL}/auth/logout", "无", "登出当前用户")

        headers_auth = {"Authorization": f"Bearer {admin_token}"}
        resp = requests.post(f"{BASE_URL}/auth/logout", headers=headers_auth)
        data = add_response(resp, ["code", "message"])

        if data and data.get("code") == 200:
            ok("登出成功")
            # 重新登录获取token
            resp = requests.post(f"{BASE_URL}/auth/login", json=TEST_ADMIN, headers=HEADERS)
            data = resp.json()
            if data and data.get("code") == 200:
                admin_token = data["data"]["access_token"]
        else:
            warn("登出失败")

    return result and admin_token is not None


# ============== Phase 2: 用户模块 ==============
def test_users():
    global admin_token, member_user_id, admin_user_id
    result = True

    add_section("Phase 2: 用户模块 `/users`")

    if not admin_token:
        add_note("需要admin token，跳过用户模块测试", is_warning=True)
        return False

    headers_auth = {"Authorization": f"Bearer {admin_token}"}

    # 2.1 创建用户（用户名与 Phase 1 登录的 member 不同）
    new_user = {
        "username": "testmember2",
        "password": "testpass123",
        "display_name": "测试成员2",
        "role": "member",
        "email": "testmember2@example.com"
    }
    add_api_test("2.1 创建用户", "POST", f"{BASE_URL}/users", new_user,
                 "需要admin权限")

    resp = requests.post(f"{BASE_URL}/users", json=new_user, headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "id", "username"])

    if data and data.get("code") == 200:
        member_user_id = data["data"].get("id")
        ok(f"用户创建成功, id={member_user_id}")
        add_expectation("code", "200")
    elif data and data.get("code") == 409001:
        add_note("用户已存在(code=409001)，跳过创建")
        add_expectation("code", "200 或 409001(已存在)", str(data.get("code")))

    # 2.2 获取用户列表
    add_api_test("2.2 获取用户列表", "GET", f"{BASE_URL}/users?page=1&page_size=20",
                 "需要admin权限")

    resp = requests.get(f"{BASE_URL}/users?page=1&page_size=20", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "items", "total", "page"])

    if data and data.get("code") == 200:
        ok(f"用户列表获取成功，共 {data['data']['total']} 个用户")
        add_expectation("data.items", "数组")
        add_expectation("data.total", "整数")
    else:
        warn("用户列表获取失败")

    # 2.3 获取当前用户信息
    add_api_test("2.3 获取当前用户信息", "GET", f"{BASE_URL}/users/me",
                 "获取登录用户信息")

    resp = requests.get(f"{BASE_URL}/users/me", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "id", "username", "role"])

    if data and data.get("code") == 200:
        admin_user_id = data["data"].get("id")
        ok(f"当前用户: {data['data']['username']}, id={admin_user_id}")
    else:
        warn("获取当前用户失败")

    # 2.4 更新用户信息
    if admin_user_id:
        update_data = {"display_name": "管理员(已修改)", "email": "admin_modified@example.com"}
        add_api_test("2.4 更新用户信息", "PATCH", f"{BASE_URL}/users/{admin_user_id}",
                     update_data, "修改用户信息")

        resp = requests.patch(f"{BASE_URL}/users/{admin_user_id}", json=update_data, headers=headers_auth)
        data = add_response(resp, ["code", "message", "data"])

        if data and data.get("code") == 200:
            ok("用户信息更新成功")
        else:
            warn("用户信息更新失败")

    # 2.5 删除用户（删除刚才创建的 testmember2）
    if member_user_id:
        add_api_test("2.5 删除用户", "DELETE", f"{BASE_URL}/users/{member_user_id}",
                     "删除指定用户")

        resp = requests.delete(f"{BASE_URL}/users/{member_user_id}", headers=headers_auth)
        data = add_response(resp, ["code", "message"])

        if data and data.get("code") == 200:
            ok("用户删除成功")
            member_user_id = None
        else:
            warn("用户删除失败")
    else:
        add_note("跳过删除用户（无 member_user_id）")

    return True


# ============== Phase 3: 文件模块 ==============
def test_files():
    global admin_token, vp_audio_file_id, meeting_audio_file_id

    add_section("Phase 3: 文件模块 `/files`")

    if not admin_token:
        add_note("需要token，跳过文件模块测试", is_warning=True)
        return False

    # 3.1 获取文件列表
    add_api_test("3.1 获取文件列表", "GET", f"{BASE_URL}/files/audio?page=1&page_size=20",
                 "获取已上传文件列表")

    resp = requests.get(f"{BASE_URL}/files/audio?page=1&page_size=20",
                       headers={"Authorization": f"Bearer {admin_token}"})
    data = add_response(resp, ["code", "message", "data", "items", "total"])

    if data and data.get("code") == 200:
        ok(f"文件列表获取成功，共 {data['data']['total']} 个文件")
    else:
        warn("文件列表获取失败")

    # 3.2 上传声纹注册用音频（qinjiajun.wav）
    add_api_test("3.2 上传声纹音频", "POST", f"{BASE_URL}/files/audio",
                 "multipart/form-data", "用于声纹注册")

    vp_audio_path = "tests/qinjiajun.wav"
    if os.path.exists(vp_audio_path):
        add_note(f"使用声纹音频: {vp_audio_path}")
        vp_audio_file_id = _upload_audio(vp_audio_path, "声纹注册测试", "声纹注册音频")
        if vp_audio_file_id:
            add_note(f"声纹音频上传成功, file_id={vp_audio_file_id}", is_warning=False)
            ok(f"声纹音频上传成功")
        else:
            warn("声纹音频上传失败")
            add_note("声纹音频上传失败", is_warning=True)
    else:
        add_note(f"声纹音频文件不存在: {vp_audio_path}", is_warning=True)

    # 3.3 上传会议转写用音频（meeting.wav）
    add_api_test("3.3 上传会议音频", "POST", f"{BASE_URL}/files/audio",
                 "multipart/form-data", "用于会议转写")

    meeting_audio_path = "tests/meeting.wav"
    if os.path.exists(meeting_audio_path):
        add_note(f"使用会议音频: {meeting_audio_path}")
        meeting_audio_file_id = _upload_audio(meeting_audio_path, "会议转写测试", "会议转写音频")
        if meeting_audio_file_id:
            add_note(f"会议音频上传成功, file_id={meeting_audio_file_id}", is_warning=False)
            ok(f"会议音频上传成功")
        else:
            warn("会议音频上传失败")
            add_note("会议音频上传失败", is_warning=True)
    else:
        add_note(f"会议音频文件不存在: {meeting_audio_path}", is_warning=True)

    # 3.4 获取文件详情（meeting 音频）
    if meeting_audio_file_id:
        add_api_test("3.4 获取文件详情", "GET", f"{BASE_URL}/files/audio/{meeting_audio_file_id}",
                     "获取指定文件详细信息")

        resp = requests.get(f"{BASE_URL}/files/audio/{meeting_audio_file_id}",
                            headers={"Authorization": f"Bearer {admin_token}"})
        data = add_response(resp, ["code", "message", "data", "file_id", "meeting_title"])

        if data and data.get("code") == 200:
            ok("文件详情获取成功")
        else:
            warn("文件详情获取失败")
    else:
        add_note("跳过获取文件详情（无 meeting_audio_file_id）")

    return True


# ============== Phase 4: 声纹模块 ==============
def test_voiceprints():
    global admin_token, vp_audio_file_id, test_voiceprint_id

    add_section("Phase 4: 声纹模块 `/voiceprints`")

    if not admin_token:
        add_note("需要token，跳过声纹模块测试", is_warning=True)
        return False

    headers_auth = {"Authorization": f"Bearer {admin_token}"}

    # 4.1 获取声纹列表
    add_api_test("4.1 获取声纹列表", "GET", f"{BASE_URL}/voiceprints?page=1&page_size=20",
                 "获取已注册声纹列表")

    resp = requests.get(f"{BASE_URL}/voiceprints?page=1&page_size=20", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "items", "total"])

    if data and data.get("code") == 200:
        ok(f"声纹列表获取成功，共 {data['data']['total']} 个")
    else:
        warn("声纹列表获取失败")

    # 4.2 注册声纹（用 vp_audio_file_id）
    if vp_audio_file_id:
        vp_data = {
            "file_id": vp_audio_file_id,
            "speaker_name": "秦佳军",
            "speaker_label": "speaker_qinjiajun",
            "time_start": 5.0,
            "time_end": 30.0
        }
        add_api_test("4.2 注册声纹", "POST", f"{BASE_URL}/voiceprints",
                     vp_data, "使用声纹音频注册说话人声纹")

        resp = requests.post(f"{BASE_URL}/voiceprints", json=vp_data, headers=headers_auth)
        data = add_response(resp, ["code", "message", "data", "voiceprint_id", "speaker_name"])

        if data and data.get("code") == 200:
            test_voiceprint_id = data["data"].get("voiceprint_id")
            ok(f"声纹注册成功, voiceprint_id={test_voiceprint_id}")
        elif data and data.get("code") == 500001:
            add_note("声纹注册失败（可能讯飞配置问题）", is_warning=True)
    else:
        add_note("跳过声纹注册（无 vp_audio_file_id）")

    # 4.3 获取声纹详情
    if test_voiceprint_id:
        add_api_test("4.3 获取声纹详情", "GET", f"{BASE_URL}/voiceprints/{test_voiceprint_id}",
                     "获取指定声纹详细信息")

        resp = requests.get(f"{BASE_URL}/voiceprints/{test_voiceprint_id}", headers=headers_auth)
        data = add_response(resp, ["code", "message", "data", "voiceprint_id", "speaker_name"])

        if data and data.get("code") == 200:
            ok("声纹详情获取成功")
        else:
            warn("声纹详情获取失败")
    else:
        add_note("跳过获取声纹详情（无 voiceprint_id）")

    # 4.4 更新声纹
    if test_voiceprint_id:
        update_data = {"speaker_name": "秦佳军（主持人）", "speaker_label": "host_001"}
        add_api_test("4.4 更新声纹", "PATCH", f"{BASE_URL}/voiceprints/{test_voiceprint_id}",
                     update_data, "更新声纹信息")

        resp = requests.patch(f"{BASE_URL}/voiceprints/{test_voiceprint_id}", json=update_data, headers=headers_auth)
        data = add_response(resp, ["code", "message", "data"])

        if data and data.get("code") == 200:
            ok("声纹更新成功")
        else:
            warn("声纹更新失败")
    else:
        add_note("跳过更新声纹（无 voiceprint_id）")

    # 注：4.5 删除声纹已取消，保留声纹用于转写时声纹比对
    if test_voiceprint_id:
        add_note("保留声纹用于后续转写声纹比对（不删除）")

    return True


# ============== Phase 5: 转写模块 ==============
def test_transcriptions():
    global admin_token, meeting_audio_file_id, test_voiceprint_id, test_transcription_id

    add_section("Phase 5: 转写模块 `/transcriptions`")

    if not admin_token:
        add_note("需要token，跳过转写模块测试", is_warning=True)
        return False

    headers_auth = {"Authorization": f"Bearer {admin_token}"}

    # 5.1 获取转写列表
    add_api_test("5.1 获取转写列表", "GET", f"{BASE_URL}/transcriptions?page=1&page_size=20",
                 "获取转写任务列表")

    resp = requests.get(f"{BASE_URL}/transcriptions?page=1&page_size=20", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "items", "total"])

    if data and data.get("code") == 200:
        ok(f"转写列表获取成功，共 {data['data']['total']} 个")
    else:
        warn("转写列表获取失败")

    # 5.2 创建转写任务（用 meeting_audio_file_id + voiceprint_ids）
    if meeting_audio_file_id:
        trans_data = {
            "file_id": meeting_audio_file_id,
            "enable_speaker_diarization": True,
            "language": "autodialect"
        }
        if test_voiceprint_id:
            trans_data["voiceprint_ids"] = [test_voiceprint_id]

        add_api_test("5.2 创建转写任务", "POST", f"{BASE_URL}/transcriptions",
                     trans_data, "上传会议音频创建转写任务（含声纹比对）")

        resp = requests.post(f"{BASE_URL}/transcriptions", json=trans_data, headers=headers_auth)
        data = add_response(resp, ["code", "message", "data", "transcription_id", "status"])

        if data and data.get("code") == 200:
            test_transcription_id = data["data"].get("transcription_id")
            ok(f"转写任务创建成功, transcription_id={test_transcription_id}")
        elif data and data.get("code") == 500001:
            add_note("转写任务创建失败（可能讯飞配置问题）", is_warning=True)
    else:
        add_note("需要先上传会议音频文件才能创建转写任务", is_warning=True)

    # 5.3 获取转写任务详情
    if test_transcription_id:
        add_api_test("5.3 获取转写任务详情", "GET", f"{BASE_URL}/transcriptions/{test_transcription_id}",
                     "获取转写任务详细信息和状态")

        resp = requests.get(f"{BASE_URL}/transcriptions/{test_transcription_id}", headers=headers_auth)
        data = add_response(resp, ["code", "message", "data", "transcription_id", "status", "segments"])

        if data and data.get("code") == 200:
            status = data["data"].get("status")
            ok(f"转写详情获取成功, status={status}")
            add_expectation("status", "completed/processing/failed", status)
        else:
            warn("转写详情获取失败")
    else:
        add_note("跳过获取转写详情（无 transcription_id）")

    return True


# ============== Phase 6: 会议纪要模块 ==============
def test_minutes():
    global admin_token, test_transcription_id, test_minutes_id

    add_section("Phase 6: 会议纪要模块 `/minutes`")

    if not admin_token:
        add_note("需要token，跳过纪要模块测试", is_warning=True)
        return False

    headers_auth = {"Authorization": f"Bearer {admin_token}"}

    # 6.1 获取纪要列表
    add_api_test("6.1 获取纪要列表", "GET", f"{BASE_URL}/minutes?page=1&page_size=20",
                 "获取会议纪要列表")

    resp = requests.get(f"{BASE_URL}/minutes?page=1&page_size=20", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "items", "total"])

    if data and data.get("code") == 200:
        ok(f"纪要列表获取成功，共 {data['data']['total']} 个")
    else:
        warn("纪要列表获取失败")

    # 6.2 生成会议纪要
    if test_transcription_id:
        add_api_test("6.2 生成会议纪要", "POST", f"{BASE_URL}/minutes",
                     {"transcription_id": test_transcription_id, "llm_model": "MiniMax-M2.7-highspeed", "llm_provider": "minimax"},
                     "基于转写结果生成AI会议纪要")

        # 轮询等待转写完成
        max_retries = 30
        retry_interval = 5
        transcription_completed = False

        add_note(f"等待转写完成（最多{max_retries * retry_interval}秒）...")

        for i in range(max_retries):
            resp = requests.get(f"{BASE_URL}/transcriptions/{test_transcription_id}", headers=headers_auth)
            trans_data = resp.json()
            if trans_data and trans_data.get("code") == 200:
                status = trans_data["data"].get("status")
                print(f"  [INFO] 第{i+1}次检查转写状态: {status}")

                if status == "completed":
                    transcription_completed = True
                    add_note("转写已完成，开始生成纪要")
                    break
                elif status == "failed":
                    add_note("转写失败，无法生成纪要", is_warning=True)
                    break

            time.sleep(retry_interval)
        else:
            add_note(f"转写超时({max_retries * retry_interval}秒)，无法生成纪要", is_warning=True)

        if transcription_completed:
            minutes_data = {
                "transcription_id": test_transcription_id,
                "llm_model": "MiniMax-M2.7-highspeed",
                "llm_provider": "minimax",
                "language": "zh_cn"
            }
            add_report(f"**纪要生成请求：**")
            add_report(f"```json")
            add_report(json.dumps(minutes_data, ensure_ascii=False, indent=2))
            add_report(f"```")
            add_report(f"")

            resp = requests.post(f"{BASE_URL}/minutes", json=minutes_data, headers=headers_auth)
            data = add_response(resp, ["code", "message", "data", "minutes_id", "status"])

            if data and data.get("code") == 200:
                test_minutes_id = data["data"].get("minutes_id")
                ok(f"纪要生成成功, minutes_id={test_minutes_id}")
            elif data and data.get("code") == 500001:
                add_note("纪要生成失败（可能LLM配置问题）", is_warning=True)
    else:
        add_note("需要先创建并完成转写任务", is_warning=True)

    # 6.3 获取纪要详情
    if test_minutes_id:
        add_api_test("6.3 获取纪要详情", "GET", f"{BASE_URL}/minutes/{test_minutes_id}",
                     "获取会议纪要详细信息")

        resp = requests.get(f"{BASE_URL}/minutes/{test_minutes_id}", headers=headers_auth)
        data = add_response(resp, ["code", "message", "data", "minutes_id", "sections"])

        if data and data.get("code") == 200:
            ok("纪要详情获取成功")
            sections = data["data"].get("sections", [])
            add_note(f"纪要分段数: {len(sections)}")
        else:
            warn("纪要详情获取失败")
    else:
        add_note("跳过获取纪要详情（无 minutes_id）")

    return True


# ============== Phase 7: 任务模块 ==============
def test_tasks():
    global admin_token, test_minutes_id, test_task_id

    add_section("Phase 7: 任务模块 `/tasks`")

    if not admin_token:
        add_note("需要token，跳过任务模块测试", is_warning=True)
        return False

    headers_auth = {"Authorization": f"Bearer {admin_token}"}

    # 7.1 获取任务列表
    add_api_test("7.1 获取任务列表", "GET", f"{BASE_URL}/tasks?page=1&page_size=20",
                 "获取待办任务列表")

    resp = requests.get(f"{BASE_URL}/tasks?page=1&page_size=20", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "items", "total"])

    if data and data.get("code") == 200:
        ok(f"任务列表获取成功，共 {data['data']['total']} 个")
    else:
        warn("任务列表获取失败")

    # 7.2 从纪要生成任务
    if test_minutes_id:
        add_api_test("7.2 从纪要生成任务", "POST", f"{BASE_URL}/tasks/generate",
                     {"minutes_id": test_minutes_id}, "从会议纪要中提取待办任务")

        # 检查纪要是否完成
        resp = requests.get(f"{BASE_URL}/minutes/{test_minutes_id}", headers=headers_auth)
        minutes_data = resp.json()

        if minutes_data and minutes_data.get("code") == 200:
            status = minutes_data["data"].get("status")
            add_note(f"当前纪要状态: {status}")

            if status == "completed":
                gen_data = {"minutes_id": test_minutes_id}
                add_report(f"**任务生成请求：**")
                add_report(f"```json")
                add_report(json.dumps(gen_data, ensure_ascii=False, indent=2))
                add_report(f"```")
                add_report(f"")

                resp = requests.post(f"{BASE_URL}/tasks/generate", json=gen_data, headers=headers_auth)
                data = add_response(resp, ["code", "message", "data", "tasks", "generated_count"])

                if data and data.get("code") == 200:
                    generated_count = data["data"].get("generated_count", 0)
                    ok(f"任务生成成功，共 {generated_count} 个")
                    if data["data"].get("tasks"):
                        test_task_id = data["data"]["tasks"][0].get("task_id")
                else:
                    warn("任务生成失败")
            else:
                add_note(f"纪要尚未完成(status={status})，无法提取任务", is_warning=True)
    else:
        add_note("需要先有完成的纪要", is_warning=True)

    # 7.3 获取任务详情
    if test_task_id:
        add_api_test("7.3 获取任务详情", "GET", f"{BASE_URL}/tasks/{test_task_id}",
                     "获取指定任务详细信息")

        resp = requests.get(f"{BASE_URL}/tasks/{test_task_id}", headers=headers_auth)
        data = add_response(resp, ["code", "message", "data", "task_id", "title", "status"])

        if data and data.get("code") == 200:
            ok("任务详情获取成功")
        else:
            warn("任务详情获取失败")
    else:
        add_note("跳过获取任务详情（无 task_id）")

    # 7.4 更新任务
    if test_task_id:
        update_data = {
            "title": "任务标题(已修改)",
            "status": "in_progress",
            "priority": "high",
            "notes": "测试更新备注"
        }
        add_api_test("7.4 更新任务", "PATCH", f"{BASE_URL}/tasks/{test_task_id}",
                     update_data, "更新任务信息")

        resp = requests.patch(f"{BASE_URL}/tasks/{test_task_id}", json=update_data, headers=headers_auth)
        data = add_response(resp, ["code", "message", "data"])

        if data and data.get("code") == 200:
            ok("任务更新成功")
        else:
            warn("任务更新失败")
    else:
        add_note("跳过更新任务（无 task_id）")

    # 7.5 删除任务
    if test_task_id:
        add_api_test("7.5 删除任务", "DELETE", f"{BASE_URL}/tasks/{test_task_id}",
                     "删除指定任务")

        resp = requests.delete(f"{BASE_URL}/tasks/{test_task_id}", headers=headers_auth)
        data = add_response(resp, ["code", "message"])

        if data and data.get("code") == 200:
            ok("任务删除成功")
            test_task_id = None
        else:
            warn("任务删除失败")
    else:
        add_note("跳过删除任务（无 task_id）")

    # 7.6 导出任务
    add_api_test("7.6 导出任务", "GET", f"{BASE_URL}/tasks/export?format=json",
                 "导出任务列表")

    resp = requests.get(f"{BASE_URL}/tasks/export?format=json", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data"])

    if data and data.get("code") == 200:
        ok(f"任务导出成功，共 {data['data']['total']} 个")
    else:
        warn("任务导出失败")

    return True


# ============== Phase 8: 任务进度模块 ==============
def test_jobs():
    global test_transcription_id

    add_section("Phase 8: 任务进度模块 `/jobs`")

    if not admin_token:
        add_note("需要token，跳过任务进度模块测试", is_warning=True)
        return False

    headers_auth = {"Authorization": f"Bearer {admin_token}"}

    # 8.1 获取进行中的任务
    add_api_test("8.1 获取进行中的任务", "GET", f"{BASE_URL}/jobs?status=processing",
                 "获取异步任务进度")

    resp = requests.get(f"{BASE_URL}/jobs?status=processing", headers=headers_auth)
    data = add_response(resp, ["code", "message", "data", "items", "total"])

    if data and data.get("code") == 200:
        ok(f"进行中任务获取成功，共 {data['data']['total']} 个")
    else:
        warn("进行中任务获取失败")

    # 8.2 获取指定 Job 详情（使用转写任务创建的 job_id）
    if test_transcription_id:
        resp = requests.get(f"{BASE_URL}/transcriptions/{test_transcription_id}", headers=headers_auth)
        trans_data = resp.json()
        if trans_data and trans_data.get("code") == 200:
            job_id = trans_data["data"].get("job_id")
            if job_id:
                add_api_test("8.2 获取指定Job详情", "GET", f"{BASE_URL}/jobs/{job_id}",
                             "获取指定Job的详细信息")

                resp = requests.get(f"{BASE_URL}/jobs/{job_id}", headers=headers_auth)
                data = add_response(resp, ["code", "message", "data", "job_id", "status", "progress"])

                if data and data.get("code") == 200:
                    ok(f"Job详情获取成功, status={data['data'].get('status')}")
                else:
                    warn("Job详情获取失败")
            else:
                add_note("转写任务无job_id，跳过8.2")
        else:
            add_note("无法获取转写任务信息，跳过8.2")
    else:
        add_note("跳过8.2（无test_transcription_id）")

    return True


# ============== 主函数 ==============
def main():
    print("="*80)
    print("会议系统 API 自动化测试")
    print("="*80)
    print(f"API地址: {BASE_URL}")
    print(f"时间: {datetime.now().isoformat()}")
    print("="*80)

    init_report()

    add_section("测试概览")
    add_report(f"**测试顺序：** 认证 → 用户 → 文件 → 声纹 → 转写 → 纪要 → 任务 → 任务进度")
    add_report(f"**开始时间：** {datetime.now().isoformat()}")
    add_report(f"")

    if not test_auth():
        add_note("认证失败，无法继续测试", is_warning=True)
        add_report("# 测试结果：失败")
        save_report()
        return

    test_users()
    test_files()
    test_voiceprints()
    test_transcriptions()
    test_minutes()
    test_tasks()
    test_jobs()

    # 总结
    add_report("---")
    add_section("测试总结")
    add_report(f"**完成时间：** {datetime.now().isoformat()}")
    add_report(f"")
    add_report(f"**注意：** 部分API需要真实文件(音频)才能完整测试")
    add_report(f"")
    add_report(f"如需完整测试，请准备：")
    add_report(f"1. 音频文件 (mp3/wav/m4a/ogg/flac, 10-60秒用于声纹测试)")
    add_report(f"2. 完整的讯飞配置 (.env中的APP_ID, ACCESS_KEY等)")
    add_report(f"3. 完整的LLM配置 (MiniMax或DeepSeek API Key)")
    add_report(f"")
    add_report(f"---")
    add_report(f"*报告生成时间：{(datetime.now() - report_start_time).total_seconds():.1f}秒*")

    save_report()


if __name__ == "__main__":
    main()
