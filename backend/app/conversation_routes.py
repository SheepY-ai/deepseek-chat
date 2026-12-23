"""会话路由：列表、创建、重命名、删除，全部校验会话归属当前用户。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Conversation, utcnow
from .schemas import ConversationCreate, ConversationOut, ConversationUpdate
from .security import CurrentUser

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

DEFAULT_TITLE = "新对话"


def _get_owned_conversation(
    db: Session, conversation_id: int, user_id: int
) -> Conversation:
    """按 ID + user_id 查询会话；不存在或不属于当前用户统一返回 404。"""
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在",
        )
    return conversation


@router.get(
    "",
    response_model=list[ConversationOut],
    summary="获取当前用户的会话列表",
)
def list_conversations(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> list[Conversation]:
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
    )
    return list(db.scalars(stmt).all())


@router.post(
    "",
    response_model=ConversationOut,
    status_code=status.HTTP_201_CREATED,
    summary="创建会话",
)
def create_conversation(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    payload: ConversationCreate | None = None,
) -> Conversation:
    title = payload.title if payload and payload.title else DEFAULT_TITLE
    conversation = Conversation(user_id=current_user.id, title=title)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.patch(
    "/{conversation_id}",
    response_model=ConversationOut,
    summary="修改会话标题",
)
def update_conversation(
    conversation_id: int,
    payload: ConversationUpdate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> Conversation:
    conversation = _get_owned_conversation(
        db, conversation_id, current_user.id
    )
    conversation.title = payload.title
    # 标题即使与原值相同也刷新更新时间
    conversation.updated_at = utcnow()
    db.commit()
    db.refresh(conversation)
    return conversation


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="删除会话及其消息",
)
def delete_conversation(
    conversation_id: int,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    conversation = _get_owned_conversation(
        db, conversation_id, current_user.id
    )
    db.delete(conversation)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
