# 数据库表删除约束

## 各表删除前置条件

| 要删除的表 | 删除前需先删除/清理的表 | 备注 |
|-----------|----------------------|------|
| **transcription_segments** | 直接删，无下级依赖 | API 已实现级联删除 |
| **transcriptions** | 直接删（API 自动级联删除 segments、meeting_minutes、minutes_sections、tasks） | |
| **minutes_sections** | 直接删，无下级依赖 | API 已实现级联删除 |
| **tasks** | 直接删，无下级依赖 | API 已实现级联删除 |
| **meeting_minutes** | 直接删（API 自动级联删除 tasks、minutes_sections） | |
| **voiceprints** | 直接删，无下级依赖 | |
| **audio_files（声纹）** | voiceprints | |
| **audio_files（会议）** | transcriptions、meeting_minutes | 删除这两个后 audio_files 才能删 |
| **audio_files（全部）** | voiceprints、transcriptions、meeting_minutes | |
| **jobs** | 直接删，无下级依赖 | |
| **users** | jobs、audio_files（voiceprints、transcriptions、meeting_minutes） | |

## API 删除实现状态

| API | 级联删除 |
|-----|---------|
| `DELETE /transcriptions/{id}` | transcription_segments → meeting_minutes → minutes_sections + tasks |
| `DELETE /minutes/{id}` | tasks → minutes_sections |
| `DELETE /jobs/{id}` | 仅删除自身 |
| `DELETE /tasks/{id}` | 仅删除自身 |
| `DELETE /voiceprints/{id}` | 仅删除自身 |
| `DELETE /audio_files/{id}` | 仅删除自身（需确保无关联数据） |

## 简化版执行顺序（按依赖从底到顶）

```
直接删 → transcription_segments（API 自动）
直接删 → minutes_sections（API 自动）
直接删 → tasks（API 自动）
直接删 → voiceprints
直接删 → jobs
transcription_segments → transcriptions（API 自动级联）
(minutes_sections, tasks) → meeting_minutes（API 自动级联）
(voiceprints, transcriptions, meeting_minutes) → audio_files
(jobs, audio_files) → users
```

## 表依赖关系图

```
users (根节点)
├── audio_files
│   ├── voiceprints (声纹音频)
│   ├── transcriptions (会议音频)
│   │   └── transcription_segments
│   └── meeting_minutes (会议音频)
│       ├── minutes_sections
│       └── tasks
└── jobs
```

## 删除约束关键点

1. **transcription_segments** 必须先于 **transcriptions** 删除
2. **minutes_sections** 和 **tasks** 必须先于 **meeting_minutes** 删除
3. **voiceprints** 必须先于其引用的 **audio_files（声纹音频）** 删除
4. **transcriptions** 必须先于其引用的 **audio_files（会议音频）** 删除
5. **meeting_minutes** 必须先于其引用的 **audio_files（会议音频）** 删除
6. **users** 是最后的根表，删除前需确保 jobs、audio_files 等关联数据已清理
