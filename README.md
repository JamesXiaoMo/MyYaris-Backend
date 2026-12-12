<div align="center">

# ⚙️ MyYaris · Backend

**连接 iPhone、Android 车机与本地 AI 语音引擎的自部署后端**

FastAPI · SQLite · Faster-Whisper · DeepSeek Function Calling · 本地 GPU Kokoro TTS · OBD & 行程遥测

![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tailscale](https://img.shields.io/badge/Tailscale-242424?logo=tailscale&logoColor=white)

[项目总览](https://github.com/JamesXiaoMo/MyYaris) · [iPhone 客户端](https://github.com/JamesXiaoMo/MyYaris-iOS) · [API 参考](docs/API参考.md)

</div>

---

MyYaris-Backend 是可自行部署的 Python FastAPI 后端服务，使用 SQLite 持久化账户、收藏地址、导航任务、音乐队列、OBD 车况遥测与行程轨迹，并为车机端提供端到端的 AI 语音助手与中文语音合成能力。支持通过 Tailscale Serve 在私有 Tailnet 内提供 HTTPS / WSS 入口。

---

## 服务架构

```mermaid
flowchart LR
    Clients["iPhone / Android 车机 / Guest DJ"] <-->|"HTTPS / WSS"| Serve["Tailscale Serve / 反向代理"]
    Serve <--> API["FastAPI (127.0.0.1:8000)"]
    API <--> DB[("SQLite\n用户 · 收藏 · 任务 · OBD · 行程")]
    API <--> Whisper["Faster-Whisper (CUDA / CPU)"]
    API <--> LLM["DeepSeek API (工具调用)"]
    API <--> TTS["本地 GPU Kokoro TTS\n(自动降级 Edge-TTS)"]
    API <--> Music["网易云第三方 API + 本地缓存"]
    API --> Maps["Google Places / Open-Meteo"]
```

---

## 核心模块与路由

| 模块 | 路由前缀 | 核心能力 |
| --- | --- | --- |
| **账户与认证** | `/api/v1/auth` | 用户名/密码登录、Argon2id 密码哈希、会话管理、头像上传、设备权限绑定与独立车机 Token。 |
| **AI 语音助手** | `/api/v1/assistant` | `/voice`（录音识别+意图执行+TTS）、`/text`、`/tts`、`/briefing`（上车问候+油量+实时天气）、`/status`。支持收藏地址优先检索、Google Places 选点、音乐播控/收藏/缓存/音量调节、车况与今日行程油耗查询及可选视觉问答。 |
| **导航与任务** | `/api/v1/destinations`, `/api/v1/tasks` | 经纬度、Google Plus Code 与地图链接解析；歧义澄清、候选确认、车机任务长轮询分发与阶段回执。 |
| **地址收藏夹** | `/api/v1/favorites`, `/api/v1/favorite-folders` | 收藏分组与地址 WGS84 坐标维护，供 iOS 管理及 AI 语音导航优先检索。 |
| **音乐与队列** | `/api/v1/music`, `/api/v1/music/netease`, `/api/v1/control` | 网易云搜索、喜欢歌单分页与差分同步、流媒体代理与并发安全本地缓存（歌级锁 + 随机 `.tmp` + LRU 配额）、WebSocket / HTTP 双向播控状态同步。 |
| **Guest DJ** | `/api/v1/dj` | 临时扫码点歌会话、乘客点歌队列插播与音效触发。 |
| **车况与行程** | `/api/v1/vehicle`, `/api/v1/trips` | OBD-II 遥测上报与快照、历史时序查询、**30 天中位数平滑油量曲线**（`/fuel-history?days=30`，自动过滤液面晃动与标记加油点）、行程轨迹点批量上报与回放查询。 |

---

## 本地启动与配置

### 1. 安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. 配置环境变量（`.env`）

编辑 `.env` 并按实际部署环境填入凭据（切勿提交真实 `.env`）：

| 变量名 | 说明 |
| --- | --- |
| `HOST` / `PORT` | 监听地址与端口，默认 `127.0.0.1:8000` |
| `MYYARIS_DATA_DIR` / `DATABASE_URL` | SQLite 数据库与缓存目录 |
| `CAR_TOKEN` / `PHONE_TOKEN` / `ADMIN_TOKEN` | 随机高强度设备与管理令牌 |
| `DEEPSEEK_API_KEY` / `DEEPSEEK_MODEL` | DeepSeek 对话与 Function Calling 凭据 |
| `GOOGLE_PLACES_API_KEY` / `GOOGLE_MAPS_API_KEY` | 地点搜索与地理编码 API Key |
| `WHISPER_MODEL_SIZE` | Faster-Whisper 模型尺寸（如 `small`），优先 CUDA 自动回退 CPU int8 |
| `LOCAL_TTS_URL` | 可选本地 GPU 中文神经 TTS 服务地址（如 Kokoro-82M-v1.1-zh `http://127.0.0.1:8012/tts`）；不可用时自动降级 `edge-tts` |
| `ASSISTANT_TTS_VOICE` | Edge-TTS 回退音色（默认 `zh-CN-XiaoyiNeural`） |
| `VISION_API_KEY` / `VISION_API_URL` / `VISION_MODEL` | 可选视觉模型配置，用于导航画面问答 |

### 3. 启动与验证

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- 健康检查：`GET /health`
- OpenAPI 文档：`http://127.0.0.1:8000/docs`
- 管理员账号初始化：`python tools/init_admin.py`（交互输入密码）
- 自动化测试：`.venv/bin/pytest`
- 部署参考模板：[deploy/](deploy/)

---

## 文档索引

- [API 参考](docs/API参考.md)
- [后端当前架构](docs/后端当前架构.md)
- [账户 API 与迁移方案](docs/用户账户API与迁移方案.md)
- [网易云喜欢歌单接入可行性](docs/网易云喜欢歌单接入可行性.md)
- [三端共享 API 契约](https://github.com/JamesXiaoMo/MyYaris/blob/main/docs/API-V2三端契约.md)

---

## 运行边界与安全说明

- 推荐使用 Linux `systemd` 托管服务并配合 `Tailscale Serve` 仅在私有 Tailnet 内暴露 HTTPS。
- 严禁将 `.env`、数据库文件（`*.db`）、网易云 Cookie、密码、缓存音频或运行日志提交至 Git。
- 网易云音乐接口依赖第三方自部署实现，可播放性受账号登录状态、版权与网络条件影响；天气简报依赖 Open-Meteo 公共接口（超时自动跳过，不影响核心播报）。


### OBD 历史保留期限

可在服务端环境配置 `OBD_TELEMETRY_RETENTION_DAYS`，例如设为 `180`。每次后端启动时清理超过保留期限的 OBD 历史采样。默认 `0`，保留已有历史。车况快照、停车位置与 GPS 行程使用独立的数据表。
