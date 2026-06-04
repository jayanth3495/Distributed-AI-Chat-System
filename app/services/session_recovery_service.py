from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.chat_service import get_session
from app.services.memory_service import get_recent_session_messages
from app.services.redis_service import count_pending_inbound_session, get_active_session


async def build_session_recovery_payload(
    db: AsyncSession,
    session_id: str,
    user_id: str,
    history_limit: int = 20,
) -> dict[str, Any] | None:
    session = await get_session(db, session_id, user_id)
    if not session:
        return None

    messages = await get_recent_session_messages(db, session_id, limit=history_limit)
    active_session = await get_active_session(session_id)
    pending_inbound = await count_pending_inbound_session(session_id)

    return {
        "session": {
            "id": str(session.id),
            "title": session.title,
            "status": session.status,
            "summary": session.summary,
            "created_at": session.created_at,
            "updated_at": session.updated_at,
        },
        "active_session": active_session,
        "pending_inbound": pending_inbound,
        "recent_messages": [
            {
                "id": str(message.id),
                "sender": message.sender,
                "role": message.role,
                "content": message.content,
                "content_type": message.content_type,
                "created_at": message.created_at,
                "updated_at": message.updated_at,
            }
            for message in messages
        ],
    }
