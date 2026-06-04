# 🚀 Complete Setup Guide - From Zero to Running

**For someone with zero project knowledge**

---

## 📋 Table of Contents

1. [System Requirements](#system-requirements)
2. [Step 1: Install Prerequisites](#step-1-install-prerequisites)
3. [Step 2: Get the Project](#step-2-get-the-project)
4. [Step 3: Setup Database](#step-3-setup-database)
5. [Step 4: Configure Environment](#step-4-configure-environment)
6. [Step 5: Install Python Dependencies](#step-5-install-python-dependencies)
7. [Step 6: Run Database Migration](#step-6-run-database-migration)
8. [Step 7: Start the Application](#step-7-start-the-application)
9. [Step 8: Verify Everything Works](#step-8-verify-everything-works)
10. [Common Issues & Fixes](#common-issues--fixes)

---

## 📦 System Requirements

Before starting, your computer needs:
- **Windows 10 or later** (Mac/Linux also works)
- **Internet connection** (for downloads)
- **4GB+ RAM**
- **2GB free disk space**

---

## Step 1: Install Prerequisites

### A. Install Python 3.11+

1. Go to: https://www.python.org/downloads/
2. Click **Download Python 3.12** (or latest 3.11+)
3. Run installer
4. ✅ **Check: "Add Python to PATH"** (important!)
5. Click **Install Now**

**Verify installation:**
```bash
python --version
# Output: Python 3.12.x
```

---

### B. Install PostgreSQL 15

1. Go to: https://www.postgresql.org/download/windows/
2. Click **Download the installer**
3. Select **PostgreSQL 15**
4. Run installer and follow these settings:

| Setting | Value |
|---------|-------|
| Installation Directory | Default |
| Components | All checked |
| Data Directory | Default |
| Username | `postgres` |
| Password | `password` (**Remember this!**) |
| Port | `5432` |
| Locale | English |

5. Click **Finish**

**Verify installation:**
```bash
psql --version
# Output: psql (PostgreSQL) 15.x
```

---

### C. Install Git (Optional but Recommended)

1. Go to: https://git-scm.com/download/win
2. Run installer with default settings
3. Click **Finish**

**Verify installation:**
```bash
git --version
# Output: git version 2.x.x
```

---

## Step 2: Get the Project

### Option A: If using Git (Recommended)
```bash
# Clone the repository
git clone <repository-url> distributed-ai-chat
cd distributed-ai-chat
```

### Option B: If not using Git
1. Download the project as ZIP from GitHub
2. Extract to folder: `C:\Users\YourName\Desktop\distributed-ai-chat`
3. Open Command Prompt
4. Go to the folder:
```bash
cd C:\Users\YourName\Desktop\distributed-ai-chat
```

---

## Step 3: Setup Database

### A. Create the Database

Open **pgAdmin** (comes with PostgreSQL):

1. Click **Windows Start Menu**
2. Search for **"pgAdmin 4"**
3. Open it (a browser window will open)
4. Left panel → **Servers** → **PostgreSQL 15**
5. Enter password: `password`
6. Right-click **Databases** → **Create** → **Database**
7. Name: `distributed_ai_chat`
8. Click **Save**

✅ Database created!

---

## Step 4: Configure Environment

The `.env` file tells the app where PostgreSQL is located and other settings.

### A. Check if `.env` exists

In your project folder, look for a file named `.env`

**If it exists:** Great! Skip to Step 5.

**If it doesn't exist:** Create it:

1. Open Notepad
2. Copy-paste this content:

```env
# ============================================================================
# LOCAL DEVELOPMENT ENVIRONMENT CONFIGURATION
# ============================================================================
APP_NAME=AI Chat Backend
DEBUG=true
LOG_LEVEL=DEBUG

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/distributed_ai_chat

# ============================================================================
# REDIS CONFIGURATION
# ============================================================================
REDIS_URL=redis://:redis_password@localhost:6379/0
REDIS_PASSWORD=redis_password

# ============================================================================
# JWT & SECURITY
# ============================================================================
JWT_SECRET_KEY=test-secret-key-for-local-development-only-change-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# ============================================================================
# AI PROVIDER CONFIGURATION
# ============================================================================
AI_PROVIDER=ollama
OPENAI_MODEL=gpt-4o-mini
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama2
AI_MAX_TOKENS=1024
AI_TEMPERATURE=0.7

# ============================================================================
# CORS & NETWORK
# ============================================================================
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000,http://127.0.0.1:3000,http://127.0.0.1:8000

# ============================================================================
# WORKER & LOGGING
# ============================================================================
WORKER_CONCURRENCY=4
LOG_TO_FILE=true
LOG_DIR=./logs
LOG_FORMAT=json
```

3. Click **File** → **Save As**
4. **Filename:** `.env`
5. **Location:** Your project folder
6. Click **Save**

✅ Configuration file created!

---

## Step 5: Install Python Dependencies

Open **Command Prompt** and navigate to your project folder:

```bash
cd C:\Users\YourName\Desktop\distributed-ai-chat
```

Install all required Python packages:

```bash
pip install -r requirements.txt
```

This will download and install ~30 libraries. **Wait 2-3 minutes** for it to complete.

**Verify installation:**
```bash
python -c "import fastapi; print('✓ Dependencies installed')"
# Output: ✓ Dependencies installed
```

---

## Step 6: Run Database Migration

The migration creates database tables that match your code.

```bash
python -m alembic upgrade head
```

**Expected output:**
```
INFO  [alembic.runtime.migration] Context impl PostgreSQLImpl.
INFO  [alembic.migration] Detected database version 0001
...
INFO  [alembic.migration] Running upgrade 0001 -> 0002, Add username verified
```

✅ Database tables created!

---

## Step 7: Start the Application

### Option A: Run with Auto-Reload (Recommended for Development)

```bash
uvicorn app.main:app --reload
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
```

### Option B: Run without Auto-Reload (Production)

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

✅ Application is now running!

---

## Step 8: Verify Everything Works

Open your web browser and go to:

### Test 1: API Documentation
```
http://localhost:8000/docs
```
You should see **Swagger UI** with all API endpoints.

### Test 2: Health Check
```
http://localhost:8000/api/health/live
```
You should see:
```json
{"status": "alive"}
```

### Test 3: Metrics (Optional)
```
http://localhost:8000/metrics
```
You should see Prometheus metrics.

✅ Everything is working!

---

## 🎮 Now What? - How to Use It

### A. Create a User (Register)

```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "Password123!",
    "full_name": "Test User"
  }'
```

**Response:**
```json
{
  "id": "uuid...",
  "email": "test@example.com",
  "username": "testuser",
  "is_active": true
}
```

### B. Login

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Password123!"
  }'
```

**Response:**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "session_id": "uuid..."
}
```

### C. Create Chat Session

Use the access token from login:

```bash
curl -X POST http://localhost:8000/api/chat/session \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My First Chat"
  }'
```

### D. Send a Message

```bash
curl -X POST http://localhost:8000/api/chat/message \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "uuid...",
    "content": "Hello, how are you?"
  }'
```

---

## 🐛 Common Issues & Fixes

### Issue 1: "python is not recognized"

**Problem:** Python not installed or not in PATH

**Fix:**
1. Reinstall Python
2. ✅ Check **"Add Python to PATH"** during installation

---

### Issue 2: "psql: command not found"

**Problem:** PostgreSQL not installed properly

**Fix:**
1. Reinstall PostgreSQL from: https://www.postgresql.org/download/windows/
2. Make sure you set a password (we use `password`)

---

### Issue 3: "Database connection refused"

**Problem:** PostgreSQL is not running

**Fix:**
1. Click **Windows Start Menu**
2. Search for **"Services"** (services.msc)
3. Find **"postgresql-x64-15"** in the list
4. Right-click → **Start**

---

### Issue 4: "FATAL: database 'distributed_ai_chat' does not exist"

**Problem:** Database was not created

**Fix:**
1. Open pgAdmin
2. Create database `distributed_ai_chat` (see Step 3)
3. Run migration again: `python -m alembic upgrade head`

---

### Issue 5: "ModuleNotFoundError: No module named 'fastapi'"

**Problem:** Python dependencies not installed

**Fix:**
```bash
pip install -r requirements.txt
```

---

### Issue 6: "bind: address already in use"

**Problem:** Port 8000 is already in use

**Fix:**
```bash
# Use a different port
uvicorn app.main:app --reload --port 8001
```

Then access it at: `http://localhost:8001/docs`

---

## 📊 Project Structure

```
distributed-ai-chat/
├── app/                          # Main application code
│   ├── main.py                  # FastAPI app entry point
│   ├── api/                     # API endpoints
│   │   ├── auth.py             # Login/Register
│   │   ├── chat.py             # Chat endpoints
│   │   └── websocket.py        # WebSocket for real-time
│   ├── db/                      # Database
│   │   ├── models.py           # User, ChatSession, Message models
│   │   └── session.py          # Database connection
│   ├── core/                    # Core utilities
│   │   ├── config.py           # Settings from .env
│   │   ├── security.py         # JWT, password hashing
│   │   └── logging.py          # Structured logging
│   ├── services/                # Business logic
│   │   ├── ai_service.py       # AI provider (OpenAI/Ollama)
│   │   └── stream_service.py   # Redis Streams queue
│   └── workers/                 # Background workers
│       └── main.py             # AI worker process
├── tests/                        # Test suite
├── alembic/                      # Database migrations
├── .env                          # Configuration (Create this!)
├── docker-compose.yml           # Docker setup
├── requirements.txt             # Python dependencies
└── README.md                    # Documentation
```

---

## 🆘 Need Help?

### Useful Commands

```bash
# Check if PostgreSQL is running
pg_isready -h localhost -p 5432

# View PostgreSQL logs
# (Check pgAdmin interface)

# Check if Python packages are installed
pip list

# View running processes
netstat -ano | findstr 8000

# Kill process on port 8000 (if stuck)
taskkill /PID <PID> /F

# View recent logs
tail -f logs/*.log
```

### Documentation Files in Project

- **README.md** - Project overview
- **API_DOCUMENTATION.md** - Complete API reference
- **ARCHITECTURE.md** - System design
- **SECURITY.md** - Security features
- **TESTING_GUIDE.md** - How to run tests
- **DOCKER.md** - Docker deployment

---

## ✅ Checklist - Setup Complete?

- [ ] Python 3.11+ installed
- [ ] PostgreSQL 15 installed
- [ ] Database `distributed_ai_chat` created
- [ ] `.env` file created in project folder
- [ ] Python dependencies installed (`pip install -r requirements.txt`)
- [ ] Database migration run (`python -m alembic upgrade head`)
- [ ] Application starting (`uvicorn app.main:app --reload`)
- [ ] Health check responding (`http://localhost:8000/api/health/live`)
- [ ] API docs available (`http://localhost:8000/docs`)

---

## 🎉 Success!

Your application is now running! You can:

1. ✅ Register new users
2. ✅ Create chat sessions
3. ✅ Send messages
4. ✅ Receive AI responses
5. ✅ Monitor everything in real-time

---

**Happy coding!** 🚀
