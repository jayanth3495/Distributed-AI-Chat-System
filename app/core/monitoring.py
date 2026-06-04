"""
Centralized monitoring module with Prometheus metrics.

Tracks:
- HTTP request latency and counts
- WebSocket connections and messages
- Queue operations (publish, read, claim, DLQ)
- AI provider request latency
- Error rates and types
"""

import time
from typing import Callable, Any
from functools import wraps
from contextvars import ContextVar

from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    Summary,
    CollectorRegistry,
    generate_latest,
)

# Global registry
REGISTRY = CollectorRegistry()

# ============================================================================
# HTTP Request Metrics
# ============================================================================
http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    labelnames=["method", "endpoint", "status_code"],
    registry=REGISTRY,
    buckets=(0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0),
)

http_request_count = Counter(
    "http_request_total",
    "Total HTTP requests",
    labelnames=["method", "endpoint", "status_code"],
    registry=REGISTRY,
)

http_error_count = Counter(
    "http_error_total",
    "Total HTTP errors",
    labelnames=["method", "endpoint", "status_code", "error_type"],
    registry=REGISTRY,
)

# ============================================================================
# WebSocket Metrics
# ============================================================================
websocket_connections_active = Gauge(
    "websocket_connections_active",
    "Number of active WebSocket connections",
    registry=REGISTRY,
)

websocket_connections_total = Counter(
    "websocket_connections_total",
    "Total WebSocket connections established",
    labelnames=["status"],
    registry=REGISTRY,
)

websocket_messages_received = Counter(
    "websocket_messages_received_total",
    "Total WebSocket messages received",
    labelnames=["session_id"],
    registry=REGISTRY,
)

websocket_messages_sent = Counter(
    "websocket_messages_sent_total",
    "Total WebSocket messages sent",
    labelnames=["session_id"],
    registry=REGISTRY,
)

websocket_message_size_bytes = Summary(
    "websocket_message_size_bytes",
    "WebSocket message size in bytes",
    labelnames=["direction"],
    registry=REGISTRY,
)

websocket_errors = Counter(
    "websocket_errors_total",
    "Total WebSocket errors",
    labelnames=["error_type"],
    registry=REGISTRY,
)

# ============================================================================
# Queue Metrics
# ============================================================================
queue_messages_published = Counter(
    "queue_messages_published_total",
    "Total messages published to queue",
    labelnames=["stream", "direction"],
    registry=REGISTRY,
)

queue_messages_read = Counter(
    "queue_messages_read_total",
    "Total messages read from queue",
    labelnames=["stream"],
    registry=REGISTRY,
)

queue_messages_claimed = Counter(
    "queue_messages_claimed_total",
    "Total stale messages claimed from queue",
    labelnames=["stream"],
    registry=REGISTRY,
)

queue_messages_dlq = Counter(
    "queue_messages_dlq_total",
    "Total messages moved to dead letter queue",
    labelnames=["stream", "reason"],
    registry=REGISTRY,
)

queue_processing_time_seconds = Histogram(
    "queue_message_processing_seconds",
    "Queue message processing time in seconds",
    labelnames=["stream"],
    registry=REGISTRY,
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0),
)

queue_size_messages = Gauge(
    "queue_size_messages",
    "Number of messages in queue",
    labelnames=["stream"],
    registry=REGISTRY,
)

queue_consumer_lag = Gauge(
    "queue_consumer_lag",
    "Consumer lag in queue",
    labelnames=["stream", "consumer"],
    registry=REGISTRY,
)

# ============================================================================
# AI Provider Metrics
# ============================================================================
ai_request_duration_seconds = Histogram(
    "ai_request_duration_seconds",
    "AI provider request latency in seconds",
    labelnames=["provider", "model", "operation"],
    registry=REGISTRY,
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
)

ai_request_count = Counter(
    "ai_request_total",
    "Total AI provider requests",
    labelnames=["provider", "model", "operation", "status"],
    registry=REGISTRY,
)

ai_token_usage = Counter(
    "ai_token_usage_total",
    "Total tokens used by AI provider",
    labelnames=["provider", "model", "token_type"],
    registry=REGISTRY,
)

ai_stream_errors = Counter(
    "ai_stream_errors_total",
    "Total AI streaming errors",
    labelnames=["provider", "model"],
    registry=REGISTRY,
)

ai_circuit_breaker_events = Counter(
    "ai_circuit_breaker_events_total",
    "Circuit breaker state changes for AI providers",
    labelnames=["provider", "state"],
    registry=REGISTRY,
)

# ============================================================================
# Error Tracking
# ============================================================================
error_count = Counter(
    "errors_total",
    "Total application errors",
    labelnames=["error_type", "severity"],
    registry=REGISTRY,
)

error_rate = Summary(
    "error_rate",
    "Error rate (errors per minute)",
    labelnames=["error_type"],
    registry=REGISTRY,
)

exceptions_unhandled = Counter(
    "exceptions_unhandled_total",
    "Total unhandled exceptions",
    labelnames=["exception_type"],
    registry=REGISTRY,
)

# ============================================================================
# Context Variables for Tracking
# ============================================================================
request_start_time_var: ContextVar[float] = ContextVar("request_start_time", default=None)
current_stream_var: ContextVar[str] = ContextVar("current_stream", default=None)


# ============================================================================
# Utility Functions
# ============================================================================
def get_metrics_snapshot() -> str:
    """Generate Prometheus metrics snapshot in text format."""
    return generate_latest(REGISTRY).decode("utf-8")


def record_http_request(
    method: str, endpoint: str, status_code: int, duration: float
) -> None:
    """Record HTTP request metrics."""
    http_request_duration_seconds.labels(method=method, endpoint=endpoint, status_code=status_code).observe(duration)
    http_request_count.labels(method=method, endpoint=endpoint, status_code=status_code).inc()


def record_http_error(
    method: str, endpoint: str, status_code: int, error_type: str
) -> None:
    """Record HTTP error metrics."""
    http_error_count.labels(
        method=method, endpoint=endpoint, status_code=status_code, error_type=error_type
    ).inc()
    error_count.labels(error_type=error_type, severity="http_error").inc()


def record_websocket_connect(status: str = "success") -> None:
    """Record WebSocket connection."""
    websocket_connections_total.labels(status=status).inc()
    if status == "success":
        websocket_connections_active.inc()


def record_websocket_disconnect() -> None:
    """Record WebSocket disconnection."""
    websocket_connections_active.dec()


def record_websocket_message(direction: str, size_bytes: int) -> None:
    """Record WebSocket message."""
    if direction == "received":
        websocket_messages_received.labels(session_id="all").inc()
    elif direction == "sent":
        websocket_messages_sent.labels(session_id="all").inc()
    websocket_message_size_bytes.labels(direction=direction).observe(size_bytes)


def record_websocket_error(error_type: str) -> None:
    """Record WebSocket error."""
    websocket_errors.labels(error_type=error_type).inc()
    error_count.labels(error_type="websocket_error", severity="warning").inc()


def record_queue_message_published(stream: str, direction: str) -> None:
    """Record queue message publication."""
    queue_messages_published.labels(stream=stream, direction=direction).inc()


def record_queue_message_read(stream: str, count: int = 1) -> None:
    """Record queue message reads."""
    queue_messages_read.labels(stream=stream).inc(count)


def record_queue_message_claimed(stream: str, count: int = 1) -> None:
    """Record stale queue messages claimed."""
    queue_messages_claimed.labels(stream=stream).inc(count)


def record_queue_message_dlq(stream: str, reason: str) -> None:
    """Record message moved to DLQ."""
    queue_messages_dlq.labels(stream=stream, reason=reason).inc()
    error_count.labels(error_type="queue_dlq", severity="error").inc()


def record_queue_processing_time(stream: str, duration: float) -> None:
    """Record queue message processing time."""
    queue_processing_time_seconds.labels(stream=stream).observe(duration)


def record_queue_metrics(stream: str, size: int, consumer_lag: int = 0) -> None:
    """Record queue size and consumer lag metrics."""
    queue_size_messages.labels(stream=stream).set(size)
    if consumer_lag >= 0:
        queue_consumer_lag.labels(stream=stream, consumer="default").set(consumer_lag)


def record_ai_request(
    provider: str, model: str, operation: str, duration: float, status: str = "success"
) -> None:
    """Record AI provider request."""
    ai_request_duration_seconds.labels(provider=provider, model=model, operation=operation).observe(duration)
    ai_request_count.labels(provider=provider, model=model, operation=operation, status=status).inc()
    if status != "success":
        error_count.labels(error_type="ai_request", severity="error").inc()


def record_ai_token_usage(provider: str, model: str, token_type: str, count: int) -> None:
    """Record AI token usage."""
    ai_token_usage.labels(provider=provider, model=model, token_type=token_type).inc(count)


def record_ai_stream_error(provider: str, model: str) -> None:
    """Record AI streaming error."""
    ai_stream_errors.labels(provider=provider, model=model).inc()
    error_count.labels(error_type="ai_stream", severity="error").inc()


def record_ai_circuit_breaker_event(provider: str, state: str) -> None:
    """Record circuit breaker state change."""
    ai_circuit_breaker_events.labels(provider=provider, state=state).inc()


def record_error(error_type: str, severity: str = "error") -> None:
    """Record a generic application error."""
    error_count.labels(error_type=error_type, severity=severity).inc()


def record_unhandled_exception(exception_type: str) -> None:
    """Record unhandled exception."""
    exceptions_unhandled.labels(exception_type=exception_type).inc()
    error_count.labels(error_type="unhandled_exception", severity="critical").inc()


# ============================================================================
# Decorators for Automatic Tracking
# ============================================================================
def track_request_latency(func: Callable) -> Callable:
    """Decorator to track request latency (for async functions)."""
    @wraps(func)
    async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            duration = time.time() - start_time
            request_start_time_var.set(duration)
    
    @wraps(func)
    def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            duration = time.time() - start_time
            request_start_time_var.set(duration)
    
    # Return appropriate wrapper
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    else:
        return sync_wrapper


def track_queue_operation(stream_name: str, operation: str) -> Callable:
    """Decorator to track queue operation metrics."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            current_stream_var.set(stream_name)
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                record_queue_processing_time(stream_name, duration)
                return result
            except Exception as exc:
                record_queue_message_dlq(stream_name, f"{operation}_error")
                raise
        
        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            current_stream_var.set(stream_name)
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                record_queue_processing_time(stream_name, duration)
                return result
            except Exception as exc:
                record_queue_message_dlq(stream_name, f"{operation}_error")
                raise
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def track_ai_operation(provider: str, model: str, operation: str = "request") -> Callable:
    """Decorator to track AI provider operations."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                record_ai_request(provider, model, operation, duration, status="success")
                return result
            except Exception as exc:
                duration = time.time() - start_time
                record_ai_request(provider, model, operation, duration, status="error")
                raise
        
        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                record_ai_request(provider, model, operation, duration, status="success")
                return result
            except Exception as exc:
                duration = time.time() - start_time
                record_ai_request(provider, model, operation, duration, status="error")
                raise
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator
