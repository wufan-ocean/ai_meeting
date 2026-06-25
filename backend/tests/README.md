# API 测试指南

## 测试脚本位置
`tests/test_api.py`

## 测试前准备

### 1. 启动 FastAPI 服务
```bash
cd c:/Dev/projects/refactor_meeting/backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. 确保数据库已初始化
```bash
cd c:/Dev/projects/refactor_meeting/backend
python -c "from app.init_db import init_db; init_db()"
```

### 3. 准备测试管理员账号
当前脚本使用 `admin` / `admin123` 登录。
如果数据库中不存在，需要手动创建：

```sql
INSERT INTO users (username, password, display_name, role, is_active)
VALUES ('admin', 'admin123', '管理员', 'admin', 1);
```

### 4. （可选）准备测试音频文件
如需完整测试声纹和转写功能，需要准备音频文件：
- 格式：mp3 / wav / m4a / ogg / flac
- 声纹注册需要：10-60秒的音频
- 文件放在 `tests/` 目录下，命名为 `sample_audio.mp3` 或 `audio.wav`

## 运行测试

```bash
cd c:/Dev/projects/refactor_meeting/backend
python -m tests.test_api
```

或

```bash
cd c:/Dev/projects/refactor_meeting/backend
python tests/test_api.py
```

## 测试顺序（按依赖关系）

| 顺序 | 模块 | API | 说明 |
|------|------|-----|------|
| 1 | 认证 | POST /auth/login | 必须先登录获取token |
| 2 | 用户 | POST /users | 需要admin权限 |
| 3 | 文件 | POST /files/audio | 需要音频文件 |
| 4 | 声纹 | POST /voiceprints | 需要音频文件+讯飞配置 |
| 5 | 转写 | POST /transcriptions | 需要音频文件+讯飞配置 |
| 6 | 纪要 | POST /minutes | 需要完成的转写+LLM配置 |
| 7 | 任务 | POST /tasks/generate | 需要完成的纪要 |
| 8 | 任务进度 | GET /jobs | 查询异步任务状态 |

## 预期输出

测试脚本会按顺序输出每个API的：
- 请求的URL和参数
- 响应的状态码
- 响应的JSON数据
- 测试结果（✅成功 / ⚠️跳过 / ❌失败）

## 完整测试所需配置 (.env)

```env
# 数据库
DATABASE_URL=mysql+pymysql://root:zhipeng123456@localhost:3306/meeting_system

# JWT
JWT_SECRET_KEY=your_secret_key
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# 讯飞声纹
XUNFEI_VP_APP_ID=your_app_id
XUNFEI_VP_ACCESS_KEY_ID=your_key_id
XUNFEI_VP_ACCESS_KEY_SECRET=your_key_secret

# 讯飞转写
XUNFEI_TRANS_APP_ID=your_app_id
XUNFEI_TRANS_ACCESS_KEY_ID=your_key_id
XUNFEI_TRANS_ACCESS_KEY_SECRET=your_key_secret

# LLM
MINIMAX_API_KEY=your_minimax_key
DEEPSEEK_API_KEY=your_deepseek_key

# 文件存储
STORAGE_AUDIO_PATH=./storage/audio
```

## 注意事项

1. **无音频文件时**：文件、声纹、转写模块的部分测试会跳过
2. **无讯飞配置时**：声纹和转写API会返回500错误
3. **无LLM配置时**：纪要生成API会返回500错误
4. **权限问题**：用户创建/删除需要admin权限