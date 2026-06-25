# 转写结果同步接口（回调兜底）

## 用途

当讯飞回调未触发、转写任务长时间停留在 `processing` 状态时，调用此接口手动查询并同步结果。

## 接口

```
POST /api/v1/transcriptions/{transcription_id}/sync
Authorization: Bearer <token>
```

## 响应

### 场景一：转写尚未完成

```json
{
  "code": 200,
  "message": "订单状态: 3，尚未完成",
  "data": {
    "status": "processing",
    "xunfei_status": 3
  }
}
```

### 场景二：转写完成，已同步入库

```json
{
  "code": 200,
  "message": "转写结果已同步",
  "data": {
    "status": "completed",
    "xunfei_status": 4
  }
}
```

同步完成后，即可调 `GET /api/v1/transcriptions/{transcription_id}` 获取 segments 和 full_text。

### 场景三：转写失败

```json
{
  "code": 200,
  "message": "讯飞转写失败",
  "data": {
    "status": "failed",
    "xunfei_status": -1
  }
}
```

## 讯飞订单状态枚举

| xunfei_status | 含义 |
|---|---|
| 0 | 排队中 |
| 1 | 处理中 |
| 2 | 处理中 |
| 3 | 处理中 |
| 4 | 转写完成 |
| -1 | 转写失败 |

## 错误码

| code | 说明 |
|---|---|
| 401 | Token 未提供或无效 |
| 403001 | 无权访问（非任务 Owner） |
| 404004 | 转写任务不存在 |
| 400005 | 该任务未提交到讯飞 |
| 500001 | 查询讯飞接口失败 |

## curl 示例

```bash
curl -X POST "https://www.shzpkj.com/aimeetingapi/api/v1/transcriptions/trans_abc123/sync" \
  -H "Authorization: Bearer {access_token}"
```

## 建议使用方式

前端在转写任务列表中对 `status=processing` 的任务提供一个"同步结果"按钮，调此接口。若返回 `xunfei_status=4` 则刷新页面获取转写内容。
