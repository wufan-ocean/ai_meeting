# 转写 speaker 相关问题分析

## 1. 讯飞原始数据确认

从 `docs/debug_transcription_output.txt` 分析：

### lattice 中 speaker 信息
```json
{"json_1best": "{\"st\":{\"sc\":\" 0.000\",\"pa\":\"0\",\"rt\":..., \"rl\":\"1\", \"ed\":\"5670\"}}"}
```
- `rl: "1"` → speaker_1
- `rl: "2"` → speaker_2

讯飞返回了正确的说话人角色编号。

### 解析后 segments 状态
```json
{
  "speaker_label": "speaker_1",
  "time_start": 0.29,
  "time_end": 5.67,
  "text": "好现在我们11月份的会议就开始了好吧",
  "confidence": 0.9
}
```

**speaker_label 存在且正确**，区分了 speaker_1 和 speaker_2。

---

## 2. 发现的问题

### 问题 A：confidence 始终为 0.9

讯飞返回的分数在 `sc` 字段（`"sc":" 0.000"`），但代码读取的是 `st.score`：

```python
# transcription_service.py 第 138 行
score = float(st.get("score", 0.9))  # ❌ 读的是 score，但讯飞用的是 sc
```

**修复**：改为 `score = float(st.get("sc", st.get("score", 0.9)).strip() or 0.9)`

---

### 问题 B：speaker_name 映射取决于 feature_ids 是否传递

`map_speaker_names` 需要：
1. `feature_ids` 非空
2. `voiceprint_map` 能匹配到 `xunfei_feature_id`

如果声纹注册时 `xunfei_feature_id` 存在但比对时没传 `feature_ids`，或匹配失败，`speaker_name` 会是 None。

**实际流程**：
- 创建转写时：`feature_ids = [vp.xunfei_feature_id for vp in voiceprints if vp.xunfei_feature_id]`
- 后台任务中：重新查询用户的声纹构建 `voiceprint_map`

如果两边都能对上，speaker_name 会被正确设置。

---

## 3. 可能的"没有区分发言人"原因

根据代码逻辑，`full_text` 生成时：
```python
speaker = _get_field(seg, "speaker_name") or _get_field(seg, "speaker_label")
```

如果 `speaker_name` 为 None，会用 `speaker_label`（即 `speaker_1`、`speaker_2`）作为前缀。

**可能场景**：
- 声纹比对时 feature_ids 没传或匹配失败 → speaker_name = None → full_text 显示 "speaker_1：xxx"
- 用户期望看到实际姓名（如"秦佳军"）而不是 "speaker_1"

---

## 4. 建议验证步骤

1. **检查数据库中 segments 的 speaker_name 字段**：看是否为 None
2. **检查 transcription.full_text**：看显示的是 "speaker_1" 还是实际姓名
3. **确认讯飞声纹 feature ID 映射**：在 `_poll_transcription_result` 中打印 `voiceprint_map` 看是否匹配

---

## 5. 优先级

| 问题 | 严重性 | 说明 |
|------|--------|------|
| confidence 取错字段 | 中 | 数值始终为 0.9，不影响功能但数据不准 |
| speaker_name 映射失败 | 需确认 | 可能是用户看到"没有区分"的直接原因 |

---

*分析时间：2026-05-08*
*依据：docs/debug_transcription_output.txt + transcription_service.py 源码*