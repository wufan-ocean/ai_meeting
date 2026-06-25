# Tasks 模块 API 文档

**版本：** v1.0.0
**更新日期：** 2026-05-13
**Base URL：** `/api/v1/tasks`

---

## 接口一览

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/generate` | 从会议纪要生成待办任务 |
| `GET` | `/` | 获取待办任务列表 |
| `GET` | `/{task_id}` | 获取单个任务详情 |
| `PATCH` | `/{task_id}` | 更新任务（前端卡片编辑） |
| `DELETE` | `/{task_id}` | 删除任务 |
| `GET` | `/export` | 导出任务数据（对接外部系统） |

---

## 1. POST `/generate` — 从纪要生成待办任务

**认证：** Bearer Token

**请求体：**

```json
{
  "minutes_id": "min_abc123def456",
  "llm_provider": "deepseek",
  "llm_model": "deepseek-v4-pro"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `minutes_id` | string | ✅ | 已完成编辑的纪要ID |
| `llm_provider` | string | ❌ | `deepseek`（默认）/ `minimax` |
| `llm_model` | string | ❌ | `deepseek-v4-pro`（默认）/ `MiniMax-M2.7-highspeed` |

**响应示例：**

```json
{
  "code": 200,
  "message": "待办任务生成成功",
  "data": {
    "generated_count": 2,
    "tasks": [
      {
        "task_id": "task_abc123def456",
        "minutes_id": "min_abc123def456",
        "title": "完成需求文档",
        "description": "根据会议讨论，完成产品需求文档的编写",
        "assignee_name": "张三",
        "accountable": "李四",
        "informed": ["王五"],
        "consulted": ["赵六"],
        "department": null,
        "deliverable": "需求文档v1.0，包含功能列表和优先级",
        "tags": null,
        "planned_start": "2026-05-10",
        "due_date": "2026-05-15",
        "priority": "high",
        "status": "pending",
        "created_at": "2026-05-07T15:54:25.531196+08:00"
      }
    ]
  },
  "timestamp": "2026-05-07T15:54:25.531196+08:00",
  "request_id": "uuid-v4"
}
```

**LLM 生成字段说明：**

| 字段 | 来源 | 说明 |
|------|------|------|
| `title` | LLM 生成 | 任务名称 |
| `description` | LLM 生成 | 任务描述，结合纪要结论和转写细节 |
| `assignee_name` | LLM 生成 | 关键执行人（仅1人） |
| `accountable` | LLM 生成 | 最终负责人（仅1人） |
| `informed` | LLM 生成 | 知会人员列表（RACI-I） |
| `consulted` | LLM 生成 | 咨询人员列表（RACI-C） |
| `department` | LLM 生成 | 固定为 null |
| `deliverable` | LLM 生成 | 交付物描述 |
| `tags` | LLM 生成 | 固定为 null |
| `planned_start` | LLM 生成 | 计划开始日期 YYYY-MM-DD |
| `due_date` | LLM 生成 | 计划截止日期 YYYY-MM-DD |
| `priority` | LLM 生成 | `high` / `medium` / `low` |
| `status` | 系统固定 | 固定为 `pending` |

---

## 2. GET `/` — 获取待办任务列表

**认证：** Bearer Token

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | ❌ | 页码，默认 1 |
| `page_size` | integer | ❌ | 每页条数，默认 20，最大 100 |
| `minutes_id` | string | ❌ | 筛选某次会议的任务 |
| `status` | string | ❌ | `pending` / `in_progress` / `done` / `cancelled` |
| `assignee_name` | string | ❌ | 按执行负责人筛选 |
| `priority` | string | ❌ | `low` / `medium` / `high` |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [
      {
        "task_id": "task_abc123def456",
        "minutes_id": "min_abc123def456",
        "title": "完成需求文档",
        "description": "根据会议讨论，完成产品需求文档的编写",
        "assignee_name": "张三",
        "accountable": "李四",
        "informed": ["王五"],
        "consulted": ["赵六"],
        "department": null,
        "deliverable": "需求文档v1.0，包含功能列表和优先级",
        "tags": null,
        "planned_start": "2026-05-10",
        "due_date": "2026-05-15",
        "priority": "high",
        "status": "pending",
        "created_at": "2026-05-07T15:54:25.531196+08:00"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-05-07T15:54:25.531196+08:00",
  "request_id": "uuid-v4"
}
```

---

## 3. GET `/{task_id}` — 获取单个任务详情

**认证：** Bearer Token

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "task_id": "task_abc123def456",
    "minutes_id": "min_abc123def456",
    "title": "完成需求文档",
    "description": "根据会议讨论，完成产品需求文档的编写",
    "assignee_name": "张三",
    "accountable": "李四",
    "informed": ["王五"],
    "consulted": ["赵六"],
    "department": null,
    "deliverable": "需求文档v1.0",
    "tags": null,
    "planned_start": "2026-05-10",
    "due_date": "2026-05-15",
    "priority": "high",
    "status": "pending",
    "notes": null,
    "created_at": "2026-05-07T15:54:25.531196+08:00",
    "updated_at": "2026-05-07T16:00:00.531196+08:00"
  },
  "timestamp": "2026-05-07T15:54:25.531196+08:00",
  "request_id": "uuid-v4"
}
```

---

## 4. PATCH `/{task_id}` — 更新任务

**认证：** Bearer Token

**请求体（所有字段均可选）：**

```json
{
  "title": "完成需求文档（修改后）",
  "description": "补充了市场调研需求",
  "assignee_name": "张三",
  "accountable": "李四",
  "informed": ["王五"],
  "consulted": ["赵六"],
  "department": "产品部",
  "deliverable": "需求文档v1.0，提交评审",
  "tags": null,
  "planned_start": "2026-05-10",
  "due_date": "2026-05-15",
  "priority": "high",
  "status": "in_progress",
  "notes": "已和PM确认方向"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `title` | string | 任务名称 |
| `description` | string | 任务描述 |
| `assignee_name` | string | 执行负责人（RACI-R） |
| `accountable` | string | 最终负责人（RACI-A） |
| `informed` | array | 知会人员列表（RACI-I） |
| `consulted` | array | 咨询人员列表（RACI-C） |
| `department` | string | 所属部门 |
| `deliverable` | string | 交付物描述 |
| `tags` | array \| null | 标签列表 |
| `planned_start` | string | 计划开始日期 YYYY-MM-DD |
| `due_date` | string | 计划截止日期 YYYY-MM-DD |
| `priority` | string | `low` / `medium` / `high` |
| `status` | string | `pending` / `in_progress` / `done` / `cancelled` |
| `notes` | string | 内部备注（不参与导出） |

**响应示例：**

```json
{
  "code": 200,
  "message": "任务已更新",
  "data": {
    "task_id": "task_abc123def456",
    "status": "in_progress",
    "updated_at": "2026-05-07T16:00:00.531196+08:00"
  },
  "timestamp": "2026-05-07T15:54:25.531196+08:00",
  "request_id": "uuid-v4"
}
```

---

## 5. DELETE `/{task_id}` — 删除任务

**认证：** Bearer Token

**响应示例：**

```json
{
  "code": 200,
  "message": "任务已删除",
  "data": null,
  "timestamp": "2026-05-07T15:54:25.531196+08:00",
  "request_id": "uuid-v4"
}
```

---

## 6. GET `/export` — 导出任务数据

**认证：** Bearer Token

**Query 参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `minutes_id` | string | ❌ | 筛选特定会议的任务 |
| `format` | string | ❌ | `json`（默认）/ `csv` |
| `status` | string | ❌ | 筛选任务状态 |

**响应示例：**

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "export_format": "json",
    "exported_at": "2026-05-07T15:54:25.531196+08:00",
    "total": 2,
    "tasks": [
      {
        "task_name": "完成需求文档",
        "planned_start": "2026-05-10",
        "planned_end": "2026-05-15",
        "tags": null,
        "description": "根据会议讨论，完成产品需求文档的编写。来源会议：产品评审会。",
        "accountable": "李四",
        "responsible": "张三",
        "department": null,
        "informed": ["王五"],
        "consulted": ["赵六"],
        "deliverable": "需求文档v1.0"
      }
    ]
  },
  "timestamp": "2026-05-07T15:54:25.531196+08:00",
  "request_id": "uuid-v4"
}
```

**导出字段说明（对应乙方系统字段）：**

| 导出字段 | 来源 | 说明 |
|----------|------|------|
| `task_name` | `tasks.title` | 任务名称 |
| `planned_start` | `tasks.planned_start` | 计划开始日期 |
| `planned_end` | `tasks.due_date` | 计划结束日期 |
| `tags` | `tasks.tags` | 标签列表 |
| `description` | `tasks.description` | 任务描述，自动附加来源会议信息 |
| `accountable` | `tasks.accountable` | 最终负责人 |
| `responsible` | `tasks.assignee_name` | 执行负责人 |
| `department` | `tasks.department` | 所属部门 |
| `informed` | `tasks.informed` | 知会人员列表 |
| `consulted` | `tasks.consulted` | 咨询人员列表 |
| `deliverable` | `tasks.deliverable` | 交付物描述 |

---

## 字段总览

### Task 数据结构

| 字段 | 类型 | generate | GET / | GET /{id} | PATCH | 说明 |
|------|------|---------|-------|-----------|------|------|
| `task_id` | string | ✅ | ✅ | ✅ | — | 任务ID |
| `minutes_id` | string | ✅ | ✅ | ✅ | — | 来源纪要ID |
| `title` | string | ✅ | ✅ | ✅ | ✅ | 任务名称 |
| `description` | string | ✅ | ✅ | ✅ | ✅ | 任务描述 |
| `assignee_name` | string | ✅ | ✅ | ✅ | ✅ | 执行负责人（RACI-R） |
| `accountable` | string | ✅ | ✅ | ✅ | ✅ | 最终负责人（RACI-A） |
| `informed` | array | ✅ | ✅ | ✅ | ✅ | 知会人员列表（RACI-I） |
| `consulted` | array | ✅ | ✅ | ✅ | ✅ | 咨询人员列表（RACI-C） |
| `department` | string | ✅ | ✅ | ✅ | ✅ | 所属部门 |
| `deliverable` | string | ✅ | ✅ | ✅ | ✅ | 交付物描述 |
| `tags` | array | ✅ | ✅ | ✅ | ✅ | 标签列表 |
| `planned_start` | date | ✅ | ✅ | ✅ | ✅ | 计划开始日期 |
| `due_date` | date | ✅ | ✅ | ✅ | ✅ | 计划截止日期 |
| `priority` | string | ✅ | ✅ | ✅ | ✅ | `low`/`medium`/`high` |
| `status` | string | ✅ | ✅ | ✅ | ✅ | `pending`/`in_progress`/`done`/`cancelled` |
| `notes` | string | — | — | ✅ | ✅ | 内部备注（不导出） |
| `created_at` | datetime | ✅ | ✅ | ✅ | — | 创建时间 |
| `updated_at` | datetime | — | — | ✅ | — | 更新时间 |