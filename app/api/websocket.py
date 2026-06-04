import asyncio
import json
import logging

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.jwt import verify_access_token
from app.db.models import User
from app.services.auth_service import get_user_by_id
from app.services.memory_service import get_recent_session_messages
from app.services.redis_service import (
    count_pending_inbound_session,
    get_session_recovery_info,
    remove_active_session,
    register_active_session,
    set_user_presence,
    update_active_session,
)
from app.services.stream_service import publish_inbound_message, read_outbound_messages
from app.utils.websocket_manager import manager
from app.utils.prompt_security import sanitize_for_prompt, PromptInjectionError
from app.core.logging import APILogger
from app.core.monitoring import (
    record_websocket_connect,
    record_websocket_disconnect,
    record_websocket_message,
    record_websocket_error,
)

router = APIRouter()
logger = logging.getLogger("security")
settings = get_settings()


def get_bearer_token(websocket: WebSocket) -> str | None:
    auth_header = websocket.headers.get("authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return websocket.query_params.get("token")


async def validate_connection(websocket: WebSocket, db: AsyncSession) -> tuple[User, str]:
    """Validate WebSocket connection with comprehensive security checks."""
    token = get_bearer_token(websocket)
    if not token:
        APILogger.log_websocket("auth_failure", details={"reason": "missing_token"}, user_id=None, session_id=None)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing authentication token")
        raise WebSocketDisconnect

    try:
        payload = verify_access_token(token)
        user_id = payload.get("sub")
    except ValueError as exc:
        APILogger.log_websocket("auth_failure", details={"reason": "invalid_token", "error": str(exc)})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid token")
        raise WebSocketDisconnect

    if not user_id:
        APILogger.log_websocket("auth_failure", details={"reason": "missing_subject"})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid credentials")
        raise WebSocketDisconnect

    user = await get_user_by_id(db, user_id)
    if not user or not user.is_active:
        APILogger.log_websocket("auth_failure", details={"reason": "user_inactive"}, user_id=user_id)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="User inactive")
        raise WebSocketDisconnect

    session_id = websocket.query_params.get("session_id")
    if not session_id:
        APILogger.log_websocket("auth_failure", details={"reason": "missing_session_id"}, user_id=user_id)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing session_id")
        raise WebSocketDisconnect

    APILogger.log_websocket("connect", session_id=session_id, user_id=user_id, details={"action": "connected"})
    return user, session_id


async def send_missed_outbound_messages(session_id: str, websocket: WebSocket, last_id: str) -> None:
    """Send missed outbound messages with size validation."""
    if last_id == "$":
        return

    current_id = last_id
    while True:
        try:
            entries = await read_outbound_messages(last_id=current_id, block=0, count=50)
            if not entries:
                break

            for entry_id, fields in entries:
                if fields.get("session_id") != session_id:
                    continue

                message = {
                    "id": entry_id,
                    "type": fields.get("type", "assistant_message"),
                    "conversation_id": fields.get("conversation_id"),
                    "content": fields.get("content"),
                    "created_at": fields.get("created_at"),
                }
                message_json = json.dumps(message)

                # Validate message size
                if len(message_json.encode()) > settings.max_websocket_message_size:
                    APILogger.log_websocket("message_too_large", session_id=session_id, details={"size": len(message_json.encode())})
                    continue

                await websocket.send_text(message_json)
                current_id = entry_id

            if len(entries) < 50:
                break
        except Exception as exc:
            APILogger.log_exception("send_missed_outbound_messages_failed", context={"error": str(exc)})
            break


async def send_session_recovery_snapshot(
    session_id: str,
    websocket: WebSocket,
    db: AsyncSession,
    recover: bool,
    last_id: str,
) -> str:
    """Send session recovery snapshot with size validation."""
    try:
        active_session = await get_session_recovery_info(session_id)
        pending_count = await count_pending_inbound_session(session_id)

        if recover:
            messages = await get_recent_session_messages(db, session_id, limit=20)
            history_response = {
                "type": "session_recovery_history",
                "session_id": session_id,
                "messages": [
                    {
                        "id": str(message.id),
                        "sender": message.sender,
                        "role": message.role,
                        "content": message.content,
                        "content_type": message.content_type,
                        "created_at": message.created_at.isoformat(),
                        "updated_at": message.updated_at.isoformat(),
                    }
                    for message in messages
                ],
            }
            history_json = json.dumps(history_response)
            if len(history_json.encode()) <= settings.max_websocket_message_size:
                await websocket.send_text(history_json)
            else:
                APILogger.log_websocket("recovery_history_too_large", session_id=session_id, details={"size": len(history_json.encode())})

        recovery_response = {
            "type": "session_recovery",
            "session_id": session_id,
            "recovered": True,
            "pending_inbound": pending_count,
            "active_session": active_session,
        }
        await websocket.send_text(json.dumps(recovery_response))

        if last_id == "$" and active_session and active_session.get("last_outbound_id"):
            return active_session.get("last_outbound_id", "$")

        return last_id
    except Exception as exc:
        APILogger.log_exception("session_recovery_snapshot_failed", context={"error": str(exc)})
        return last_id


@router.websocket("/")
async def websocket_endpoint(websocket: WebSocket, db: AsyncSession = Depends(get_db)):
    """WebSocket endpoint with comprehensive security and validation."""
    try:
        user, session_id = await validate_connection(websocket, db)
    except WebSocketDisconnect:
        return

    last_id = websocket.query_params.get("last_id", "$")
    recover_connection = websocket.query_params.get("recover", "false").lower() == "true"

    try:
        await websocket.accept()
    except Exception as exc:
        APILogger.log_exception("websocket_accept_failed", context={"error": str(exc)})
        return

    await register_active_session(str(user.id), session_id, metadata={"status": "active"})
    await set_user_presence(str(user.id), session_id, status="online")
    await manager.connect(session_id, str(user.id), websocket)
    
    # Record connection metrics
    record_websocket_connect(status="success")

    try:
        last_id = await send_session_recovery_snapshot(session_id, websocket, db, recover_connection, last_id)
        await send_missed_outbound_messages(session_id, websocket, last_id)

        # Main message loop with timeout enforcement
        while True:
            try:
                # Apply connection timeout
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=settings.websocket_connection_timeout,
                )
            except asyncio.TimeoutError:
                APILogger.log_websocket("timeout", session_id=session_id, user_id=str(user.id))
                await websocket.close(code=status.WS_1000_NORMAL_CLOSURE, reason="Connection timeout")
                break

            # Validate message size
            if len(data.encode()) > settings.max_websocket_message_size:
                logger.warning("WebSocket message exceeds size limit: %d bytes", len(data.encode()))
                record_websocket_message("received", len(data.encode()))
                error_response = json.dumps({"error": f"Message exceeds maximum size of {settings.max_websocket_message_size} bytes"})
                await websocket.send_text(error_response)
                record_websocket_message("sent", len(error_response.encode()))
                continue

            try:
                payload = json.loads(data)
                record_websocket_message("received", len(data.encode()))
            except json.JSONDecodeError:
                APILogger.log_websocket("invalid_json", session_id=session_id, user_id=str(user.id))
                record_websocket_error("json_decode_error")
                error_response = json.dumps({"error": "Invalid JSON format"})
                await websocket.send_text(error_response)
                record_websocket_message("sent", len(error_response.encode()))
                continue

            # Handle ping/pong
            if payload.get("type") == "ping":
                pong_response = json.dumps({
                    "type": "pong",
                    "timestamp": int(asyncio.get_running_loop().time()),
                })
                await websocket.send_text(pong_response)
                record_websocket_message("sent", len(pong_response.encode()))
                continue

            # Extract and validate content
            content = payload.get("content")
            if not content:
                error_response = json.dumps({"error": "Message content is required"})
                await websocket.send_text(error_response)
                continue

            # Sanitize content for prompt injection
            try:
                sanitized_content = sanitize_for_prompt(content)
            except PromptInjectionError as exc:
                APILogger.log_websocket("prompt_injection", session_id=session_id, user_id=str(user.id), details={"reason": str(exc)})
                error_response = json.dumps({
                    "error": "Message contains invalid content patterns",
                })
                await websocket.send_text(error_response)
                continue

            conversation_id = payload.get("conversation_id")
            try:
                message_id = await publish_inbound_message(
                    session_id=session_id,
                    user_id=str(user.id),
                    conversation_id=conversation_id,
                    content=sanitized_content,
                    metadata={"source": "websocket"},
                )
                await update_active_session(session_id)

                queued_response = json.dumps({
                    "status": "queued",
                    "message_id": message_id,
                })
                await websocket.send_text(queued_response)
                record_websocket_message("sent", len(queued_response.encode()))
                APILogger.log_websocket("message_queued", session_id=session_id, user_id=str(user.id), details={"message_id": message_id})
            except Exception as exc:
                APILogger.log_exception("publish_inbound_failed", context={"error": str(exc)})
                record_websocket_error("publish_failed")
                error_response = json.dumps({"error": "Failed to process message"})
                await websocket.send_text(error_response)
                record_websocket_message("sent", len(error_response.encode()))

    except WebSocketDisconnect:
        APILogger.log_websocket("disconnect", session_id=session_id, user_id=str(user.id))
        record_websocket_disconnect()
    except Exception as exc:
        APILogger.log_exception("websocket_unexpected_error", context={"error": str(exc)})
        record_websocket_error("unexpected_error")
    finally:
        await remove_active_session(session_id)
        await set_user_presence(str(user.id), session_id, status="offline")
        await manager.disconnect(session_id)
        APILogger.log_websocket("cleanup", session_id=session_id, user_id=str(user.id))
