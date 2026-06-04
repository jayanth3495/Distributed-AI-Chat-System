# Quick Start Guide - Docker Deployment

Get your AI Chat Backend running in minutes with Docker!

## 30-Second Start

### Linux/macOS
```bash
# Make script executable
chmod +x scripts/start.sh

# Run it!
./scripts/start.sh --build
```

### Windows
```cmd
scripts\start.bat --build
```

### Manual (All Platforms)
```bash
cp .env.example .env          # Create environment file
docker compose up --build      # Start all services
```

Done! Your services are running.

## Access Your Services

| Service | URL | Purpose |
|---------|-----|---------|
| **API** | http://localhost:8000 | REST API base |
| **Docs** | http://localhost:8000/docs | Swagger UI (interactive docs) |
| **ReDoc** | http://localhost:8000/redoc | Alternative API docs |
| **Health** | http://localhost:8000/health | Health check endpoint |
| **Metrics** | http://localhost:8000/metrics | Prometheus metrics |
| **WebSocket** | ws://localhost:8000/ws | Real-time chat |

## What's Running?

- **Backend** (port 8000): FastAPI application serving REST & WebSocket
- **PostgreSQL** (port 5432): Database for user data, sessions, messages
- **Redis** (port 6379): Cache, rate limiting, message streams
- **AI Worker**: Processes chat messages and calls AI providers

## First Steps

### 1. Check Everything is Running
```bash
# View all services
docker compose ps

# All should show "Up" status
```

### 2. Try the API
```bash
# Get API docs
curl http://localhost:8000/docs

# Check system health
curl http://localhost:8000/health

# View metrics
curl http://localhost:8000/metrics
```

### 3. View Logs
```bash
# All logs
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f ai-worker
```

### 4. Access Database
```bash
# PostgreSQL CLI
docker compose exec postgres psql -U postgres -d ai_chat

# Redis CLI
docker compose exec redis redis-cli
```

## Configuration

### Before First Run
Edit `.env` and update:
- `DB_PASSWORD`: Database password
- `REDIS_PASSWORD`: Redis password
- `JWT_SECRET`: Security key (generate with: `python -c "import secrets; print(secrets.token_urlsafe(32))"`)
- `OPENAI_API_KEY`: If using OpenAI (required for API calls)

### After First Run
Migrations run automatically. If you need to manage them:
```bash
# Run pending migrations
docker compose exec backend alembic upgrade head

# View history
docker compose exec backend alembic history

# Create new migration
docker compose exec backend alembic revision --autogenerate -m "Your message"
```

## Common Commands

### Stop Everything
```bash
docker compose down
```

### Restart a Service
```bash
docker compose restart backend
```

### View Real-Time Logs
```bash
docker compose logs -f
```

### Enter Container Shell
```bash
docker compose exec backend bash
```

### Clean Up Everything (Delete Data)
```bash
docker compose down -v
```

## Testing

### Test API Endpoints
```bash
# Health check
curl http://localhost:8000/health

# User registration (example - update with real endpoint)
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"secure_password"}'
```

### Test WebSocket
```bash
# Using websocat (install: https://github.com/vi/websocat)
websocat ws://localhost:8000/ws

# Using wscat (install: npm install -g wscat)
wscat -c ws://localhost:8000/ws
```

## Monitoring

### View Prometheus Metrics
```bash
# Raw metrics
curl http://localhost:8000/metrics

# Key metrics to check:
# - http_request_duration_seconds: API latency
# - http_error_total: Error count
# - websocket_connections_active: Active connections
# - queue_size_messages: Message queue depth
# - ai_request_duration_seconds: AI provider latency
```

### Set Up Prometheus (Optional)
1. Install Prometheus: https://prometheus.io/download/
2. Create `prometheus.yml`:
```yaml
global:
  scrape_interval: 30s

scrape_configs:
  - job_name: 'ai-chat'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
```
3. Run: `prometheus --config.file=prometheus.yml`
4. View dashboard: http://localhost:9090

## Troubleshooting

### Services Not Starting?
```bash
# Check logs
docker compose logs backend

# Common issues:
# - Port in use: Change APP_PORT in .env
# - Out of memory: Close other apps
# - Database error: Wait longer, then check logs
```

### Can't Connect to Services?
```bash
# Verify network
docker network inspect ai-chat-network

# Check service connectivity
docker compose exec backend ping postgres
docker compose exec backend redis-cli -h redis ping
```

### Slow Performance?
```bash
# Check resource usage
docker stats

# Increase allocations:
# - Edit docker-compose.yml
# - Add deploy.resources.limits
# - Restart with: docker compose down && docker compose up -d
```

### Need Fresh Start?
```bash
# Stop and remove everything
docker compose down -v

# Rebuild from scratch
docker compose up --build

# Clean unused Docker stuff
docker system prune
```

## Production Notes

### Before Deploying to Production
- [ ] Change all passwords in `.env`
- [ ] Generate secure JWT_SECRET: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
- [ ] Set `DEBUG=false`
- [ ] Configure resource limits in docker-compose.yml
- [ ] Use external database (not Docker container)
- [ ] Use external Redis (not Docker container)
- [ ] Set up HTTPS/TLS with reverse proxy (nginx)
- [ ] Configure monitoring and alerting
- [ ] Set up automated backups

### Production Environment
```bash
# Create .env.production
cp .env.example .env.production

# Update with production values
nano .env.production

# Run with production file
docker compose --env-file .env.production up -d
```

## Useful Links

- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Docker Docs**: https://docs.docker.com/
- **PostgreSQL Docs**: https://www.postgresql.org/docs/
- **Redis Docs**: https://redis.io/documentation
- **Prometheus**: https://prometheus.io/

## Still Need Help?

1. Check `DOCKER.md` for detailed documentation
2. View logs: `docker compose logs -f`
3. Check service health: `curl http://localhost:8000/health`
4. Enter container: `docker compose exec backend bash`

## Next Steps

- [ ] Start services: `docker compose up --build`
- [ ] Open browser: http://localhost:8000/docs
- [ ] Create first user (via API)
- [ ] Test chat with WebSocket
- [ ] View metrics: http://localhost:8000/metrics
- [ ] Set up monitoring (Prometheus)
- [ ] Configure for production

---

**Everything working?** 🎉

Your AI Chat Backend is ready! Start building amazing features.

For detailed documentation, see `DOCKER.md`.
