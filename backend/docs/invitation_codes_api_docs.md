# 邀请码功能接口文档

## 概述

邀请码用于管理员向下分发账号权限，允许被邀请用户通过邀请码上传文件或注册声纹，相关资源归属管理员账户。

## 数据模型

### InvitationCode 邀请码表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | VARCHAR(32) | 主键，格式 `inv_{12位随机字符}` |
| code | VARCHAR(32) | 邀请码值，唯一索引 |
| creator_id | INT | 创建者（管理员）用户ID |
| max_uses | INT | 允许使用次数，NULL=不限 |
| used_count | INT | 已使用次数，默认0 |
| expires_at | DATETIME | 过期时间，NULL=永不过期 |
| is_active | BOOL | 是否启用，默认TRUE |
| created_at | DATETIME | 创建时间 |

---

## 接口列表

### 1. 创建邀请码

**路径**: `POST /api/v1/invitation-codes/`

**权限**: 管理员

**请求体**:
```json
{
  "max_uses": 10,          // 可选，允许使用次数，null表示不限
  "expires_at": "2026-05-20T00:00:00+08:00"  // 可选，过期时间，null表示永不过期
}
```

**响应**:
```json
{
  "code": 200,
  "message": "邀请码创建成功",
  "data": {
    "id": "inv_abc123def456",
    "code": "A3F2K9",
    "creator_id": 1,
    "max_uses": 10,
    "used_count": 0,
    "expires_at": "2026-05-20T00:00:00+08:00",
    "is_active": true,
    "created_at": "2026-05-13T15:00:00+08:00"
  }
}
```

---

### 2. 列出邀请码

**路径**: `GET /api/v1/invitation-codes/`

**权限**: 管理员（仅返回自己创建的邀请码）

**查询参数**:
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| page | int | 1 | 页码 |
| page_size | int | 20 | 每页数量，最大100 |

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "inv_abc123def456",
        "code": "A3F2K9",
        "max_uses": 10,
        "used_count": 3,
        "expires_at": "2026-05-20T00:00:00+08:00",
        "is_active": true,
        "created_at": "2026-05-13T15:00:00+08:00"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  }
}
```

---

### 3. 删除邀请码

**路径**: `DELETE /api/v1/invitation-codes/{inv_id}`

**权限**: 管理员（仅能删除自己创建的邀请码）

**响应**:
```json
{
  "code": 200,
  "message": "邀请码已删除",
  "data": null
}
```

---

### 4. 邀请码文件上传

**路径**: `POST /api/v1/files/audio/invite`

**权限**: 无需登录，但需提供有效邀请码

**表单参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| invitation_code | string | 是 | 邀请码 |
| file | file | 是 | 音频文件 |
| meeting_title | string | 是 | 会议标题 |
| meeting_date | datetime | 否 | 会议日期 |
| description | string | 否 | 描述 |

**响应**:
```json
{
  "code": 200,
  "message": "文件上传成功",
  "data": {
    "file_id": "file_abc123def456",
    "original_name": "meeting.wav",
    "storage_path": "/uploads/audio/2026/05/file_abc123def456.wav",
    "file_size": 1048576,
    "duration_seconds": null,
    "format": "wav",
    "meeting_title": "产品评审会",
    "meeting_date": "2026-05-07T10:00:00+08:00",
    "owner_id": 1,
    "created_at": "2026-05-07T15:54:25.531196+08:00"
  }
}
```

**业务逻辑**:
1. 验证邀请码有效性（存在、未过期、未超限、已启用）
2. 文件归属为邀请码的创建者（`creator_id`）
3. 成功使用后 `used_count + 1`
4. 如果 `used_count >= max_uses`，自动将 `is_active` 设为 false

---

### 5. 邀请码声纹注册

**路径**: `POST /api/v1/voiceprints/invite`

**权限**: 无需登录，但需提供有效邀请码

**请求参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| invitation_code | string | 是 | 邀请码 |
| file_id | string | 是 | 音频文件ID |
| speaker_name | string | 是 | 说话人姓名 |
| speaker_label | string | 否 | 说话人标签 |
| time_start | float | 否 | 音频起始时间（秒） |
| time_end | float | 否 | 音频结束时间（秒） |

**响应**:
```json
{
  "code": 200,
  "message": "声纹注册成功",
  "data": {
    "voiceprint_id": "vp_abc123def456",
    "speaker_name": "张三",
    "speaker_label": "speaker_001",
    "file_id": "file_abc123def456",
    "xunfei_feature_id": "xf_vp_xxx",
    "status": "registered",
    "created_at": "2026-05-07T15:54:25.531196+08:00"
  }
}
```

**业务逻辑**:
1. 验证邀请码有效性
2. 声纹归属为邀请码的创建者（`creator_id`）
3. 成功使用后 `used_count + 1`
4. 如果 `used_count >= max_uses`，自动将 `is_active` 设为 false

---

## 邀请码验证规则

```
is_valid = is_active
          AND (expires_at IS NULL OR expires_at > now())
          AND (max_uses IS NULL OR used_count < max_uses)
```

| 状态 | is_valid | 说明 |
|------|----------|------|
| 正常 | true | 可正常使用 |
| 已禁用 | false | 管理员手动禁用 |
| 已过期 | false | 超过 expires_at |
| 已用尽 | false | used_count >= max_uses |

---

## 业务流程示例

```
1. adminA 登录系统
2. 调用 POST /api/v1/invitation-codes/ 创建邀请码
   - max_uses = 10
   - expires_at = 7天后
   - 返回 code = "ABCD1234EFGH5678"

3. adminA 将邀请码发给用户B

4. 用户B 调用 POST /api/v1/files/audio/invite
   - invitation_code = "ABCD1234EFGH5678"
   - 上传文件

5. 系统验证邀请码有效，文件 owner_id = adminA.id，used_count = 1

6. 用户B 调用 POST /api/v1/voiceprints/invite
   - invitation_code = "ABCD1234EFGH5678"
   - 注册声纹

7. 系统验证邀请码有效，声纹 owner_id = adminA.id，used_count = 2

8. 重复步骤4-7，直到 used_count = 10 或过期
```