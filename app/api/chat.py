from datetime import datetime
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.db.models import User
from app.schemas.chat import (
    DeleteResponse,
    HistoryResponse,
    MessageHistoryItem,
    SessionCreate,
    SessionRecoveryResponse,
    SessionResponse,
    MessageRequest,
)
from app.services.chat_service import (
    create_session,
    delete_session,
    get_session,
    get_session_history,
    list_sessions,
)
from app.services.memory_service import create_or_get_chat_session, persist_conversation_message
from app.services.session_recovery_service import build_session_recovery_payload
from app.services.redis_service import (
    allow_rate_limit,
    buffer_message,
    cache_conversation,
    get_cached_conversation,
    set_user_presence,
)
from app.services.stream_service import publish_inbound_message
from app.utils.rate_limiter import check_rate_limit
from app.utils.prompt_security import sanitize_for_prompt, PromptInjectionError

router = APIRouter()
logger = logging.getLogger("security")


class ConversationResponse(BaseModel):
    session_id: str
    title: str | None
    status: str


class MeResponse(BaseModel):
    id: str
    email: str
    full_name: str | None


class MessageResponse(BaseModel):
    status: str
    session_id: str
    conversation_id: str | None
    cached: bool


@router.get("/me", response_model=MeResponse)
async def read_current_user(current_user: User = Depends(get_current_user)):
    return MeResponse(id=str(current_user.id), email=current_user.email, full_name=current_user.full_name)


@router.get("/sessions", response_model=list[SessionResponse])
async def get_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sessions = await list_sessions(db, str(current_user.id))
    return [
        SessionResponse(
            id=str(session.id),
            title=session.title,
            status=session.status,
            summary=session.summary,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )
        for session in sessions
    ]


@router.post("/session", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_chat_session(
    payload: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await create_session(db, str(current_user.id), payload.title)
    return SessionResponse(
        id=str(session.id),
        title=session.title,
        status=session.status,
        summary=session.summary,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.get("/session/{session_id}", response_model=SessionResponse)
async def read_chat_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await get_session(db, session_id, str(current_user.id))
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    return SessionResponse(
        id=str(session.id),
        title=session.title,
        status=session.status,
        summary=session.summary,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.get("/session/{session_id}/recover", response_model=SessionRecoveryResponse)
async def recover_chat_session(
    session_id: str,
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payload = await build_session_recovery_payload(db, session_id, str(current_user.id), history_limit=limit)
    if not payload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    return payload


@router.get("/history/{session_id}", response_model=HistoryResponse)
async def get_history(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    messages = await get_session_history(db, session_id, str(current_user.id), limit=limit, offset=offset)
    return HistoryResponse(
        session_id=session_id,
        messages=[
            MessageHistoryItem(
                id=str(message.id),
                sender=message.sender,
                role=message.role,
                content=message.content,
                content_type=message.content_type,
                created_at=message.created_at,
                updated_at=message.updated_at,
            )
            for message in messages
        ],
    )


@router.delete("/session/{session_id}", response_model=DeleteResponse)
async def remove_chat_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    deleted = await delete_session(db, session_id, str(current_user.id))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    return DeleteResponse(deleted=True, session_id=session_id)


@router.post("/message", response_model=MessageResponse)
async def send_message(
    payload: MessageRequest,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    session_id: str = Query(..., description="Client session ID for Redis session tracking"),
):
    """Send a message with rate limiting and prompt injection protection."""
    user_id = str(current_user.id)

    # Apply rate limiting
    rate_limit = await check_rate_limit(user_id, "message")
    if not rate_limit.allowed:
        logger.warning("Message rate limit exceeded for user: %s", user_id)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before sending another message.",
            headers={"Retry-After": str(rate_limit.retry_after), "X-RateLimit-Remaining": str(rate_limit.remaining)},
        )

    # Apply legacy rate limit as well for backward compatibility
    legacy_rate = await allow_rate_limit(user_id, "message", limit=20, period=60)
    if not legacy_rate.allowed:
        logger.warning("Legacy rate limit exceeded for user: %s", user_id)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
        )

    # Sanitize and validate message content for prompt injection
    try:
        sanitized_content = sanitize_for_prompt(payload.content)
    except PromptInjectionError as exc:
        logger.warning("Prompt injection attempt detected from user %s: %s", user_id, str(exc))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message contains invalid content patterns. Please try a different message.",
        ) from exc

    chat_session = await create_or_get_chat_session(db, user_id, payload.conversation_id)
    await persist_conversation_message(
        db,
        chat_session,
        sender="user",
        role="user",
        content=sanitized_content,
    )

    await set_user_presence(user_id, session_id, status="active")
    await buffer_message(
        session_id,
        {
            "user_id": user_id,
            "content": sanitized_content,
            "created_at": datetime.utcnow().isoformat(),
        },
    )

    conversation_id = str(chat_session.id)
    cached = False
    if payload.conversation_id:
        await cache_conversation(
            conversation_id,
            {
                "last_message": sanitized_content,
                "updated_at": datetime.utcnow().isoformat(),
            },
        )
        cached = True

    await publish_inbound_message(
        session_id=session_id,
        user_id=user_id,
        conversation_id=conversation_id,
        content=sanitized_content,
        metadata={"source": "http"},
    )

    logger.info("Message sent successfully by user %s to session %s", user_id, conversation_id)

    return MessageResponse(
        status="queued",
        session_id=session_id,
        conversation_id=conversation_id,
        cached=cached,
    )


@router.get("/conversation/cache/{conversation_id}")
async def read_conversation_cache(conversation_id: str):
    cache = await get_cached_conversation(conversation_id)
    return {"conversation_id": conversation_id, "cache": cache}



class MessageResponse(BaseModel):
    status: str
    session_id: str
    conversation_id: str | None
    cached: bool


@router.get("/me", response_model=MeResponse)
async def read_current_user(current_user: User = Depends(get_current_user)):
    return MeResponse(id=str(current_user.id), email=current_user.email, full_name=current_user.full_name)


@router.get("/sessions", response_model=list[SessionResponse])
async def get_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sessions = await list_sessions(db, str(current_user.id))
    return [
        SessionResponse(
            id=str(session.id),
            title=session.title,
            status=session.status,
            summary=session.summary,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )
        for session in sessions
    ]


@router.post("/session", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_chat_session(
    payload: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await create_session(db, str(current_user.id), payload.title)
    return SessionResponse(
        id=str(session.id),
        title=session.title,
        status=session.status,
        summary=session.summary,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.get("/session/{session_id}", response_model=SessionResponse)
async def read_chat_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await get_session(db, session_id, str(current_user.id))
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    return SessionResponse(
        id=str(session.id),
        title=session.title,
        status=session.status,
        summary=session.summary,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.get("/session/{session_id}/recover", response_model=SessionRecoveryResponse)
async def recover_chat_session(
    session_id: str,
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payload = await build_session_recovery_payload(db, session_id, str(current_user.id), history_limit=limit)
    if not payload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    return payload


@router.get("/history/{session_id}", response_model=HistoryResponse)
async def get_history(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    messages = await get_session_history(db, session_id, str(current_user.id), limit=limit, offset=offset)
    return HistoryResponse(
        session_id=session_id,
        messages=[
            MessageHistoryItem(
                id=str(message.id),
                sender=message.sender,
                role=message.role,
                content=message.content,
                content_type=message.content_type,
                created_at=message.created_at,
                updated_at=message.updated_at,
            )
            for message in messages
        ],
    )


@router.delete("/session/{session_id}", response_model=DeleteResponse)
async def remove_chat_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    deleted = await delete_session(db, session_id, str(current_user.id))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    return DeleteResponse(deleted=True, session_id=session_id)


@router.post("/message", response_model=MessageResponse)
async def send_message(
    payload: MessageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    session_id: str = Query(..., description="Client session ID for Redis session tracking"),
):
    rate = await allow_rate_limit(str(current_user.id), "message", limit=20, period=60)
    if not rate.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Retry in {rate.reset_in}s.",
        )

    chat_session = await create_or_get_chat_session(db, str(current_user.id), payload.conversation_id)
    await persist_conversation_message(
        db,
        chat_session,
        sender="user",
        role="user",
        content=payload.content,
    )

    await set_user_presence(str(current_user.id), session_id, status="active")
    await buffer_message(session_id, {"user_id": str(current_user.id), "content": payload.content, "created_at": datetime.utcnow().isoformat()})

    conversation_id = str(chat_session.id)
    cached = False
    if payload.conversation_id:
        await cache_conversation(conversation_id, {"last_message": payload.content, "updated_at": datetime.utcnow().isoformat()})
        cached = True

    await publish_inbound_message(
        session_id=session_id,
        user_id=str(current_user.id),
        conversation_id=conversation_id,
        content=payload.content,
        metadata={"source": "http"},
    )

    return MessageResponse(
        status="queued",
        session_id=session_id,
        conversation_id=conversation_id,
        cached=cached,
    )


@router.get("/conversation/cache/{conversation_id}")
async def read_conversation_cache(conversation_id: str):
    cache = await get_cached_conversation(conversation_id)
    return {"conversation_id": conversation_id, "cache": cache}
