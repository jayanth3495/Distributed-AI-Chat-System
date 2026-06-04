import logging
import json
import sys
import uuid
import time
from typing import Any, Dict, Optional
import contextvars

from app.core.config import get_settings

# Context vars for correlating logs
request_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("request_id", default=None)
user_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("user_id", default=None)
session_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("session_id", default=None)


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add context vars if present
        req_id = request_id_var.get()
        if req_id:
            payload["request_id"] = req_id
        user_id = user_id_var.get()
        if user_id:
            payload["user_id"] = user_id
        session_id = session_id_var.get()
        if session_id:
            payload["session_id"] = session_id

        # Include any extra structured data passed via record.extra
        extra = getattr(record, "extra", None)
        if isinstance(extra, dict):
            payload.update(extra)

        # Include exception info if present
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging(level: int = logging.INFO) -> None:
    settings = get_settings()
    root = logging.getLogger()
    root.setLevel(level)

    # Avoid adding handlers multiple times
    if not root.handlers:
        handler = logging.StreamHandler(stream=sys.stdout)
        formatter = JSONFormatter()
        handler.setFormatter(formatter)
        root.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


class APILogger:
    """Convenience structured logging API used by middleware and services."""

    @staticmethod
    def bind_request(request_id: Optional[str] = None, user_id: Optional[str] = None, session_id: Optional[str] = None) -> None:
        if request_id:
            request_id_var.set(request_id)
        if user_id:
            user_id_var.set(user_id)
        if session_id:
            session_id_var.set(session_id)

    @staticmethod
    def clear_request() -> None:
        request_id_var.set(None)
        user_id_var.set(None)
        session_id_var.set(None)

    @staticmethod
    def log_request(method: str, path: str, user_id: Optional[str] = None, ip_address: Optional[str] = None, extra: Optional[Dict[str, Any]] = None) -> None:
        logger = get_logger("api")
        payload = {"method": method, "path": path, "ip": ip_address}
        if user_id:
            payload["user_id"] = user_id
        if extra:
            payload.update(extra)
        logger.info("http_request", extra={"extra": payload})

    @staticmethod
    def log_response(method: str, path: str, status_code: int, duration_ms: float, user_id: Optional[str] = None, response_size: Optional[int] = None, extra: Optional[Dict[str, Any]] = None) -> None:
        logger = get_logger("api")
        payload = {"method": method, "path": path, "status_code": status_code, "duration_ms": round(duration_ms, 2)}
        if response_size is not None:
            payload["response_size"] = response_size
        if user_id:
            payload["user_id"] = user_id
        if extra:
            payload.update(extra)
        logger.info("http_response", extra={"extra": payload})

    @staticmethod
    def log_error(method: str, path: str, error: str, status_code: int = 500, user_id: Optional[str] = None, extra: Optional[Dict[str, Any]] = None) -> None:
        logger = get_logger("api")
        payload = {"method": method, "path": path, "status_code": status_code, "error": error}
        if user_id:
            payload["user_id"] = user_id
        if extra:
            payload.update(extra)
        logger.error("http_error", extra={"extra": payload})

    @staticmethod
    def log_websocket(event: str, session_id: Optional[str] = None, user_id: Optional[str] = None, details: Optional[Dict[str, Any]] = None) -> None:
        logger = get_logger("websocket")
        payload = {"event": event}
        if session_id:
            payload["session_id"] = session_id
        if user_id:
            payload["user_id"] = user_id
        if details:
            payload.update(details)
        logger.info("websocket_event", extra={"extra": payload})

    @staticmethod
    def log_queue(event: str, stream: Optional[str] = None, message_id: Optional[str] = None, details: Optional[Dict[str, Any]] = None) -> None:
        logger = get_logger("queue")
        payload = {"event": event}
        if stream:
            payload["stream"] = stream
        if message_id:
            payload["message_id"] = message_id
        if details:
            payload.update(details)
        logger.info("queue_event", extra={"extra": payload})

    @staticmethod
    def log_ai(event: str, provider: Optional[str] = None, model: Optional[str] = None, details: Optional[Dict[str, Any]] = None) -> None:
        logger = get_logger("ai")
        payload = {"event": event}
        if provider:
            payload["provider"] = provider
        if model:
            payload["model"] = model
        if details:
            payload.update(details)
        logger.info("ai_event", extra={"extra": payload})

    @staticmethod
    def log_exception(error: str, context: Optional[Dict[str, Any]] = None) -> None:
        logger = get_logger("error")
        payload = {"error": error}
        if context:
            payload.update(context)
        logger.exception("exception", extra={"extra": payload})
import logging
import logging.handlers
import json
import sys
import os
from datetime import datetime
from typing import Any, Optional, Dict
import uuid
import traceback
from pythonjsonlogger import jsonlogger


class StructuredFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter for structured logging."""

    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]) -> None:
        """Add custom fields to log records."""
        super().add_fields(log_record, record, message_dict)
        log_record["timestamp"] = datetime.utcnow().isoformat()
        log_record["logger_name"] = record.name
        log_record["level"] = record.levelname
        log_record["module"] = record.module
        log_record["function"] = record.funcName
        log_record["line_number"] = record.lineno

        # Add exception info if present
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)

        # Add extra fields from LoggerAdapter
        if hasattr(record, "correlation_id"):
            log_record["correlation_id"] = record.correlation_id
        if hasattr(record, "user_id"):
            log_record["user_id"] = record.user_id
        if hasattr(record, "request_id"):
            log_record["request_id"] = record.request_id
        if hasattr(record, "session_id"):
            log_record["session_id"] = record.session_id
        if hasattr(record, "duration_ms"):
            log_record["duration_ms"] = record.duration_ms


class ContextFilter(logging.Filter):
    """Add context information to log records."""

    def __init__(self):
        super().__init__()
        self._context_stack = {}

    def filter(self, record: logging.LogRecord) -> bool:
        """Add context to the record."""
        return True


class LoggerFactory:
    """Factory for creating and configuring loggers."""

    _loggers: Dict[str, logging.Logger] = {}
    _context_filter = ContextFilter()

    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        """Get or create a logger instance."""
        if name not in LoggerFactory._loggers:
            logger = logging.getLogger(name)
            LoggerFactory._configure_logger(logger, name)
            LoggerFactory._loggers[name] = logger
        return LoggerFactory._loggers[name]

    @staticmethod
    def _configure_logger(logger: logging.Logger, name: str) -> None:
        """Configure a logger with handlers and formatters."""
        # Prevent duplicate handlers
        if logger.handlers:
            return

        log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        logger.setLevel(getattr(logging, log_level))
        logger.addFilter(LoggerFactory._context_filter)

        # Console handler (JSON formatted)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level))
        console_formatter = StructuredFormatter()
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        # File handler (JSON formatted) if enabled
        if os.getenv("LOG_TO_FILE", "true").lower() == "true":
            log_dir = os.getenv("LOG_DIR", "./logs")
            os.makedirs(log_dir, exist_ok=True)
            file_handler = logging.handlers.RotatingFileHandler(
                f"{log_dir}/{name}.log",
                maxBytes=int(os.getenv("LOG_MAX_SIZE", "10485760")),  # 10MB
                backupCount=int(os.getenv("LOG_BACKUP_COUNT", "5")),
            )
            file_handler.setLevel(getattr(logging, log_level))
            file_handler.setFormatter(console_formatter)
            logger.addHandler(file_handler)

        # Prevent propagation to root logger
        logger.propagate = False


class LoggerAdapter(logging.LoggerAdapter):
    """Custom logger adapter with context information."""

    def __init__(self, logger: logging.Logger, context: Optional[Dict[str, Any]] = None):
        super().__init__(logger, context or {})
        self.correlation_id = context.get("correlation_id", str(uuid.uuid4())) if context else str(uuid.uuid4())

    def process(self, msg: str, kwargs: Dict[str, Any]) -> tuple[str, Dict[str, Any]]:
        """Process log message and add context."""
        return f"[{self.correlation_id}] {msg}", kwargs

    def set_context(self, **kwargs) -> None:
        """Update context information."""
        self.extra.update(kwargs)
        # Also add to logging filter for proper record handling
        for key, value in kwargs.items():
            if key in ["user_id", "request_id", "session_id", "duration_ms"]:
                self.logger.logger._thread_context = getattr(self.logger.logger, "_thread_context", {})
                self.logger.logger._thread_context[key] = value

    def bind_user(self, user_id: str) -> "LoggerAdapter":
        """Bind user context."""
        self.extra["user_id"] = user_id
        return self

    def bind_request(self, request_id: str) -> "LoggerAdapter":
        """Bind request context."""
        self.extra["request_id"] = request_id
        return self

    def bind_session(self, session_id: str) -> "LoggerAdapter":
        """Bind session context."""
        self.extra["session_id"] = session_id
        return self


# Component-specific logger factories
class APILogger:
    """Logger for API endpoints and HTTP requests."""

    _logger = None

    @staticmethod
    def get() -> LoggerAdapter:
        if APILogger._logger is None:
            base_logger = LoggerFactory.get_logger("api")
            APILogger._logger = LoggerAdapter(base_logger, {"component": "api"})
        return APILogger._logger

    @staticmethod
    def log_request(method: str, path: str, user_id: Optional[str] = None, ip_address: Optional[str] = None) -> None:
        """Log incoming API request."""
        logger = APILogger.get()
        logger.info(
            "HTTP request received",
            extra={
                "http_method": method,
                "http_path": path,
                "user_id": user_id,
                "ip_address": ip_address,
                "component": "api",
            },
        )

    @staticmethod
    def log_response(
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        user_id: Optional[str] = None,
        response_size: Optional[int] = None,
    ) -> None:
        """Log outgoing API response."""
        logger = APILogger.get()
        logger.info(
            "HTTP response sent",
            extra={
                "http_method": method,
                "http_path": path,
                "http_status": status_code,
                "duration_ms": duration_ms,
                "response_size": response_size,
                "user_id": user_id,
                "component": "api",
            },
        )

    @staticmethod
    def log_error(
        method: str,
        path: str,
        error: str,
        status_code: int = 500,
        user_id: Optional[str] = None,
        traceback_str: Optional[str] = None,
    ) -> None:
        """Log API error."""
        logger = APILogger.get()
        logger.error(
            f"HTTP error: {error}",
            extra={
                "http_method": method,
                "http_path": path,
                "http_status": status_code,
                "user_id": user_id,
                "error": error,
                "traceback": traceback_str,
                "component": "api",
            },
        )


class WebSocketLogger:
    """Logger for WebSocket connections and messages."""

    _logger = None

    @staticmethod
    def get() -> LoggerAdapter:
        if WebSocketLogger._logger is None:
            base_logger = LoggerFactory.get_logger("websocket")
            WebSocketLogger._logger = LoggerAdapter(base_logger, {"component": "websocket"})
        return WebSocketLogger._logger

    @staticmethod
    def log_connection(session_id: str, user_id: str, ip_address: Optional[str] = None) -> None:
        """Log WebSocket connection established."""
        logger = WebSocketLogger.get()
        logger.info(
            "WebSocket connection established",
            extra={
                "session_id": session_id,
                "user_id": user_id,
                "ip_address": ip_address,
                "event": "connect",
                "component": "websocket",
            },
        )

    @staticmethod
    def log_disconnection(session_id: str, user_id: str, reason: Optional[str] = None, duration_seconds: Optional[float] = None) -> None:
        """Log WebSocket disconnection."""
        logger = WebSocketLogger.get()
        logger.info(
            "WebSocket connection closed",
            extra={
                "session_id": session_id,
                "user_id": user_id,
                "reason": reason,
                "duration_seconds": duration_seconds,
                "event": "disconnect",
                "component": "websocket",
            },
        )

    @staticmethod
    def log_message_received(session_id: str, user_id: str, message_type: str, message_size: int) -> None:
        """Log incoming WebSocket message."""
        logger = WebSocketLogger.get()
        logger.debug(
            "WebSocket message received",
            extra={
                "session_id": session_id,
                "user_id": user_id,
                "message_type": message_type,
                "message_size": message_size,
                "event": "message_received",
                "component": "websocket",
            },
        )

    @staticmethod
    def log_message_sent(session_id: str, message_type: str, message_size: int) -> None:
        """Log outgoing WebSocket message."""
        logger = WebSocketLogger.get()
        logger.debug(
            "WebSocket message sent",
            extra={
                "session_id": session_id,
                "message_type": message_type,
                "message_size": message_size,
                "event": "message_sent",
                "component": "websocket",
            },
        )

    @staticmethod
    def log_error(session_id: str, user_id: Optional[str], error: str, error_code: Optional[str] = None) -> None:
        """Log WebSocket error."""
        logger = WebSocketLogger.get()
        logger.error(
            f"WebSocket error: {error}",
            extra={
                "session_id": session_id,
                "user_id": user_id,
                "error": error,
                "error_code": error_code,
                "event": "error",
                "component": "websocket",
            },
        )


class QueueLogger:
    """Logger for message queue operations (Redis Streams)."""

    _logger = None

    @staticmethod
    def get() -> LoggerAdapter:
        if QueueLogger._logger is None:
            base_logger = LoggerFactory.get_logger("queue")
            QueueLogger._logger = LoggerAdapter(base_logger, {"component": "queue"})
        return QueueLogger._logger

    @staticmethod
    def log_message_published(
        stream_name: str,
        message_id: str,
        user_id: str,
        message_type: str,
        message_size: Optional[int] = None,
    ) -> None:
        """Log message published to queue."""
        logger = QueueLogger.get()
        logger.info(
            f"Message published to {stream_name}",
            extra={
                "stream": stream_name,
                "message_id": message_id,
                "user_id": user_id,
                "message_type": message_type,
                "message_size": message_size,
                "operation": "publish",
                "component": "queue",
            },
        )

    @staticmethod
    def log_message_consumed(
        stream_name: str,
        message_id: str,
        consumer_group: str,
        processing_time_ms: float,
        success: bool = True,
        error: Optional[str] = None,
    ) -> None:
        """Log message consumed from queue."""
        logger = QueueLogger.get()
        level = logging.INFO if success else logging.ERROR
        logger.log(
            level,
            f"Message processed from {stream_name}",
            extra={
                "stream": stream_name,
                "message_id": message_id,
                "consumer_group": consumer_group,
                "processing_time_ms": processing_time_ms,
                "success": success,
                "error": error,
                "operation": "consume",
                "component": "queue",
            },
        )

    @staticmethod
    def log_message_acknowledged(stream_name: str, message_id: str, consumer_group: str) -> None:
        """Log message acknowledged."""
        logger = QueueLogger.get()
        logger.debug(
            f"Message acknowledged from {stream_name}",
            extra={
                "stream": stream_name,
                "message_id": message_id,
                "consumer_group": consumer_group,
                "operation": "acknowledge",
                "component": "queue",
            },
        )

    @staticmethod
    def log_dead_letter(stream_name: str, message_id: str, reason: str, retry_count: int) -> None:
        """Log message moved to dead letter queue."""
        logger = QueueLogger.get()
        logger.warning(
            f"Message moved to DLQ from {stream_name}",
            extra={
                "stream": stream_name,
                "message_id": message_id,
                "reason": reason,
                "retry_count": retry_count,
                "operation": "dlq",
                "component": "queue",
            },
        )

    @staticmethod
    def log_queue_stats(stream_name: str, pending_count: int, consumer_group: str, lag: Optional[int] = None) -> None:
        """Log queue statistics."""
        logger = QueueLogger.get()
        logger.info(
            f"Queue statistics for {stream_name}",
            extra={
                "stream": stream_name,
                "pending_count": pending_count,
                "consumer_group": consumer_group,
                "lag": lag,
                "operation": "stats",
                "component": "queue",
            },
        )


class AILogger:
    """Logger for AI service interactions."""

    _logger = None

    @staticmethod
    def get() -> LoggerAdapter:
        if AILogger._logger is None:
            base_logger = LoggerFactory.get_logger("ai")
            AILogger._logger = LoggerAdapter(base_logger, {"component": "ai"})
        return AILogger._logger

    @staticmethod
    def log_request(
        conversation_id: str,
        user_id: str,
        provider: str,
        model: str,
        token_count: Optional[int] = None,
    ) -> None:
        """Log AI request sent."""
        logger = AILogger.get()
        logger.info(
            f"AI request sent to {provider}",
            extra={
                "conversation_id": conversation_id,
                "user_id": user_id,
                "provider": provider,
                "model": model,
                "token_count": token_count,
                "operation": "request",
                "component": "ai",
            },
        )

    @staticmethod
    def log_response(
        conversation_id: str,
        provider: str,
        duration_ms: float,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        total_tokens: Optional[int] = None,
    ) -> None:
        """Log AI response received."""
        logger = AILogger.get()
        logger.info(
            f"AI response received from {provider}",
            extra={
                "conversation_id": conversation_id,
                "provider": provider,
                "duration_ms": duration_ms,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "operation": "response",
                "component": "ai",
            },
        )

    @staticmethod
    def log_error(
        conversation_id: str,
        user_id: str,
        provider: str,
        error: str,
        retry_count: Optional[int] = None,
    ) -> None:
        """Log AI error."""
        logger = AILogger.get()
        logger.error(
            f"AI error from {provider}: {error}",
            extra={
                "conversation_id": conversation_id,
                "user_id": user_id,
                "provider": provider,
                "error": error,
                "retry_count": retry_count,
                "operation": "error",
                "component": "ai",
            },
        )

    @staticmethod
    def log_circuit_breaker_change(provider: str, state: str, failure_count: int) -> None:
        """Log circuit breaker state change."""
        logger = AILogger.get()
        logger.warning(
            f"AI circuit breaker state changed: {provider} -> {state}",
            extra={
                "provider": provider,
                "state": state,
                "failure_count": failure_count,
                "operation": "circuit_breaker",
                "component": "ai",
            },
        )


class ErrorLogger:
    """Logger for application errors and exceptions."""

    _logger = None

    @staticmethod
    def get() -> LoggerAdapter:
        if ErrorLogger._logger is None:
            base_logger = LoggerFactory.get_logger("error")
            ErrorLogger._logger = LoggerAdapter(base_logger, {"component": "error"})
        return ErrorLogger._logger

    @staticmethod
    def log_exception(
        error_type: str,
        message: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        exc_info: Optional[Exception] = None,
    ) -> None:
        """Log an exception."""
        logger = ErrorLogger.get()
        tb_str = None
        if exc_info:
            tb_str = "".join(traceback.format_exception(type(exc_info), exc_info, exc_info.__traceback__))

        logger.error(
            f"Exception: {error_type} - {message}",
            extra={
                "error_type": error_type,
                "user_id": user_id,
                "session_id": session_id,
                "traceback": tb_str,
                "context": context,
                "component": "error",
            },
        )

    @staticmethod
    def log_database_error(error: str, query_context: Optional[str] = None) -> None:
        """Log database error."""
        logger = ErrorLogger.get()
        logger.error(
            f"Database error: {error}",
            extra={
                "error_type": "database_error",
                "query_context": query_context,
                "error": error,
                "component": "error",
            },
        )

    @staticmethod
    def log_redis_error(error: str, operation: Optional[str] = None) -> None:
        """Log Redis error."""
        logger = ErrorLogger.get()
        logger.error(
            f"Redis error: {error}",
            extra={
                "error_type": "redis_error",
                "operation": operation,
                "error": error,
                "component": "error",
            },
        )

    @staticmethod
    def log_validation_error(field: str, reason: str, user_id: Optional[str] = None) -> None:
        """Log validation error."""
        logger = ErrorLogger.get()
        logger.warning(
            f"Validation error: {field} - {reason}",
            extra={
                "error_type": "validation_error",
                "field": field,
                "reason": reason,
                "user_id": user_id,
                "component": "error",
            },
        )

    @staticmethod
    def log_security_error(error_type: str, message: str, user_id: Optional[str] = None, ip_address: Optional[str] = None) -> None:
        """Log security-related error."""
        logger = ErrorLogger.get()
        logger.warning(
            f"Security error: {error_type} - {message}",
            extra={
                "error_type": f"security_{error_type}",
                "user_id": user_id,
                "ip_address": ip_address,
                "message": message,
                "component": "error",
            },
        )


# Module-level logger instances for convenience
api_logger = APILogger.get()
websocket_logger = WebSocketLogger.get()
queue_logger = QueueLogger.get()
ai_logger = AILogger.get()
error_logger = ErrorLogger.get()
