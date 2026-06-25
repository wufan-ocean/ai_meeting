# 会议系统录音软件接口文档

**版本：** v2.0.0（含错误码）
**Base URL：** `https://api.yourdomain.com/api/v1`
**认证方式：** Bearer Token (JWT)

---

## 目录

1. [全局约定](#1-全局约定)
2. [认证模块](#2-认证模块)
3. [文件上传模块](#3-文件上传模块)
4. [声纹管理模块](#4-声纹管理模块)
5. [转写任务模块](#5-转写任务模块)

---

## 1. 全局约定

### 请求规范

| 项目 | 约定 |
|------|------|
| 协议 | HTTPS |
| 编码 | UTF-8 |
| 请求体格式 | `application/json`（文件上传除外，使用 `multipart/form-data`） |
| 认证头 | `Authorization: Bearer <token>` |
| 时间格式 | ISO 8601 |

### 统一响应结构

```json
{
  "code": 200,
  "message": "success",
  "data": { },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "uuid-v4"
}
```

### 错误响应结构

```json
{
  "code": 401004,
  "message": "用户名或密码错误",
  "data": null,
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "uuid-v4"
}
```

### Token 有效期

| 配置项 | 值 | 说明 |
|--------|-----|------|
| `expires_in` | 86400 | Token 有效期 24 小时（单位：秒） |
| 刷新方式 | POST /api/v1/auth/refresh | Token 过期前可使用 refresh 接口获取新 Token |

### 错误码速查

| code | message | 说明 |
|------|---------|------|
| 400001 | 参数缺失 | 必填参数未提供 |
| 400002 | 参数格式错误 | 参数格式不符合要求 |
| 401001 | Token未提供 | 缺少Authorization头 |
| 401002 | Token已过期 | JWT token已过期 |
| 401003 | Token无效 | Token格式错误或解析失败 |
| 401004 | 用户名或密码错误 | 登录失败 |
| 403001 | 用户已被禁用 | 账号已被禁用 |
| 403001 | 无权访问该资源 | 权限不足 |
| 404002 | 文件不存在 | 音频文件ID不存在 |
| 422001 | 文件格式不支持 | 文件扩展名不在支持列表中 |
| 422002 | 文件大小超出限制 | 文件超过500MB |
| 409002 | 文件正在处理中，不可重复提交 | 同一文件重复创建转写任务 |
| 500001 | 讯飞API调用失败 | 讯飞声纹或转写API调用失败 |
| 500001 | 声纹注册失败: xxx | 声纹注册失败，xxx为具体讯飞错误 |

---

## 2. 认证模块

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
| `password` | string | ✅ | 明文密码 |

**成功响应：**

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

**错误响应：**

| code | message | 触发场景 |
|------|---------|----------|
| 401004 | 用户名或密码错误 | 用户名不存在或密码错误 |
| 403001 | 用户已被禁用 | 账号已被禁用 |

---

### 2.2 刷新 Token

```
POST /api/v1/auth/refresh
```

**请求体：**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `access_token` | string | ✅ | 当前有效的 access_token |

**成功响应：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 86400
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "uuid"
}
```

**错误响应：**

| code | message | 触发场景 |
|------|---------|----------|
| 401003 | Token无效 | Token 格式错误或无法解析 |
| 401001 | 用户不存在或已禁用 | 用户不存在或已被禁用 |

---

## 3. 文件上传模块

### 3.1 上传会议音频文件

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

**成功响应：**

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

**错误响应：**

| code | message | 触发场景 |
|------|---------|----------|
| 401001 | Token未提供 | 缺少Authorization头 |
| 403001 | 无权访问该资源 | 非文件所有者且非管理员 |
| 422001 | 文件格式不支持 | 文件扩展名不在支持列表中 |
| 422002 | 文件大小超出限制 | 文件超过500MB |

---

## 4. 声纹管理模块

### 4.1 获取声纹列表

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

**成功响应：**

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
      },
      {
        "voiceprint_id": "vp_00456",
        "speaker_name": "李四",
        "speaker_label": "speaker_002",
        "xunfei_feature_id": "20250918230019446ygDeLdBoiC08RTKG",
        "status": "registered",
        "created_at": "2026-05-07T10:12:00+08:00"
      }
    ],
    "total": 2,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-05-07T10:00:00+08:00",
  "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
}
```

---

## 5. 转写任务模块

### 5.1 创建转写任务（含声纹比对）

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
  "language": "autodialect"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | ✅ | 要转写的音频文件ID |
| `enable_speaker_diarization` | boolean | ❌ | 是否启用多说话人分离，默认 `true` |
| `voiceprint_ids` | array | ❌ | 参与比对的声纹ID列表，不填则使用用户所有声纹 |
| `language` | string | ❌ | `autodialect` — 自动检测中英+方言（默认，推荐会议场景）<br>`autominor` — 37语种自动检测 |

**声纹比对比知识点**：
- `voiceprint_ids` 最多传64个（讯飞限制）
- 声纹比对依赖特征匹配效果，会议录音质量差时识别效果下降
- 若未传 `voiceprint_ids`，系统使用通用角色分离（盲分）

**成功响应：**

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

**错误响应：**

| code | message | 触发场景 |
|------|---------|----------|
| 401001 | Token未提供 | 缺少Authorization头 |
| 403001 | 无权访问该资源 | 非文件所有者 |
| 404002 | 文件不存在 | 音频文件ID不存在 |
| 409002 | 文件正在处理中，不可重复提交 | 该文件已有进行中的转写任务 |
| 500001 | 讯飞API调用失败 | 上传音频到讯飞失败，可能是网络超时或文件读取失败 |

---

## 调用流程示例

```
1. 登录获取 token
   POST /api/v1/auth/login
   → access_token

2. 上传会议音频
   POST /api/v1/files/audio (multipart/form-data)
   → file_id

3. 获取声纹列表（供用户选择与会人员）
   GET /api/v1/voiceprints
   → voiceprint_id 列表

4. 创建转写任务（带上用户选择的声纹ID）
   POST /api/v1/transcriptions
   → transcription_id

```

---

## 错误码完整对照表

### 4xx 客户端错误

| code | message | 说明 |
|------|---------|------|
| 400001 | 参数缺失 | 必填参数未提供 |
| 400002 | 参数格式错误 | 参数格式不符合要求 |
| 401001 | Token未提供 | 缺少Authorization头 |
| 401002 | Token已过期 | JWT token已过期 |
| 401003 | Token无效 | Token格式错误或解析失败 |
| 401004 | 用户名或密码错误 | 登录失败 |
| 403001 | 用户已被禁用 | 账号已被禁用 |
| 403001 | 无权访问该资源 | 权限不足 |
| 404002 | 文件不存在 | 音频文件ID不存在 |
| 409002 | 文件正在处理中，不可重复提交 | 同一文件重复创建转写任务 |
| 422001 | 文件格式不支持 | 文件扩展名不在支持列表中 |
| 422002 | 文件大小超出限制 | 文件超过500MB |

### 5xx 服务端错误

| code | message | 说明 |
|------|---------|------|
| 500001 | 讯飞API调用失败 | 讯飞声纹或转写API调用失败 |
| 500001 | 声纹注册失败: xxx | 声纹注册失败，xxx为具体讯飞错误 |
| 500002 | LLM调用失败 | 纪要生成时LLM调用失败 |
| 500003 | 数据库操作失败 | 数据库操作异常 |