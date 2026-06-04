import math
import uuid
from dataclasses import dataclass
from typing import Any, Iterable, List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import ChatSession, Message
from app.services.ai_service import AIResponse, AIService


settings = get_settings()


@dataclass
class ConversationMemoryConfig:
    window_messages: int = settings.memory_window_messages
    max_context_tokens: int = settings.memory_max_context_tokens
    summary_trigger_messages: int = settings.memory_summary_trigger_messages
    summary_update_every: int = settings.memory_summary_update_every
    summary_max_tokens: int = settings.memory_summary_max_tokens
    summary_temperature: float = settings.memory_summary_temperature


memory_config = ConversationMemoryConfig()


def _to_uuid(value: str) -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(value)


def estimate_token_count(text: str) -> int:
    text = text or ""
    token_count = math.ceil(len(text) / 4)
    return max(1, token_count)


async def get_chat_session(db: AsyncSession, session_id: str, user_id: str | None = None) -> ChatSession | None:
    query = select(ChatSession).where(ChatSession.id == _to_uuid(session_id))
    if user_id:
        query = query.where(ChatSession.user_id == _to_uuid(user_id))
    result = await db.execute(query)
    return result.scalars().first()


async def get_user_chat_sessions(db: AsyncSession, user_id: str, limit: int = 50) -> list[ChatSession]:
    query = (
        select(ChatSession)
        .where(ChatSession.user_id == _to_uuid(user_id))
        .order_by(ChatSession.updated_at.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


async def create_chat_session(
    db: AsyncSession,
    user_id: str,
    title: str | None = None,
) -> ChatSession:
    session = ChatSession(user_id=_to_uuid(user_id), title=title)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def get_or_create_chat_session(
    db: AsyncSession,
    user_id: str,
    conversation_id: str | None = None,
    title: str | None = None,
) -> ChatSession:
    if conversation_id:
        session = await get_chat_session(db, conversation_id, user_id=user_id)
        if session:
            return session
    return await create_chat_session(db, user_id=user_id, title=title)


async def persist_conversation_message(
    db: AsyncSession,
    chat_session: ChatSession,
    sender: str,
    role: str,
    content: str,
    content_type: str = "text",
) -> Message:
    message = Message(
        session_id=chat_session.id,
        sender=sender,
        role=role,
        content=content,
        content_type=content_type,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message


async def get_recent_session_messages(
    db: AsyncSession,
    session_id: str,
    limit: int = memory_config.window_messages * 2,
) -> list[Message]:
    query = (
        select(Message)
        .where(Message.session_id == _to_uuid(session_id))
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    messages = result.scalars().all()
    return list(reversed(messages))


async def get_session_message_count(db: AsyncSession, session_id: str) -> int:
    query = select(func.count()).select_from(Message).where(Message.session_id == _to_uuid(session_id))
    result = await db.execute(query)
    return int(result.scalar_one() or 0)


async def build_session_context(
    db: AsyncSession,
    session_id: str,
    include_summary: bool = True,
    max_messages: int | None = None,
    token_budget: int | None = None,
) -> list[dict[str, str]]:
    session = await get_chat_session(db, session_id)
    if not session:
        return []

    if max_messages is None:
        max_messages = memory_config.window_messages
    if token_budget is None:
        token_budget = memory_config.max_context_tokens

    history_records = await get_recent_session_messages(db, session_id, limit=max_messages * 2)
    context: list[dict[str, str]] = []

    if session.title:
        context.append({"role": "system", "content": f"Conversation title: {session.title}"})

    if include_summary and session.summary:
        context.append({"role": "system", "content": f"Conversation summary:\n{session.summary}"})

    current_tokens = sum(estimate_token_count(item["content"]) for item in context)
    recent_context: list[dict[str, str]] = []

    for message in history_records:
        message_tokens = estimate_token_count(message.content)
        if token_budget and current_tokens + message_tokens > token_budget:
            break
        recent_context.append({"role": message.role, "content": message.content})
        current_tokens += message_tokens

    context.extend(recent_context)
    return context


async def should_refresh_summary(db: AsyncSession, session_id: str) -> bool:
    total = await get_session_message_count(db, session_id)
    if total < memory_config.summary_trigger_messages:
        return False
    return total % memory_config.summary_update_every == 0


async def summarize_session(
    db: AsyncSession,
    session_id: str,
    ai_service: AIService,
    force: bool = False,
) -> str:
    chat_session = await get_chat_session(db, session_id)
    if not chat_session:
        raise ValueError("Chat session not found for summary generation.")

    if not force and not await should_refresh_summary(db, session_id):
        return chat_session.summary or ""

    history_messages = await get_recent_session_messages(
        db,
        session_id,
        limit=memory_config.summary_trigger_messages * 2,
    )

    if not history_messages:
        return chat_session.summary or ""

    summary_preamble = "Summarize this conversation in concise bullet points for future context. Mention user preferences, goals, open tasks, and any important details."
    history: list[dict[str, str]] = []

    if chat_session.summary:
        history.append({"role": "system", "content": f"Existing summary:\n{chat_session.summary}"})

    for message in history_messages:
        history.append({"role": message.role, "content": message.content})

    response = await ai_service.create_response(
        user_input=summary_preamble,
        history=history,
        additional_context=(
            "You are a memory assistant. Condense the provided conversation into a durable summary. "
            "Keep it short, factual, and useful for future reference."
        ),
        stream=False,
        max_tokens=memory_config.summary_max_tokens,
        temperature=memory_config.summary_temperature,
    )

    if isinstance(response, AIResponse):
        summary_text = response.text.strip()
    else:
        summary_text = ""

    if summary_text:
        chat_session.summary = summary_text
        db.add(chat_session)
        await db.commit()
        await db.refresh(chat_session)

    return summary_text


create_or_get_chat_session = get_or_create_chat_session
