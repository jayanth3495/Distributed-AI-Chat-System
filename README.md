# Distributed AI Chat System

[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009485.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776ab.svg?style=flat&logo=python)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg?style=flat&logo=postgresql)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D.svg?style=flat&logo=redis)](https://redis.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg?style=flat&logo=docker)](https://docs.docker.com/compose/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A production-ready, distributed AI chat system with real-time WebSocket communication, scalable queue architecture, and comprehensive monitoring. Designed for high availability, fault tolerance, and horizontal scalability.

## 📑 Table of Contents

- [Project Overview](#-project-overview)
- [Architecture](#-architecture)
- [Features](#-features)
- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Docker Setup](#-docker-setup)
- [API Documentation](#-api-documentation)
- [Scalability Strategy](#-scalability-strategy)
- [Fault Tolerance](#-fault-tolerance)
- [Monitoring & Observability](#-monitoring--observability)
- [Configuration](#-configuration)
- [Testing](#-testing)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [Future Enhancements](#-future-enhancements)

---

## 🎯 Project Overview

The Distributed AI Chat System is an enterprise-grade backend service that enables real-time conversations with AI models (OpenAI and Ollama). The system is built with scalability, fault tolerance, and comprehensive observability as first-class requirements.

### Key Highlights

- **Real-time Communication:** WebSocket support for instant message delivery and response streaming
- **AI Integration:** Support for both OpenAI API and self-hosted Ollama instances
- **Distributed Architecture:** Redis Streams-based message queue for handling high-volume conversations
- **Session Recovery:** Automatic recovery mechanism for dropped connections without message loss
- **Enterprise Security:** JWT authentication, rate limiting, input validation, and prompt injection protection
- **Production-Ready Monitoring:** Structured logging (JSON), Prometheus metrics, and distributed tracing support

### Use Cases

- Customer support chatbots with AI assistance
- Interactive learning platforms with AI tutoring
- Internal knowledge assistants
- Real-time collaborative chat applications
- Multi-user AI interaction platforms

---

## 🏗️ Architecture

### System Architecture

The system follows a microservices-inspired distributed architecture with clear separation of concerns:

```
┌─────────────┐
│   Clients   │ (Web, Mobile, SDK)
└──────┬──────┘
       │
       ▼
┌─────────────────────────┐
│  Load Balancer / CDN    │ (nginx / AWS ALB)
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│   API Gateway / Security Layer  │ (Rate Limiting, Auth)
└──────┬──────────────────────────┘
       │
       ▼
┌────────────────────────────────────────────┐
│        FastAPI Backend (Replicas)          │
│  ┌──────────────────────────────────────┐  │
│  │  REST API    │  WebSocket Handler   │  │
│  │  Auth Logic  │  Session Management  │  │
│  └──────────────────────────────────────┘  │
└────────────┬─────────────────────────────┬─┘
             │                             │
             ▼                             ▼
       ┌──────────────┐            ┌─────────────────┐
       │ PostgreSQL   │            │ Redis Cluster   │
       │ (Primary)    │            │ (Streams, Cache)│
       └──────┬───────┘            └────────┬────────┘
              │                             │
    ┌─────────┴──────────┐      ┌──────────┴──────────┐
    ▼                    ▼      ▼                     ▼
┌────────┐         ┌──────────┐ ┌─────────┐      ┌─────────┐
│Replicas│         │ Inbound  │ │ Outbound│      │ Pub/Sub │
│(Read)  │         │ Streams  │ │ Streams │      │ Channel │
└────────┘         └─────┬────┘ └────┬────┘      └────┬────┘
                         │           │                │
                         ▼           ▼                │
                    ┌──────────────────────┐          │
                    │  AI Worker Pool      │          │
                    │ (Async Queue Handler)│          │
                    └──────────┬───────────┘          │
                               │                       │
                ┌──────────────┴──────────────┐        │
                ▼                             ▼        │
         ┌──────────────┐            ┌──────────────┐ │
         │ OpenAI API   │            │ Ollama API   │ │
         │(Cloud Model) │            │(Self-hosted) │ │
         └──────────────┘            └──────────────┘ │
                                                      │
                    ┌─────────────────────────────────┘
                    │
                    ▼
            ┌──────────────────┐
            │ WebSocket Pub/Sub │
            │ (Real-time Output)│
            └──────────────────┘
```

### Component Responsibilities

| Component | Role | Scaling |
|-----------|------|---------|
| **FastAPI Backend** | HTTP/REST endpoints, WebSocket gateway, session management | Horizontal (stateless) |
| **PostgreSQL** | User data, session history, message storage | Vertical + Read Replicas |
| **Redis Streams** | Distributed message queue, consumer groups | Horizontal (cluster) |
| **AI Workers** | Long-running AI model calls, streaming responses | Horizontal (async queue) |
| **Monitoring Stack** | Prometheus, logs, traces | Horizontal (separate infra) |

### Data Flow

1. **User Message Flow:**
   - Client → WebSocket → Backend → Validate/Sanitize → Redis Inbound Stream
   - AI Worker → Consume Inbound Stream → Call AI Provider → Response to Outbound Stream
   - Redis Outbound Stream → WebSocket → Client

2. **Session Recovery Flow:**
   - Client reconnects → Request recovery flag → Backend queries last seen ID
   - Fetch messages from last ID forward → Send history snapshot
   - Stream new messages as they arrive

---

## ✨ Features

### Core Features

- ✅ **User Authentication**
  - JWT-based access tokens with configurable expiration
  - Refresh token mechanism for long-lived sessions
  - Secure password hashing (bcrypt)
  - Rate limiting on auth endpoints

- ✅ **Chat Management**
  - Create/read/update/delete chat sessions
  - Multi-session support per user
  - Message history with pagination
  - Session recovery after disconnection

- ✅ **Real-time Communication**
  - WebSocket endpoint with authentication
  - Binary and text message support
  - Connection health monitoring (heartbeat)
  - Automatic reconnection with message recovery

- ✅ **AI Integration**
  - OpenAI API support (GPT-3.5, GPT-4)
  - Ollama self-hosted model support
  - Streaming responses with token counting
  - Fallback mechanism between providers

- ✅ **Security**
  - Prompt injection detection and prevention
  - Input validation and sanitization
  - CORS configuration
  - Security headers (CSP, HSTS, X-Frame-Options)
  - Rate limiting (per-user, per-IP)

- ✅ **Observability**
  - Structured JSON logging (correlation IDs)
  - Prometheus metrics (40+ metrics)
  - Request/response tracing
  - Error aggregation and alerts

### Enterprise Features

- ✅ **High Availability**
  - Multi-instance deployment support
  - Session affinity with sticky sessions
  - Redis Sentinel support for failover
  - Database read replicas

- ✅ **Fault Tolerance**
  - Automatic message queue dead-letter handling
  - Circuit breaker pattern for AI provider calls
  - Graceful degradation on service failures
  - Async task retry mechanism with exponential backoff

- ✅ **Performance**
  - Response caching (Redis)
  - Connection pooling (database, cache)
  - Async/await throughout (no blocking I/O)
  - Message batching in queue processing

- ✅ **Scalability**
  - Horizontal scaling for stateless services
  - Database query optimization and indexing
  - Redis cluster support for caching/queuing
  - Load balancing ready

---

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose (or Python 3.11+, PostgreSQL 15, Redis 7)
- 4GB RAM minimum
- 10GB disk space for database

### 30-Second Startup

```bash
# Clone repository
git clone <repository-url>
cd ai-chat-system

# Start all services
docker compose up --build

# Wait for services to initialize (30-60 seconds)
# Services ready when you see: "Application startup complete"
```

The system will be available at:
- **API:** http://localhost:8000
- **WebSocket:** ws://localhost:8000/ws
- **Documentation:** http://localhost:8000/docs
- **Metrics:** http://localhost:8000/metrics

### Verify Installation

```bash
# Health check
curl http://localhost:8000/api/health/live

# API documentation
open http://localhost:8000/docs
```

---

## 📦 Installation

### Prerequisites

- **Python 3.11+**
- **PostgreSQL 15+**
- **Redis 7+**
- **pip or poetry** for dependency management

### Local Setup (Development)

#### 1. Clone Repository

```bash
git clone <repository-url>
cd ai-chat-system
```

#### 2. Create Virtual Environment

```bash
# macOS/Linux
python3.11 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

#### 4. Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit .env with your settings
# - Set DATABASE_URL for PostgreSQL
# - Set REDIS_URL for Redis
# - Set AI provider API keys (OPENAI_API_KEY or OLLAMA_BASE_URL)
# - Set JWT secret (JWT_SECRET_KEY)
```

#### 5. Initialize Database

```bash
# Run migrations
alembic upgrade head

# Or manually run init script
psql -U postgres -f scripts/init-db.sql
```

#### 6. Start Services

```bash
# Start Redis (if not running)
redis-server

# Start PostgreSQL (if not running)
# (On macOS: brew services start postgresql)

# Start backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start AI worker (in separate terminal)
python -m app.worker.main
```

### Verify Installation

```bash
# Check API health
curl http://localhost:8000/api/health/live

# Access API documentation
# Open http://localhost:8000/docs in browser
```

---

## 🐳 Docker Setup

### Quick Start with Docker Compose

#### 1. Prerequisites

- Docker 20.10+
- Docker Compose 1.29+
- 4GB RAM available

#### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration (optional)
# vim .env
```

#### 3. Start Services

```bash
# Build and start all services
docker compose up --build

# Run in background
docker compose up -d --build

# View logs
docker compose logs -f

# View specific service logs
docker compose logs -f backend
docker compose logs -f ai-worker
```

#### 4. Services

| Service | Port | Status |
|---------|------|--------|
| **PostgreSQL** | 5432 | Internal only |
| **Redis** | 6379 | Internal only |
| **Backend** | 8000 | http://localhost:8000 |
| **AI Worker** | N/A | Background task |

#### 5. Stop Services

```bash
# Stop without removing containers
docker compose stop

# Stop and remove containers/networks
docker compose down

# Remove volumes (WARNING: deletes data)
docker compose down -v
```

### Docker Compose Configuration

**Services included:**
- PostgreSQL 15 (database)
- Redis 7 (cache/queue)
- FastAPI Backend (API server)
- AI Worker (async queue processor)

**Features:**
- Health checks for all services
- Automatic startup order management
- Volume persistence for databases
- Environment variable configuration
- Network isolation (ai-chat-network)

See [DOCKER.md](DOCKER.md) for detailed Docker documentation.

---

## 📚 API Documentation

### Complete API Reference

Full API documentation available at [API_DOCUMENTATION.md](API_DOCUMENTATION.md)

### Quick API Overview

#### Authentication

```bash
# Register user
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!",
    "full_name": "John Doe"
  }'

# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!"
  }'
```

#### Chat Endpoints

```bash
# Get current user
curl -X GET http://localhost:8000/api/chat/me \
  -H "Authorization: Bearer <token>"

# List sessions
curl -X GET http://localhost:8000/api/chat/sessions \
  -H "Authorization: Bearer <token>"

# Create session
curl -X POST http://localhost:8000/api/chat/session \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "My Chat"}'

# Send message
curl -X POST http://localhost:8000/api/chat/message?session_id=<id> \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"content": "What is AI?"}'
```

#### WebSocket

```javascript
// Connect to WebSocket
const token = "YOUR_JWT_TOKEN";
const sessionId = "YOUR_SESSION_ID";
const ws = new WebSocket(
  `ws://localhost:8000/ws?token=${token}&session_id=${sessionId}`
);

// Send message
ws.send(JSON.stringify({
  type: "message",
  content: "Hello AI!",
  session_id: sessionId
}));

// Receive messages
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log("Response:", message);
};
```

### Interactive Documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **OpenAPI Schema:** http://localhost:8000/openapi.json

---

## 📈 Scalability Strategy

### Horizontal Scaling

#### FastAPI Backend

**Stateless Design** - Each backend instance is independent with no session affinity requirement:

```yaml
# Example Kubernetes deployment
replicas: 3  # Start with 3, auto-scale to 10+
resources:
  requests:
    cpu: 250m
    memory: 512Mi
  limits:
    cpu: 500m
    memory: 1Gi
```

**Load Balancing Strategy:**
- Round-robin across instances
- Session affinity disabled (stateless)
- Connection draining on shutdown (30s grace period)
- Health check: `/api/health/ready` (10s interval)

#### AI Worker Pool

**Queue-based Scaling** - Process messages asynchronously:

```yaml
# Kubernetes deployment
replicas: 5  # One worker per 20 concurrent users
# Auto-scale based on queue depth (Redis Streams lag)
target_lag: 100  # messages
max_replicas: 50
```

**Message Processing:**
- Batched consumption (50 messages/batch)
- Parallel processing (asyncio)
- Dead-letter queue for failures
- Exponential backoff retry (1s → 32s)

#### PostgreSQL Scaling

**Read Scaling:**
```sql
-- Primary (write)
POSTGRES_MAIN=postgresql://user:pass@postgres-primary:5432/db

-- Replicas (read)
POSTGRES_REPLICA_1=postgresql://user:pass@postgres-replica-1:5432/db
POSTGRES_REPLICA_2=postgresql://user:pass@postgres-replica-2:5432/db
```

**Write Scaling:**
- Implement read-write splitting at application level
- Use connection pooling (PgBouncer): 100 connections/pool
- Vertical scaling first, then sharding if needed

#### Redis Scaling

**Cache Tier:**
- Redis Cluster with 6 nodes (3 primary + 3 replica)
- Automatic failover with Sentinel
- Consistent hashing for key distribution

**Queue Tier (Redis Streams):**
- Separate Redis instance or cluster
- Consumer groups for parallel processing
- Dead-letter queue stream for failed messages

### Capacity Planning

**Baseline Configuration (M5.large equivalent):**
- 2 vCPU, 8GB RAM
- Supports: ~500 concurrent users, ~50 req/s

**Scaling Formula:**
```
Backends = ceil(concurrent_users / 250)
Workers = ceil(concurrent_users / 100)
Memory = backends * 1GB + workers * 2GB + infra * 4GB
```

### Performance Optimization

**Application Level:**
- Connection pooling (SQLAlchemy + asyncpg)
- Redis caching for frequently accessed data
- Message compression (gzip for large payloads)
- Query optimization (indexes, eager loading)

**Infrastructure Level:**
- CDN for static assets
- API gateway for request deduplication
- Load balancer connection pooling
- Rate limiting at edge

**Monitoring Scaling:**
```bash
# Watch queue depth
redis-cli XINFO STREAM inbound_messages

# Monitor worker lag
redis-cli XINFO GROUPS inbound_messages

# Check connection pools
psql -c "SELECT datname, usename, count(*) FROM pg_stat_activity GROUP BY datname, usename;"
```

---

## 🛡️ Fault Tolerance

### Failure Scenarios & Mitigation

#### 1. Database Failures

| Failure | Impact | Mitigation |
|---------|--------|-----------|
| Connection pool exhaustion | New requests blocked | Connection timeout + auto-recovery |
| Primary failure | All writes fail | Automatic failover to replica (5-30s) |
| Slow queries | Cascading timeouts | Query timeout (30s), indexing, connection limits |

**Implementation:**
```python
# Database connection resilience
DB_POOL_SIZE = 20
DB_MAX_OVERFLOW = 10
DB_POOL_TIMEOUT = 30
DB_POOL_RECYCLE = 3600  # Reconnect every hour
```

#### 2. Redis Failures

| Failure | Impact | Mitigation |
|---------|--------|-----------|
| Cache miss | Increased latency | Fallback to database, cache warming |
| Streams unavailable | Message loss | Dead-letter queue, persistence |
| Connection loss | Message queue blocked | Automatic reconnection, backoff |

**Implementation:**
```python
# Circuit breaker for Redis
CIRCUIT_BREAKER_FAILURE_THRESHOLD = 5
CIRCUIT_BREAKER_RECOVERY_TIMEOUT = 60  # seconds
CIRCUIT_BREAKER_EXPECTED_EXCEPTION = redis.ConnectionError
```

#### 3. AI Provider Failures

| Failure | Impact | Mitigation |
|---------|--------|-----------|
| API timeout | Slow responses | Timeout (30s), retry with backoff |
| Rate limit exceeded | Rejected requests | Queue prioritization, fallback model |
| Service unavailable | No responses | Fallback to Ollama, offline mode |

**Implementation:**
```python
# AI request resilience
AI_REQUEST_TIMEOUT = 30  # seconds
AI_RETRY_ATTEMPTS = 3
AI_RETRY_BACKOFF = 2  # exponential
AI_FALLBACK_PROVIDER = "ollama"  # if OpenAI fails
```

#### 4. WebSocket Disconnections

| Failure | Impact | Mitigation |
|---------|--------|-----------|
| Network timeout | Lost connection | Auto-reconnect with last_id parameter |
| Missed messages | Message loss | Message recovery from Redis Streams |
| Session expired | Re-authentication required | Graceful disconnect + token refresh flow |

**Implementation:**
```javascript
// WebSocket resilience (client-side)
const reconnectStrategy = {
  maxRetries: 10,
  initialDelay: 1000,
  maxDelay: 30000,
  backoffMultiplier: 1.5
};
```

### Health Checks

**Application Health Endpoints:**
```bash
# Liveness (is process alive?)
GET /api/health/live
Response: {"status": "ok"}

# Readiness (ready to serve traffic?)
GET /api/health/ready
Response: {"status": "ok"}
```

**Dependency Health Checks:**
```python
# Checked by readiness probe
- Database connectivity (query timeout)
- Redis connectivity (ping)
- Disk space (< 90% triggers alert)
- Memory usage (< 95% triggers warning)
```

### Data Persistence & Recovery

**Message Durability:**
```
User Message → Redis Inbound Stream (persistent) → 
  AI Worker → Redis Outbound Stream (persistent) → 
    WebSocket delivery (at-least-once semantics)
```

**Session Recovery:**
- Last processed message ID tracked in Redis
- Reconnect with `last_id` parameter
- Recover missed messages from Redis Streams

**Database Backups:**
```bash
# Daily automated backups
* 2 * * * * pg_dump $DATABASE_URL > /backups/db-$(date +%Y%m%d).sql

# Point-in-time recovery enabled (wal_level=replica)
# Retention: 7 days (adjustable)
```

---

## 📊 Monitoring & Observability

### Structured Logging

All events logged as structured JSON with correlation IDs:

```json
{
  "timestamp": "2026-06-03T10:30:45.123456",
  "level": "INFO",
  "logger": "api",
  "message": "HTTP response sent",
  "http_method": "POST",
  "http_path": "/api/chat/message",
  "http_status": 200,
  "duration_ms": 45.3,
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "request_id": "req-123456789",
  "component": "api"
}
```

**Log Levels:**
- DEBUG: Development debugging
- INFO: Normal operations
- WARNING: Potential issues
- ERROR: Errors requiring attention
- CRITICAL: System-level failures

### Prometheus Metrics

**40+ metrics** across 5 domains:

```promql
# HTTP Request Metrics
http_requests_total{method="POST",endpoint="/api/chat/message",status="200"}
http_request_duration_seconds{endpoint="/api/chat/message",quantile="0.95"}

# WebSocket Metrics
websocket_connections_total{status="connected"}
websocket_messages_total{direction="inbound"}

# Queue Metrics
queue_messages_published_total{stream="inbound_messages"}
queue_consumer_lag{stream="inbound_messages",group="workers"}

# AI Metrics
ai_request_duration_seconds{provider="openai",status="success"}
ai_tokens_total{provider="openai",type="input"}

# Error Metrics
errors_total{type="api_error",status_code="500"}
errors_rate{window="1m"}
```

**Access Metrics:**
```bash
curl http://localhost:8000/metrics
```

### Dashboards

**Recommended Grafana Dashboards:**
- Request latency distribution
- Error rates by endpoint
- Queue depth and lag
- AI provider performance
- Resource utilization (CPU, memory)
- Database connection pool status

### Alerts

**Key Alert Rules:**

| Alert | Threshold | Action |
|-------|-----------|--------|
| High Error Rate | > 5% | Page on-call engineer |
| Queue Lag | > 1000 messages | Scale workers up |
| DB Connection Pool | > 80% utilized | Investigate slow queries |
| AI Provider Failure | > 3 consecutive | Fallback + notify team |
| Memory Pressure | > 90% | Auto-restart service |

See [MONITORING.md](MONITORING.md) for detailed monitoring setup.

---

## ⚙️ Configuration

### Environment Variables

**Core Configuration:**
```bash
# Application
APP_NAME=AI Chat System
DEBUG=False
LOG_LEVEL=INFO

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost/ai_chat
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Cache & Queue
REDIS_URL=redis://localhost:6379
REDIS_PASSWORD=None
REDIS_DB=0

# JWT Authentication
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=30

# AI Providers
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-3.5-turbo
OLLAMA_BASE_URL=http://localhost:11434

# Security
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
CORS_CREDENTIALS=True
```

See [.env.example](.env.example) for complete configuration reference.

---

## 🧪 Testing

### Test Suite

**192 test cases** covering:
- Authentication & authorization
- API endpoints (CRUD)
- Database operations
- Redis operations
- WebSocket communication
- Queue processing
- Error handling

**Run Tests:**
```bash
# All tests
pytest

# Specific test category
pytest tests/test_auth.py
pytest tests/test_websocket.py

# With coverage report
pytest --cov=app --cov-report=html

# Specific markers
pytest -m "asyncio"
pytest -k "test_login"
```

**Test Configuration:**
```bash
# tests/conftest.py - Fixtures
# pytest.ini - Test settings
# .github/workflows/tests.yml - CI/CD
```

See [TESTING_GUIDE.md](TESTING_GUIDE.md) for testing documentation.

---

## 🔧 Troubleshooting

### Common Issues

#### "Connection refused" on localhost

```bash
# Check services are running
docker compose ps

# View service logs
docker compose logs backend
docker compose logs redis
docker compose logs postgres

# Restart services
docker compose restart
```

#### "Database connection failed"

```bash
# Verify PostgreSQL running
docker compose exec postgres pg_isready

# Check connection string
echo $DATABASE_URL

# Test connection
psql $DATABASE_URL -c "SELECT 1;"
```

#### "Redis connection error"

```bash
# Verify Redis running
docker compose exec redis redis-cli ping
# Should respond: PONG

# Check Redis URL
echo $REDIS_URL

# Monitor Redis operations
docker compose exec redis redis-cli MONITOR
```

#### "Rate limit exceeded"

```bash
# Check rate limit settings in .env
RATE_LIMIT_MESSAGES=20
RATE_LIMIT_MESSAGES_WINDOW=60

# View rate limit headers in response
curl -i http://localhost:8000/api/health/live | grep X-RateLimit
```

#### "WebSocket connection failed"

```bash
# Ensure token is valid
curl -X POST http://localhost:8000/api/auth/login ...

# Check WebSocket endpoint
ws://localhost:8000/ws?token=<token>&session_id=<id>

# Monitor WebSocket in browser DevTools
# Look for connection errors in Console
```

### Performance Troubleshooting

```bash
# Monitor resource usage
docker compose stats

# Check slow queries
docker compose exec postgres \
  psql -U postgres -d ai_chat \
  -c "SELECT * FROM pg_stat_statements WHERE mean_time > 100 ORDER BY mean_time DESC;"

# View Redis memory usage
docker compose exec redis redis-cli INFO memory

# Check queue depth
docker compose exec redis redis-cli XINFO STREAM inbound_messages
```

---

## 🤝 Contributing

### Development Workflow

1. **Fork & Clone**
   ```bash
   git clone <your-fork>
   cd ai-chat-system
   ```

2. **Create Feature Branch**
   ```bash
   git checkout -b feature/your-feature
   ```

3. **Install Development Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Make Changes & Test**
   ```bash
   # Run linters
   black app/ tests/
   flake8 app/ tests/
   mypy app/

   # Run tests
   pytest
   ```

5. **Commit & Push**
   ```bash
   git add .
   git commit -m "feat: description of your change"
   git push origin feature/your-feature
   ```

6. **Create Pull Request**
   - Reference related issues
   - Add test coverage for new features
   - Update documentation

### Code Standards

- **Python Version:** 3.11+
- **Code Style:** PEP 8 (enforced by Black)
- **Type Hints:** Required for all functions
- **Tests:** 80%+ coverage required for new code
- **Documentation:** All public functions documented

---

## 🚀 Future Enhancements

### Planned Features (Roadmap)

#### Phase 2 (Q3 2026)
- [ ] Multi-language support (i18n)
- [ ] File upload & processing support
- [ ] Audio/voice conversation capability
- [ ] Message search and filtering
- [ ] User preferences and settings
- [ ] Team/workspace management

#### Phase 3 (Q4 2026)
- [ ] End-to-end encryption for messages
- [ ] Advanced analytics dashboard
- [ ] Custom AI model support (fine-tuned models)
- [ ] Conversation branching (chat tree)
- [ ] Integration marketplace (Slack, Teams, etc.)
- [ ] API rate limit tiers

#### Phase 4 (2027)
- [ ] Multi-user collaboration features
- [ ] Conversation export (PDF, Markdown)
- [ ] Knowledge base integration
- [ ] Auto-generated documentation from chats
- [ ] Advanced caching strategies (vector databases)
- [ ] Mobile app (iOS/Android)

### Performance Improvements

- [ ] Implement vector caching for semantic search
- [ ] Add response streaming for faster perception
- [ ] Optimize database queries with materialized views
- [ ] Implement distributed caching with consistent hashing
- [ ] Add connection pooling for AI providers

### Infrastructure

- [ ] Helm charts for Kubernetes deployment
- [ ] Terraform modules for AWS/GCP/Azure
- [ ] Multi-region deployment support
- [ ] Advanced backup and disaster recovery
- [ ] GitOps workflow (ArgoCD)

### Security

- [ ] OAuth2/OpenID Connect integration
- [ ] SAML support for enterprise SSO
- [ ] Role-based access control (RBAC) enhancements
- [ ] API key management
- [ ] Audit logging compliance (SOC 2)

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 📞 Support & Contact

### Documentation

- **API Documentation:** [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- **Docker Setup:** [DOCKER.md](DOCKER.md)
- **Monitoring:** [MONITORING.md](MONITORING.md)
- **Testing:** [TESTING_GUIDE.md](TESTING_GUIDE.md)
- **Logging:** [STRUCTURED_LOGGING.md](STRUCTURED_LOGGING.md)

### Getting Help

- **GitHub Issues:** [Report bugs or request features](../../issues)
- **GitHub Discussions:** [Ask questions and discuss ideas](../../discussions)
- **Email:** support@aichat.local

---

## 🙏 Acknowledgments

This project is built on excellent open-source software:
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [SQLAlchemy](https://www.sqlalchemy.org/) - SQL toolkit
- [Pydantic](https://docs.pydantic.dev/) - Data validation
- [Redis](https://redis.io/) - In-memory data store
- [PostgreSQL](https://www.postgresql.org/) - Relational database
- [Prometheus](https://prometheus.io/) - Monitoring
- [Docker](https://www.docker.com/) - Containerization

---

## 📊 Project Statistics

- **Lines of Code:** 5,000+ (core)
- **Test Coverage:** 80%+
- **Test Cases:** 192
- **API Endpoints:** 15+
- **Monitoring Metrics:** 40+
- **Documentation:** 3,000+ lines
- **Docker Images:** 2
- **Supported AI Providers:** 2+

---

**Last Updated:** June 3, 2026

**Version:** 1.0.0

**Status:** Production Ready ✅

---

For the latest updates, visit the [GitHub Repository](../../) or check the [CHANGELOG](CHANGELOG.md).
