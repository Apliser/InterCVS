# InterCVS

基于 DeepSeek 文字大模型 + MiniMax 语音合成的角色聊天应用。

## 功能

- **多角色聊天**：31 个预设角色，每个角色有独立 id、人设、音色与对话历史，互不串台
- **流式回复**：DeepSeek 逐字流式输出
- **语音合成**：MiniMax TTS，按句切分边播边合成，支持情绪识别（happy / sad / angry 等）与语速微调
- **自动朗读 / 手动朗读**：右上角开关控制自动播报；每条回复下方「朗读」按钮点击播放、再点停止
- **持久化记忆（MySQL）**：对话历史按角色 id 落库；超过 20 条时自动把旧消息压缩成长期摘要存表，聊天时注入 system prompt
- **深色移动端风格网页**：左侧抽屉切换角色、顶部点击查看完整人设、历史记录自动回显

## 技术栈

- Python >= 3.15
- FastAPI + Uvicorn（Web 服务）
- OpenAI SDK（DeepSeek，`base_url="https://api.deepseek.com"`）
- MiniMax TTS HTTP API（`https://api.minimax.cn/v1/t2a_v2`）
- PyMySQL + MySQL 8（默认库名 `intercvs`）

## 目录结构

```
src/
├── main.py                    # 终端调试版入口（固定用小王角色）
└── intercvs/
    ├── __init__.py
    ├── api.py                 # FastAPI 路由
    ├── services/              # 业务逻辑
    │   ├── llm.py             # DeepSeek 对话与记忆摘要
    │   ├── tts.py             # MiniMax 语音合成（含重试）
    │   ├── emotion.py         # 关键词情绪识别
    │   └── characters.py      # 角色配置读取与校验
    ├── storage/               # 数据存取
    │   ├── db.py              # MySQL 连接、建库建表、角色同步与外键
    │   └── memory.py          # 对话历史、长期记忆摘要的增删查
    ├── static/
    │   └── index.html         # 前端单页
    └── data/
        └── characters.json    # 角色配置（id / name / persona / system_prompt / voice_id）
```

## 快速开始

1. 安装依赖（需要 [uv](https://docs.astral.sh/uv/)）：

   ```powershell
   uv sync
   ```

2. 准备 `.env`（放在项目根目录，可参考 `.env.example`）：

   ```dotenv
   DEEPSEEK_API_KEY=你的DeepSeekKey
   MINIMAX_API_KEY=你的MiniMaxKey
   MYSQL_PASSWORD=你的MySQL密码
   # 以下可选，不写则用默认值
   # MYSQL_HOST=127.0.0.1
   # MYSQL_PORT=3306
   # MYSQL_USER=root
   # MYSQL_DB=intercvs
   ```

3. 确保本机 MySQL 已启动（无需手动建库建表，启动服务时 `db.py` 会自动创建 `intercvs` 库及 `characters` / `messages` / `memories` 表）。

4. 启动服务：

   ```powershell
   uv run uvicorn --app-dir src intercvs.api:app --reload
   ```

   浏览器打开 <http://127.0.0.1:8000>。

5. 终端版（可选）：

   ```powershell
   uv run python src/main.py
   ```

## Docker 部署

项目自带 `Dockerfile` 和 `docker-compose.yml`（app + MySQL 8.4 两个容器）。

1. 服务器装好 Docker 与 Compose 插件，把代码拉到服务器：

   ```bash
   git clone https://github.com/Apliser/InterCVS.git
   cd InterCVS
   ```

2. 在项目根目录准备 `.env`（Compose 会自动读取用于变量替换）：

   ```dotenv
   DEEPSEEK_API_KEY=你的DeepSeekKey
   MINIMAX_API_KEY=你的MiniMaxKey
   MYSQL_PASSWORD=自定义的intercvs库密码
   MYSQL_ROOT_PASSWORD=自定义的MySQL root密码
   ```

3. 构建并启动：

   ```bash
   docker compose up -d --build
   docker compose logs -f app
   ```

   看到 uvicorn 启动日志后访问 `http://服务器IP:8000`。数据库表由应用启动时自动创建，数据存在 `mysql_data` 卷里。

4. 更新代码后重新部署：

   ```bash
   git pull && docker compose up -d --build
   ```

5. 上线建议：用 Caddy/Nginx 反向代理到 `app:8000`（同网络）做 HTTPS；`proxy_buffering off`；`.env` 权限 `600`；不要把 MySQL 端口暴露到公网。

## 添加 / 修改角色

编辑 `src/intercvs/data/characters.json` 的 `characters` 数组，新增一项并重启服务即可：

```json
{
  "id": "唯一英文id",
  "name": "显示名字",
  "persona": "一句话人设简介",
  "system_prompt": "完整的角色设定提示词",
  "voice_id": "MiniMax 音色 id"
}
```

- `id` 必须唯一，用于隔离历史与记忆
- `voice_id` 可在 MiniMax 控制台或用 `POST https://api.minimax.cn/v1/get_voice`（`{"voice_type": "system"}`）查询

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 聊天页面 |
| GET | `/characters` | 角色列表（含 `current`、`persona`、`system_prompt`） |
| POST | `/character/{char_id}` | 切换服务端默认角色 |
| GET | `/history?char_id=xxx` | 指定角色最近 20 条历史 |
| POST | `/chat` | 请求体 `{char_id, text}`，流式返回回复文本 |
| POST | `/speak` | 请求体 `{char_id, text}`，返回 mp3 音频 |
| POST | `/reset` | 请求体 `{char_id}`，清空该角色消息与长期记忆摘要 |

## 数据库表

- `characters(id PK, name)`：与配置文件同步的角色表
- `messages(id, char_id FK→characters.id, role, content, created_at)`：对话历史
- `memories(char_id PK, summary, updated_at)`：每个角色的长期记忆摘要

## 说明

- MiniMax 账号有 RPM（每分钟请求数）限制，短时间大量切换或朗读可能触发 `1002 rate limit`，稍等即可
- 语音按句合成，每句都会调用一次 `/speak`；网络异常时前后端均有最多 3 次重试
- 角色 id 不存在时接口返回 404；`messages.char_id` 有外键约束保证不会写入未知角色
