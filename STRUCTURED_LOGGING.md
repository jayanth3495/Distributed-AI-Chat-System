# Structured Logging System

## Overview

The distributed AI chat system includes a comprehensive structured logging framework that provides JSON-formatted logs across all components. This enables centralized log aggregation, advanced filtering, and analytics.

## Features

- **Structured JSON Logging**: All logs are JSON formatted for easy parsing and analysis
- **Component-Based Loggers**: Separate loggers for API, WebSocket, Queue, AI, and Error components
- **Context Correlation**: Request IDs and correlation IDs for tracing related logs
- **Multiple Output Targets**: Console and file outputs with configurable log levels
- **Log Rotation**: Automatic log file rotation to prevent disk space issues
- **Contextual Information**: Automatic inclusion of timestamps, module names, line numbers, and stack traces

## Logger Components

### 1. API Logger (`APILogger`)

Logs HTTP requests and responses.

**Usage:**
```python
from app.core.logging import APILogger

# Log incoming request
APILogger.log_request(
    method="POST",
    path="/message",
    user_id="user-123",
    ip_address="192.168.1.1"
)

# Log successful response
APILogger.log_response(
    method="POST",
    path="/message",
    status_code=200,
    duration_ms=45.3,
    user_id="user-123",
    response_size=256
)

# Log error response
APILogger.log_error(
    method="POST",
    path="/message",
    error="Database connection failed",
    status_code=500,
    user_id="user-123"
)
```

**Log Output:**
```json
{
  "timestamp": "2026-06-02T10:30:45.123456",
  "logger_name": "api",
  "level": "INFO",
  "message": "HTTP response sent",
  "http_method": "POST",
  "http_path": "/message",
  "http_status": 200,
  "duration_ms": 45.3,
  "response_size": 256,
  "user_id": "user-123",
  "component": "api"
}
```

### 2. WebSocket Logger (`WebSocketLogger`)

Logs WebSocket connections, messages, and events.

**Usage:**
```python
from app.core.logging import WebSocketLogger

# Log connection established
WebSocketLogger.log_connection(
    session_id="session-456",
    user_id="user-123",
    ip_address="192.168.1.1"
)

# Log incoming message
WebSocketLogger.log_message_received(
    session_id="session-456",
    user_id="user-123",
    message_type="chat_message",
    message_size=512
)

# Log outgoing message
WebSocketLogger.log_message_sent(
    session_id="session-456",
    message_type="assistant_response",
    message_size=1024
)

# Log disconnection
WebSocketLogger.log_disconnection(
    session_id="session-456",
    user_id="user-123",
    reason="client_disconnect",
    duration_seconds=1234.5
)

# Log error
WebSocketLogger.log_error(
    session_id="session-456",
    user_id="user-123",
    error="Token validation failed",
    error_code="401"
)
```

**Log Output:**
```json
{
  "timestamp": "2026-06-02T10:30:45.123456",
  "logger_name": "websocket",
  "level": "INFO",
  "message": "WebSocket connection established",
  "session_id": "session-456",
  "user_id": "user-123",
  "ip_address": "192.168.1.1",
  "event": "connect",
  "component": "websocket"
}
```

### 3. Queue Logger (`QueueLogger`)

Logs message queue operations (Redis Streams).

**Usage:**
```python
from app.core.logging import QueueLogger

# Log message published
QueueLogger.log_message_published(
    stream_name="chat_inbound",
    message_id="msg-789",
    user_id="user-123",
    message_type="user_message",
    message_size=256
)

# Log message consumed
QueueLogger.log_message_consumed(
    stream_name="chat_inbound",
    message_id="msg-789",
    consumer_group="ai_workers",
    processing_time_ms=125.5,
    success=True
)

# Log message acknowledged
QueueLogger.log_message_acknowledged(
    stream_name="chat_inbound",
    message_id="msg-789",
    consumer_group="ai_workers"
)

# Log dead letter queue move
QueueLogger.log_dead_letter(
    stream_name="chat_inbound",
    message_id="msg-789",
    reason="Max retries exceeded",
    retry_count=5
)

# Log queue statistics
QueueLogger.log_queue_stats(
    stream_name="chat_inbound",
    pending_count=42,
    consumer_group="ai_workers",
    lag=3
)
```

**Log Output:**
```json
{
  "timestamp": "2026-06-02T10:30:45.123456",
  "logger_name": "queue",
  "level": "INFO",
  "message": "Message published to chat_inbound",
  "stream": "chat_inbound",
  "message_id": "msg-789",
  "user_id": "user-123",
  "message_type": "user_message",
  "message_size": 256,
  "operation": "publish",
  "component": "queue"
}
```

### 4. AI Logger (`AILogger`)

Logs AI service interactions and API calls.

**Usage:**
```python
from app.core.logging import AILogger

# Log AI request
AILogger.log_request(
    conversation_id="conv-123",
    user_id="user-123",
    provider="openai",
    model="gpt-4o-mini",
    token_count=256
)

# Log AI response
AILogger.log_response(
    conversation_id="conv-123",
    provider="openai",
    duration_ms=1234.5,
    input_tokens=256,
    output_tokens=128,
    total_tokens=384
)

# Log AI error
AILogger.log_error(
    conversation_id="conv-123",
    user_id="user-123",
    provider="openai",
    error="Rate limit exceeded",
    retry_count=2
)

# Log circuit breaker state change
AILogger.log_circuit_breaker_change(
    provider="openai",
    state="open",
    failure_count=5
)
```

**Log Output:**
```json
{
  "timestamp": "2026-06-02T10:30:45.123456",
  "logger_name": "ai",
  "level": "INFO",
  "message": "AI response received from openai",
  "conversation_id": "conv-123",
  "provider": "openai",
  "duration_ms": 1234.5,
  "input_tokens": 256,
  "output_tokens": 128,
  "total_tokens": 384,
  "operation": "response",
  "component": "ai"
}
```

### 5. Error Logger (`ErrorLogger`)

Logs application errors and exceptions.

**Usage:**
```python
from app.core.logging import ErrorLogger

# Log exception
try:
    # some code
    pass
except Exception as e:
    ErrorLogger.log_exception(
        error_type="ValueError",
        message="Invalid input provided",
        user_id="user-123",
        session_id="session-456",
        exc_info=e
    )

# Log database error
ErrorLogger.log_database_error(
    error="Connection timeout",
    query_context="SELECT * FROM users WHERE id = ?"
)

# Log Redis error
ErrorLogger.log_redis_error(
    error="Connection refused",
    operation="set_rate_limit"
)

# Log validation error
ErrorLogger.log_validation_error(
    field="email",
    reason="Invalid email format",
    user_id="user-123"
)

# Log security error
ErrorLogger.log_security_error(
    error_type="injection_attempt",
    message="Prompt injection pattern detected",
    user_id="user-123",
    ip_address="192.168.1.1"
)
```

**Log Output:**
```json
{
  "timestamp": "2026-06-02T10:30:45.123456",
  "logger_name": "error",
  "level": "ERROR",
  "message": "Exception: ValueError - Invalid input provided",
  "error_type": "ValueError",
  "user_id": "user-123",
  "session_id": "session-456",
  "traceback": "Traceback (most recent call last):\\n...",
  "component": "error"
}
```

## Configuration

### Environment Variables

```bash
# Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL=INFO

# Enable file logging
LOG_TO_FILE=true

# Log directory
LOG_DIR=./logs

# Max log file size (bytes)
LOG_MAX_SIZE=10485760

# Number of backup log files to keep
LOG_BACKUP_COUNT=5

# Log format (json or text)
LOG_FORMAT=json
```

### Configuration File (.env)

```
LOG_LEVEL=INFO
LOG_TO_FILE=true
LOG_DIR=./logs
LOG_MAX_SIZE=10485760
LOG_BACKUP_COUNT=5
LOG_FORMAT=json
```

## Log File Structure

When file logging is enabled, logs are organized by component:

```
logs/
├── api.log
├── websocket.log
├── queue.log
├── ai.log
└── error.log
```

Each file is rotated when it exceeds the max size, creating backup files:
```
api.log           (current)
api.log.1         (oldest backup)
api.log.2
api.log.3
api.log.4
api.log.5         (newest backup)
```

## Log Context

Each log entry includes:

- **timestamp**: ISO 8601 formatted timestamp
- **logger_name**: Name of the logger (api, websocket, queue, ai, error)
- **level**: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- **module**: Python module name
- **function**: Function name
- **line_number**: Line number where log was generated
- **component**: Component category
- **[Optional] exception**: Full exception traceback
- **[Optional] correlation_id**: For request tracing
- **[Optional] user_id**: Associated user ID
- **[Optional] request_id**: HTTP request ID
- **[Optional] session_id**: WebSocket session ID
- **[Optional] duration_ms**: Operation duration in milliseconds

## Integration Examples

### FastAPI Endpoint

```python
from fastapi import APIRouter, Depends
from app.core.logging import api_logger, error_logger

router = APIRouter()

@router.post("/message")
async def send_message(payload: MessageRequest):
    try:
        api_logger.info(
            "Processing message",
            extra={"user_id": "user-123"}
        )
        # Process message
        return {"status": "ok"}
    except Exception as e:
        error_logger.log_exception(
            error_type=type(e).__name__,
            message=str(e),
            exc_info=e
        )
        raise
```

### WebSocket Handler

```python
from app.core.logging import websocket_logger

async def websocket_endpoint(websocket: WebSocket):
    session_id = "session-456"
    user_id = "user-123"
    
    websocket_logger.log_connection(session_id, user_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            websocket_logger.log_message_received(
                session_id, user_id, "chat_message", len(data)
            )
    except Exception as e:
        websocket_logger.log_error(session_id, user_id, str(e))
    finally:
        websocket_logger.log_disconnection(session_id, user_id)
```

### Background Worker

```python
from app.core.logging import queue_logger, ai_logger, error_logger

async def process_message(message_id, content):
    queue_logger.log_message_consumed(
        stream_name="chat_inbound",
        message_id=message_id,
        consumer_group="ai_workers",
        processing_time_ms=0,
        success=True
    )
    
    try:
        ai_logger.log_request("conv-123", "user-123", "openai", "gpt-4o-mini")
        # Call AI
        response = await ai_provider.complete(content)
        ai_logger.log_response("conv-123", "openai", duration_ms=100)
    except Exception as e:
        error_logger.log_exception(
            error_type="ai_error",
            message=str(e),
            exc_info=e
        )
```

## Log Analysis

### Finding Errors

```bash
# All error logs
grep '"level": "ERROR"' logs/error.log

# Errors from specific user
grep 'user-123' logs/error.log | grep '"level": "ERROR"'

# Parse and display formatted
cat logs/error.log | jq 'select(.level == "ERROR")'
```

### Performance Analysis

```bash
# API response times
cat logs/api.log | jq '.duration_ms' | sort -n

# Slowest endpoints
cat logs/api.log | jq '{path: .http_path, duration: .duration_ms}' | \
  sort -k 2 -n | tail -20
```

### Tracing User Actions

```bash
# All logs for specific user
grep 'user-123' logs/*.log

# With time ordering
grep -h 'user-123' logs/*.log | jq -s 'sort_by(.timestamp)'
```

### Queue Performance

```bash
# Message processing times
cat logs/queue.log | jq \
  'select(.operation == "consume") | {msg_id: .message_id, time: .processing_time_ms}'

# Dead letter queue entries
cat logs/queue.log | jq 'select(.operation == "dlq")'
```

## Performance Considerations

- **Async Logging**: All logging operations are non-blocking
- **Log Rotation**: Prevents log files from consuming excessive disk space
- **Level Filtering**: Set `LOG_LEVEL=WARNING` in production to reduce I/O
- **Batch Processing**: Consider using log aggregation services for high-volume scenarios

## Best Practices

1. **Always Include Context**
   ```python
   logger.info("User action", extra={"user_id": user_id, "session_id": session_id})
   ```

2. **Use Appropriate Log Levels**
   - DEBUG: Detailed information for debugging
   - INFO: General informational messages
   - WARNING: Warning messages for potentially harmful situations
   - ERROR: Error messages for problems
   - CRITICAL: Critical issues requiring immediate attention

3. **Log Exceptions Properly**
   ```python
   try:
       pass
   except Exception as e:
       error_logger.log_exception("error_type", str(e), exc_info=e)
   ```

4. **Track Performance**
   ```python
   start = time.time()
   result = await operation()
   duration_ms = (time.time() - start) * 1000
   logger.info("Operation completed", extra={"duration_ms": duration_ms})
   ```

5. **Use Structured Data**
   ```python
   # Good
   logger.info("User action", extra={"action": "login", "user_id": "123"})
   
   # Avoid
   logger.info(f"User {user_id} performed login")
   ```

## Requirements

The logging system requires the `python-json-logger` package:

```bash
pip install python-json-logger
```

Add to `requirements.txt`:
```
python-json-logger>=2.0.0
```
