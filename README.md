# DeepSeek 聊天页面

前后端分离的 AI 对话应用：React + FastAPI + MySQL，支持注册登录、多会话管理、SSE 流式对话、Markdown 渲染、深度思考、联网搜索与模型切换（Flash / v4 Pro）。

## 目录结构

```
deepseek-chat/
├── backend/          # FastAPI 后端
│   ├── app/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env          # 环境变量（不提交 git）
├── frontend/         # React + Vite + TS 前端
│   ├── src/
│   ├── Dockerfile
│   └── nginx.conf
├── docs/             # PRD、HLD、schema.sql
├── plans/            # 后端实现计划
└── docker-compose.yml
```

## 环境变量（backend/.env）

| 变量 | 说明 |
|---|---|
| LLM_BASE_URL | 大模型兼容接口地址 |
| LLM_API_KEY | 模型服务密钥 |
| MODEL_FLASH / MODEL_PRO | 两个可选模型名 |
| JWT_SECRET | JWT 签名密钥 |
| MYSQL_HOST/PORT/USER/PASSWORD/DB | 数据库连接 |

## 本地开发

### 后端
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 前端
```bash
cd frontend
npm install
npm run dev
```
前端代理 `/api` 到 `http://localhost:8000`，访问 http://localhost:5173。

## Docker 一键启动（三容器）

```bash
docker compose up --build
```

- 前端：http://localhost:5173
- 后端健康检查：http://localhost:8000/api/health
- MySQL：localhost:3306

## 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | /api/auth/register | 注册 |
| POST | /api/auth/login | 登录 |
| GET/POST | /api/conversations | 会话列表 / 新建 |
| PATCH/DELETE | /api/conversations/{id} | 重命名 / 删除 |
| GET | /api/conversations/{id}/messages | 历史消息 |
| POST | /api/chat/stream | SSE 流式对话 |

## Gitflow
- `main`：受保护，仅通过 PR 合入；
- `dev`：集成分支；
- `feature/*`：从 dev 切出，开发完成合回 dev。

## 远程仓库与交付记录
- 远程：https://github.com/SheepY-ai/deepseek-chat
- PR：#1 `dev → main`，已合并（10 commits 合入 main，合并提交 `217e5e2`）。
- main 保护规则：必须通过 PR 合并、禁止直推/强推、禁止删除分支。
- 交付截图目录：`screenshots/`
  - `01-PR-merged.png`：PR 已合并页面。
  - `03-git-graph.txt`：本地 Git 分支合并历史图（终端执行 `git log --graph --oneline --all --decorate` 即可截图）。
  - 分支保护规则网页截图：登录后打开仓库 Settings → Branches → main 规则页补拍。

## 模型配置
- Flash：`deepseek-chat`；v4 Pro（深度思考）：`deepseek-reasoner`。
- 密钥与本地配置仅放在 `backend/.env`（已 gitignore，不入库），入库仅 `.env.example`。
