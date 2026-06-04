import uuid
from typing import List

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ChatSession, Message


def _to_uuid(value: str) -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(value)


async def create_session(db: AsyncSession, user_id: str, title: str | None = None) -> ChatSession:
    session = ChatSession(user_id=_to_uuid(user_id), title=title)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def get_session(db: AsyncSession, session_id: str, user_id: str) -> ChatSession | None:
    query = select(ChatSession).where(
        ChatSession.id == _to_uuid(session_id),
        ChatSession.user_id == _to_uuid(user_id),
    )
    result = await db.execute(query)
    return result.scalars().first()


async def list_sessions(db: AsyncSession, user_id: str, limit: int = 50) -> list[ChatSession]:
    query = (
        select(ChatSession)
        .where(ChatSession.user_id == _to_uuid(user_id))
        .order_by(ChatSession.updated_at.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


async def delete_session(db: AsyncSession, session_id: str, user_id: str) -> bool:
    query = select(ChatSession).where(
        ChatSession.id == _to_uuid(session_id),
        ChatSession.user_id == _to_uuid(user_id),
    )
    result = await db.execute(query)
    session = result.scalars().first()
    if not session:
        return False

    await db.delete(session)
    await db.commit()
    return True


async def get_session_history(
    db: AsyncSession,
    session_id: str,
    user_id: str,
    limit: int = 100,
    offset: int = 0,
) -> list[Message]:
    session_query = select(ChatSession).where(
        ChatSession.id == _to_uuid(session_id),
        ChatSession.user_id == _to_uuid(user_id),
    )
    session_result = await db.execute(session_query)
    session = session_result.scalars().first()
    if not session:
        return []

    query = (
        select(Message)
        .where(Message.session_id == _to_uuid(session_id))
        .order_by(Message.created_at.asc())
        .offset(offset)
        .limit(min(limit, 200))
    )
    result = await db.execute(query)
    return result.scalars().all()
