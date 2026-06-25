# 会议转写与AI纪要系统 — 完整API文档

**版本：** v1.2.0
**技术栈：** Python (FastAPI) + Vue 3 + MySQL
**Base URL：** `https://api.yourdomain.com/api/v1`
**认证方式：** Bearer Token (JWT)
**文档更新日期：** 2026-05-08

---

## 目录

1. [全局约定](#1-全局约定)
2. [认证模块 `/auth`](#2-认证模块-auth)
3. [用户模块 `/users`](#3-用户模块-users)
4. [文件上传模块 `/files`](#4-文件上传模块-files)
5. [声纹管理模块 `/voiceprints`](#5-声纹管理模块-voiceprints)
6. [转写任务模块 `/transcriptions`](#6-转写任务模块-transcriptions)
7. [会议纪要模块 `/minutes`](#7-会议纪要模块-minutes)
8. [待办任务模块 `/tasks`](#8-待办任务模块-tasks)
9. [任务进度模块 `/jobs`](#9-任务进度模块-jobs)
10. [数据库设计](#10-数据库设计)
11. [错误码规范](#11-错误码规范)
12. [讯飞声纹接口对接说明（内部）](#12-讯飞声纹接口对接说明内部)
13. [讯飞转写接口对接说明（内部）](#13-讯飞转写接口对接说明内部)
14. [前端状态保留规范](#14-前端状态保留规范)
15. [会议纪要固定格式规范](#15-会议纪要固定格式规范)

---

## 1. 全局约定

### 1.1 请求规范

| 项目 | 约定 |
|------|------|
| 协议 | HTTPS |
| 编码 | UTF-8 |
| 请求体格式 | `application/json`（文件上传除外，使用 `multipart/form-data`） |
| 认证头 | `Authorization: Bearer <token>` |
| 时间格式 | ISO 8601，如 `2026-05-07T10:00:00+08:00` |

### 1.2 统一响应结构

所有接口均返回以下结构：

```json
{
  "code": 200,
  "message": "success",
  "data": { },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "uuid-v4"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | integer | 业务状态码（见第11节） |
| `message` | string | 简短描述 |
| `data` | object/array/null | 实际返回数据 |
| `timestamp` | string | 服务器响应时间，北京时间 ISO 8601 格式 |
| `request_id` | string | 请求唯一ID，用于排查问题 |

### 1.3 分页结构

涉及列表的接口，`data` 统一包含：

```json
{
  "items": [],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5
}
```

### 1.4 权限说明

| 角色 | 说明 |
|------|------|
| `admin` | 系统管理员，可访问所有资源 |
| `member` | 普通用户，只能访问自己的资源 |

---

## 2. 认证模块 `/auth`

### 2.1 用户登录

```
POST /api/v1/auth/login
```

**请求体：**

```json
{
  "username": "string",
  "password": "string"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `username` | string | ✅ | 用户名 |
| `password` | string | ✅ | 明文密码（系统要求明文存储） |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "Bearer",
    "expires_in": 86400,
    "user": {
      "id": 1,
      "username": "zhangsan",
      "role": "member",
      "display_name": "张三"
    }
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 2.2 刷新Token

```
POST /api/v1/auth/refresh
```

**请求体：**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...(new)",
    "expires_in": 86400
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 2.3 登出

```
POST /api/v1/auth/logout
Authorization: Bearer <token>
```

**请求体：** 无

**响应示例：**

```json
{
  "code": 200,
  "message": "已退出登录",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 3. 用户模块 `/users`

### 3.1 创建用户（管理员）

```
POST /api/v1/users
Authorization: Bearer <admin_token>
```

**请求体：**

```json
{
  "username": "lisi",
  "password": "123456",
  "display_name": "李四",
  "role": "member",
  "email": "lisi@example.com"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `username` | string | ✅ | 唯一用户名，3-30字符 |
| `password` | string | ✅ | 明文密码 |
| `display_name` | string | ✅ | 显示名称 |
| `role` | string | ✅ | `admin` / `member` |
| `email` | string | ❌ | 邮箱地址 |

**响应示例：**

```json
{
  "code": 200,
  "message": "用户创建成功",
  "data": {
    "id": 5,
    "username": "lisi",
    "display_name": "李四",
    "role": "member",
    "email": "lisi@example.com",
    "created_at": "2026-05-07T10:00:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 3.2 获取用户列表（管理员）

```
GET /api/v1/users?page=1&page_size=20
Authorization: Bearer <admin_token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | ❌ | 页码，默认1 |
| `page_size` | integer | ❌ | 每页条数，默认20，最大100 |
| `keyword` | string | ❌ | 按用户名/显示名搜索 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 1,
        "username": "zhangsan",
        "display_name": "张三",
        "role": "admin",
        "created_at": "2026-01-01T00:00:00+08:00"
      }
    ],
    "total": 10,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 3.3 获取当前用户信息

```
GET /api/v1/users/me
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "username": "zhangsan",
    "display_name": "张三",
    "role": "member",
    "email": "zhangsan@example.com",
    "created_at": "2026-01-01T00:00:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 3.4 更新用户信息

```
PATCH /api/v1/users/{user_id}
Authorization: Bearer <token>
```

**Path 参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| `user_id` | integer | 用户ID，普通用户只能修改自己 |

**请求体（字段均为可选）：**

```json
{
  "display_name": "张三(新)",
  "email": "new@example.com",
  "password": "newpassword123"
}
```

**响应示例：**

```json
{
  "code": 200,
  "message": "用户信息已更新",
  "data": {
    "id": 1,
    "username": "zhangsan",
    "display_name": "张三(新)",
    "email": "new@example.com"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 3.5 删除用户（管理员）

```
DELETE /api/v1/users/{user_id}
Authorization: Bearer <admin_token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "用户已删除",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 4. 文件上传模块 `/files`

### 4.1 上传会议音频文件

```
POST /api/v1/files/audio
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**表单字段：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file` | file | ✅ | 音频文件，支持 mp3/wav/m4a/ogg/flac，最大500MB |
| `meeting_title` | string | ✅ | 会议标题 |
| `meeting_date` | string | ❌ | 会议日期，ISO 8601，默认为上传时间 |
| `description` | string | ❌ | 备注说明 |

**响应示例：**

```json
{
  "code": 200,
  "message": "文件上传成功",
  "data": {
    "file_id": "file_abc123",
    "original_name": "meeting_2026.mp3",
    "storage_path": "/storage/audio/2026/05/file_abc123.mp3",
    "file_size": 52428800,
    "duration_seconds": 3600,
    "format": "mp3",
    "meeting_title": "Q2季度复盘会议",
    "meeting_date": "2026-05-07T10:00:00+08:00",
    "owner_id": 1,
    "created_at": "2026-05-07T10:05:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 4.2 获取文件列表

```
GET /api/v1/files/audio?page=1&page_size=20
Authorization: Bearer <token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | ❌ | 页码，默认1 |
| `page_size` | integer | ❌ | 每页条数，默认20 |
| `keyword` | string | ❌ | 会议标题搜索 |
| `start_date` | string | ❌ | 开始日期筛选 |
| `end_date` | string | ❌ | 结束日期筛选 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "file_id": "file_abc123",
        "original_name": "meeting_2026.mp3",
        "file_size": 52428800,
        "duration_seconds": 3600,
        "meeting_title": "Q2季度复盘会议",
        "meeting_date": "2026-05-07T10:00:00+08:00",
        "transcription_status": "completed",
        "created_at": "2026-05-07T10:05:00+08:00"
      }
    ],
    "total": 50,
    "page": 1,
    "page_size": 20,
    "total_pages": 3
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 4.3 获取文件详情

```
GET /api/v1/files/audio/{file_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "file_id": "file_abc123",
    "original_name": "meeting_2026.mp3",
    "storage_path": "/storage/audio/2026/05/file_abc123.mp3",
    "file_size": 52428800,
    "duration_seconds": 3600,
    "format": "mp3",
    "meeting_title": "Q2季度复盘会议",
    "meeting_date": "2026-05-07T10:00:00+08:00",
    "owner_id": 1,
    "transcription_status": "completed",
    "transcription_id": "trans_xyz789",
    "minutes_id": "min_001",
    "created_at": "2026-05-07T10:05:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 4.4 删除音频文件

```
DELETE /api/v1/files/audio/{file_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "文件已删除",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 5. 声纹管理模块 `/voiceprints`

### 5.1 注册声纹

通过上传的音频文件提取并注册说话人声纹，保存至数据库供后续比对使用。

```
POST /api/v1/voiceprints
Authorization: Bearer <token>
```

**请求体：**

```json
{
  "file_id": "file_abc123",
  "speaker_name": "张三",
  "speaker_label": "speaker_001",
  "time_start": 10.5,
  "time_end": 40.5
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | ✅ | 已上传的音频文件ID |
| `speaker_name` | string | ✅ | 说话人姓名（用于展示） |
| `speaker_label` | string | ❌ | 说话人标识符，不填则自动生成 |
| `time_start` | float | ❌ | 截取声纹的音频起始秒数，不填使用全段 |
| `time_end` | float | ❌ | 截取声纹的音频结束秒数 |

**响应示例：**

```json
{
  "code": 200,
  "message": "声纹注册成功",
  "data": {
    "voiceprint_id": "vp_00123",
    "speaker_name": "张三",
    "speaker_label": "speaker_001",
    "file_id": "file_abc123",
    "xunfei_feature_id": "20250918230019446ygDeLdBoiC08RTKG",
    "status": "registered",
    "created_at": "2026-05-07T10:10:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 5.2 获取声纹列表

```
GET /api/v1/voiceprints?page=1&page_size=20
Authorization: Bearer <token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | ❌ | 页码，默认1 |
| `page_size` | integer | ❌ | 每页条数，默认20 |
| `name_keyword` | string | ❌ | 按说话人姓名模糊搜索 |
| `label_keyword` | string | ❌ | 按工号/label模糊搜索 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "voiceprint_id": "vp_00123",
        "speaker_name": "张三",
        "speaker_label": "speaker_001",
        "xunfei_feature_id": "20250918230019446ygDeLdBoiC08RTKG",
        "status": "registered",
        "created_at": "2026-05-07T10:10:00+08:00"
      }
    ],
    "total": 5,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 5.3 获取声纹详情

```
GET /api/v1/voiceprints/{voiceprint_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "voiceprint_id": "vp_00123",
    "speaker_name": "张三",
    "speaker_label": "speaker_001",
    "file_id": "file_abc123",
    "xunfei_feature_id": "20250918230019446ygDeLdBoiC08RTKG",
    "status": "registered",
    "created_at": "2026-05-07T10:10:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 5.4 更新声纹信息

```
PATCH /api/v1/voiceprints/{voiceprint_id}
Authorization: Bearer <token>
```

**请求体（字段均为可选）：**

```json
{
  "speaker_name": "张三（主持人）",
  "speaker_label": "host_001"
}
```

**响应示例：**

```json
{
  "code": 200,
  "message": "声纹信息已更新",
  "data": {
    "voiceprint_id": "vp_00123",
    "speaker_name": "张三（主持人）",
    "speaker_label": "host_001"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 5.5 删除声纹

```
DELETE /api/v1/voiceprints/{voiceprint_id}
Authorization: Bearer <token>
```

**注意**：删除声纹后，该声纹在历史转写片段中的 `matched_voiceprint_id` 和 `speaker_name` 保留不变（仅标记该声纹已从系统移除，不级联删除或修改已生成的转写片段数据）。

**响应示例：**

```json
{
  "code": 200,
  "message": "声纹已删除",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 6. 转写任务模块 `/transcriptions`

### 6.1 创建转写任务（含声纹比对）

发起转写任务，后端调用讯飞接口执行转写，同时利用已注册声纹信息实现多说话人自动识别。

```
POST /api/v1/transcriptions
Authorization: Bearer <token>
```

**请求体：**

```json
{
  "file_id": "file_abc123",
  "enable_speaker_diarization": true,
  "voiceprint_ids": ["vp_00123", "vp_00456"],
  "language": "zh_cn",
  "callback_url": "https://yourapp.com/webhook/transcription"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | ✅ | 要转写的音频文件ID |
| `enable_speaker_diarization` | boolean | ❌ | 是否启用多说话人分离，默认 `true` |
| `voiceprint_ids` | array | ❌ | 参与比对的声纹ID列表，不填则使用用户所有声纹 |
| `language` | string | ❌ | 识别语言：<br>`autodialect` — 自动检测中英+方言（**默认，推荐会议场景使用**）<br>`autominor` — 37语种自动检测 |
| `callback_url` | string | ❌ | 任务完成后的回调地址 |

**声纹比对比知识点**：
- `voiceprint_ids` 顺序与转写结果中说话人编号对应（第1个声纹对应 `speaker_1`，第2个对应 `speaker_2`，以此类推）
- 声纹比对依赖特征匹配效果，会议录音质量差（噪音大、多人同时说话）时识别效果下降
- 若未传 `voiceprint_ids`，系统使用通用角色分离（盲分），只能分出说话人数量，无法得知具体是哪位说话人
- `featureIds` 最多传64个（讯飞限制）

**响应示例（任务已提交，异步处理）：**

```json
{
  "code": 200,
  "message": "转写任务已提交",
  "data": {
    "transcription_id": "trans_xyz789",
    "file_id": "file_abc123",
    "job_id": "job_001",
    "status": "pending",
    "created_at": "2026-05-07T10:15:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 6.2 获取转写任务状态

```
GET /api/v1/transcriptions/{transcription_id}
Authorization: Bearer <token>
```

**响应示例（处理中）：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "transcription_id": "trans_xyz789",
    "file_id": "file_abc123",
    "status": "processing",
    "progress": 45,
    "job_id": "job_001",
    "created_at": "2026-05-07T10:15:00+08:00",
    "updated_at": "2026-05-07T10:18:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

**响应示例（已完成）：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "transcription_id": "trans_xyz789",
    "file_id": "file_abc123",
    "status": "completed",
    "progress": 100,
    "segments": [
      {
        "segment_id": "seg_001",
        "speaker_label": "speaker_001",
        "speaker_name": "张三",
        "matched_voiceprint_id": "vp_00123",
        "time_start": 0.0,
        "time_end": 12.5,
        "text": "大家好，今天的会议主要讨论三个议题。",
        "confidence": 0.95
      },
      {
        "segment_id": "seg_002",
        "speaker_label": "speaker_002",
        "speaker_name": "李四",
        "matched_voiceprint_id": "vp_00456",
        "time_start": 13.0,
        "time_end": 28.3,
        "text": "我先汇报一下上季度的销售情况。",
        "confidence": 0.92
      }
    ],
    // confidence 来源：讯飞 lattice.json_1best.st.score，范围 0~1
    "full_text": "张三：大家好，今天的会议主要讨论三个议题。\n李四：我先汇报一下上季度的销售情况。",
    "duration_seconds": 3600,
    "created_at": "2026-05-07T10:15:00+08:00",
    "completed_at": "2026-05-07T10:25:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 6.3 获取转写列表

```
GET /api/v1/transcriptions?page=1&page_size=20
Authorization: Bearer <token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | ❌ | 页码，默认1 |
| `page_size` | integer | ❌ | 每页条数，默认20 |
| `status` | string | ❌ | 筛选状态：`pending`/`processing`/`completed`/`failed` |
| `file_id` | string | ❌ | 筛选特定文件 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "transcription_id": "trans_xyz789",
        "file_id": "file_abc123",
        "meeting_title": "Q2季度复盘会议",
        "status": "completed",
        "progress": 100,
        "created_at": "2026-05-07T10:15:00+08:00",
        "completed_at": "2026-05-07T10:25:00+08:00"
      }
    ],
    "total": 20,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 6.4 更新转写片段（人工校正）

```
PATCH /api/v1/transcriptions/{transcription_id}/segments/{segment_id}
Authorization: Bearer <token>
```

**请求体（字段均为可选）：**

```json
{
  "text": "大家好，今天的会议主要讨论三个议题（已校正）。",
  "speaker_name": "张三",
  "speaker_label": "speaker_001"
}
```

**响应示例：**

```json
{
  "code": 200,
  "message": "转写片段已更新",
  "data": {
    "segment_id": "seg_001",
    "text": "大家好，今天的会议主要讨论三个议题（已校正）。",
    "speaker_name": "张三",
    "updated_at": "2026-05-07T11:00:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 6.5 删除转写任务

删除转写任务时，会级联删除该任务下的所有转写片段。

```
DELETE /api/v1/transcriptions/{transcription_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "转写任务已删除",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 6.6 手动同步转写结果（回调兜底）

当讯飞回调未触发时，手动查询讯飞订单状态并拉取结果入库。

```
POST /api/v1/transcriptions/{transcription_id}/sync
Authorization: Bearer <token>
```

**使用场景：** 转写提交后长时间停留在 `processing` 状态，可能因回调丢失导致。调用此接口主动查询讯飞并同步结果。

**响应示例（尚未完成）：**

```json
{
  "code": 200,
  "message": "订单状态: 3，尚未完成",
  "data": {
    "status": "processing",
    "xunfei_status": 3
  },
  "timestamp": "2026-05-07T10:20:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

**响应示例（已完成并同步）：**

```json
{
  "code": 200,
  "message": "转写结果已同步",
  "data": {
    "status": "completed",
    "xunfei_status": 4
  },
  "timestamp": "2026-05-07T10:25:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

**响应示例（转写失败）：**

```json
{
  "code": 200,
  "message": "讯飞转写失败",
  "data": {
    "status": "failed",
    "xunfei_status": -1
  },
  "timestamp": "2026-05-07T10:15:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

**讯飞订单状态（`xunfei_status`）：**

| 值 | 含义 |
|---|---|
| `0` | 排队中 |
| `1` | 处理中 |
| `2` | 处理中 |
| `3` | 处理中 |
| `4` | 转写完成 |
| `-1` | 转写失败 |

> 接口内部逻辑：查询讯飞 → 若 `status=4` 则拉结果入库并标记 `completed`，若 `status=-1` 则标记 `failed`，其余状态仅返回当前状态不处理。

---

## 7. 会议纪要模块 `/minutes`

### 7.1 生成会议纪要

基于已完成的转写文件，调用选定LLM模型生成标准格式的会议纪要。

```
POST /api/v1/minutes
Authorization: Bearer <token>
```

**请求体：**

```json
{
  "transcription_id": "trans_xyz789",
  "llm_model": "deepseek-v4-pro",
  "llm_provider": "minimax",
  "custom_prompt": "请特别关注决策事项和风险点",
  "language": "zh_cn"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `transcription_id` | string | ✅ | 已完成的转写ID |
| `llm_model` | string | ✅ | LLM模型名称（见下方支持列表） |
| `llm_provider` | string | ✅ | LLM提供商：`minimax` / `deepseek` |
| `custom_prompt` | string | ❌ | 自定义补充提示词 |
| `language` | string | ❌ | 纪要语言，默认 `zh_cn` |

**支持的LLM模型（枚举值）：**

| `llm_provider` | `llm_model` |
|---|---|
| `minimax` | `MiniMax-M2.7-highspeed` |
| `deepseek` | `deepseek-v4-pro` |

**响应示例：**

```json
{
  "code": 200,
  "message": "纪要生成成功",
  "data": {
    "minutes_id": "min_001",
    "transcription_id": "trans_xyz789",
    "job_id": "job_002",
    "status": "completed",
    "llm_model": "deepseek-v4-pro",
    "llm_provider": "minimax",
    "created_at": "2026-05-07T10:30:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 7.2 获取会议纪要详情

```
GET /api/v1/minutes/{minutes_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "minutes_id": "min_001",
    "transcription_id": "trans_xyz789",
    "file_id": "file_abc123",
    "meeting_title": "Q2季度复盘会议",
    "meeting_date": "2026-05-07T10:00:00+08:00",
    "status": "completed",
    "llm_model": "deepseek-v4-pro",
    "llm_provider": "minimax",
    "sections": [
      {
        "section_id": "sec_001",
        "title": "会议基本信息",
        "content": "会议时间：2026年5月7日 10:00-12:00\n会议地点：线上（腾讯会议）\n主持人：张三\n参会人员：张三、李四、王五",
        "order": 1
      },
      {
        "section_id": "sec_002",
        "title": "会议主题与背景",
        "content": "本次会议为Q2季度复盘，重点讨论Q1销售完成情况及Q2目标制定。",
        "order": 2
      },
      {
        "section_id": "sec_003",
        "title": "主要议题与讨论内容",
        "content": "李四汇报Q1销售额达到2000万，超出目标15%，主要增长来自于线上渠道拓展...",
        "order": 3
      },
      {
        "section_id": "sec_004",
        "title": "决策与结论",
        "content": "1. Q2目标定为2500万，由李四负责制定详细执行方案\n2. 新增两名销售人员，王五负责招聘工作",
        "order": 4
      },
      {
        "section_id": "sec_005",
        "title": "待办事项与后续跟进",
        "content": "王五：本周五前完成招聘JD撰写\n李四：下周一前提交Q2详细销售计划",
        "order": 5
      },
      {
        "section_id": "sec_006",
        "title": "其他补充说明",
        "content": "关于新增销售人员的薪资预算问题，需进一步与财务确认后再启动招聘。",
        "order": 6
      }
    ],
    "created_at": "2026-05-07T10:30:00+08:00",
    "completed_at": "2026-05-07T10:33:00+08:00",
    "last_edited_at": "2026-05-07T11:00:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 7.3 更新会议纪要分段内容

前端展示纪要后，用户可编辑各分段内容，保存即覆盖原始纪要。

```
PATCH /api/v1/minutes/{minutes_id}/sections/{section_id}
Authorization: Bearer <token>
```

**请求体：**

```json
{
  "content": "- 【王五】本周五前完成招聘JD撰写（已确认）\n- 【李四】下周一前提交Q2详细销售计划（优先级：高）"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `content` | string | ✅ | 该分段的新内容，保存即覆盖 |

**响应示例：**

```json
{
  "code": 200,
  "message": "分段内容已保存",
  "data": {
    "section_id": "sec_005",
    "title": "待办事项与后续跟进",
    "content": "王五：本周五前完成招聘JD撰写（已确认）\n李四：下周一前提交Q2详细销售计划（优先级：高）",
    "updated_at": "2026-05-07T11:00:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 7.4 批量更新会议纪要分段

一次性保存多个分段，用于前端"全量保存"功能。

```
PUT /api/v1/minutes/{minutes_id}/sections
Authorization: Bearer <token>
```

**请求体：**

```json
{
  "sections": [
    {
      "section_id": "sec_001",
      "content": "会议时间：2026年5月7日 10:00-12:00（更新）"
    },
    {
      "section_id": "sec_005",
      "content": "- 【王五】本周五前完成招聘JD"
    }
  ]
}
```

**响应示例：**

```json
{
  "code": 200,
  "message": "纪要已全量保存",
  "data": {
    "minutes_id": "min_001",
    "updated_sections": ["sec_001", "sec_005"],
    "updated_at": "2026-05-07T11:05:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 7.5 获取会议纪要列表

```
GET /api/v1/minutes?page=1&page_size=20
Authorization: Bearer <token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | ❌ | 页码，默认1 |
| `page_size` | integer | ❌ | 每页条数，默认20 |
| `status` | string | ❌ | `pending`/`processing`/`completed`/`failed` |
| `keyword` | string | ❌ | 按会议标题搜索 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "minutes_id": "min_001",
        "meeting_title": "Q2季度复盘会议",
        "meeting_date": "2026-05-07T10:00:00+08:00",
        "status": "completed",
        "llm_model": "deepseek-v4-pro",
        "created_at": "2026-05-07T10:30:00+08:00"
      }
    ],
    "total": 15,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 7.6 删除会议纪要

删除纪要时，会级联删除该纪要下的所有分段。

```
DELETE /api/v1/minutes/{minutes_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "纪要已删除",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 8. 待办任务模块 `/tasks`

### 8.1 从纪要生成待办任务

```
POST /api/v1/tasks/generate
Authorization: Bearer <token>
```

**请求体：**

```json
{
  "minutes_id": "min_001",
  "llm_provider": "minimax",
  "llm_model": "MiniMax-M2.7-highspeed"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `minutes_id` | string | ✅ | 已完成编辑的纪要ID，系统将结合纪要和原始转写文本提取任务 |
| `llm_provider` | string | ❌ | LLM 提供商，可选 `deepseek`（默认）/ `minimax` |
| `llm_model` | string | ❌ | LLM 模型，可选 `deepseek-v4-pro`（默认）/ `MiniMax-M2.7-highspeed` |

**响应示例：**

```json
{
  "code": 200,
  "message": "待办任务生成成功",
  "data": {
    "generated_count": 3,
    "tasks": [
      {
        "task_id": "task_001",
        "minutes_id": "min_001",
        "title": "完成招聘JD撰写",
        "description": "为新增销售人员职位撰写招聘职位描述",
        "assignee_name": "王五",
        "accountable": "李四",
        "informed": ["赵六"],
        "consulted": ["孙七"],
        "department": null,
        "deliverable": "招聘JD文档，包含职位要求、薪资范围和招聘流程",
        "tags": null,
        "planned_start": "2026-05-08",
        "due_date": "2026-05-09",
        "priority": "high",
        "status": "pending",
        "created_at": "2026-05-07T11:10:00+08:00"
      },
      {
        "task_id": "task_002",
        "minutes_id": "min_001",
        "title": "提交Q2详细销售计划",
        "description": "基于会议确认的Q2目标2500万，制定详细销售计划",
        "assignee_name": "李四",
        "accountable": "李四",
        "informed": [],
        "consulted": ["王五"],
        "department": null,
        "deliverable": "Q2销售计划文档，包含目标分解和执行策略",
        "tags": null,
        "planned_start": "2026-05-10",
        "due_date": "2026-05-11",
        "priority": "high",
        "status": "pending",
        "created_at": "2026-05-07T11:10:00+08:00"
      }
    ]
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```
```

---

### 8.2 获取待办任务列表

```
GET /api/v1/tasks?page=1&page_size=20
Authorization: Bearer <token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | ❌ | 页码，默认1 |
| `page_size` | integer | ❌ | 每页条数，默认20 |
| `minutes_id` | string | ❌ | 筛选某次会议的任务 |
| `status` | string | ❌ | `pending`/`in_progress`/`done`/`cancelled` |
| `assignee_name` | string | ❌ | 按负责人筛选 |
| `priority` | string | ❌ | `low`/`medium`/`high` |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "task_id": "task_001",
        "minutes_id": "min_001",
        "title": "完成招聘JD撰写",
        "description": "为新增销售人员职位撰写招聘职位描述",
        "assignee_name": "王五",
        "accountable": "李四",
        "informed": ["赵六"],
        "consulted": ["孙七"],
        "department": null,
        "deliverable": "招聘JD文档，包含职位要求、薪资范围和招聘流程",
        "tags": null,
        "planned_start": "2026-05-08",
        "due_date": "2026-05-09",
        "priority": "high",
        "status": "pending",
        "created_at": "2026-05-07T11:10:00+08:00"
      }
    ],
    "total": 10,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 8.3 获取单个任务详情

```
GET /api/v1/tasks/{task_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "task_id": "task_001",
    "minutes_id": "min_001",
    "title": "完成招聘JD撰写",
    "description": "为新增销售人员职位撰写招聘职位描述",
    "assignee_name": "王五",
    "accountable": "李四",
    "informed": ["赵六"],
    "consulted": ["孙七"],
    "department": null,
    "deliverable": "招聘JD文档，包含职位要求、薪资范围和招聘流程",
    "tags": null,
    "planned_start": "2026-05-08",
    "due_date": "2026-05-09",
    "priority": "high",
    "status": "pending",
    "notes": "",
    "created_at": "2026-05-07T11:10:00+08:00",
    "updated_at": "2026-05-07T11:10:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 8.4 更新任务（前端卡片编辑）

```
PATCH /api/v1/tasks/{task_id}
Authorization: Bearer <token>
```

**请求体（字段均为可选）：**

```json
{
  "title": "完成招聘JD撰写（修改后）",
  "description": "为新增销售人员职位撰写招聘职位描述，需要市场调研",
  "assignee_name": "王五",
  "accountable": "王五",
  "informed": ["张三"],
  "consulted": [],
  "department": "人力资源部",
  "deliverable": "招聘JD文档，提交HR系统",
  "tags": null,
  "planned_start": "2026-05-07",
  "due_date": "2026-05-10",
  "priority": "high",
  "status": "in_progress",
  "notes": "已和HR确认方向"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `title` | string | ❌ | 任务名称 |
| `description` | string | ❌ | 任务描述 |
| `assignee_name` | string | ❌ | 执行负责人（RACI-R） |
| `accountable` | string | ❌ | 最终负责人（RACI-A），不填默认同 `assignee_name` |
| `informed` | array | ❌ | 知会人员列表（RACI-I），如 `["张三","李四"]` |
| `consulted` | array | ❌ | 咨询人员列表（RACI-C） |
| `department` | string | ❌ | 所属部门 |
| `deliverable` | string | ❌ | 交付物描述 |
| `tags` | array \| null | ❌ | 标签列表 |
| `planned_start` | string | ❌ | 计划开始日期，格式 `YYYY-MM-DD` |
| `due_date` | string | ❌ | 计划截止日期，格式 `YYYY-MM-DD` |
| `priority` | string | ❌ | `low`/`medium`/`high` |
| `status` | string | ❌ | `pending`/`in_progress`/`done`/`cancelled` |
| `notes` | string | ❌ | 内部备注（不参与导出） |

**响应示例：**

```json
{
  "code": 200,
  "message": "任务已更新",
  "data": {
    "task_id": "task_001",
    "status": "in_progress",
    "updated_at": "2026-05-07T11:30:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 8.5 删除任务

```
DELETE /api/v1/tasks/{task_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "任务已删除",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 8.6 导出任务数据（对接外部系统预留）

将任务数据导出为符合乙方系统字段规范的标准格式，供后续对接或手动提交使用。

```
GET /api/v1/tasks/export?minutes_id=min_001&format=json
Authorization: Bearer <token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `minutes_id` | string | ❌ | 筛选特定会议的任务 |
| `format` | string | ❌ | 导出格式：`json`（默认）/`csv` |
| `status` | string | ❌ | 筛选任务状态 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "export_format": "json",
    "exported_at": "2026-05-07T12:00:00+08:00",
    "total": 2,
    "tasks": [
      {
        "task_name": "完成招聘JD撰写",
        "planned_start": "2026-05-07",
        "planned_end": "2026-05-09",
        "tags": null,
        "description": "为新增销售人员职位撰写招聘职位描述，需要市场调研。来源会议：Q2季度复盘会议（2026-05-07）。",
        "accountable": "王五",
        "responsible": "王五",
        "department": null,
        "informed": [],
        "consulted": [],
        "deliverable": "完成招聘JD文档并提交HR审核"
      },
      {
        "task_name": "提交Q2详细销售计划",
        "planned_start": "2026-05-07",
        "planned_end": "2026-05-11",
        "tags": null,
        "description": "基于会议确认的Q2目标2500万，制定详细销售计划并提交。来源会议：Q2季度复盘会议（2026-05-07）。",
        "accountable": "李四",
        "responsible": "李四",
        "department": null,
        "informed": [],
        "consulted": [],
        "deliverable": "Q2销售计划文档"
      }
    ]
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

**导出字段说明（对应乙方系统字段）：**

| 导出字段 | 类型 | 来源 | 说明 |
|----------|------|------|------|
| `task_name` | string | `tasks.title` | 任务名称 |
| `planned_start` | string \| null | `tasks.planned_start` | 计划开始日期，格式 `YYYY-MM-DD` |
| `planned_end` | string \| null | `tasks.due_date` | 计划结束日期，格式 `YYYY-MM-DD` |
| `tags` | array \| null | `tasks.tags` | 标签列表，暂为 null |
| `description` | string | `tasks.description` | 任务描述，系统自动附加来源会议信息 |
| `accountable` | string \| null | `tasks.accountable` | 最终负责人（对结果负责，RACI中A） |
| `responsible` | string \| null | `tasks.assignee_name` | 执行负责人（RACI中R），默认与 accountable 相同 |
| `department` | string \| null | `tasks.department` | 所属部门，可为 null |
| `informed` | array | `tasks.informed` | 知会人员列表（RACI中I） |
| `consulted` | array | `tasks.consulted` | 咨询人员列表（RACI中C） |
| `deliverable` | string \| null | `tasks.deliverable` | 交付物描述 |

---

## 9. 任务进度模块 `/jobs`

用于前端轮询异步任务状态，防止刷新丢失进度。

### 9.1 获取Job状态

```
GET /api/v1/jobs/{job_id}
Authorization: Bearer <token>
```

**响应示例（进行中）：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "job_id": "job_001",
    "job_type": "transcription",
    "status": "processing",
    "progress": 60,
    "message": "正在进行声纹比对...",
    "related_id": "trans_xyz789",
    "created_at": "2026-05-07T10:15:00+08:00",
    "updated_at": "2026-05-07T10:18:00+08:00",
    "estimated_seconds_remaining": 120
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

**响应示例（已完成）：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "job_id": "job_001",
    "job_type": "transcription",
    "status": "completed",
    "progress": 100,
    "message": "转写完成",
    "related_id": "trans_xyz789",
    "result": {
      "transcription_id": "trans_xyz789"
    },
    "created_at": "2026-05-07T10:15:00+08:00",
    "completed_at": "2026-05-07T10:25:00+08:00"
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

**Job状态枚举：**

| 状态 | 说明 |
|------|------|
| `pending` | 等待执行 |
| `processing` | 执行中 |
| `completed` | 执行完成 |
| `failed` | 执行失败 |

**Job类型枚举：**

| 类型 | 说明 |
|------|------|
| `transcription` | 转写任务 |
| `minutes_generation` | 纪要生成 |
| `task_extraction` | 任务提取 |

---

### 9.2 获取用户所有进行中的Job

用于前端页面加载时恢复任务进度。

```
GET /api/v1/jobs?status=processing
Authorization: Bearer <token>
```

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `status` | string | ❌ | 筛选状态，默认返回所有 |
| `job_type` | string | ❌ | 筛选类型 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "job_id": "job_002",
        "job_type": "minutes_generation",
        "status": "processing",
        "progress": 30,
        "message": "正在生成会议纪要...",
        "related_id": "min_001",
        "created_at": "2026-05-07T10:30:00+08:00"
      }
    ],
    "total": 1
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

### 9.3 删除任务进度

```
DELETE /api/v1/jobs/{job_id}
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "message": "任务进度已删除",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 10. 数据库设计

### 10.1 users（用户表）

```sql
CREATE TABLE users (
  id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  username     VARCHAR(50)  NOT NULL UNIQUE COMMENT '用户名',
  password     VARCHAR(255) NOT NULL COMMENT '明文密码',
  display_name VARCHAR(100) NOT NULL COMMENT '显示名称',
  role         ENUM('admin','member') NOT NULL DEFAULT 'member',
  email        VARCHAR(100) COMMENT '邮箱',
  is_active    TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';
```

---

### 10.2 audio_files（音频文件表）

```sql
CREATE TABLE audio_files (
  id              VARCHAR(64) PRIMARY KEY COMMENT '文件ID，格式：file_xxx',
  original_name   VARCHAR(255) NOT NULL COMMENT '原始文件名',
  storage_path    VARCHAR(500) NOT NULL COMMENT '服务器存储路径',
  file_size       BIGINT UNSIGNED NOT NULL COMMENT '文件大小（字节）',
  duration_seconds INT UNSIGNED COMMENT '音频时长（秒）',
  format          VARCHAR(20) COMMENT '音频格式：mp3/wav/m4a等',
  meeting_title   VARCHAR(200) NOT NULL COMMENT '会议标题',
  meeting_date    DATETIME COMMENT '会议时间',
  description     TEXT COMMENT '备注',
  owner_id        INT UNSIGNED NOT NULL COMMENT '上传用户ID',
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (owner_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='音频文件表';
```

---

### 10.3 voiceprints（声纹表）

```sql
CREATE TABLE voiceprints (
  id                   VARCHAR(64) PRIMARY KEY COMMENT '声纹ID，格式：vp_xxx',
  speaker_name         VARCHAR(100) NOT NULL COMMENT '说话人姓名',
  speaker_label        VARCHAR(100) NOT NULL COMMENT '说话人标识符',
  file_id              VARCHAR(64) NOT NULL COMMENT '来源音频文件ID',
  xunfei_feature_id   VARCHAR(200) COMMENT '讯飞平台返回的声纹特征ID（feature_id）',
  status               ENUM('pending','registered','failed') NOT NULL DEFAULT 'pending',
  owner_id             INT UNSIGNED NOT NULL COMMENT '所属用户ID',
  created_at           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (file_id) REFERENCES audio_files(id),
  FOREIGN KEY (owner_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='声纹表';
```

---

### 10.4 transcriptions（转写任务表）

```sql
CREATE TABLE transcriptions (
  id                       VARCHAR(64) PRIMARY KEY COMMENT '转写ID，格式：trans_xxx',
  file_id                  VARCHAR(64) NOT NULL COMMENT '音频文件ID',
  job_id                   VARCHAR(64) COMMENT '关联的异步任务ID',
  status                   ENUM('pending','processing','completed','failed') NOT NULL DEFAULT 'pending',
  progress                 TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '进度0-100',
  enable_speaker_diarization TINYINT(1) NOT NULL DEFAULT 1,
  language                 VARCHAR(20) NOT NULL DEFAULT 'autodialect' COMMENT '识别语言：autodialect/autominor',
  full_text                LONGTEXT COMMENT '完整转写文本',
  xunfei_task_id           VARCHAR(200) COMMENT '讯飞平台任务ID',
  error_message            TEXT COMMENT '失败原因',
  owner_id                 INT UNSIGNED NOT NULL,
  created_at               DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at             DATETIME,
  updated_at               DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (file_id) REFERENCES audio_files(id),
  FOREIGN KEY (owner_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='转写任务表';
```

---

### 10.5 transcription_segments（转写片段表）

```sql
CREATE TABLE transcription_segments (
  id                    VARCHAR(64) PRIMARY KEY COMMENT '片段ID，格式：seg_xxx',
  transcription_id      VARCHAR(64) NOT NULL COMMENT '所属转写任务ID',
  speaker_label         VARCHAR(100) COMMENT '说话人标识',
  speaker_name          VARCHAR(100) COMMENT '说话人姓名（声纹匹配后填充）',
  matched_voiceprint_id VARCHAR(64) COMMENT '匹配的声纹ID',
  time_start            FLOAT NOT NULL COMMENT '片段起始秒数',
  time_end              FLOAT NOT NULL COMMENT '片段结束秒数',
  text                  TEXT NOT NULL COMMENT '转写文本',
  confidence            FLOAT COMMENT '识别置信度',
  sort_order            INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '排序',
  created_at            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (transcription_id) REFERENCES transcriptions(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='转写片段表';
```

---

### 10.6 meeting_minutes（会议纪要表）

```sql
CREATE TABLE meeting_minutes (
  id               VARCHAR(64) PRIMARY KEY COMMENT '纪要ID，格式：min_xxx',
  transcription_id VARCHAR(64) NOT NULL COMMENT '来源转写ID',
  file_id          VARCHAR(64) NOT NULL COMMENT '来源音频文件ID',
  meeting_title    VARCHAR(200) COMMENT '会议标题',
  meeting_date     DATETIME COMMENT '会议时间',
  llm_model        VARCHAR(100) NOT NULL COMMENT '生成使用的LLM模型',
  llm_provider     VARCHAR(50) NOT NULL COMMENT 'LLM提供商',
  job_id           VARCHAR(64) COMMENT '关联的异步任务ID',
  status           ENUM('pending','processing','completed','failed') NOT NULL DEFAULT 'pending',
  error_message    TEXT,
  owner_id         INT UNSIGNED NOT NULL,
  created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at     DATETIME,
  last_edited_at   DATETIME,
  updated_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (transcription_id) REFERENCES transcriptions(id),
  FOREIGN KEY (owner_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='会议纪要表';
```

---

### 10.7 minutes_sections（纪要分段表）

```sql
CREATE TABLE minutes_sections (
  id         VARCHAR(64) PRIMARY KEY COMMENT '分段ID，格式：sec_xxx',
  minutes_id VARCHAR(64) NOT NULL COMMENT '所属纪要ID',
  title      VARCHAR(200) NOT NULL COMMENT '分段标题（固定格式）',
  content    LONGTEXT COMMENT '分段内容，可编辑覆盖',
  sort_order INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '展示顺序',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (minutes_id) REFERENCES meeting_minutes(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='纪要分段表';
```

---

### 10.8 tasks（待办任务表）

```sql
CREATE TABLE tasks (
  id             VARCHAR(64)  PRIMARY KEY COMMENT '任务ID，格式：task_xxx',
  minutes_id     VARCHAR(64)  NOT NULL COMMENT '来源纪要ID',
  title          VARCHAR(500) NOT NULL COMMENT '任务名称（对应导出字段 task_name）',
  description    TEXT         COMMENT '任务描述（对应导出字段 description）',
  assignee_name  VARCHAR(100) COMMENT '执行负责人，RACI-R（对应导出字段 responsible）',
  accountable    VARCHAR(100) COMMENT '最终负责人，RACI-A（对应导出字段 accountable）',
  informed       JSON         COMMENT '知会人员列表，RACI-I，格式：["张三","李四"]',
  consulted      JSON         COMMENT '咨询人员列表，RACI-C，格式：["王五"]',
  department     VARCHAR(100) COMMENT '所属部门（对应导出字段 department）',
  deliverable    TEXT         COMMENT '交付物描述（对应导出字段 deliverable）',
  tags           JSON         COMMENT '标签列表，格式：["标签A","标签B"]',
  planned_start  DATE         COMMENT '计划开始日期（对应导出字段 planned_start）',
  due_date       DATE         COMMENT '计划结束/截止日期（对应导出字段 planned_end）',
  priority       ENUM('low','medium','high') NOT NULL DEFAULT 'medium',
  status         ENUM('pending','in_progress','done','cancelled') NOT NULL DEFAULT 'pending',
  source_section VARCHAR(200) COMMENT '来源纪要分段标题',
  notes          TEXT         COMMENT '内部备注（不导出）',
  owner_id       INT UNSIGNED NOT NULL,
  created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (minutes_id) REFERENCES meeting_minutes(id),
  FOREIGN KEY (owner_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='待办任务表';
```

---

### 10.9 jobs（异步任务表）

```sql
CREATE TABLE jobs (
  id                        VARCHAR(64) PRIMARY KEY COMMENT '任务ID，格式：job_xxx',
  job_type                  ENUM('transcription','minutes_generation','task_extraction') NOT NULL,
  status                    ENUM('pending','processing','completed','failed') NOT NULL DEFAULT 'pending',
  progress                  TINYINT UNSIGNED NOT NULL DEFAULT 0,
  message                   VARCHAR(500) COMMENT '状态描述',
  related_id                VARCHAR(64) COMMENT '关联业务对象ID',
  result                    JSON COMMENT '完成结果',
  error_message             TEXT,
  estimated_seconds_remaining INT COMMENT '预计剩余秒数',
  owner_id                  INT UNSIGNED NOT NULL,
  created_at                DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at              DATETIME,
  updated_at                DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (owner_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='异步任务表';
```

---

## 11. 错误码规范

### HTTP状态码

| 状态码 | 说明 |
|--------|------|
| `200` | 请求成功 |
| `400` | 参数错误 |
| `401` | 未认证（Token无效或过期） |
| `403` | 无权限 |
| `404` | 资源不存在 |
| `409` | 资源冲突 |
| `422` | 参数校验失败 |
| `500` | 服务器内部错误 |

### 业务错误码

| `code` | 说明 |
|--------|------|
| `200` | 成功 |
| `400001` | 参数缺失 |
| `400002` | 参数格式错误 |
| `401001` | Token未提供 |
| `401002` | Token已过期 |
| `401003` | Token无效 |
| `401004` | 用户名或密码错误 |
| `403001` | 无权访问该资源 |
| `404001` | 用户不存在 |
| `404002` | 文件不存在 |
| `404003` | 声纹不存在 |
| `404004` | 转写任务不存在 |
| `404005` | 纪要不存在 |
| `404006` | 任务不存在 |
| `409001` | 用户名已存在 |
| `409002` | 文件正在处理中，不可重复提交 |
| `422001` | 文件格式不支持 |
| `422002` | 文件大小超出限制 |
| `422003` | 转写任务尚未完成，无法生成纪要 |
| `422004` | 纪要尚未完成，无法提取任务 |
| `500001` | 讯飞API调用失败 |
| `500002` | LLM调用失败 |
| `500003` | 数据库操作失败 |

**错误响应示例：**

```json
{
  "code": 422003,
  "message": "转写任务尚未完成，无法生成纪要",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 12. 讯飞声纹接口对接说明（内部）

> 本章节仅供后端开发参考，描述服务端如何调用讯飞声纹相关API，不对前端暴露。
> 官方文档：https://www.xfyun.cn/doc/spark/asr_llm/voice_print.html

### 12.1 配置项

```python
# config/xunfei_voiceprint.py
XUNFEI_APP_ID              = "your_app_id"
XUNFEI_ACCESS_KEY_ID       = "your_access_key_id"       # 控制台获取
XUNFEI_ACCESS_KEY_SECRET   = "your_access_key_secret"   # 用于签名

# 声纹注册端点
XUNFEI_VP_REGISTER_URL = "https://office-api-personal-dx.iflyaisol.com/res/feature/v1/register"
# 声纹更新端点
XUNFEI_VP_UPDATE_URL   = "https://office-api-personal-dx.iflyaisol.com/res/feature/v1/update"
# 声纹删除端点
XUNFEI_VP_DELETE_URL   = "https://office-api-personal-dx.iflyaisol.com/res/feature/v1/delete"
```

### 12.2 鉴权签名构造（HMAC-SHA1）

声纹接口与转写接口**签名算法相同**，均使用 HMAC-SHA1，但配置文件和调用实例**严格隔离**。
签名函数统一放在 `utils/xunfei_auth.py`，两个模块分别 import 使用，不得共享实例状态。

```python
# utils/xunfei_auth.py
import hmac, hashlib, base64, urllib.parse
from urllib.parse import urlencode

def build_xunfei_signature(access_key_secret: str, params: dict) -> str:
    """
    讯飞通用签名算法（HMAC-SHA1）
    1. 移除 signature 字段
    2. 按参数名自然排序（TreeMap规则）
    3. 对每个非空值的 key/value 做 URL 编码后拼接为 baseString
    4. HMAC-SHA1(access_key_secret, baseString) -> Base64
    """
    filtered = {k: v for k, v in params.items() if k != "signature" and v}
    sorted_params = sorted(filtered.items())
    base_string = "&".join(
        f"{k}={urllib.parse.quote(str(v), safe='')}"
        for k, v in sorted_params
    )
    signature = hmac.new(
        access_key_secret.encode("utf-8"),
        base_string.encode("utf-8"),
        hashlib.sha1
    ).digest()
    return base64.b64encode(signature).decode("utf-8")


def build_xunfei_query_params(app_id: str, access_key_id: str,
                               access_key_secret: str,
                               extra: dict = None) -> dict:
    """构造完整的 Query 参数（含签名），声纹和转写模块均调用此函数"""
    from datetime import datetime, timezone, timedelta
    import random, string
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
```

### 12.3 声纹注册流程

**触发时机：** 用户调用 `POST /api/v1/voiceprints` 时，后端在 `services/voiceprint_service.py` 中异步执行：

```
1. 从 audio_files 表取得音频 storage_path

2. 若用户指定了 time_start / time_end，用 ffmpeg 截取并转换为 pcm/wav：
     ffmpeg -i input.mp3 -ss {time_start} -to {time_end} \
            -ar 16000 -ac 1 -f wav segment.wav
   ⚠️ 注意：音频时长必须在 [10s, 60s] 之间，否则讯飞拒绝注册
   ⚠️ **前端负责时长校验**：前端根据 `time_end - time_start` 预估时长，
     若 <10s 或 >60s，前端阻止提交并提示用户重新选择时段

3. 将音频文件读取为字节流并做标准 Base64 编码

4. 构造 Query 参数（含签名）

5. POST https://office-api-personal-dx.iflyaisol.com/res/feature/v1/register
   Headers: { "Content-Type": "application/json", "signature": "<sig>" }
   Query:   { appId, accessKeyId, dateTime, signatureRandom, signature }
   Body:    { "audio_data": "<base64>", "audio_type": "raw", "uid": "<可选的用户ID>" }

6. 解析响应：
     data 字段为 JSON 字符串，需二次解析
     feature_id = json.loads(response["data"])["feature_id"]

7. 将 feature_id 写入 voiceprints.xunfei_feature_id（注意：字段名是 feature_id，非 speaker_id）
8. 更新 voiceprints.status = "registered"
9. 更新 jobs 表对应记录
```

**讯飞声纹注册成功响应：**

```json
{
  "code": "000000",
  "desc": "success",
  "data": "{\"feature_id\":\"20250918230019446ygDeLdBoiC08RTKG\",\"status\":1}",
  "sid": "b4f76122d531419cb5cf33c590f75a39"
}
```

> ⚠️ `data` 字段是**字符串类型的 JSON**，后端需要 `json.loads(resp["data"])` 二次解析才能取到 `feature_id`。

### 12.4 声纹更新流程

**触发时机：** 后端提供管理接口，当同一说话人需要用新音频重新提取声纹时调用。

```
POST https://office-api-personal-dx.iflyaisol.com/res/feature/v1/update
Body: {
  "audio_data": "<base64>",
  "audio_type": "raw",
  "feature_id": "20250918230019446ygDeLdBoiC08RTKG"
}
```

成功后更新 `voiceprints.xunfei_feature_id`（若 feature_id 不变则仅更新 `updated_at`）。

### 12.5 声纹删除流程

**触发时机：** 用户调用 `DELETE /api/v1/voiceprints/{voiceprint_id}` 时，后端先调用讯飞删除，再删除本地记录。

```
POST https://office-api-personal-dx.iflyaisol.com/res/feature/v1/delete
Body: {
  "feature_ids": ["20250918230019446ygDeLdBoiC08RTKG"]   // string[] 类型
}
```

### 12.6 数据库字段变更说明

> 原设计中 `voiceprints.xunfei_speaker_id` 字段名有误，根据讯飞实际返回字段修正：

```sql
-- 将原字段 xunfei_speaker_id 改为 xunfei_feature_id
ALTER TABLE voiceprints
  CHANGE COLUMN xunfei_speaker_id xunfei_feature_id VARCHAR(200)
  COMMENT '讯飞平台返回的声纹特征ID（feature_id）';
```

### 12.7 异常处理

| 讯飞 code | 含义 | 本系统处理 |
|-----------|------|------------|
| `000000` | 成功 | 正常写库 |
| `000001` | 参数错误或不完整 | status=failed，记录错误，返回 500002 |
| `100007` | 权限错误（AppID无权限） | 告警，通知管理员检查配置 |
| `100008` | 签名时间超限 | 检查服务器时钟同步，重试一次 |
| `100009` | 签名校验不通过 | 告警，检查 access_key_secret 配置 |
| 音频时长不足（<10s） | 讯飞返回错误 | status=failed，`error_message` 提示"请选择10秒以上的音频片段" |
| 音频时长超限（>60s） | 讯飞返回错误 | status=failed，`error_message` 提示"请选择60秒以内的音频片段" |
| 其他 | 未知错误 | status=failed，原始 code+desc 写入 `voiceprints.error_message` |

---

## 13. 讯飞转写接口对接说明（内部）

> 本章节仅供后端开发参考，描述服务端如何调用讯飞录音文件转写大模型API，不对前端暴露。
> 官方文档：https://www.xfyun.cn/doc/spark/asr_llm/Ifasr_llm.html

### 13.1 配置项

```python
# config/xunfei_transcription.py
XUNFEI_APP_ID              = "your_app_id"
XUNFEI_ACCESS_KEY_ID       = "your_access_key_id"
XUNFEI_ACCESS_KEY_SECRET   = "your_access_key_secret"

# 转写接口基础地址
XUNFEI_TRANS_BASE_URL      = "https://office-api-ist-dx.iflyaisol.com"
XUNFEI_TRANS_UPLOAD_URL    = f"{XUNFEI_TRANS_BASE_URL}/v2/upload"
XUNFEI_TRANS_RESULT_URL    = f"{XUNFEI_TRANS_BASE_URL}/v2/getResult"

# 轮询配置
XUNFEI_TRANS_POLL_INTERVAL = 30        # 轮询间隔（秒）
XUNFEI_TRANS_POLL_TIMEOUT  = 21600     # 最大等待时间（6小时）

# 声纹角色分离模式
ROLE_TYPE_NONE             = 0   # 不开启角色分离
ROLE_TYPE_GENERAL          = 1   # 通用角色分离（无声纹）
ROLE_TYPE_VOICEPRINT       = 3   # 声纹角色分离（需传 featureIds）
```

### 13.2 鉴权签名构造

与声纹模块**共用** `utils/xunfei_auth.py` 中的 `build_xunfei_query_params` 函数（见12.2节），但上传接口有特殊要求：`signature` 放在请求头而非 Query 中，且 `Content-Type` 固定为 `application/octet-stream`。

```python
# services/transcription_service.py
import requests
from utils.xunfei_auth import build_xunfei_query_params
from config.xunfei_transcription import *

def upload_audio(file_path: str, file_name: str, duration_ms: int,
                 role_type: int = ROLE_TYPE_VOICEPRINT,
                 feature_ids: list[str] = None,
                 callback_url: str = None) -> str:
    """上传音频，返回 orderId"""
    file_size = os.path.getsize(file_path)
    extra = {
        "fileSize": str(file_size),
        "fileName": file_name,
        "duration": str(duration_ms),
        "language": "autodialect",
        "roleType": str(role_type),
        "roleNum": str(len(feature_ids)) if feature_ids else "0",
        "pd": "com",   # 领域：企业会议
    }
    if feature_ids:
        extra["featureIds"] = ",".join(feature_ids)  # 逗号分隔，最多64个
    if callback_url:
        extra["callbackUrl"] = callback_url

    params = build_xunfei_query_params(
        XUNFEI_APP_ID, XUNFEI_ACCESS_KEY_ID, XUNFEI_ACCESS_KEY_SECRET, extra
    )
    signature = params.pop("signature")  # 从 Query 取出，放进 Header

    with open(file_path, "rb") as f:
        audio_data = f.read()

    resp = requests.post(
        XUNFEI_TRANS_UPLOAD_URL,
        params=params,
        headers={
            "Content-Type": "application/octet-stream",
            "signature": signature,
        },
        data=audio_data,
        timeout=60
    )
    result = resp.json()
    if result.get("code") != "000000":
        raise Exception(f"TRANS_ERR_UPLOAD: {result}")
    return result["content"]["orderId"]
```

### 13.3 转写结果查询（轮询）

```python
def query_result(order_id: str) -> dict:
    """查询转写结果，返回完整 content 对象"""
    params = build_xunfei_query_params(
        XUNFEI_APP_ID, XUNFEI_ACCESS_KEY_ID, XUNFEI_ACCESS_KEY_SECRET,
        {"orderId": order_id, "resultType": "transfer"}
    )
    signature = params.pop("signature")
    resp = requests.post(
        XUNFEI_TRANS_RESULT_URL,
        params=params,
        headers={
            "Content-Type": "application/json",
            "signature": signature,
        },
        json={},      # 必须传空 JSON 对象
        timeout=30
    )
    result = resp.json()
    if result.get("code") != "000000":
        raise Exception(f"TRANS_ERR_QUERY: {result}")
    return result["content"]
```

**订单状态枚举（`orderInfo.status`）：**

| status | 含义 |
|--------|------|
| `0` | 订单已创建 |
| `3` | 处理中 |
| `4` | 已完成 |
| `-1` | 失败 |

### 13.4 完整转写+声纹比对流程

```
1. 查询用户指定的 voiceprint_ids 对应的 xunfei_feature_id 列表
   （未指定则取该用户下所有 status="registered" 的声纹）

2. 调用 upload_audio()，传入：
     - roleType = 3（声纹角色分离）
     - featureIds = ",".join(feature_id_list)  // 最多64个，逗号分隔
     - roleNum = len(feature_id_list)           // 提供预期人数提升效果
   若无声纹，则 roleType = 1（通用角色分离，盲分）
   讯飞返回 orderId，写入 transcriptions.xunfei_task_id

3. Celery 异步任务启动轮询（间隔30s）：
     while True:
         content = query_result(order_id)
         status = content["orderInfo"]["status"]
         if status == 4:   break  # 完成
         if status == -1:  raise  # 失败
         sleep(30)

4. 解析 orderResult（JSON字符串，需先 json.loads）：
     order_result = json.loads(content["orderResult"])
     lattice = order_result["lattice"]

   每个 lattice 元素结构：
     {
       "json_1best": "{ \"st\": { \"bg\": \"880\", \"ed\": \"1680\",
                        \"rl\": \"1\",       <-- 角色编号（字符串）
                        \"score\": \"0.95\", <-- 识别置信度（范围 0~1）
                        \"rt\": [{ \"ws\": [{ \"cw\": [{\"w\": \"你好\"}] }] }]
                      } }"
     }

5. 对每个 lattice 元素：
     st = json.loads(lattice_item["json_1best"])["st"]
     bg_ms    = int(st["bg"])          # 开始时间（毫秒）
     ed_ms    = int(st["ed"])          # 结束时间（毫秒）
     role_num = st.get("rl", "0")      # 角色编号（字符串，"1"/"2"...）
     score    = float(st.get("score", 0.9))  # 识别置信度，范围 0~1
     text     = "".join(cw["w"] for ws in st["rt"] for cw in ws["cw"]
                         if cw.get("wp") not in ("s", "p", "g"))

6. 声纹比对映射：
     # 讯飞 rl 字段从 "1" 开始计数，对应传入 featureIds 的顺序
     role_index = int(role_num) - 1
     if 0 <= role_index < len(feature_id_list):
         feature_id = feature_id_list[role_index]
         voiceprint = db.query(Voiceprint).filter_by(xunfei_feature_id=feature_id).first()
         speaker_name = voiceprint.speaker_name if voiceprint else f"未知说话人_{role_num}"
     else:
         speaker_name = f"未知说话人_{role_num}"

7. 将解析后的片段写入 transcription_segments 表：
     - time_start = bg_ms / 1000.0
     - time_end   = ed_ms / 1000.0
     - speaker_label = f"speaker_{role_num}"
     - speaker_name（映射结果）
     - matched_voiceprint_id（本地 voiceprints.id）
     - confidence = score（来自讯飞 st.score）
     - text

8. 拼接 full_text（按 bg_ms 排序），写入 transcriptions.full_text
9. 更新 transcriptions.status = "completed"
10. 更新 jobs 表 status = "completed"，前端轮询感知
```

### 13.5 音频上传参数完整说明

| 参数名 | 类型 | 必传 | 说明 |
|--------|------|------|------|
| `appId` | string | ✅ | 讯飞应用ID |
| `accessKeyId` | string | ✅ | 访问密钥ID |
| `dateTime` | string | ✅ | 格式 `yyyy-MM-dd'T'HH:mm:ss+0800` |
| `signatureRandom` | string | ✅ | 16位随机字母+数字 |
| `fileSize` | string | ✅ | 文件字节数（字符串类型） |
| `fileName` | string | ✅ | 文件名，含后缀 |
| `duration` | string | ❌ | 音频时长（毫秒）。**本系统关闭了时长校验**（`durationCheckDisable=true`），此字段不传，由讯飞自动处理。 |
| `language` | string | ✅ | `autodialect`（中英+方言） / `autominor`（37语种） |
| `pd` | string | ❌ | 领域优化：会议场景建议使用 `com`（企业）|
| `roleType` | short | ❌ | `0`=不分离，`1`=通用分离，`3`=声纹分离 |
| `roleNum` | short | ❌ | 预期说话人数，0=盲分，范围[0,10] |
| `featureIds` | string | 条件必传 | roleType=3时必传，逗号分隔的 feature_id，最多64个 |
| `callbackUrl` | string | ❌ | 转写完成回调地址（GET请求，带 orderId 和 status） |
| `audioMode` | string | ❌ | `fileStream`（默认，流上传）/ `urlLink`（外链） |
| `eng_colloqproc` | boolean | ❌ | 口语规整，默认false |

### 13.6 异常处理

| 讯飞 code / failType | 含义 | 本系统处理 |
|---------------------|------|------|
| `100008` | 签名时间超限（>5分钟） | 检查服务器时钟，重试一次 |
| `100009` | 签名校验失败 | 告警，检查 access_key_secret |
| `100012` | 请求频率超限 | 加入队列，延迟30s重试 |
| `100033` | roleNum 超出范围[0,10] | 截断到10，记录警告日志 |
| `100042` | 外链地址无效（urlLink模式） | transcription.status=failed |
| `failType=1` | 音频上传失败 | 重新上传，最多3次 |
| `failType=2` | 音频转码失败 | status=failed，建议用户转换为wav格式后重试 |
| `failType=3` | 音频识别失败 | status=failed，记录日志 |
| `failType=4` | 音频超过5小时 | status=failed，提示用户分割音频 |
| `failType=5` | duration与实际时长不符 | status=failed，提示检查音频文件 |
| `failType=6` | 静音文件 | status=failed，提示用户检查音频内容 |
| `status=-1` | 订单失败 | 读 failType 分支处理 |

### 13.7 模块间隔离原则

| 项目 | 声纹模块 | 转写模块 |
|------|----------|----------|
| 配置文件 | `config/xunfei_voiceprint.py` | `config/xunfei_transcription.py` |
| 服务类 | `services/voiceprint_service.py` | `services/transcription_service.py` |
| 日志文件 | `logs/xunfei_voiceprint.log` | `logs/xunfei_transcription.log` |
| 错误前缀 | `VP_ERR_xxx` | `TRANS_ERR_xxx` |
| 数据库写入表 | `voiceprints` | `transcriptions` / `transcription_segments` |
| 共享工具 | `utils/xunfei_auth.py`（签名函数） | 同左 |

> 两个模块**共用签名工具函数**，但业务逻辑**严禁跨模块调用**。出现问题时，通过日志前缀（`VP_ERR_` vs `TRANS_ERR_`）和独立日志文件快速定位。

---

## 14. 前端状态保留规范

### 14.1 Token管理

- 登录后将 `access_token` 存入 `localStorage`（key: `meeting_token`）
- 所有API请求统一在 Axios 拦截器中注入：
  ```javascript
  axios.interceptors.request.use(config => {
    const token = localStorage.getItem('meeting_token')
    if (token) config.headers['Authorization'] = `Bearer ${token}`
    return config
  })
  ```
- Token过期（401）时自动调用 `/auth/refresh`，失败则跳转登录页

### 14.2 进行中任务的恢复

- 页面加载时（`App.vue` `onMounted`）调用 `GET /api/v1/jobs?status=processing`
- 对每个进行中的 Job，恢复前端对应的轮询状态（转写中/纪要生成中）
- Job状态存入 Pinia store（`useJobStore`），以 `job_id` 为 key 持久化到 `localStorage`
- 轮询间隔建议3秒，完成后自动停止

### 14.3 Pinia Store 结构建议

```javascript
// stores/jobStore.js
export const useJobStore = defineStore('jobs', {
  state: () => ({
    activeJobs: {}  // { job_id: { status, progress, job_type, related_id } }
  }),
  actions: {
    addJob(job) { this.activeJobs[job.job_id] = job },
    updateJob(job_id, updates) { Object.assign(this.activeJobs[job_id], updates) },
    removeJob(job_id) { delete this.activeJobs[job_id] }
  },
  persist: true  // 使用 pinia-plugin-persistedstate 持久化
})
```

---

## 15. 会议纪要固定格式规范

> 所有AI生成的纪要均按以下固定章节顺序输出，对应 `minutes_sections` 表中的 `title` 和 `sort_order`。

| `sort_order` | `title`（分段标题） | 内容说明 |
|---|---|---|
| 1 | 会议基本信息 | 时间、地点、主持人、参会人员 |
| 2 | 会议主题与背景 | 1-2句概述 |
| 3 | 主要议题与讨论内容 | 按议题分组的讨论要点、不同立场、数据依据 |
| 4 | 决策与结论 | 本次会议达成的正式决定 |
| 5 | 待办事项与后续跟进 | 责任人 + 事项 + 截止时间 |
| 6 | 其他补充说明 | 争议点、未解决问题等 |

**LLM System Prompt 模板（后端固定）：**

```
你是一位专业的会议记录员。我将提供一份包含发言人姓名、时间戳和发言内容的会议转录文档，请你根据以下要求生成一份完整版会议纪要。

【输出结构】
1. 会议基本信息（时间、参会人、主持人，如转录中有提及）
2. 会议主题与背景（1-2句概述）
3. 主要议题与讨论内容（按议题自然分段，每个议题下涵盖讨论要点、不同立场或意见、数据或事实依据）
4. 决策与结论（明确列出达成一致的决定）
5. 待办事项与后续跟进（一个责任人 + 事项 + 截止时间，如有提及）
6. 其他补充说明（争议点、未解决问题等，如有）

【分段原则】
- 按议题或话题转折自然分段，不强行按时间戳切割
- 同一议题下的相关发言应归并整合，不要逐句罗列
- 段落之间保持逻辑连贯，过渡自然
- 每段长度适中，避免过于碎片化或过于冗长

【语言与格式】
- 使用书面正式中文，保持客观中立
- 保留关键数字、专有名词、人名等原始信息
- 对发言人观点可适当注明归属（如"XX提出……"）
- 不添加转录中没有的信息，不做主观评价
- 输出语言与转录文档语言保持一致
- 今天日期是{today}

【标题格式】
严格使用以下Markdown格式作为每个章节的标题：
## 会议基本信息
## 会议主题与背景
## 主要议题与讨论内容
## 决策与结论
## 待办事项与后续跟进
## 其他补充说明

请直接输出会议纪要正文，不需要额外说明。
```

---

## 16. 项目结构规划

### 16.1 FastAPI 后端目录结构

```
backend/                        # 项目根目录（FastAPI）
├── app/                         # 应用代码
│   ├── __init__.py
│   ├── main.py                  # FastAPI 入口，注册路由、中间件
│   ├── config.py                # 环境变量配置（从 .env 加载）
│   ├── database.py              # SQLAlchemy 数据库连接
│   ├── models/                  # 数据库模型（对应文档第10章）
│   │   ├── __init__.py
│   │   ├── user.py              # users 表
│   │   ├── audio_file.py        # audio_files 表
│   │   ├── voiceprint.py        # voiceprints 表
│   │   ├── transcription.py      # transcriptions 表
│   │   ├── transcription_segment.py  # transcription_segments 表
│   │   ├── meeting_minutes.py    # meeting_minutes 表
│   │   ├── minutes_section.py    # minutes_sections 表
│   │   ├── task.py               # tasks 表
│   │   └── job.py                # jobs 表
│   ├── schemas/                  # Pydantic 模型（请求/响应 DTO）
│   │   ├── __init__.py
│   │   ├── auth.py               # 认证相关 DTO
│   │   ├── user.py
│   │   ├── file.py
│   │   ├── voiceprint.py
│   │   ├── transcription.py
│   │   ├── minutes.py
│   │   ├── task.py
│   │   └── common.py             # 分页、通用响应等
│   ├── routers/                  # API 路由（对应文档第2-9章）
│   │   ├── __init__.py
│   │   ├── auth.py               # /auth
│   │   ├── users.py              # /users
│   │   ├── files.py              # /files
│   │   ├── voiceprints.py        # /voiceprints
│   │   ├── transcriptions.py     # /transcriptions
│   │   ├── minutes.py            # /minutes
│   │   ├── tasks.py              # /tasks
│   │   └── jobs.py               # /jobs
│   ├── services/                 # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── voiceprint_service.py # 讯飞声纹对接（文档第12章）
│   │   ├── transcription_service.py  # 讯飞转写对接（文档第13章）
│   │   ├── minutes_service.py     # LLM 生成纪要
│   │   └── task_service.py        # 任务提取
│   └── utils/                    # 工具函数
│       ├── __init__.py
│       └── xunfei_auth.py        # 讯飞签名算法
├── config/                       # 外部配置文件（不随代码提交）
│   ├── __init__.py
│   ├── xunfei_voiceprint.py     # 声纹模块配置
│   └── xunfei_transcription.py   # 转写模块配置
├── storage/                      # 本地文件存储
│   └── audio/                    # 会议音频文件
├── tests/                        # 测试代码
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_transcription.py
│   └── test_voiceprint.py
├── alembic/                     # 数据库迁移（可选）
├── requirements.txt              # Python 依赖
├── .env                         # 环境变量（不上传 git）
├── .gitignore
└── README.md
```

### 16.2 关键文件说明

| 文件路径 | 职责 | 对应文档章节 |
|----------|------|-------------|
| `app/main.py` | FastAPI 实例创建、路由注册、中间件配置 | 全局约定 |
| `app/config.py` | 从 `.env` 加载所有配置项 | 各模块配置 |
| `app/database.py` | SQLAlchemy engine/session 管理 | 10.数据库设计 |
| `app/utils/xunfei_auth.py` | HMAC-SHA1 签名，供声纹和转写共用 | 12.2 / 13.2 |
| `app/services/voiceprint_service.py` | 声纹注册/更新/删除，调用讯飞 API | 12.3-12.5 |
| `app/services/transcription_service.py` | 音频上传、结果轮询，调用讯飞 API | 13.2-13.4 |
| `app/routers/*.py` | HTTP 接口定义，参数校验，调用 service | 2-9章 |

### 16.3 开发顺序建议

1. **Phase 1：基础设施**
   - 项目初始化（FastAPI + SQLAlchemy + MySQL）
   - `backend/` 目录搭建 + 所有 model 定义
   - `.env` 配置模板
   - `app/utils/xunfei_auth.py` 签名工具

2. **Phase 2：核心 API**
   - 认证模块（/auth）
   - 用户模块（/users）
   - 文件上传模块（/files）

3. **Phase 3：讯飞集成**
   - 声纹模块（/voiceprints + voiceprint_service）
   - 转写模块（/transcriptions + transcription_service）
   - 异步任务轮询（/jobs）

4. **Phase 4：AI 纪要**
   - 纪要模块（/minutes + minutes_service）
   - 任务模块（/tasks + task_service）

### 16.4 前端 Vue 3 项目目录结构

```
frontend/                        # 前端项目根目录（Vue 3）
├── public/                      # 静态资源
├── src/
│   ├── api/                     # API 调用层（对应文档 2-9 章）
│   │   ├── request.js           # Axios 实例（拦截器、Token 注入、baseURL）
│   │   ├── auth.js              # /auth 接口
│   │   ├── users.js             # /users 接口
│   │   ├── files.js             # /files 接口
│   │   ├── voiceprints.js       # /voiceprints 接口
│   │   ├── transcriptions.js    # /transcriptions 接口
│   │   ├── minutes.js           # /minutes 接口
│   │   ├── tasks.js             # /tasks 接口
│   │   └── jobs.js              # /jobs 接口
│   ├── components/              # 公共组件
│   │   ├── common/              # 通用组件（Button, Input, Modal 等）
│   │   ├── layout/              # 布局组件（Header, Sidebar 等）
│   │   ├── audio/               # 音频相关
│   │   │   ├── AudioUploader.vue   # 音频上传
│   │   │   └── AudioPlayer.vue      # 音频播放
│   │   ├── transcription/        # 转写相关
│   │   │   ├── TranscriptionPanel.vue  # 转写结果展示
│   │   │   └── SegmentEditor.vue       # 片段编辑
│   │   ├── minutes/             # 纪要相关
│   │   │   ├── MinutesViewer.vue     # 纪要展示（固定7段式）
│   │   │   └── MinutesEditor.vue      # 纪要编辑
│   │   └── task/                # 任务相关
│   │       ├── TaskCard.vue         # 任务卡片
│   │       └── TaskBoard.vue         # 任务看板
│   ├── views/                   # 页面视图
│   │   ├── Login.vue             # 登录页
│   │   ├── Dashboard.vue         # 首页仪表盘
│   │   ├── audio/
│   │   │   ├── AudioList.vue    # 音频文件列表
│   │   │   └── AudioDetail.vue  # 音频详情（含转写入口）
│   │   ├── voiceprint/
│   │   │   ├── VoiceprintList.vue    # 声纹管理列表
│   │   │   └── VoiceprintRegister.vue # 声纹注册
│   │   ├── transcription/
│   │   │   └── TranscriptionDetail.vue # 转写详情 + 编辑
│   │   ├── minutes/
│   │   │   ├── MinutesList.vue  # 纪要列表
│   │   │   └── MinutesEditor.vue # 纪要查看/编辑
│   │   └── task/
│   │       ├── TaskList.vue     # 任务列表
│   │       └── TaskExport.vue   # 任务导出
│   ├── stores/                  # Pinia 状态管理
│   │   ├── user.js             # 用户信息、Token
│   │   ├── audio.js            # 音频文件列表
│   │   ├── voiceprint.js       # 声纹数据
│   │   ├── transcription.js    # 转写任务状态
│   │   ├── minutes.js          # 纪要数据
│   │   ├── task.js             # 任务数据
│   │   └── job.js              # 异步任务进度（localStorage 持久化）
│   ├── router/
│   │   └── index.js            # Vue Router 配置
│   ├── utils/                  # 工具函数
│   │   ├── format.js           # 时间、文件大小格式化
│   │   └── audio.js            # 音频处理
│   ├── App.vue                 # 根组件
│   └── main.js                 # 应用入口
├── tests/                     # 测试
├── .env                       # 环境变量（VITE_API_BASE_URL 等）
├── .env.production
├── index.html
├── vite.config.js
├── package.json
└── README.md
```

### 16.5 前端关键文件说明

| 文件路径 | 职责 | 对应文档章节 |
|----------|------|-------------|
| `src/api/request.js` | Axios 实例（注入 Token、处理 401 刷新） | 14.1 Token 管理 |
| `src/stores/job.js` | 异步任务状态（Pinia + localStorage 持久化） | 14.2-14.3 |
| `src/views/minutes/MinutesViewer.vue` | 按固定7段式渲染纪要 | 15.会议纪要固定格式 |
| `src/components/transcription/TranscriptionPanel.vue` | 按 speaker 展示转写片段 | 6.转写任务模块 |

### 16.6 前后端并列结构

```
C:\Dev\projects\refactor_meeting\
├── backend/                    # FastAPI 后端（16.1 节）
│   ├── app/
│   ├── config/
│   ├── storage/
│   ├── requirements.txt
│   └── .env
│
└── frontend/                   # Vue 3 前端（16.4 节）
    ├── src/
    ├── public/
    ├── package.json
    └── .env
```

> 前端 `.env` 中配置 `VITE_API_BASE_URL=http://localhost:8000/api/v1`，开发时 Vite 代理转发。

---

*文档版本 v1.2.0 | 生成日期：2026-05-08 | 讯飞模块文档修订：置信度来源、声纹比对比知识点、前端校验职责等*
