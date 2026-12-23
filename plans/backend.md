# 后端实现计划（plans/backend.md）

## 技术栈
FastAPI + SQLAlchemy 2.0 + PyMySQL + python-jose(JWT) + passlib/bcrypt + python-dotenv + httpx，Python 3.13。

## 任务拆分

| 序号 | 任务 | 分支 | 改动文件 | 测试点 |
|---|---|---|---|---|
| 1 | 配置与数据库连接 | feature/auth | app/config.py、app/database.py | 配置从 .env 读取；数据库 URL 为 mysql+pymysql |
| 2 | 数据模型 | feature/auth | app/models.py、docs/schema.sql | users/conversations/messages 三表，外键与索引齐全 |
| 3 | 鉴权：注册/登录/JWT | feature/auth | app/security.py、app/auth_routes.py、app/schemas.py | 密码哈希；登录签发 token；未登录 401；用户名唯一 |
| 4 | 会话 CRUD | feature/conversation | app/conversation_routes.py | 列表/新建/重命名/删除；校验归属，越权 404 |
| 5 | SSE 流式对话 | feature/chat-sse | app/chat_routes.py | 透传大模型流式响应；消息落库；历史可拉取 |
| 6 | 深度思考 / 联网搜索 | feature/thinking-search | app/chat_routes.py、app/schemas.py | 开关随请求透传；思考过程 reasoning_content 展示；搜索工具参数 |
| 7 | 模型切换 | feature/model-switch | app/chat_routes.py、app/config.py | 别名 flash/pro 映射真实模型名；非法模型兜底 |

## 数据库表

- users：id, username(唯一), password_hash, created_at
- conversations：id, user_id(→users.id), title, created_at, updated_at
- messages：id, conversation_id(→conversations.id), role, content, thinking, model, enable_search, enable_thinking, created_at

## 接口清单

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| POST | /api/auth/register | 否 | 注册并返回 token |
| POST | /api/auth/login | 否 | 登录并返回 token |
| GET | /api/conversations | 是 | 会话列表 |
| POST | /api/conversations | 是 | 新建会话 |
| PATCH | /api/conversations/{id} | 是 | 重命名 |
| DELETE | /api/conversations/{id} | 是 | 删除会话及消息 |
| GET | /api/conversations/{id}/messages | 是 | 历史消息 |
| POST | /api/chat/stream | 是 | SSE 流式对话 |

## 测试方式
- pytest 接口测试：注册/登录/会话归属/越权访问；
- 启动后端连 MySQL，调健康检查 `/api/health`；
- SSE 用前端流式接收验证。
