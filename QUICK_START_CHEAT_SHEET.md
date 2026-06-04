# ⚡ Quick Setup Cheat Sheet (5 Minutes)

## Prerequisites Installed?
```bash
python --version          # Should show 3.11+
psql --version           # Should show PostgreSQL 15+
git --version            # Optional but recommended
```

---

## 1️⃣ Get the Project
```bash
# Option A: Clone with Git
git clone <repository-url>
cd distributed-ai-chat

# Option B: Manual
# Download ZIP → Extract → Open Command Prompt
cd C:\Users\YourName\Desktop\distributed-ai-chat
```

---

## 2️⃣ Create Database
1. Open **pgAdmin 4** (search in Windows Start)
2. Login with password: `password`
3. Right-click **Databases** → **Create** → **Database**
4. Name: `distributed_ai_chat` → **Save**

---

## 3️⃣ Configure Environment (If `.env` doesn't exist)

Create `.env` file in project root:

```env
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/distributed_ai_chat
REDIS_URL=redis://:redis_password@localhost:6379/0
JWT_SECRET_KEY=test-secret-key-local-only
AI_PROVIDER=ollama
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
```

---

## 4️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```
⏱️ **Wait 2-3 minutes**

---

## 5️⃣ Apply Database Migration
```bash
python -m alembic upgrade head
```

---

## 6️⃣ Start Application
```bash
uvicorn app.main:app --reload
```

---

## 7️⃣ Verify It Works
- Open: http://localhost:8000/docs
- Should see API documentation
- Try: http://localhost:8000/api/health/live

---

## 🧪 Quick API Test

### Register User
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","username":"testuser","password":"Password123!"}'
```

### Login
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"Password123!"}'
```

### Create Chat
```bash
curl -X POST http://localhost:8000/api/chat/session \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"My Chat"}'
```

---

## 🆘 Troubleshooting

| Error | Fix |
|-------|-----|
| `python not found` | Reinstall Python with PATH checked |
| `psql not found` | Reinstall PostgreSQL |
| `Connection refused` | Start PostgreSQL (Services → postgresql-x64-15 → Start) |
| `Database doesn't exist` | Create in pgAdmin (Step 2) |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| `Port 8000 in use` | Use `--port 8001` instead |

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `.env` | Configuration (create this!) |
| `app/main.py` | Application entry point |
| `app/db/models.py` | Database models |
| `requirements.txt` | Python dependencies |
| `alembic/` | Database migrations |

---

## 🎯 What's Running?

- **FastAPI App:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/health/live
- **Metrics:** http://localhost:8000/metrics

---

## 📖 For More Help

- Read: **SETUP_GUIDE.md** (detailed guide)
- Read: **README.md** (project overview)
- Read: **API_DOCUMENTATION.md** (API reference)

---

**Total Time: ~15-20 minutes** ⏱️
