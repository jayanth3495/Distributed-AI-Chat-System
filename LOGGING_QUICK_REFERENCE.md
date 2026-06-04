# Structured Logging Quick Reference

## Import Loggers

```python
# Import specific loggers
from app.core.logging import api_logger, websocket_logger, queue_logger, ai_logger, error_logger

# Or import logger classes
from app.core.logging import APILogger, WebSocketLogger, QueueLogger, AILogger, ErrorLogger
```

## API Logging

```python
# Log request
api_logger.info("Processing request", extra={"user_id": "123"})

# Log response
APILogger.log_response("GET", "/messages", 200, 45.3, user_id="123")

# Log error
APILogger.log_error("POST", "/message", "Database error", 500, user_id="123")
```

## WebSocket Logging

```python
# Connection events
WebSocketLogger.log_connection("session-456", "user-123")
WebSocketLogger.log_disconnection("session-456", "user-123", "client_disconnect", 1234.5)

# Messages
WebSocketLogger.log_message_received("session-456", "user-123", "chat", 512)
WebSocketLogger.log_message_sent("session-456", "response", 1024)

# Errors
WebSocketLogger.log_error("session-456", "user-123", "Timeout")
```

## Queue Logging

```python
# Message operations
QueueLogger.log_message_published("chat_inbound", "msg-123", "user-123", "user_message", 256)
QueueLogger.log_message_consumed("chat_inbound", "msg-123", "ai_workers", 125.5, True)
QueueLogger.log_message_acknowledged("chat_inbound", "msg-123", "ai_workers")

# Dead letter queue
QueueLogger.log_dead_letter("chat_inbound", "msg-123", "Max retries", 5)

# Stats
QueueLogger.log_queue_stats("chat_inbound", 42, "ai_workers", 3)
```

## AI Logging

```python
# Request/response
AILogger.log_request("conv-123", "user-123", "openai", "gpt-4o-mini", 256)
AILogger.log_response("conv-123", "openai", 1234.5, 256, 128)

# Errors
AILogger.log_error("conv-123", "user-123", "openai", "Rate limit", 2)

# Circuit breaker
AILogger.log_circuit_breaker_change("openai", "open", 5)
```

## Error Logging

```python
# Exception
error_logger.log_exception("ValueError", "Invalid input", user_id="123", exc_info=e)

# Database error
ErrorLogger.log_database_error("Connection timeout", "SELECT * FROM users")

# Redis error
ErrorLogger.log_redis_error("Connection refused", "set_rate_limit")

# Validation error
ErrorLogger.log_validation_error("email", "Invalid format", user_id="123")

# Security error
ErrorLogger.log_security_error("injection_attempt", "Pattern detected", user_id="123")
```

## Context Binding

```python
# Bind user context
logger = api_logger.bind_user("user-123")
logger.info("User action")

# Bind request ID
logger = api_logger.bind_request("req-456")
logger.info("Request processing")

# Bind session ID
logger = websocket_logger.bind_session("session-789")
logger.info("Session activity")
```

## Configuration

```bash
# .env file
LOG_LEVEL=INFO              # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_TO_FILE=true            # Enable file logging
LOG_DIR=./logs              # Log directory
LOG_MAX_SIZE=10485760       # 10MB max file size
LOG_BACKUP_COUNT=5          # Keep 5 backup files
LOG_FORMAT=json             # JSON format
```

## Log Files Location

```
logs/
├── api.log          # HTTP requests/responses
├── websocket.log    # WebSocket connections and messages
├── queue.log        # Message queue operations
├── ai.log          # AI service operations
└── error.log       # Application errors
```

## Log Output Format

```json
{
  "timestamp": "2026-06-02T10:30:45.123456",
  "logger_name": "api",
  "level": "INFO",
  "message": "User action",
  "module": "chat",
  "function": "send_message",
  "line_number": 85,
  "user_id": "user-123",
  "duration_ms": 45.3
}
```

## Common Queries

```bash
# View all API logs
cat logs/api.log | jq '.'

# Filter by level
cat logs/error.log | jq 'select(.level == "ERROR")'

# Filter by user
grep 'user-123' logs/*.log | jq '.'

# Performance stats
cat logs/api.log | jq '[.duration_ms] | add / length'

# Slowest requests
cat logs/api.log | jq -s 'sort_by(-.duration_ms) | .[0:10]'

# Error count by type
cat logs/error.log | jq '.error_type' | sort | uniq -c

# User activity timeline
grep 'user-123' logs/*.log | jq -s 'sort_by(.timestamp)'
```

## Best Practices

1. **Always include context**
   ```python
   logger.info("Action", extra={"user_id": user_id, "session_id": session_id})
   ```

2. **Use appropriate levels**
   - DEBUG: Detailed debugging info
   - INFO: General informational messages
   - WARNING: Warning messages
   - ERROR: Error messages
   - CRITICAL: Critical issues

3. **Log exceptions properly**
   ```python
   try:
       pass
   except Exception as e:
       error_logger.log_exception("type", str(e), exc_info=e)
   ```

4. **Track performance**
   ```python
   start = time.time()
   result = await operation()
   duration_ms = (time.time() - start) * 1000
   logger.info("Done", extra={"duration_ms": duration_ms})
   ```

5. **Use structured data**
   ```python
   # Good
   logger.info("Action", extra={"action": "login", "user_id": "123"})
   
   # Avoid
   logger.info(f"User {user_id} performed login")
   ```

## Troubleshooting

**No logs appearing?**
- Check `LOG_TO_FILE=true`
- Check `LOG_DIR` directory exists
- Check `LOG_LEVEL` is set appropriately

**Logs not rotating?**
- Check `LOG_MAX_SIZE` (default 10MB)
- Check disk space available
- Check file permissions

**High disk usage?**
- Reduce `LOG_MAX_SIZE` for more frequent rotation
- Increase `LOG_BACKUP_COUNT` for fewer backups
- Set `LOG_LEVEL=WARNING` in production

**Missing context fields?**
- Ensure using LoggerAdapter for binding
- Check context is set before logging
- Verify field names match expected names

## Dependencies

Install logging dependencies:
```bash
pip install python-json-logger>=2.0.0
```

## Documentation

- **Full Documentation**: See `STRUCTURED_LOGGING.md`
- **Integration Guide**: See `LOGGING_INTEGRATION.md`
- **Configuration**: See `.env.logging.example`
