# 补充删除 API 文档

本文档记录本次新增的删除类 API 接口。

---

## 6.5 删除转写任务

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

## 7.6 删除会议纪要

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

## 9.3 删除任务进度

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
