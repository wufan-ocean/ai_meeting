# API 测试清单

> 每测完一个就勾选 ✅

---

## 1. 认证模块 `/auth`

- [x] `POST /api/v1/auth/login` — 登录（用户名 admin，密码 admin123）
- [x] `POST /api/v1/auth/refresh` — 刷新Token
- [x] `POST /api/v1/auth/logout` — 登出

---

## 2. 用户模块 `/users`

- [x] `GET /api/v1/users/me` — 获取当前用户信息
- [x] `POST /api/v1/users` — 创建用户（需 admin）
- [x] `GET /api/v1/users` — 获取用户列表（需 admin）
- [x] `PATCH /api/v1/users/{user_id}` — 更新用户信息
- [x] `DELETE /api/v1/users/{user_id}` — 删除用户（需 admin）

---

## 3. 文件模块 `/files`

- [x] `POST /api/v1/files/audio` — 上传音频文件（form-data）
- [x] `GET /api/v1/files/audio` — 获取文件列表
- [x] `GET /api/v1/files/audio/{file_id}` — 获取文件详情
- [x] `DELETE /api/v1/files/audio/{file_id}` — 删除文件

---

## 4. 声纹模块 `/voiceprints`

- [x] `POST /api/v1/voiceprints` — 注册声纹（需配置讯飞）
- [x] `GET /api/v1/voiceprints` — 获取声纹列表
- [x] `GET /api/v1/voiceprints/{voiceprint_id}` — 获取声纹详情
- [x] `PATCH /api/v1/voiceprints/{voiceprint_id}` — 更新声纹信息
- [x] `DELETE /api/v1/voiceprints/{voiceprint_id}` — 删除声纹

---

## 5. 转写模块 `/transcriptions`

- [x] `POST /api/v1/transcriptions` — 创建转写任务（需配置讯飞）
- [x] `GET /api/v1/transcriptions` — 获取转写列表
- [x] `GET /api/v1/transcriptions/{transcription_id}` — 获取转写详情
- [x] `PATCH /api/v1/transcriptions/{transcription_id}/segments/{segment_id}` — 更新转写片段

---

## 6. 纪要模块 `/minutes`

- [x] `POST /api/v1/minutes` — 生成会议纪要（需配置 LLM）
- [x] `GET /api/v1/minutes` — 获取纪要列表
- [x] `GET /api/v1/minutes/{minutes_id}` — 获取纪要详情
- [x] `PATCH /api/v1/minutes/{minutes_id}/sections/{section_id}` — 更新纪要分段
- [x] `PUT /api/v1/minutes/{minutes_id}/sections` — 批量更新纪要分段

---

## 7. 任务模块 `/tasks`

- [x] `POST /api/v1/tasks/generate` — 从纪要生成任务
- [x] `GET /api/v1/tasks` — 获取任务列表
- [x] `GET /api/v1/tasks/{task_id}` — 获取任务详情
- [x] `PATCH /api/v1/tasks/{task_id}` — 更新任务
- [x] `DELETE /api/v1/tasks/{task_id}` — 删除任务
- [x] `GET /api/v1/tasks/export` — 导出任务（⚠️ 路由顺序已修复）

---

## 8. 任务进度模块 `/jobs`

- [x] `GET /api/v1/jobs` — 获取所有 Job
- [ ] `GET /api/v1/jobs/{job_id}` — 获取单个 Job 状态（⚠️ Job 表未实际存储数据，返回 404）

---

## 响应格式验证

每次测试后验证响应是否包含以下 5 个字段：
```
code, message, data, timestamp, request_id
```

示例：
```json
{
  "code": 200,
  "message": "success",
  "data": {...},
  "timestamp": "2026-05-07T15:54:25.531196+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 外部依赖说明

| 接口 | 依赖项 | 不配置时的现象 |
|------|--------|--------------|
| 声纹注册 | `.env` 中 `XUNFEI_VP_*` | 返回讯飞接口错误 |
| 转写任务 | `.env` 中 `XUNFEI_TRANS_*` | 返回讯飞接口错误 |
| 生成纪要 | `.env` 中 `MINIMAX_API_KEY` 或 `DEEPSEEK_API_KEY` | 返回 LLM 调用失败 |

---

## Bug 修复记录

| 日期 | Bug | 修复方案 |
|------|-----|---------|
| 2026-05-09 | `/tasks/export` 返回 404006 | 路由顺序错误，`/export` 需在 `/{task_id}` 之前定义 |

---

**测试记录**

| 日期 | 通过数 | 失败数 | 备注 |
|------|--------|--------|------|
| 2026-05-07 | / | / | 统一响应工具已实施，响应格式新增 timestamp/request_id |
| 2026-05-08 | 33 | 2 | 完成首次全量测试，发现 export 路由顺序问题 |
| 2026-05-09 | 34 | 1 | 修复 export 路由顺序，Jobs 模块待优化 |
