# 04 - 系统设计（HLD / LLD）

## 一、架构
前后端分离：
- 前端 React 调用后端 REST + SSE 接口；
- 后端 FastAPI 提供接口，SQLAlchemy 操作 MySQL；
- 后端通过 OpenAI 兼容协议调用大模型服务，流式透传到前端。

```mermaid
flowchart LR
    Browser[React 前端 :5173] -->|REST / SSE /api| Backend[FastAPI 后端 :8000]
    Backend --> MySQL[(MySQL 8)]
    Backend --> LLM[大模型兼容接口 /chat/completions]
```

## 二、模块划分

### 后端 backend/app
- `config.py`：环境变量配置；
- `database.py`：引擎、会话、建表；
- `models.py`：ORM 模型；
- `schemas.py`：Pydantic 请求/响应模型；
- `security.py`：密码哈希、JWT、鉴权依赖；
- `auth_routes.py`：注册/登录；
- `conversation_routes.py`：会话 CRUD；
- `chat_routes.py`：SSE 流式对话、历史消息；
- `main.py`：应用入口、CORS、路由挂载。

### 前端 frontend/src
- `api/client.ts`：接口封装、token、SSE 解析；
- `auth/AuthPage.tsx`：登录注册；
- `chat/ChatPage.tsx`：聊天主页面；
- `chat/Sidebar.tsx`：会话侧栏；
- `chat/ControlBar.tsx`：模型切换与开关；
- `chat/MessageList/MessageItem.tsx`：消息气泡；
- `chat/Markdown.tsx`：Markdown 渲染。

## 三、数据表
见 `docs/schema.sql`：users、conversations、messages。

## 四、API 设计

| 方法 | 路径 | 鉴权 | 入参 | 出参 |
|---|---|---|---|---|
| POST | /api/auth/register | 否 | username, password | access_token, user |
| POST | /api/auth/login | 否 | username, password | access_token, user |
| GET | /api/conversations | 是 | - | Conversation[] |
| POST | /api/conversations | 是 | title? | Conversation |
| PATCH | /api/conversations/{id} | 是 | title | Conversation |
| DELETE | /api/conversations/{id} | 是 | - | 204 |
| GET | /api/conversations/{id}/messages | 是 | - | Message[] |
| POST | /api/chat/stream | 是 | conversation_id, message, model(flash/pro), enable_thinking, enable_search | SSE 帧：delta / thinking / done / error |

### SSE 帧格式
```
event: delta
data: {"content": "片段"}

event: thinking
data: {"content": "思考片段"}

event: done
data: {"message_id": 1, "content": "完整回复"}

event: error
data: {"detail": "错误信息"}
```

## 五、外部依赖与密钥
- 大模型兼容接口：`LLM_BASE_URL`、`LLM_API_KEY`，从 `backend/.env` 读取；
- 模型别名：`flash → MODEL_FLASH`，`pro → MODEL_PRO`；
- JWT 密钥：`JWT_SECRET`；
- 数据库连接：`MYSQL_HOST/PORT/USER/PASSWORD/DB`。

## 六、部署
- `frontend/Dockerfile`：Node 构建静态资源 + nginx 托管，代理 `/api` 到后端；
- `backend/Dockerfile`：Python 镜像 + uvicorn；
- `docker-compose.yml`：mysql、backend、frontend 三容器编排。
