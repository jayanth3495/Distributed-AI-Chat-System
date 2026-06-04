# Structured Logging Integration Guide

This guide shows how to integrate the structured logging system into your existing services.

## 1. Chat API Integration

### Current Implementation (Without Logging)

```python
# app/api/chat.py
from fastapi import APIRouter
from app.schemas.chat import MessageRequest

router = APIRouter()

@router.post("/message")
async def send_message(payload: MessageRequest, current_user: User, db: AsyncSession):
    # Process message without logging
    chat_session = await create_or_get_chat_session(db, str(current_user.id))
    await persist_conversation_message(db, chat_session, content=payload.content)
    await publish_inbound_message(
        session_id=session_id,
        user_id=str(current_user.id),
        conversation_id=str(chat_session.id),
        content=payload.content,
    )
    return MessageResponse(status="queued", ...)
```

### Enhanced Implementation (With Logging)

```python
# app/api/chat.py
from fastapi import APIRouter, Request
from app.schemas.chat import MessageRequest
from app.core.logging import api_logger, error_logger

router = APIRouter()

@router.post("/message")
async def send_message(
    payload: MessageRequest,
    request: Request,
    current_user: User,
    db: AsyncSession
):
    user_id = str(current_user.id)
    client_ip = request.client.host if request.client else "unknown"
    
    # Log incoming request with user context
    api_logger.bind_user(user_id).info(
        "Processing message request",
        extra={"content_length": len(payload.content), "ip_address": client_ip}
    )
    
    try:
        # Process message
        chat_session = await create_or_get_chat_session(db, user_id)
        session_id = str(chat_session.id)
        
        await persist_conversation_message(
            db,
            chat_session,
            content=payload.content
        )
        
        # Log message persisted
        api_logger.bind_user(user_id).debug(
            "Message persisted to database",
            extra={"session_id": session_id}
        )
        
        await publish_inbound_message(
            session_id=session_id,
            user_id=user_id,
            conversation_id=str(chat_session.id),
            content=payload.content,
        )
        
        # Log successful message queuing
        api_logger.bind_user(user_id).info(
            "Message queued for processing",
            extra={"session_id": session_id}
        )
        
        return MessageResponse(status="queued", session_id=session_id, ...)
        
    except ValueError as e:
        error_logger.log_validation_error(
            field="message_content",
            reason=str(e),
            user_id=user_id
        )
        raise
    except Exception as e:
        error_logger.log_exception(
            error_type=type(e).__name__,
            message=str(e),
            user_id=user_id,
            exc_info=e
        )
        raise
```

## 2. WebSocket Integration

### Current Implementation (Without Logging)

```python
# app/api/websocket.py
@router.websocket("/")
async def websocket_endpoint(websocket: WebSocket, db: AsyncSession):
    user, session_id = await validate_connection(websocket, db)
    await websocket.accept()
    
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            content = payload.get("content")
            
            await publish_inbound_message(
                session_id=session_id,
                user_id=str(user.id),
                content=content,
            )
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(session_id)
```

### Enhanced Implementation (With Logging)

```python
# app/api/websocket.py
from app.core.logging import websocket_logger
import time

@router.websocket("/")
async def websocket_endpoint(websocket: WebSocket, db: AsyncSession):
    user, session_id = await validate_connection(websocket, db)
    user_id = str(user.id)
    
    # Log connection
    client_ip = websocket.client.host if websocket.client else "unknown"
    websocket_logger.log_connection(session_id, user_id, client_ip)
    
    connection_start = time.time()
    
    try:
        await websocket.accept()
        
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30
                )
                
                # Log incoming message
                websocket_logger.log_message_received(
                    session_id=session_id,
                    user_id=user_id,
                    message_type="chat_message",
                    message_size=len(data)
                )
                
                payload = json.loads(data)
                content = payload.get("content")
                
                message_id = await publish_inbound_message(
                    session_id=session_id,
                    user_id=user_id,
                    content=content,
                )
                
                # Log message queued
                response = json.dumps({"status": "queued", "message_id": message_id})
                await websocket.send_text(response)
                
                websocket_logger.log_message_sent(
                    session_id=session_id,
                    message_type="status",
                    message_size=len(response)
                )
                
            except asyncio.TimeoutError:
                websocket_logger.log_error(
                    session_id=session_id,
                    user_id=user_id,
                    error="Connection timeout"
                )
                await websocket.close(code=1000, reason="timeout")
                break
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        websocket_logger.log_error(
            session_id=session_id,
            user_id=user_id,
            error=str(e)
        )
    finally:
        duration = time.time() - connection_start
        websocket_logger.log_disconnection(
            session_id=session_id,
            user_id=user_id,
            duration_seconds=duration
        )
        await manager.disconnect(session_id)
```

## 3. Worker Service Integration

### Current Implementation (Without Logging)

```python
# app/services/worker_service.py
class AIWorkerService:
    async def _worker_loop(self):
        for worker_id in range(self.worker_concurrency):
            asyncio.create_task(self._process_worker(worker_id))
    
    async def _process_worker(self, worker_id: int):
        while True:
            try:
                message = self.queue.get_nowait()
                conversation_id = message.get("conversation_id")
                content = message.get("content")
                
                response = await self.ai_service.complete(
                    conversation_id,
                    content
                )
                
                await self.stream_service.publish_outbound_message(
                    session_id=message.get("session_id"),
                    conversation_id=conversation_id,
                    content=response
                )
            except Exception:
                pass
```

### Enhanced Implementation (With Logging)

```python
# app/services/worker_service.py
from app.core.logging import queue_logger, ai_logger, error_logger
import time

class AIWorkerService:
    async def _worker_loop(self):
        for worker_id in range(self.worker_concurrency):
            asyncio.create_task(self._process_worker(worker_id))
    
    async def _process_worker(self, worker_id: int):
        while True:
            try:
                message = self.queue.get_nowait()
                message_id = message.get("message_id")
                conversation_id = message.get("conversation_id")
                user_id = message.get("user_id")
                content = message.get("content")
                session_id = message.get("session_id")
                
                # Log message consumption start
                process_start = time.time()
                queue_logger.log_message_consumed(
                    stream_name="chat_inbound",
                    message_id=message_id,
                    consumer_group="ai_workers",
                    processing_time_ms=0,
                    success=True
                )
                
                # Log AI request
                ai_logger.log_request(
                    conversation_id=conversation_id,
                    user_id=user_id,
                    provider=self.ai_service.provider,
                    model=self.ai_service.model
                )
                
                # Call AI with timing
                ai_start = time.time()
                response = await self.ai_service.complete(
                    conversation_id,
                    content
                )
                ai_duration = (time.time() - ai_start) * 1000
                
                # Log AI response
                ai_logger.log_response(
                    conversation_id=conversation_id,
                    provider=self.ai_service.provider,
                    duration_ms=ai_duration
                )
                
                # Publish outbound message
                await self.stream_service.publish_outbound_message(
                    session_id=session_id,
                    conversation_id=conversation_id,
                    content=response
                )
                
                # Log message acknowledgment
                processing_time = (time.time() - process_start) * 1000
                queue_logger.log_message_consumed(
                    stream_name="chat_inbound",
                    message_id=message_id,
                    consumer_group="ai_workers",
                    processing_time_ms=processing_time,
                    success=True
                )
                
            except Exception as e:
                error_logger.log_exception(
                    error_type=type(e).__name__,
                    message=str(e),
                    exc_info=e
                )
                
                # Log processing failure
                if 'message_id' in locals():
                    queue_logger.log_message_consumed(
                        stream_name="chat_inbound",
                        message_id=message_id,
                        consumer_group="ai_workers",
                        processing_time_ms=(time.time() - process_start) * 1000,
                        success=False,
                        error=str(e)
                    )
```

## 4. Authentication Integration

### Enhanced Login Endpoint

```python
# app/api/auth.py
from app.core.logging import api_logger, error_logger
from app.utils.audit_log import AuditLogger

@router.post("/login")
async def login(request: TokenRequest, req: Request, db: AsyncSession):
    client_ip = req.client.host if req.client else "unknown"
    
    try:
        # Check rate limit
        rate_limit = await check_rate_limit(client_ip, "login")
        if not rate_limit.allowed:
            api_logger.info(
                "Login rate limit exceeded",
                extra={"ip_address": client_ip, "action": "login"}
            )
            raise HTTPException(status_code=429)
        
        # Authenticate user
        user = await authenticate_user(db, request.email, request.password)
        if not user:
            api_logger.warning(
                "Failed login attempt",
                extra={"email": request.email, "ip_address": client_ip}
            )
            AuditLogger.log_auth_attempt(
                success=False,
                email=request.email,
                ip_address=client_ip,
                reason="Invalid credentials"
            )
            raise HTTPException(status_code=401)
        
        # Generate tokens
        access_token = create_access_token(str(user.id))
        
        # Log successful login
        api_logger.bind_user(str(user.id)).info(
            "User login successful",
            extra={"ip_address": client_ip}
        )
        
        AuditLogger.log_auth_attempt(
            success=True,
            user_id=str(user.id),
            email=request.email,
            ip_address=client_ip
        )
        
        return TokenResponse(access_token=access_token)
        
    except Exception as e:
        error_logger.log_security_error(
            error_type="login_error",
            message=str(e),
            ip_address=client_ip
        )
        raise
```

## 5. Database Operations Integration

```python
# app/services/memory_service.py
from app.core.logging import error_logger, queue_logger

async def persist_conversation_message(db, session, content):
    try:
        message = Message(
            session_id=session.id,
            content=content
        )
        db.add(message)
        await db.commit()
        
        queue_logger.log_message_published(
            stream_name="database",
            message_id=str(message.id),
            user_id=str(session.user_id),
            message_type="message_persistence"
        )
        
    except Exception as e:
        error_logger.log_database_error(
            error=str(e),
            query_context="INSERT INTO messages"
        )
        raise
```

## Monitoring and Analysis

### Check Recent Errors

```bash
# List last 10 errors
tail -10 logs/error.log | jq '.'

# Errors in last hour (Unix timestamp)
HOUR_AGO=$(date -d '1 hour ago' +%s)
cat logs/error.log | jq "select(.timestamp > $(date -d '1 hour ago' --iso-8601=seconds))"
```

### Performance Monitoring

```bash
# Average API response time
cat logs/api.log | jq '[.duration_ms] | add / length'

# Slowest AI requests
cat logs/ai.log | jq 'select(.operation == "response")' | \
  jq -s 'sort_by(-.duration_ms) | .[0:10]'
```

### User Activity Tracking

```bash
# All actions by a user
grep '"user_id": "user-123"' logs/*.log | jq '.'

# User message activity
grep '"user_id": "user-123"' logs/queue.log | \
  jq 'select(.operation == "publish")'
```

## Migration Checklist

- [ ] Install `python-json-logger` package
- [ ] Add logging configuration to `.env`
- [ ] Import loggers in existing services
- [ ] Add logging to API endpoints
- [ ] Add logging to WebSocket handlers
- [ ] Add logging to background workers
- [ ] Add logging to authentication functions
- [ ] Add logging to database operations
- [ ] Update middleware with request/response logging
- [ ] Configure log rotation and retention
- [ ] Set up log aggregation (optional)
- [ ] Create dashboards/alerts (optional)
