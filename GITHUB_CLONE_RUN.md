# 🎯 Running After GitHub Clone

**For someone who just cloned the project from GitHub**

---

## ✅ What You Already Have

After cloning:
```bash
git clone https://github.com/username/distributed-ai-chat.git
cd distributed-ai-chat
```

You now have:
- ✅ All source code
- ✅ All configuration files
- ✅ All documentation
- ✅ Database migrations

---

## 📋 Step 1: Check Prerequisites (2 minutes)

Open Command Prompt and verify:

```bash
# Check Python (need 3.11+)
python --version

# Check PostgreSQL (need 15+)
psql --version

# Check Git
git --version
```

**All three should show versions.** If any are missing, see [Installation Guide](#installation-help).

---

## 🔧 Step 2: Setup Environment File (1 minute)

The `.env` file should already be in the cloned folder. **Just verify it exists:**

```bash
# In your project directory
type .env
```

If `.env` already exists, **check if it has these lines:**
```env
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/distributed_ai_chat
REDIS_URL=redis://:redis_password@localhost:6379/0
JWT_SECRET_KEY=test-secret-key-local-only
```

**If `.env` is missing**, create it (see Step 2 in SETUP_GUIDE.md).

---

## 🗄️ Step 3: Ensure PostgreSQL is Running (1 minute)

```bash
# Test PostgreSQL connection
psql -U postgres -d postgres -c "SELECT 1"
```

**If you see error "connection refused":**

1. Press **Windows + R**
2. Type: `services.msc`
3. Find: **postgresql-x64-15** (or your version)
4. Right-click → **Start**
5. Try again

---

## 📦 Step 4: Install Python Dependencies (3-5 minutes)

```bash
# Go to project directory (if not already there)
cd distributed-ai-chat

# Install all dependencies
pip install -r requirements.txt
```

**This downloads ~30 packages.** ⏱️ Wait for it to complete.

**Verify:**
```bash
python -c "import fastapi; print('✓ OK')"
```

---

## 🗄️ Step 5: Create Database (1 minute)

Open **pgAdmin** (comes with PostgreSQL):

1. **Windows Start** → Search **"pgAdmin 4"** → Open
2. Login with password: `password`
3. **Left panel** → **Servers** → **PostgreSQL 15** → Login
4. **Right-click Databases** → **Create** → **Database**
5. **Name:** `distributed_ai_chat`
6. **Click Save**

---

## ⚡ Step 6: Apply Database Migration (1 minute)

```bash
python -m alembic upgrade head
```

**Expected output:**
```
INFO  [alembic.runtime.migration] Context impl PostgreSQLImpl.
INFO  [alembic.migration] Running upgrade 0001 -> 0002
SUCCESS
```

✅ Database tables are now created with the correct schema.

---

## 🚀 Step 7: Start the Application (30 seconds)

```bash
uvicorn app.main:app --reload
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
```

✅ Application is RUNNING!

---

## ✨ Step 8: Verify Everything Works (1 minute)

Open your browser and test:

### Test 1: API Documentation
```
http://localhost:8000/docs
```
You should see Swagger UI with all endpoints.

### Test 2: Health Check
```
http://localhost:8000/api/health/live
```
Response:
```json
{"status": "alive"}
```

### Test 3: Metrics (Optional)
```
http://localhost:8000/metrics
```
Shows Prometheus metrics.

✅ **Everything is working!**

---

## 📊 Quick Summary

| Step | Command | Time |
|------|---------|------|
| 1. Verify Prerequisites | `python --version` | 2 min |
| 2. Check `.env` file | `type .env` | 1 min |
| 3. Start PostgreSQL | Services.msc | 1 min |
| 4. Install Dependencies | `pip install -r requirements.txt` | 3-5 min |
| 5. Create Database | pgAdmin UI | 1 min |
| 6. Run Migration | `python -m alembic upgrade head` | 1 min |
| 7. Start App | `uvicorn app.main:app --reload` | 30 sec |
| 8. Verify | http://localhost:8000/docs | 1 min |
| **TOTAL** | | **~10-15 min** |

---

## 🧪 Quick API Test

Once running, test the API:

### Register a User
```bash
curl -X POST http://localhost:8000/api/auth/register ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"user@example.com\",\"username\":\"testuser\",\"password\":\"Password123!\"}"
```

### Login
```bash
curl -X POST http://localhost:8000/api/auth/login ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"user@example.com\",\"password\":\"Password123!\"}"
```

Response:
```json
{
  "access_token": "eyJ0eXAiOi...",
  "token_type": "bearer",
  "session_id": "uuid..."
}
```

✅ API is responding!

---

## 🆘 Common Issues

### Issue: `python not found`
**Solution:** Reinstall Python with **"Add Python to PATH"** checked

### Issue: `psql not found`
**Solution:** Reinstall PostgreSQL from https://www.postgresql.org/download/windows/

### Issue: `Connection refused` (PostgreSQL)
**Solution:** 
```bash
# Start PostgreSQL service
# Windows + R → services.msc
# Find postgresql-x64-15 → Right-click → Start
```

### Issue: `database distributed_ai_chat does not exist`
**Solution:** Create database in pgAdmin (Step 5)

### Issue: `ModuleNotFoundError: No module named 'fastapi'`
**Solution:** 
```bash
pip install -r requirements.txt
```

### Issue: `Port 8000 already in use`
**Solution:** 
```bash
uvicorn app.main:app --reload --port 8001
```
Then access: http://localhost:8001/docs

---

## 📚 More Information

After cloning, explore these files:

| File | Purpose |
|------|---------|
| `README.md` | Project overview |
| `API_DOCUMENTATION.md` | Complete API reference |
| `ARCHITECTURE.md` | System design & flow |
| `SETUP_GUIDE.md` | Detailed setup (if issues) |
| `QUICK_START_CHEAT_SHEET.md` | Quick reference |
| `.env` | Configuration (edit if needed) |

---

## ✅ You're Done!

Your cloned project is now:
- ✅ Dependencies installed
- ✅ Database setup
- ✅ Migrations applied
- ✅ Application running
- ✅ Ready to use

---

## 🎮 What's Next?

The app is running! Now you can:

1. **Access API:** http://localhost:8000/docs
2. **Register users:** POST /api/auth/register
3. **Create chats:** POST /api/chat/session
4. **Send messages:** POST /api/chat/message
5. **View metrics:** http://localhost:8000/metrics
6. **Read code:** Explore `app/` directory
7. **Run tests:** `pytest tests/ -v`

---

**Happy coding!** 🚀
