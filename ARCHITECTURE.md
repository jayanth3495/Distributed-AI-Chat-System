# System Architecture

Production-grade architecture for the AI Chat Backend with distributed components, scalability, and monitoring.

## Architecture Overview

```mermaid
graph TB
    subgraph "Client Layer"
        web["🌐 Web Client"]
        mobile["📱 Mobile Client"]
        sdk["🔌 SDK Client"]
    end

    subgraph "Edge & Load Balancing"
        cdn["🌍 CDN"]
        lb["⚖️ Load Balancer<br/>nginx/AWS ALB"]
    end

    subgraph "API Gateway & Security"
        waf["🛡️ WAF/DDoS Protection"]
        apigw["🔐 API Gateway"]
        auth["🔑 Auth Service"]
    end

    subgraph "Application Layer"
        be1["🚀 FastAPI Backend #1"]
        be2["🚀 FastAPI Backend #2"]
        be3["🚀 FastAPI Backend #3"]
        ws["📡 WebSocket Handler"]
    end

    subgraph "Cache & Message Queue"
        redis["⚡ Redis Cluster<br/>Cache & Session"]
        streams["📊 Redis Streams<br/>Message Queue"]
        pubsub["📢 Redis Pub/Sub<br/>Real-time Events"]
    end

    subgraph "Data Processing"
        worker1["🤖 AI Worker #1"]
        worker2["🤖 AI Worker #2"]
        worker3["🤖 AI Worker #3"]
    end

    subgraph "AI Providers"
        openai["🧠 OpenAI API"]
        ollama["🏠 Ollama Local"]
    end

    subgraph "Data Layer"
        primary["💾 PostgreSQL Primary"]
        replica["💾 PostgreSQL Replica"]
        backup["💾 PostgreSQL Backup"]
    end

    subgraph "Monitoring & Observability"
        prom["📈 Prometheus"]
        grafana["📊 Grafana"]
        logs["📝 Log Aggregation<br/>ELK/Datadog"]
        jaeger["🔍 Jaeger Tracing"]
        alerts["🚨 Alert Manager"]
    end

    subgraph "Storage & External"
        s3["🗄️ S3 Storage"]
        vault["🔐 Secret Vault"]
    end

    %% Client connections
    web --> cdn
    mobile --> cdn
    sdk --> cdn
    cdn --> lb

    %% Load balancing
    lb --> waf
    waf --> apigw
    apigw --> auth

    %% API routing
    auth --> be1
    auth --> be2
    auth --> be3

    %% WebSocket
    auth --> ws
    ws --> pubsub

    %% Backend to cache/queue
    be1 --> redis
    be2 --> redis
    be3 --> redis

    be1 --> streams
    be2 --> streams
    be3 --> streams

    be1 --> pubsub
    be2 --> pubsub
    be3 --> pubsub

    %% Backend to database
    be1 --> primary
    be2 --> primary
    be3 --> primary
    primary --> replica

    %% Queue to workers
    streams --> worker1
    streams --> worker2
    streams --> worker3

    %% Workers to AI providers
    worker1 --> openai
    worker1 --> ollama
    worker2 --> openai
    worker2 --> ollama
    worker3 --> openai
    worker3 --> ollama

    %% Workers to database
    worker1 --> primary
    worker2 --> primary
    worker3 --> primary

    %% Workers to cache
    worker1 --> redis
    worker2 --> redis
    worker3 --> redis

    %% External services
    be1 --> vault
    be2 --> vault
    be3 --> vault
    be1 --> s3
    be2 --> s3
    be3 --> s3

    %% Database backup
    primary --> backup

    %% Monitoring connections
    be1 -.-> prom
    be2 -.-> prom
    be3 -.-> prom
    worker1 -.-> prom
    worker2 -.-> prom
    worker3 -.-> prom
    redis -.-> prom
    primary -.-> prom
    streams -.-> prom

    prom --> grafana
    prom --> alerts
    prom --> jaeger

    be1 -.-> logs
    be2 -.-> logs
    be3 -.-> logs
    worker1 -.-> logs
    worker2 -.-> logs
    worker3 -.-> logs

    logs --> grafana
    logs --> alerts
    alerts -.->|notifications| ops["👨‍💼 Operations Team"]

    style web fill:#4A90E2
    style mobile fill:#4A90E2
    style sdk fill:#4A90E2
    style cdn fill:#50C878
    style lb fill:#FFB84D
    style waf fill:#E84855
    style apigw fill:#E84855
    style auth fill:#E84855
    style be1 fill:#6C5CE7
    style be2 fill:#6C5CE7
    style be3 fill:#6C5CE7
    style ws fill:#6C5CE7
    style redis fill:#FF6B6B
    style streams fill:#FF6B6B
    style pubsub fill:#FF6B6B
    style worker1 fill:#A29BFE
    style worker2 fill:#A29BFE
    style worker3 fill:#A29BFE
    style openai fill:#00D9FF
    style ollama fill:#00D9FF
    style primary fill:#1ABC9C
    style replica fill:#1ABC9C
    style backup fill:#1ABC9C
    style prom fill:#FFA500
    style grafana fill:#FFA500
    style logs fill:#FFA500
    style jaeger fill:#FFA500
    style alerts fill:#E74C3C
    style s3 fill:#FF9500
    style vault fill:#9B59B6
```

## Component Descriptions

### Client Layer
- **Web Client**: Browser-based user interface with React/Vue
- **Mobile Client**: Native mobile applications (iOS/Android)
- **SDK Client**: Third-party integrations using Python/Node.js SDK

### Edge & Load Balancing
- **CDN**: Content delivery network for static assets (Cloudflare/AWS CloudFront)
- **Load Balancer**: Distributes traffic across multiple backend instances
  - Primary: AWS ALB or nginx
  - Sticky sessions for WebSocket connections
  - SSL/TLS termination

### API Gateway & Security
- **WAF/DDoS Protection**: Web Application Firewall
  - AWS Shield/Cloudflare
  - Rate limiting and IP filtering
- **API Gateway**: Request routing and validation
  - Request logging and audit
  - API versioning
- **Auth Service**: Authentication and authorization
  - JWT token validation
  - User session management
  - Role-based access control

### Application Layer
- **FastAPI Backend**: Multiple instances (3+ in production)
  - REST API endpoints (/api/*)
  - Health checks and metrics
  - Request validation and serialization
  - Database connection pooling
- **WebSocket Handler**: Real-time communication
  - Active connection management
  - Message broadcasting
  - Presence tracking

### Cache & Message Queue
- **Redis Cluster**: High-availability cache
  - Session storage
  - Rate limit counters
  - User presence data
  - Cache for frequently accessed data
- **Redis Streams**: Distributed message queue
  - Inbound message stream: User messages to AI
  - Outbound message stream: AI responses to users
  - Consumer groups for worker coordination
  - Dead letter queue for failed messages
- **Redis Pub/Sub**: Real-time event broadcasting
  - WebSocket notifications
  - Presence updates
  - System events

### Data Processing
- **AI Workers**: Multiple worker instances (3+ in production)
  - Process messages from Redis Streams
  - Call AI providers (OpenAI/Ollama)
  - Generate responses
  - Handle retries and failures
  - Store results in database

### AI Providers
- **OpenAI API**: Cloud-based LLM
  - GPT-4, GPT-3.5-turbo models
  - Streaming responses
  - Token usage tracking
- **Ollama Local**: On-premise LLM
  - Privacy-focused alternative
  - Local model deployment
  - No API key required
  - Fallback option

### Data Layer
- **PostgreSQL Primary**: Main relational database
  - User data (accounts, profiles)
  - Session data (conversations)
  - Message history
  - Metadata and configuration
- **PostgreSQL Replica**: Read replica for scaling
  - Analytical queries
  - Reporting
  - Offload read traffic
- **PostgreSQL Backup**: Continuous backup
  - Point-in-time recovery
  - Disaster recovery
  - Daily snapshots

### Monitoring & Observability
- **Prometheus**: Metrics collection
  - HTTP request duration and errors
  - WebSocket connections and messages
  - Queue depth and lag
  - AI provider latency and tokens
  - Database connection pools
  - Cache hit rates
- **Grafana**: Visualization dashboards
  - Real-time metrics display
  - Performance trends
  - Alert visualization
- **Log Aggregation**: Centralized logging
  - ELK Stack (Elasticsearch, Logstash, Kibana)
  - Datadog, New Relic, or Splunk
  - Structured JSON logs
  - Log retention policies
- **Jaeger**: Distributed tracing
  - Request flow tracking
  - Service dependencies
  - Performance bottleneck identification
- **Alert Manager**: Alert routing and notifications
  - Slack, PagerDuty, email
  - Alert escalation
  - On-call schedules

### Storage & External Services
- **S3 Storage**: Object storage
  - User file uploads
  - Chat history exports
  - Backup storage
- **Secret Vault**: Credential management
  - API keys (OpenAI, external services)
  - Database credentials
  - Encryption keys
  - AWS Secrets Manager or HashiCorp Vault

## Data Flow

### 1. User Message Flow
```
Web Client
    ↓
Load Balancer
    ↓
FastAPI Backend (REST or WebSocket)
    ↓
Redis Streams (inbound queue)
    ↓
AI Worker
    ↓
OpenAI/Ollama API
    ↓
PostgreSQL (store response)
    ↓
Redis Streams (outbound queue)
    ↓
WebSocket → Web Client
```

### 2. Real-time Communication Flow
```
Web Client 1
    ↓ (WebSocket)
API Backend
    ↓
Redis Pub/Sub
    ↓
API Backend
    ↓ (WebSocket)
Web Client 2
```

### 3. Monitoring Flow
```
All Services
    ↓ (metrics/logs)
Prometheus + Logs Aggregator
    ↓
Grafana Dashboards
    ↓
Alert Manager
    ↓
Operations Team
```

## Scaling Strategy

### Horizontal Scaling
1. **FastAPI Backends**: Add more instances behind load balancer
   - Stateless design enables easy scaling
   - Auto-scaling based on CPU/Memory
   - Health checks for automatic recovery

2. **AI Workers**: Add more consumer instances
   - Consumer group distributes messages
   - Horizontal scaling for throughput
   - Load balancing via Redis Streams

3. **Redis Cluster**: Sharding across multiple nodes
   - Data distribution
   - High availability with replication
   - Sentinel for automatic failover

### Vertical Scaling
1. Increase instance resources (CPU, RAM)
2. Optimize database indices and queries
3. Tune connection pools and timeouts

### Database Scaling
1. **Read Scaling**: Multiple replicas
2. **Write Scaling**: Sharding by user ID or tenant
3. **Archive**: Move old data to separate storage

## Deployment Environments

### Development
- Single FastAPI instance
- Single Redis instance
- Single PostgreSQL instance (SQLite for local)
- Local Ollama or OpenAI API

### Staging
- 2 FastAPI instances
- Redis cluster (2 nodes)
- PostgreSQL with replica
- Real OpenAI API with test keys

### Production
- 3+ FastAPI instances
- Redis cluster (3+ nodes)
- PostgreSQL primary + 2+ replicas + backup
- Multiple AI worker instances
- Full monitoring and logging
- CDN and WAF enabled
- Load balancer with health checks

## High Availability & Disaster Recovery

### Redundancy
- Load balancer failover
- Multiple backend instances
- Redis cluster replication
- PostgreSQL replication and backup
- Multi-zone deployment

### Failover Strategies
1. **Backend Failure**: Load balancer routes to healthy instances
2. **Redis Failure**: Automatic failover via Sentinel
3. **Database Failure**: Promote replica to primary
4. **Worker Failure**: Message reclaimed by other consumers

### Backup & Recovery
- Automated PostgreSQL backups (daily + hourly)
- Point-in-time recovery capability
- Cross-region backup replication
- Recovery time objective (RTO): < 1 hour
- Recovery point objective (RPO): < 15 minutes

## Security Layers

### Network Security
1. **DDoS Protection**: WAF and CDN
2. **SSL/TLS**: Encrypted communication
3. **VPN/VPC**: Private network isolation
4. **Security Groups**: Firewall rules

### Application Security
1. **Authentication**: JWT tokens with expiration
2. **Authorization**: Role-based access control
3. **Input Validation**: Request sanitization
4. **Rate Limiting**: Prevent abuse

### Data Security
1. **Encryption**: At-rest and in-transit
2. **Secret Management**: Vault for credentials
3. **Database**: User isolation, row-level security
4. **Backup**: Encrypted backups, separate storage

### Compliance
1. **Audit Logging**: All actions logged
2. **Data Retention**: Configurable retention policies
3. **Access Control**: Least privilege principle
4. **Vulnerability Scanning**: Regular security audits

## Performance Metrics

### Target SLOs
- **Availability**: 99.9% (4 nines)
- **Latency**: < 200ms p95 for API requests
- **AI Response Time**: < 5s p95
- **WebSocket Latency**: < 100ms p95
- **Error Rate**: < 0.1%

### Monitoring Dashboards
1. **System Health**: CPU, Memory, Disk
2. **API Performance**: Request duration, error rates
3. **Queue Metrics**: Size, lag, throughput
4. **AI Metrics**: Latency, tokens, provider status
5. **Database**: Connections, query time, replication lag
6. **Cost**: Requests, AI tokens, storage usage

## Cost Optimization

### Infrastructure
- Right-sizing instances (t3, t4g)
- Reserved instances for predictable workloads
- Spot instances for workers (with fallback)
- Auto-scaling to match demand

### AI Providers
- Batching requests
- Token optimization
- Rate limiting by user tier
- Caching responses when possible

### Storage
- Tiered storage (hot/warm/cold)
- S3 Intelligent Tiering
- Compression and deduplication
- Archive old data

## Disaster Recovery Plan

### RTO by Component
- Backend services: 5-10 minutes
- Redis cache: Rebuild automatically
- PostgreSQL: 30-60 minutes (failover faster)
- AI services: Graceful degradation

### Backup Frequency
- Database: Hourly snapshots + daily full backup
- Configuration: Version controlled (Git)
- Secrets: Encrypted vault with backup
- Logs: Retention based on retention policy

### Testing
- Monthly failover drills
- Quarterly full recovery tests
- Annual disaster recovery exercises
- Chaos engineering for resilience

---

**Architecture Type**: Microservices with distributed queue
**Scalability**: Horizontal scaling for all components
**Availability**: Multi-zone, multi-region capable
**Monitoring**: Full observability with metrics, logs, and traces
**Security**: Defense in depth with multiple security layers
