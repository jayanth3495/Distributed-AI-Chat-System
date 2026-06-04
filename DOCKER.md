# Docker Setup Guide

Complete Docker configuration for the AI Chat Backend with all services (FastAPI, PostgreSQL, Redis, AI Worker).

## Quick Start

### Prerequisites
- Docker and Docker Compose installed ([Download Docker Desktop](https://www.docker.com/products/docker-desktop))
- 4GB+ RAM available
- Ports 8000, 5432, 6379 available

### Startup Options

**Option 1: Automated Startup Script (Recommended)**

**Linux/macOS:**
```bash
chmod +x scripts/start.sh
./scripts/start.sh --build
```

**Windows:**
```cmd
scripts\start.bat --build
```

**Option 2: Manual Docker Compose**

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your configuration (especially secrets)
# Then start services
docker compose up --build

# Or in detached mode
docker compose up --build -d
```

## Services

### 1. FastAPI Backend (`backend`)
- **Image**: Custom (Dockerfile)
- **Port**: 8000
- **URL**: http://localhost:8000
- **Health Check**: http://localhost:8000/health
- **Metrics**: http://localhost:8000/metrics
- **API Docs**: http://localhost:8000/docs (Swagger UI)

### 2. PostgreSQL (`postgres`)
- **Image**: postgres:15-alpine
- **Port**: 5432
- **Database**: ai_chat
- **User**: postgres
- **Password**: (from .env DB_PASSWORD)
- **Volume**: postgres_data (persistent)

### 3. Redis (`redis`)
- **Image**: redis:7-alpine
- **Port**: 6379
- **Password**: (from .env REDIS_PASSWORD)
- **Volume**: redis_data (persistent)
- **Features**: Append-only file (AOF) for persistence

### 4. AI Worker (`ai-worker`)
- **Image**: Custom (Dockerfile.worker)
- **Purpose**: Process inbound messages and generate AI responses
- **Depends on**: postgres, redis, backend
- **Communication**: Redis Streams

## Configuration

### Environment Variables

Copy `.env.example` to `.env` and customize:

```bash
cp .env.example .env
```

**Critical Variables for Production:**
- `JWT_SECRET` - Generate with: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
- `DB_PASSWORD` - Strong password for PostgreSQL
- `REDIS_PASSWORD` - Strong password for Redis
- `OPENAI_API_KEY` - Your OpenAI API key (if using OpenAI)

See `.env.example` for complete documentation on all variables.

## Common Tasks

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f redis
docker compose logs -f postgres

# Last 100 lines
docker compose logs -n 100 backend
```

### Access Services

```bash
# PostgreSQL CLI
docker compose exec postgres psql -U postgres -d ai_chat

# Redis CLI
docker compose exec redis redis-cli

# Python shell in backend
docker compose exec backend python

# Bash in backend
docker compose exec backend bash
```

### Database Migrations

```bash
# Run pending migrations
docker compose exec backend alembic upgrade head

# Create new migration
docker compose exec backend alembic revision --autogenerate -m "Migration name"

# Show migration history
docker compose exec backend alembic history
```

### Check Service Health

```bash
# Backend health
curl http://localhost:8000/health

# Metrics endpoint
curl http://localhost:8000/metrics

# PostgreSQL
docker compose exec postgres pg_isready

# Redis
docker compose exec redis redis-cli ping
```

### Stop and Cleanup

```bash
# Stop all services (keep data)
docker compose down

# Remove services and volumes (delete data)
docker compose down -v

# Remove unused images
docker image prune
```

### Restart Services

```bash
# Restart all
docker compose restart

# Restart specific service
docker compose restart backend
```

### View Container Status

```bash
# Show all containers
docker compose ps

# Show detailed stats
docker stats

# Show container logs with timestamps
docker compose logs -f --timestamps
```

## Docker Networks

All services communicate through the `ai-chat-network` bridge network:
- Backend → PostgreSQL: `postgres:5432`
- Backend → Redis: `redis:6379`
- Worker → PostgreSQL: `postgres:5432`
- Worker → Redis: `redis:6379`

## Data Persistence

### Volumes

- `postgres_data` - PostgreSQL data directory
- `redis_data` - Redis data directory

**Important**: Volumes persist when containers stop but are deleted with `docker compose down -v`.

### Backup

```bash
# Backup PostgreSQL
docker compose exec postgres pg_dump -U postgres ai_chat > backup.sql

# Restore PostgreSQL
docker compose exec -T postgres psql -U postgres ai_chat < backup.sql

# Backup Redis (RDB format)
docker compose exec redis redis-cli BGSAVE
docker cp $(docker compose ps -q redis):/data/dump.rdb ./redis-backup.rdb
```

## Production Deployment

### Security Checklist

- [ ] Change all default passwords in `.env`
- [ ] Use strong JWT_SECRET (32+ characters)
- [ ] Rotate API keys regularly
- [ ] Enable HTTPS/TLS (use reverse proxy like nginx)
- [ ] Use secrets management (AWS Secrets, HashiCorp Vault)
- [ ] Set `DEBUG=false`
- [ ] Configure resource limits
- [ ] Set up monitoring and alerting

### Production Environment File

Create `.env.production` for production settings:

```bash
cp .env.example .env.production

# Edit with production values:
# - DEBUG=false
# - ENVIRONMENT=production
# - Strong passwords
# - AI API keys
# - Monitoring endpoints
```

### Docker Compose Override

For production, use override file:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

**Example `docker-compose.prod.yml`:**
```yaml
version: '3.9'
services:
  backend:
    restart: always
    environment:
      DEBUG: "false"
    healthcheck:
      retries: 5
```

### Resource Limits

Add to `docker-compose.yml` services:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

### Monitoring Setup

The metrics endpoint at `/metrics` returns Prometheus-formatted metrics:

```bash
# View metrics
curl http://localhost:8000/metrics

# Or set up Prometheus scraping
cat > prometheus.yml <<EOF
global:
  scrape_interval: 30s

scrape_configs:
  - job_name: 'ai-chat-backend'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
EOF
```

## Troubleshooting

### Port Already in Use

```bash
# Find process using port 8000
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Change port in .env
APP_PORT=8001
```

### Container Exit Immediately

```bash
# Check logs
docker compose logs backend

# Common issues:
# - Database not ready: wait for postgres healthcheck
# - Missing environment variables: check .env
# - Port already in use
```

### Cannot Connect to Services

```bash
# Check network
docker network ls
docker network inspect ai-chat-network

# Check service connectivity
docker compose exec backend ping postgres
docker compose exec backend redis-cli -h redis ping
```

### High Memory Usage

```bash
# Check container memory
docker stats

# Reduce buffer pool for PostgreSQL
POSTGRES_INITDB_ARGS="--shared_buffers=256MB"
```

### Slow Startup

```bash
# Increase timeout in docker-compose.yml
healthcheck:
  start_period: 30s  # Increase from default

# Check logs
docker compose logs -f postgres
docker compose logs -f backend
```

## Development Workflow

### Local Development with Hot Reload

The docker-compose.yml mounts the `app/` directory:

```yaml
backend:
  volumes:
    - ./app:/app/app  # Hot reload changes
```

Changes to Python files automatically reload in development mode.

### Running Tests

```bash
# Inside backend container
docker compose exec backend pytest

# With coverage
docker compose exec backend pytest --cov=app

# Specific test file
docker compose exec backend pytest tests/test_auth.py
```

### Database Development

```bash
# Start fresh database
docker compose down -v
docker compose up postgres -d

# Run migrations
docker compose exec backend alembic upgrade head

# Create seed data
docker compose exec backend python scripts/seed_db.py
```

## Advanced Features

### Custom Image Registry

```bash
# Tag images for custom registry
docker tag ai-chat-backend:latest myregistry.com/ai-chat-backend:latest

# Push to registry
docker push myregistry.com/ai-chat-backend:latest
```

### Multi-Stage Build

The Dockerfiles use multi-stage builds to minimize image size:
- Builder stage: Install dependencies
- Final stage: Copy only necessary files

### Non-Root User

Containers run as `appuser` (UID 1000) for security.

## Docker Compose Commands Reference

```bash
# Lifecycle
docker compose up              # Start and view logs
docker compose up -d           # Start in background
docker compose down            # Stop services
docker compose restart         # Restart services

# Viewing
docker compose ps              # List containers
docker compose logs            # Show logs
docker compose logs -f         # Follow logs
docker compose config          # Show effective config

# Debugging
docker compose exec            # Execute command in service
docker compose run             # Run one-off command
docker compose port            # Show port mapping

# Building
docker compose build           # Build images
docker compose build --no-cache # Force rebuild
```

## Support & Documentation

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Redis Documentation](https://redis.io/documentation)

## Next Steps

1. **Copy environment template**: `cp .env.example .env`
2. **Update secrets in `.env`**
3. **Start services**: `docker compose up --build`
4. **Access API**: http://localhost:8000/docs
5. **View metrics**: http://localhost:8000/metrics
6. **Check logs**: `docker compose logs -f`

---

**Ready to deploy?** Run:
```bash
docker compose up --build
```

All services will start, initialize databases, run migrations, and be ready for requests!
