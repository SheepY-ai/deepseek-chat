"""对话路由：SSE 流式对话、历史消息。

- POST /api/chat/stream：鉴权后校验会话归属，调用大模型兼容接口流式返回，
  支持深度思考（reasoning_content 透传展示）、联网搜索（web_search 工具）、模型切换。
- GET  /api/conversations/{conversation_id}/messages：拉取会话历史消息。
"""

from __future__ import annotations

import json
from typing import Annotated, AsyncIterator

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import Conversation, Message
from .schemas import ChatRequest, MessageOut
from .security import CurrentUser

router = APIRouter(tags=["chat"])

# 前端模型别名 -> .env 中的真实模型名
MODEL_ALIASES = {
    "flash": settings.model_flash,
    "pro": settings.model_pro,
}

SYSTEM_PROMPT = "你是一个乐于助人、表达清晰的中文 AI 助手。"


def _sse(event: str, data: dict) -> str:
    """组装一条 SSE 事件帧。"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _get_owned_conversation(
    db: Session, conversation_id: int, user_id: int
) -> Conversation:
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="会话不存在"
        )
    return conversation


@router.get(
    "/api/conversations/{conversation_id}/messages",
    response_model=list[MessageOut],
    summary="获取会话历史消息",
)
def list_messages(
    conversation_id: int,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> list[Message]:
    _get_owned_conversation(db, conversation_id, current_user.id)
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.asc())
    )
    return list(db.scalars(stmt).all())


@router.post("/api/chat/stream", summary="SSE 流式对话")
def chat_stream(
    payload: ChatRequest,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> StreamingResponse:
    conversation = _get_owned_conversation(db, payload.conversation_id, current_user.id)

    real_model = MODEL_ALIASES.get(payload.model, settings.model_flash)

    # 1. 落库用户消息
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=payload.message,
        model=real_model,
        enable_search=payload.enable_search,
        enable_thinking=payload.enable_thinking,
    )
    db.add(user_message)
    db.commit()

    # 2. 组装大模型上下文（历史 + 新消息）
    history = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.id.asc())
    ).all()
    llm_messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in history:
        llm_messages.append({"role": msg.role, "content": msg.content})

    request_body: dict = {
        "model": real_model,
        "messages": llm_messages,
        "stream": True,
    }
    # 联网搜索：方舟 Web Search 工具（字段名以官方文档为准）
    if payload.enable_search:
        request_body["tools"] = [{"type": "web_search"}]

    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"

    async def event_generator() -> AsyncIterator[str]:
        answer_parts: list[str] = []
        thinking_parts: list[str] = []

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(120.0, connect=10.0)
            ) as client:
                async with client.stream(
                    "POST", url, headers=headers, json=request_body
                ) as resp:
                    if resp.status_code != 200:
                        err_body = (await resp.aread()).decode("utf-8", "ignore")
                        yield _sse(
                            "error",
                            {"detail": f"模型服务返回 {resp.status_code}: {err_body[:300]}"},
                        )
                        return

                    async for line in resp.aiter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                        except json.JSONDecodeError:
                            continue

                        choices = chunk.get("choices") or []
                        if not choices:
                            continue
                        delta = choices[0].get("delta") or {}

                        content = delta.get("content")
                        if content:
                            answer_parts.append(content)
                            yield _sse("delta", {"content": content})

                        # 深度思考过程（兼容 reasoning_content 字段）
                        reasoning = delta.get("reasoning_content")
                        if reasoning:
                            thinking_parts.append(reasoning)
                            yield _sse("thinking", {"content": reasoning})

        except httpx.HTTPError as exc:
            yield _sse("error", {"detail": f"模型服务连接失败: {exc}"})
            return

        # 3. 落库助手消息
        answer = "".join(answer_parts).strip()
        thinking = "".join(thinking_parts).strip() or None
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=answer,
            thinking=thinking,
            model=real_model,
            enable_search=payload.enable_search,
            enable_thinking=payload.enable_thinking,
        )
        db.add(assistant_message)
        db.commit()

        yield _sse("done", {"message_id": assistant_message.id, "content": answer})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
