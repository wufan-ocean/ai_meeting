# Task 生成接口改动记录

## 改动时间

2026-05-12

---

## 改动背景

原 `POST /api/v1/tasks/generate` 使用正则解析"待办任务"章节的 `【负责人】描述` 格式，存在以下问题：
- 格式稍有变化即解析失败
- 无法利用转写原文的细节信息
- 字段不完整，缺少 RACI 相关字段、deliverable、tags、planned_start 等

改为调用 LLM（MiniMax / DeepSeek），综合会议纪要 + 转写原文生成结构化任务 JSON。

---

## 改动范围

| 文件 | 改动说明 |
|------|---------|
| `app/services/task_service.py` | 重写为 LLM 调用，删除所有正则解析逻辑 |
| `app/schemas/task.py` | `TaskGenerateRequest` 新增 `llm_provider`/`llm_model` 字段；响应示例更新 |
| `app/routers/tasks.py` | `generate_tasks` 路由传入 `transcription.full_text` 给 service；响应示例更新 |
| `docs/meeting_system_api_docs.md` | 8.1 节请求体/响应示例更新 |

---

## 8.1 从纪要生成待办任务 — 改动详情

### 请求体

| 字段 | 原版 | 新版 | 必填 | 说明 |
|------|------|------|------|------|
| `minutes_id` | ✅ | ✅ | 必填 | 不变 |
| `llm_provider` | ✗ | ✅ | 选填 | 默认 `"minimax"`，可选 `"deepseek"` |
| `llm_model` | ✗ | ✅ | 选填 | 默认 `"MiniMax-M2.7-highspeed"`，可选 `"deepseek-v4-pro"` |

### 响应 tasks 数组字段变动

**移除：**
- `source_section` — 不再从纪要章节提取

**新增：**
- `accountable` — RACI-A，最终负责人
- `informed` — RACI-I，知会人员列表
- `consulted` — RACI-C，咨询对象列表
- `department` — 所属部门（LLM 输出固定为 null）
- `deliverable` — 交付物说明
- `tags` — 标签列表（LLM 输出固定为 null）
- `planned_start` — 计划开始日期

---

## TaskService.extract_tasks_from_minutes 新增 LLM Prompt

```text
你是一个严谨的项目管理专家。
我将为你提供【会议纪要】和【会议转写内容】。请你综合两者，提取出所有明确或隐含的任务，并输出为 JSON。

提取原则：
1. **以纪要为纲**：纪要中提到的任务是核心决策，必须优先提取。
2. **以转录为补**：从原始转录中挖掘任务的细节（如：具体的交付标准、更精确的时间节点、提到的相关联系人等）。
3. **数据清洗**：修正口语中的模糊表达（如"下周五"需根据今天日期 {today} 换算为 YYYY-MM-DD）。
4. **谨慎归类**：accountable（最终责任人）和 responsible（关键执行人）只能填 1 人；informed（知会人员）和 consulted（咨询对象）可填多人或空数组；tags 和 department 固定为 null。

输出要求：
- 仅输出合法 JSON 数组，严禁包含任何说明文字。
- JSON 字段：title, planned_start, due_date, tags, description, accountable, assignee_name, department, informed, consulted, deliverable, priority。

JSON 模板：
[
  {
    "title": "任务名称",
    "planned_start": "YYYY-MM-DD",
    "due_date": "YYYY-MM-DD",
    "tags": null,
    "description": "基于纪要结论并结合转录细节的任务详细说明",
    "accountable": "最终负责人（仅1人）",
    "assignee_name": "关键执行人（仅1人）",
    "department": null,
    "informed": ["任务相关知会人员（非直接执行者）"],
    "consulted": ["咨询对象"],
    "deliverable": "具体交付成果及其标准",
    "priority": "根据任务紧急状态选择high/medium/low"
  }
]
```

---

## 其他 task 接口

`GET /tasks`、`GET /tasks/export`、`GET /tasks/{id}`、`PATCH /tasks/{id}`、`DELETE /tasks/{id}` — **均未改动**

---

## 关联缺陷修复

对应 error_log 条目：**#25 Task 生成用正则解析，不安全且字段不完整**

---

## 附：会议纪要章节改动（同期）

### 7 章节 → 6 章节

同日对 `POST /api/v1/minutes` 生成的纪要章节结构进行调整：

| 旧（7章） | 新（6章） |
|---------|---------|
| 会议基本信息 | 会议基本信息 |
| 会议议程 | 会议主题与背景（合并） |
| 讨论内容摘要 | 主要议题与讨论内容（合并） |
| 决策事项 | 决策与结论（微调） |
| 待办任务 | 待办事项与后续跟进（微调） |
| 风险与遗留问题 | 其他补充说明（合并） |
| 下次会议安排 | （并入其他补充说明） |

**影响文件：**
- `app/services/minutes_service.py` — `LLM_SYSTEM_PROMPT`、`FIXED_SECTION_TITLES`、注释
- `docs/meeting_system_api_docs.md` — 章节定义表、prompt 模板、响应示例
- `docs/error_log.md` — 新增 #26 条目