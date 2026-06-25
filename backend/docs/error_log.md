# 错误日志

## 1. ModuleNotFoundError: No module named 'pydantic_settings'

**原因：** `pydantic-settings` 未安装

**修复：**
```bash
pip install pydantic-settings==2.5.2
```

**解决状态：** ✅ 已修复（已加入 requirements.txt）

---

## 2. NameError: name 'Integer' is not defined (meeting_minutes.py)

**原因：** `meeting_minutes.py` 导入语句漏写 `Integer`

**修复：** 在 `app/models/meeting_minutes.py` 第 3 行添加 `Integer`：
```python
# 错误
from sqlalchemy import Column, String, DateTime, Text, Enum as SQLEnum, ForeignKey

# 正确
from sqlalchemy import Column, String, Integer, DateTime, Text, Enum as SQLEnum, ForeignKey
```

**解决状态：** ✅ 已修复

---

## 3. NameError: name 'DateTime' is not defined (task.py)

**原因：** `task.py` 导入语句只有 `Date` 没有 `DateTime`

**修复：** 在 `app/models/task.py` 第 3 行添加 `DateTime`：
```python
# 错误
from sqlalchemy import Column, String, Integer, Date, Text, Enum as SQLEnum, ForeignKey, JSON

# 正确
from sqlalchemy import Column, String, Integer, Date, DateTime, Text, Enum as SQLEnum, ForeignKey, JSON
```

**解决状态：** ✅ 已修复

---

## 4. SAWarning: Can't validate argument 'onupdate_current_timestamp'

**原因：** `onupdate_current_timestamp` 不是 SQLAlchemy Column 的有效参数，正确参数名是 `onupdate`

**修复：** 将所有 model 文件中的 `onupdate_current_timestamp="CURRENT_TIMESTAMP"` 替换为 `onupdate=func.now()`，并添加 `func` 到 sqlalchemy import

**影响文件：** user.py, audio_file.py, voiceprint.py, transcription.py, meeting_minutes.py, task.py, job.py

**解决状态：** ✅ 已修复

---

## 5. MySQL Invalid default value for 'created_at'

**原因：** `server_default="CURRENT_TIMESTAMP"` 生成的是字符串 `'CURRENT_TIMESTAMP'`，MySQL 需要 SQL 函数 `CURRENT_TIMESTAMP`

**修复：** 改用 `server_default=sql_text("CURRENT_TIMESTAMP")`，同时将 sqlalchemy 的 `text` 函数导入为 `sql_text`（避免与 `TranscriptionSegment.text` 字段名冲突）

**影响文件：** user.py, audio_file.py, voiceprint.py, transcription.py, meeting_minutes.py, task.py, job.py

**解决状态：** ✅ 已修复

---

## 6. 数据库表未创建

**原因：** 数据库创建后没有建表脚本

**修复：** 创建 `app/init_db.py`，一次性建表脚本

```bash
python -m app.init_db
```

**解决状态：** ✅ 已修复（建表脚本已创建）

---

## 7. 插入用户报错：Field 'is_active' doesn't have a default value

**原因：** QUICKSTART 中的 INSERT 语句漏了 `is_active` 字段

**修复：** 补上 `is_active` 字段

```sql
INSERT INTO users (id, username, password, display_name, role, is_active, created_at, updated_at)
VALUES (1, 'admin', 'admin123', '管理员', 'admin', 1, NOW(), NOW());
```

**解决状态：** ✅ 已修复（QUICKSTART 已更新）

---

## 8. Token无效或已过期（401）- sub 必须为字符串

**原因：** `python-jose` 默认要求 JWT payload 中 `sub` 必须是字符串。登录时 `sub` 传入整数 `1`，导致验证失败。

**修复：** 在 `app/main.py` 的 `jwt.decode()` 调用中添加 `options={"verify_sub": False}`：

```python
payload = jwt.decode(
    token,
    settings.jwt_secret_key,
    algorithms=[settings.jwt_algorithm],
    options={"verify_sub": False},
)
```

**解决状态：** ✅ 已修复

---

## 9. API 路径与文档不一致（router 前缀错误）

**原因：** `app/main.py` 中所有 router 挂载时使用的 `prefix` 缺少子路径层级。例如：
- `auth.router` 挂载为 `/api/v1`，导致 `/auth/login` 变成了 `/login`
- `users.router` 挂载为 `/api/v1`，导致 `/users/me` 变成了 `/me`
- `files.router` 挂载为 `/api/v1`，导致 `/files/audio` 变成了 `/audio`

**修复：** 修改 `app/main.py` 中的 router 挂载语句，添加正确的子路径前缀：

```python
# 修改前（错误）
app.include_router(auth.router, prefix=settings.api_v1_prefix, tags=["认证"])
app.include_router(users.router, prefix=settings.api_v1_prefix, tags=["用户"])
app.include_router(files.router, prefix=settings.api_v1_prefix, tags=["文件"])
...

# 修改后（正确）
app.include_router(auth.router, prefix=f"{settings.api_v1_prefix}/auth", tags=["认证"])
app.include_router(users.router, prefix=f"{settings.api_v1_prefix}/users", tags=["用户"])
app.include_router(files.router, prefix=f"{settings.api_v1_prefix}/files", tags=["文件"])
app.include_router(voiceprints.router, prefix=f"{settings.api_v1_prefix}/voiceprints", tags=["声纹"])
app.include_router(transcriptions.router, prefix=f"{settings.api_v1_prefix}/transcriptions", tags=["转写"])
app.include_router(minutes.router, prefix=f"{settings.api_v1_prefix}/minutes", tags=["纪要"])
app.include_router(tasks.router, prefix=f"{settings.api_v1_prefix}/tasks", tags=["任务"])
app.include_router(jobs.router, prefix=f"{settings.api_v1_prefix}/jobs", tags=["任务进度"])
```

**解决状态：** ✅ 已修复（所有路径已与文档一致）

---

## 10. 缺少全局统一响应工具

**原因：** 所有 router 各自手写 dict 响应，缺少 `timestamp` 和 `request_id` 字段，不符合文档第 1.2 节定义。

**修复：** 创建 `app/utils/response.py`，实现全局响应工具函数：

```python
def success(data=None, message="success", code=200) -> dict
def success_list(items, total, page, page_size) -> dict
def error(code, message, data=None) -> dict
# + 常用错误码快捷函数（user_not_found, file_not_found 等）
```

所有 8 个 router 的所有 API 改用 `app/utils/response.py` 中的函数返回响应。

**影响文件：**
- 新增：`app/utils/response.py`
- 修改：`app/routers/auth.py`、`users.py`、`files.py`、`voiceprints.py`、`transcriptions.py`、`minutes.py`、`tasks.py`、`jobs.py`

**响应格式（符合文档 1.2 节）：**
```json
{
  "code": 200,
  "message": "success",
  "data": {...},
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "uuid-v4"
}
```

**解决状态：** ✅ 已修复

---

## 12. API 文档响应示例缺少统一字段

**原因：** 文档第 1.2 节已定义统一响应结构（含 `timestamp` 和 `request_id`），但所有响应示例均未包含这两个字段，导致文档与实际实现不一致。

**修复：** 更新 `meeting_system_api_docs.md`，为所有响应示例补全 `timestamp` 和 `request_id` 字段。

**额外修正：**
- 7.2 节（获取会议纪要详情）section 的 `content` 改为字符串格式（原文档多行结构与实际实现不符）
- 7.2 节 section 数量改为 6 个（与实际实现一致）
- 7.1 节响应示例 status 改为 `completed`（原文档写 pending，与实际同步生成行为一致）

**影响文件：**
- `meeting_system_api_docs.md` — 第 2-9 章所有响应示例、第 11 章错误响应示例

**解决状态：** ✅ 已修复

---

## 13. Swagger 文档 Example Value 显示 "string"

**原因：** Pydantic schema 未配置 `json_schema_extra`，OpenAPI 文档只能显示类型名 `string`，无法显示完整的响应结构。

**修复：**
1. 更新全部 7 个 schema 文件，为每个 Response Model 添加 `ConfigDict(json_schema_extra={"examples": [...]})`
2. 更新全部 8 个 router，为每个端点添加 `responses={200: {"content": {"application/json": {"example": {...}}}}}` 参数

**影响文件：**
- `app/schemas/common.py` — BaseResponse、PaginatedResponse、ErrorResponse
- `app/schemas/auth.py` — LoginResponse、RefreshResponse
- `app/schemas/user.py` — UserResponse、UserListItem、CurrentUserResponse
- `app/schemas/file.py` — AudioFileUploadResponse、AudioFileListItem、AudioFileDetail
- `app/schemas/voiceprint.py` — VoiceprintResponse、VoiceprintListItem
- `app/schemas/transcription.py` — TranscriptionSegment、TranscriptionResponse、TranscriptionListItem
- `app/schemas/minutes.py` — MinutesSectionResponse、MinutesResponse、MinutesListItem
- `app/schemas/task.py` — TaskResponse、TaskListItem、TaskGenerateResponse、TaskExportResponse
- `app/routers/auth.py` — login、refresh、logout
- `app/routers/users.py` — create_user、list_users、get_me、update_user、delete_user
- `app/routers/files.py` — upload_audio、list_audio_files、get_audio_file、delete_audio_file
- `app/routers/voiceprints.py` — register_voiceprint、list_voiceprints、get_voiceprint、update_voiceprint、delete_voiceprint
- `app/routers/transcriptions.py` — create_transcription、get_transcription、list_transcriptions、update_segment
- `app/routers/minutes.py` — create_minutes、get_minutes、update_section、batch_update_sections、list_minutes
- `app/routers/tasks.py` — generate_tasks、list_tasks、get_task、update_task、delete_task、export_tasks
- `app/routers/jobs.py` — get_job、list_jobs

**解决状态：** ✅ 已修复

---

## 14. LLM Provider 切换为 MiniMax + DeepSeek

**原因：** 项目仅支持 MiniMax 和 DeepSeek，移除 anthropic / openai / zhipu / qianwen。

**修复：**
1. `app/config.py` — 删除 `anthropic_api_key` / `openai_api_key` / `zhipu_api_key`，新增 `minimax_api_key` / `minimax_base_url` / `deepseek_api_key` / `deepseek_base_url`
2. `app/services/minutes_service.py` — 删除 `_call_anthropic` / `_call_openai` / `_call_zhipu`，新增 `_call_minimax` / `_call_deepseek`，都复用 OpenAI SDK
3. `app/schemas/minutes.py` — `llm_provider` 枚举改为 `Literal["minimax", "deepseek"]`，示例更新
4. `meeting_system_api_docs.md` — 更新 7.1 节 LLM 模型列表和所有相关示例
5. `.env` — 替换旧的 LLM key 为新的

**影响文件：**
- `app/config.py`
- `app/services/minutes_service.py`
- `app/schemas/minutes.py`
- `meeting_system_api_docs.md`
- `.env`

**解决状态：** ✅ 已修复

---

## 15. NameError: name 'urllib' is not defined (xunfei_auth.py)

**原因：** `app/utils/xunfei_auth.py` 中 `quote` 函数使用 `urllib.parse.quote()` 形式调用，但只导入了 `urlencode`，未导入 `quote`。

**修复：** 修改导入语句和调用：
```python
# 错误
from urllib.parse import urlencode
urllib.parse.quote(str(v), safe='')

# 正确
from urllib.parse import quote, urlencode
quote(str(v), safe='')
```

**影响文件：** `app/utils/xunfei_auth.py`

**解决状态：** ✅ 已修复

---

## 16. GET /jobs/{job_id} 返回 404006 "任务不存在"（应为"任务进度不存在"）

**原因：** `app/routers/jobs.py` 中查询 Job 不存在时返回的错误码 `404006`（任务不存在），与 Job 类型不符。

**修复：** 将错误码改为 `404005`（任务进度不存在）：
```python
# 错误
return error(404006, "任务不存在")

# 正确
return error(404005, "任务进度不存在")
```

**影响文件：** `app/routers/jobs.py`

**解决状态：** ✅ 已修复

---

## 17. GET /tasks/export 空列表时返回 404（应返回 200 空列表）

**原因：** `app/routers/tasks.py` 中 `export_tasks` 函数在查询结果为空时使用了 `error()` 返回 404006，导致导出空任务列表时返回错误。

**修复：** 查询结果为空时直接返回成功响应（含空列表），不再调用 `error()`。

**影响文件：** `app/routers/tasks.py`

**解决状态：** ✅ 已修复

---

## 18. 转写任务提交后永远卡在 processing（缺少后台结果处理）

**原因：** `POST /transcriptions` 上传音频到讯飞后立即返回，`TranscriptionService.poll_and_parse()` 从未被调用，没有任何程序去讯飞拿结果并更新数据库。

**修复：** 使用 FastAPI `BackgroundTasks` 添加 `_poll_transcription_result()` 后台任务。上传讯飞成功后启动后台轮询，讯飞返回结果后自动写入数据库并更新状态为 `completed`。

**影响文件：** `app/routers/transcriptions.py`

**解决状态：** ✅ 已修复

---

## 19. 转写片段 confidence 硬编码为 0.9，未提取讯飞 st.score

**原因：** `TranscriptionService.poll_and_parse()` 在解析讯飞 lattice 结果时，`confidence` 字段硬编码为 `0.9`，未从讯飞返回的 `st.score` 字段提取。

**文档依据：** `meeting_system_api_docs.md` v1.2.0 第 13.4 节明确 `score = float(st.get("score", 0.9))` 应作为识别置信度来源。

**修复：** 解析 lattice 时增加 `score = float(st.get("score", 0.9))` 提取，用 `confidence: score` 替代硬编码值。

**影响文件：** `app/services/transcription_service.py`

**解决状态：** ✅ 已修复

---

## 20. map_speaker_names 定义后从未调用，声纹比对功能完全未启用

**原因：** `TranscriptionService.map_speaker_names()` 方法已定义（实现逻辑正确），但 `_poll_transcription_result` 后台任务中从未调用它，导致转写结果的 `speaker_name` 和 `matched_voiceprint_id` 始终为 null，声纹比对功能形同虚设。

**文档依据：** `meeting_system_api_docs.md` v1.2.0 第 13.4 节完整流程第 6 步明确要求调用声纹比对映射。

**修复：** 在 `_poll_transcription_result` 中：
1. 查询用户所有 status="registered" 且 xunfei_feature_id 不为空的声纹，构建 `xunfei_feature_id → voiceprint` 映射
2. `poll_and_parse()` 调用后、写入 DB 前，插入 `map_speaker_names()` 调用

**影响文件：** `app/routers/transcriptions.py`

**解决状态：** ✅ 已修复

---

## 21. poll_and_parse 解析 lattice 时访问路径错误，KeyError: 'cw'

**原因：** `TranscriptionService.poll_and_parse()` 解析讯飞 `lattice` 结果时，对 `st.rt[].ws` 结构理解错误。代码写成 `ws["cw"]`，但讯飞实际返回的 `ws` 是 `{'ws': [list of cw items], 'wb': 4, 'we': 12}`，`cw` 在 `ws['ws'][j]['cw']` 里，不是 `ws['cw']`。

**现象：** 数据库 `transcriptions.error_message = 'cw'`，转写状态直接变 `failed`。

**修复：** 调整 text 提取的三层嵌套访问路径：
```python
# 错误：
for ws in st["rt"]:
    for cw in ws["cw"]:

# 正确：
for w in st["rt"]:
    for ws_item in w["ws"]:
        for cw in ws_item["cw"]:
```

**影响文件：** `app/services/transcription_service.py`

**解决状态：** ✅ 已修复

---

## 22. _build_full_text 无法处理 dict 类型的 segments

**原因：** `_build_full_text` 使用属性访问（`seg.time_start`、`seg.speaker_name`），但 `poll_and_parse` 返回的是 dict 列表，dict 没有属性访问。

**现象：** `AttributeError: 'dict' object has no attribute 'time_start'`，转写状态变 `failed`。

**修复：** `_build_full_text` 内部用 `_get_field()` 统一处理 dict 和对象两种访问方式。

**影响文件：** `app/routers/transcriptions.py`

**解决状态：** ✅ 已修复

---

## 23. completed_at 使用 Unix 时间戳而非 DateTime 格式

**原因：** `_poll_transcription_result` 使用 `time.time()` 返回 Unix timestamp 写入 `completed_at` 字段，但数据库 `completed_at` 是 `DateTime` 类型，MySQL 无法将 `1778219044.577304` 解析为日期时间。

**现象：** `OperationalError: (1292, "Incorrect datetime value: '1778219044.577304' for column 'completed_at'"`），转写状态永远卡在 `processing`。

**修复：** 将 `time.time()` 改为 `datetime.now()`，导入顶层 `from datetime import datetime`。

**影响文件：** `app/routers/transcriptions.py`

**解决状态：** ✅ 已修复
---

## 24. 删除转写/纪要 500 错误（外键约束导致）

**原因：** 删除转写任务时，只删除了 `transcription_segments`，但 `meeting_minutes` 也关联该 `transcription_id`，外键约束导致删除失败。同理，删除纪要时只删除了 `minutes_sections`，但 `tasks` 也关联该 `minutes_id`。

**修复：**

删除 transcription 时，级联删除：
- transcription_segments
- meeting_minutes
- minutes_sections（通过 meeting_minutes）

删除 minutes 时，级联删除：
- tasks
- minutes_sections

**影响文件：**
- `app/routers/transcriptions.py` — delete_transcription
- `app/routers/minutes.py` — delete_minutes

**解决状态：** ✅ 已修复

---

## 25. Task 生成用正则解析，不安全且字段不完整

**原因：** 原 `TaskService.extract_tasks_from_minutes()` 用正则从"待办任务"章节解析 `【负责人】描述` 格式，存在风险（格式稍有变化就解析失败），且无法利用转写原文的细节信息。生成字段也只有 title/description/assignee_name/due_date/priority/source_section，缺少 RACI 相关字段、deliverable、tags、planned_start 等。

**修复：**
1. `app/services/task_service.py` — 替换正则解析为 LLM 调用（MiniMax/DeepSeek），新增 `TASK_SYSTEM_PROMPT`（综合会议纪要+转写原文提取任务），新增 `_call_llm()` 方法，复用 OpenAI SDK
2. `app/schemas/task.py` — `TaskGenerateRequest` 新增 `llm_provider`（默认 "minimax"）、`llm_model`（默认 "MiniMax-M2.7-highspeed"）
3. `app/routers/tasks.py` — `generate_tasks` 路由将 `transcription.full_text` 传入 service；Task 写入时填充所有 RACI 相关字段（accountable/informed/consulted/department/deliverable/tags/planned_start）

**影响文件：**
- `app/services/task_service.py`
- `app/schemas/task.py`
- `app/routers/tasks.py`

**解决状态：** ✅ 已修复

---

## 26. 会议纪要从 7 章节改为 6 章节

**原因：** 原纪要 7 章节（会议基本信息/会议议程/讨论内容摘要/决策事项/待办任务/风险与遗留问题/下次会议安排）结构冗余，"会议议程"和"讨论内容摘要"可合并，"风险与遗留问题"和"下次会议安排"内容较少可并入"其他补充说明"，改为更精简的 6 章节结构。

**修复：**
1. `app/services/minutes_service.py` — `LLM_SYSTEM_PROMPT` 替换为新 prompt（6章节）；`FIXED_SECTION_TITLES` 更新为 6 项新标题；注释 `确保7个` 改为 `确保6个`
2. `docs/meeting_system_api_docs.md` — 章节定义表（sort_order 1-6）、LLM prompt 模板、7.2/7.3 响应示例中的 sections 全部更新为新 6 章节

**新 6 章节：**
1. 会议基本信息
2. 会议主题与背景
3. 主要议题与讨论内容
4. 决策与结论
5. 待办事项与后续跟进
6. 其他补充说明

**影响文件：**
- `app/services/minutes_service.py`
- `docs/meeting_system_api_docs.md`

**解决状态：** ✅ 已修复

---

## 27. POST /tasks/generate NameError: name 'transcription' is not defined

**原因：** `generate_tasks` 路由中直接使用了 `transcription.full_text`，但 `transcription` 变量从未被查询/定义。

**修复：**
```python
# 错误
transcription_text=transcription.full_text or "",

# 正确：先查 Transcription
transcription = db.query(Transcription).filter(
    Transcription.id == minutes.transcription_id
).first()
transcription_text=transcription.full_text or "" if transcription else "",
```

并补充 `Transcription` 到 import 语句。

**影响文件：** `app/routers/tasks.py`

**解决状态：** ✅ 已修复

---

## 28. GET /tasks 列表和详情接口字段不完整，与 generate 接口不一致

**原因：** `/tasks/generate` 返回完整的 RACI 字段（informed/consulted/department/deliverable/tags/planned_start），但 `GET /tasks` 列表和 `GET /tasks/{task_id}` 详情只返回部分字段，swagger 示例也未更新。

**修复：**
1. `GET /tasks` 列表返回字段补全：informed、consulted、department、deliverable、tags、planned_start（移除 meeting_title）
2. `GET /tasks/{task_id}` 详情返回字段移除 meeting_title（其余字段已完整）
3. 更新两接口的 swagger example

**影响文件：** `app/routers/tasks.py`

**解决状态：** ✅ 已修复

**文档同步更新：** `docs/meeting_system_api_docs.md` 第 8.2 节和 8.3 节响应示例已同步更新

---

## 29. 认证失败返回格式不标准（`{"detail": "..."}` 而非统一错误格式）

**原因：** `app/main.py` 中 `get_current_user` 和 `get_current_admin` 在 token 验证失败时抛出 FastAPI 原生 `HTTPException`，返回格式为 `{"detail": "..."}`，不符合接口文档第 1.2 节定义的统一错误响应格式。

**影响 API：** 所有需要认证的 API（认证失败时）

| 场景 | 原 detail | 业务 code | message |
|------|---------|---------|---------|
| token 有效但 sub 为空 | "Token无效" | 401003 | Token无效 |
| JWT 解码失败（过期/签名错误） | "Token无效或已过期" | 401002 | Token已过期或无效 |
| 用户不存在/已禁用 | "用户不存在" | 401001 | 用户不存在 |
| 非管理员访问 admin 接口 | "需要管理员权限" | 403001 | 需要管理员权限 |

**修复：**
1. 创建 `AuthException` 自定义异常类，携带 `code` 和 `message`
2. `get_current_user` / `get_current_admin` 改为抛出 `AuthException`（替代 `HTTPException`）
3. 注册 `@app.exception_handler(AuthException)` 将异常转换为标准 JSON 响应格式（`code` + `message` + `data` + `timestamp` + `request_id`）

**影响文件：** `app/main.py`

**解决状态：** ✅ 已修复

---

## 30. 声纹列表搜索参数单一，只支持姓名

**原因：** `GET /voiceprints` 只有一个 `keyword` 参数，仅能模糊搜索 `speaker_name`，不支持按工号（`speaker_label`）搜索。

**修复：**
- 删除 `keyword` 参数
- 新增 `name_keyword`（按说话人姓名模糊搜索）和 `label_keyword`（按工号/label 模糊搜索），均为 Optional
- 两者独立过滤，同时传时为 AND 关系

**影响文件：** `app/routers/voiceprints.py`

**解决状态：** ✅ 已修复

---

## 31. 声纹比对失败，speaker_name 显示"未知说话人_xxx"

**原因：** `map_speaker_names` 中把讯飞返回的 `rl`（即 `role_num_str`）当成数字索引处理（`int() - 1`），但 voiceprint 模式下 `rl` 直接就是 `xunfei_feature_id` 字符串，无法转为 int，报 ValueError 后直接标记为"未知说话人"。

**修复：**
1. 优先用 `role_num_str` 直接去 `feature_ids` 列表中匹配（voiceprint 模式）
2. 匹配成功则用 `voiceprint_map` 查 speaker_name
3. 兜底再用 `int() - 1` 当数字索引处理（general 模式）

**影响文件：** `app/services/transcription_service.py`

**解决状态：** ✅ 已修复

---

## 32. 后台任务声纹映射使用用户全部声纹，而非请求指定的声纹

**原因：** `_poll_transcription_result` 函数签名只有 `transcription_id, order_id, file_id, owner_id`，未接收请求时传入的 `feature_ids` 和 `voiceprint_map`。后台任务启动后自行查询用户**所有已注册**声纹做映射，超过讯飞支持的 64 个声纹上限，同时导致映射结果不准确。

**修复：**
1. `_poll_transcription_result` 函数签名增加 `feature_ids: list[str]` 和 `voiceprint_map: dict` 参数
2. `create_transcription` 在创建后台任务时把这两个参数传进去
3. 后台任务删除重新查询声纹的逻辑，直接使用传入的映射

**影响文件：** `app/routers/transcriptions.py`

**解决状态：** ✅ 已修复

---

## 33. 缺少全局 API 请求日志记录

**原因：** 项目没有任何请求日志基础设施，每次 API 调用不记录访问日志，出问题无法追踪。

**修复：**
1. 新增 `app/utils/logger.py`：按天轮转（保留 30 天）+ 按大小轮转（100MB 切文件），目录结构 `logs/YYYY-MM/app.log`
2. 新增 `app/middleware/request_log.py`：每次请求记录方法、路径、用户、响应时间、业务 code
3. 新增 `app/middleware/error_log.py`：捕获所有 500 未处理异常，写完整堆栈到 `error.log`
4. 跳过 `/health`、`/docs`、`/redoc` 等健康检查路径的日志记录

**影响文件：**
- 新增：`app/utils/logger.py`、`app/middleware/request_log.py`、`app/middleware/error_log.py`
- 修改：`app/main.py`

**解决状态：** ✅ 已修复
