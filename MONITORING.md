# Monitoring Implementation

## Overview
Complete Prometheus-based monitoring system for distributed AI chat service with structured logging correlation.

## Architecture

### Core Module: `app/core/monitoring.py`
Centralized metrics collection using Prometheus client library with custom registry.

#### HTTP Request Metrics
- **`http_request_duration_seconds`** (Histogram): Request latency by method, endpoint, status code
  - Buckets: 10ms, 25ms, 50ms, 75ms, 100ms, 250ms, 500ms, 750ms, 1s, 2.5s, 5s
- **`http_request_total`** (Counter): Total requests by method, endpoint, status code
- **`http_error_total`** (Counter): Total HTTP errors with error type classification

#### WebSocket Metrics
- **`websocket_connections_active`** (Gauge): Real-time active connection count
- **`websocket_connections_total`** (Counter): Historical connection attempts (success/failure)
- **`websocket_messages_received_total`** (Counter): Messages received by session
- **`websocket_messages_sent_total`** (Counter): Messages sent by session
- **`websocket_message_size_bytes`** (Summary): Message size distribution (inbound/outbound)
- **`websocket_errors_total`** (Counter): WebSocket-specific errors (json_decode, timeout, etc.)

#### Queue/Stream Metrics
- **`queue_messages_published_total`** (Counter): Messages published by stream and direction (inbound/outbound/requeue)
- **`queue_messages_read_total`** (Counter): Messages read from streams
- **`queue_messages_claimed_total`** (Counter): Stale messages claimed
- **`queue_messages_dlq_total`** (Counter): Messages moved to dead-letter queue by reason
- **`queue_message_processing_seconds`** (Histogram): Message processing latency
- **`queue_size_messages`** (Gauge): Current queue size by stream
- **`queue_consumer_lag`** (Gauge): Pending message count per consumer

#### AI Provider Metrics
- **`ai_request_duration_seconds`** (Histogram): AI provider request latency by provider, model, operation
  - Buckets: 100ms, 250ms, 500ms, 1s, 2.5s, 5s, 10s, 30s, 60s
  - Operations: "complete", "stream"
- **`ai_request_total`** (Counter): Total AI requests with status (success/error)
- **`ai_token_usage_total`** (Counter): Token consumption by provider, model, type (prompt/completion/total)
- **`ai_stream_errors_total`** (Counter): Streaming errors by provider and model
- **`ai_circuit_breaker_events_total`** (Counter): Circuit breaker state transitions (open/closed/half-open)

#### Error & Exception Tracking
- **`errors_total`** (Counter): All application errors by type and severity (error/warning/critical)
- **`error_rate`** (Summary): Error rate metric for analysis
- **`exceptions_unhandled_total`** (Counter): Unhandled exceptions by type

## Integration Points

### 1. Middleware (`app/core/middleware.py`)
- Tracks HTTP request duration and status codes
- Records error metrics for failed requests
- Records unhandled exception counts

```python
record_http_request(method, endpoint, status_code, duration)
record_http_error(method, endpoint, status_code, error_type)
record_unhandled_exception(exception_type)
```

### 2. API Endpoint (`app/main.py`)
- Added `/metrics` endpoint (GET) returning Prometheus text format
- Available at `http://localhost:8000/metrics` (or configured port)
- Exposed for Prometheus scraping

```
GET /metrics → text/plain (Prometheus format)
```

### 3. AI Service (`app/services/ai_service.py`)
- Tracks request latency and status for both OpenAI and Ollama providers
- Records token usage (prompt, completion, total) for OpenAI
- Tracks streaming errors and circuit breaker events
- Latency includes full round-trip time and error handling

```python
record_ai_request(provider, model, operation, duration, status)
record_ai_token_usage(provider, model, token_type, count)
record_ai_stream_error(provider, model)
record_ai_circuit_breaker_event(provider, state)
```

### 4. Queue/Stream Service (`app/services/stream_service.py`)
- Tracks message publishing (inbound, outbound, requeue)
- Tracks message reads and stale message claims
- Records dead-letter queue movements with reason
- Reports queue sizes and consumer lag at metrics endpoint

```python
record_queue_message_published(stream, direction)
record_queue_message_read(stream, count)
record_queue_message_claimed(stream, count)
record_queue_message_dlq(stream, reason)
record_queue_metrics(stream, size, consumer_lag)
```

### 5. WebSocket Handler (`app/api/websocket.py`)
- Tracks connection establishment and disconnection
- Records message sizes and directions
- Categorizes WebSocket errors (json_decode, timeout, injection, etc.)
- Correlates metrics with structured logging

```python
record_websocket_connect(status)
record_websocket_disconnect()
record_websocket_message(direction, size_bytes)
record_websocket_error(error_type)
```

### 6. Global Exception Handler (`app/main.py`)
- Captures unhandled exceptions from all endpoints
- Records exception type for later analysis
- Correlates with structured logging via `APILogger.log_exception()`

## Monitoring Workflow

### Prometheus Scraping
1. **Configuration**: Configure Prometheus to scrape `http://localhost:8000/metrics` (see `prometheus.yml` example below)
2. **Interval**: Recommend scrape interval of 30-60 seconds
3. **Labels**: All metrics include relevant labels (method, endpoint, provider, stream, etc.)

### Example `prometheus.yml` Configuration
```yaml
global:
  scrape_interval: 30s
  evaluation_interval: 30s

scrape_configs:
  - job_name: 'ai_chat_backend'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
```

### Prometheus Queries (Examples)
```promql
# Request latency (p95)
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate percentage
rate(http_error_total[5m]) / rate(http_request_total[5m]) * 100

# Active WebSocket connections
websocket_connections_active

# AI provider latency (p99)
histogram_quantile(0.99, rate(ai_request_duration_seconds_bucket{operation="complete"}[5m]))

# Queue depth
queue_size_messages

# Token usage rate
rate(ai_token_usage_total[1m])
```

## Correlation with Structured Logging

Metrics are emitted alongside structured JSON logs via `APILogger`:
- Request IDs propagated via context vars for distributed tracing
- User IDs and session IDs included in log context
- Errors tracked in both logs (detailed) and metrics (aggregated)
- Circuit breaker state changes logged and metricated

## Utilities & Decorators

### Available Decorators
```python
@track_request_latency  # For async/sync functions
@track_queue_operation(stream_name, operation)  # For queue ops
@track_ai_operation(provider, model, operation)  # For AI calls
```

## Performance Considerations

- **Low Overhead**: Prometheus client uses efficient in-memory data structures
- **Custom Registry**: Separate registry prevents conflicts with other instrumentation
- **Histogram Buckets**: Tuned for each operation type (requests ~ms, AI ~seconds, etc.)
- **Gauge Updates**: Called periodically at metrics snapshot time, not per-operation

## Future Enhancements

1. **Distributed Tracing**: Add OpenTelemetry instrumentation for trace correlation
2. **Custom Dashboards**: Pre-built Grafana dashboards for key metrics
3. **Alerting Rules**: Define alert thresholds for error rates, latency SLOs
4. **Metric Retention**: Configure Prometheus retention policy (default 15 days)
5. **Alert Manager**: Route alerts to Slack, PagerDuty, etc.
6. **SLO Tracking**: Define and track SLOs based on latency and error rate targets

## Files Modified

- `app/core/monitoring.py` - NEW: Central metrics module
- `app/core/middleware.py` - Updated: HTTP metrics recording
- `app/main.py` - Updated: /metrics endpoint, exception handler
- `app/services/ai_service.py` - Updated: AI provider metrics
- `app/services/stream_service.py` - Updated: Queue metrics
- `app/api/websocket.py` - Updated: WebSocket metrics and error tracking

## Verification

All files compiled successfully via `py_compile`:
```
✓ app/core/monitoring.py
✓ app/core/middleware.py
✓ app/main.py
✓ app/services/ai_service.py
✓ app/services/stream_service.py
✓ app/api/websocket.py
```

## Next Steps

1. Deploy and run application
2. Configure Prometheus scraping
3. Validate metrics at `/metrics` endpoint
4. Set up Grafana dashboards
5. Configure alerting rules based on SLOs
6. Monitor queue depths and AI provider latencies
