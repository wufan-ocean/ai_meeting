# 快速启动（Windows）- API 测试

## 环境要求
- Python 3.10+
- MySQL 5.7+ / 8.0+
- ffmpeg（加入系统PATH）

---

## 第一步：安装依赖

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## 第二步：配置环境变量

```bash
copy .env.example .env
```

编辑 `.env`，修改必填项：
```ini
DATABASE_URL=mysql+pymysql://root:你的MySQL密码@localhost:3306/meeting_system
JWT_SECRET_KEY=随机字符串
```

生成随机字符串：
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 第三步：创建数据库

```bash
mysql -u root -p
```
```sql
CREATE DATABASE meeting_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;
```
```sql
CREATE DATABASE meeting_system_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;
```

## 第四步：创建表（只需一次）

```bash
python -m app.init_db
```

## 第五步：启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --root-path /aimeetingapi
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001 --root-path /aimeetingapitest
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

浏览器打开 http://localhost:8000/docs 查看Swagger文档。

---

## 测试 API（按顺序）

### 1. 登录
在 Swagger 找到 `POST /api/v1/auth/login`，先在 MySQL 创建管理员用户：

```bash
mysql -u root -p meeting_system
```
```sql
INSERT INTO users (id, username, password, display_name, role, is_active, created_at, updated_at)
VALUES (1, 'admin', 'admin123', '管理员', 'admin', 1, NOW(), NOW());
```

然后在 Swagger 登录（用户名 `admin`，密码 `admin123`），复制返回的 `access_token`。

### 2. Authorize
点击 Swagger 右上角 **Authorize**，输入：
```
Bearer 复制的token
```

### 3. 获取当前用户信息
找到 `GET /api/v1/users/me`，点击 Execute。

正常返回用户信息。若返回 401，检查：
- token 是否过期（重新登录）
- 数据库中 `id` 是否与 token 中 `sub` 匹配

### 4. 上传音频文件
找到 `POST /api/v1/files/audio`，在 Body 选择 form-data：

| 字段 | 类型 | 值 |
|------|------|-----|
| `file` | file | 选择一个 mp3/wav 文件 |
| `meeting_title` | string | Q2季度复盘会议 |

点击 Execute，正常返回 `file_id`（如 `file_abc123`）。

### 5. 注册声纹（需配置讯飞）
找到 `POST /api/v1/voiceprints`，Body 填 JSON：

```json
{
  "file_id": "上一步返回的file_id",
  "speaker_name": "张三",
  "time_start": 10,
  "time_end": 40
}
```

**注意：** 需要在 `.env` 配置 `XUNFEI_APP_ID` / `XUNFEI_ACCESS_KEY_ID` / `XUNFEI_ACCESS_KEY_SECRET`，否则会返回讯飞接口错误。

### 6. 创建转写任务（需配置讯飞）
找到 `POST /api/v1/transcriptions`，Body 填 JSON：

```json
{
  "file_id": "file_id",
  "enable_speaker_diarization": true
}
```

### 7. 获取转写状态
找到 `GET /api/v1/transcriptions/{transcription_id}`，填入转写ID。

### 8. 生成会议纪要（需配置 LLM）
找到 `POST /api/v1/minutes`，Body 填 JSON：

```json
{
  "transcription_id": "转写ID",
  "llm_model": "MiniMax-M2.7-highspeed",
  "llm_provider": "minimax"
}
```

**注意：** 需要在 `.env` 配置 `MINIMAX_API_KEY`（使用 minimax 时）或 `DEEPSEEK_API_KEY`（使用 deepseek 时），否则 LLM 调用会失败。

### 9. 提取待办任务
找到 `POST /api/v1/tasks/generate`，Body 填 JSON：

```json
{
  "minutes_id": "纪要ID"
}
```

### 10. 查看任务列表
找到 `GET /api/v1/tasks`，可加参数 `minutes_id=min_xxx` 筛选。

### 11. 导出任务
找到 `GET /api/v1/tasks/export?minutes_id=min_xxx&format=json`。

### 12. 查看异步任务状态
找到 `GET /api/v1/jobs`，返回所有 Job。

找到 `GET /api/v1/jobs/{job_id}`，查看单个 Job 进度。

---

## 完整接口路径速查

| 模块 | 方法 | 路径 | 需外部配置 |
|------|------|------|-----------|
| 认证 | POST | `/api/v1/auth/login` | - |
| 认证 | POST | `/api/v1/auth/refresh` | - |
| 认证 | POST | `/api/v1/auth/logout` | - |
| 用户 | GET | `/api/v1/users/me` | - |
| 用户 | POST | `/api/v1/users` | admin |
| 用户 | GET | `/api/v1/users` | admin |
| 用户 | PATCH | `/api/v1/users/{user_id}` | - |
| 用户 | DELETE | `/api/v1/users/{user_id}` | admin |
| 文件 | POST | `/api/v1/files/audio` | - |
| 文件 | GET | `/api/v1/files/audio` | - |
| 文件 | GET | `/api/v1/files/audio/{file_id}` | - |
| 文件 | DELETE | `/api/v1/files/audio/{file_id}` | - |
| 声纹 | POST | `/api/v1/voiceprints` | 讯飞 |
| 声纹 | GET | `/api/v1/voiceprints` | - |
| 声纹 | GET | `/api/v1/voiceprints/{voiceprint_id}` | - |
| 声纹 | PATCH | `/api/v1/voiceprints/{voiceprint_id}` | - |
| 声纹 | DELETE | `/api/v1/voiceprints/{voiceprint_id}` | - |
| 转写 | POST | `/api/v1/transcriptions` | 讯飞 |
| 转写 | GET | `/api/v1/transcriptions` | - |
| 转写 | GET | `/api/v1/transcriptions/{transcription_id}` | - |
| 转写 | PATCH | `/api/v1/transcriptions/{transcription_id}/segments/{segment_id}` | - |
| 纪要 | POST | `/api/v1/minutes` | LLM |
| 纪要 | GET | `/api/v1/minutes` | - |
| 纪要 | GET | `/api/v1/minutes/{minutes_id}` | - |
| 纪要 | PATCH | `/api/v1/minutes/{minutes_id}/sections/{section_id}` | - |
| 纪要 | PUT | `/api/v1/minutes/{minutes_id}/sections` | - |
| 任务 | POST | `/api/v1/tasks/generate` | - |
| 任务 | GET | `/api/v1/tasks` | - |
| 任务 | GET | `/api/v1/tasks/{task_id}` | - |
| 任务 | PATCH | `/api/v1/tasks/{task_id}` | - |
| 任务 | DELETE | `/api/v1/tasks/{task_id}` | - |
| 任务 | GET | `/api/v1/tasks/export` | - |
| 进度 | GET | `/api/v1/jobs` | - |
| 进度 | GET | `/api/v1/jobs/{job_id}` | - |

---

## 常见错误

| 错误 | 解决方法 |
|------|---------|
| `ModuleNotFoundError` | `pip install -r requirements.txt` |
| 数据库连接失败 | 确认 MySQL 运行中，DATABASE_URL 密码正确 |
| 端口占用 | `netstat -ano \| findstr :8000`，关闭进程或改 `--port 8001` |
| ffmpeg 找不到 | 确认 ffmpeg 已加入系统 PATH，重启终端 |
| 讯飞接口失败 | 检查 `.env` 中 `XUNFEI_*` 配置 |
| LLM 接口失败 | 检查 `.env` 中 `MINIMAX_API_KEY` 或 `DEEPSEEK_API_KEY` 配置 |

---

## 停止服务

`Ctrl + C`

---

## 重新启动

```bash
cd C:\Dev\projects\refactor_meeting\backend
venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```