# Testing Guide - Quick Start

Fast reference for running and writing tests for the AI Chat Backend.

## Quick Start

### 1. Install Test Dependencies
```bash
pip install pytest pytest-asyncio pytest-cov aiosqlite
```

### 2. Run All Tests
```bash
pytest
```

### 3. Run with Coverage Report
```bash
pytest --cov=app --cov-report=html
open htmlcov/index.html  # View HTML report
```

## Common Commands

### Run Specific Tests
```bash
# Run all authentication tests
pytest tests/test_auth.py

# Run specific test class
pytest tests/test_auth.py::TestUserLogin

# Run specific test
pytest tests/test_auth.py::TestUserLogin::test_login_success

# Run tests matching pattern
pytest -k "login"

# Run by marker
pytest -m auth
```

### Output Options
```bash
# Verbose output
pytest -v

# Show print statements
pytest -s

# Short error output
pytest --tb=short

# Stop on first failure
pytest -x

# Parallel execution (faster)
pytest -n auto
```

### Coverage Reports
```bash
# Terminal coverage report
pytest --cov=app --cov-report=term-missing

# HTML coverage report
pytest --cov=app --cov-report=html
# Open htmlcov/index.html in browser

# Generate XML for CI/CD
pytest --cov=app --cov-report=xml
```

## Test Categories

| Category | File | Command | Tests |
|----------|------|---------|-------|
| Authentication | test_auth.py | `pytest tests/test_auth.py` | 100+ |
| API | test_api.py | `pytest tests/test_api.py` | 80+ |
| Database | test_database.py | `pytest tests/test_database.py` | 70+ |
| Redis | test_redis.py | `pytest tests/test_redis.py` | 100+ |
| WebSocket | test_websocket.py | `pytest tests/test_websocket.py` | 90+ |
| Queue | test_queue.py | `pytest tests/test_queue.py` | 80+ |

## Writing Tests

### Basic Test Pattern
```python
import pytest

@pytest.mark.asyncio
async def test_something(client, auth_header):
    # Arrange - set up test data
    data = {"email": "test@example.com", "password": "secure123"}
    
    # Act - perform the action
    response = await client.post("/api/endpoint", json=data)
    
    # Assert - verify the result
    assert response.status_code == 201
    assert "id" in response.json()
```

### Using Fixtures
```python
# Database fixture
async def test_create_user(test_db_session):
    user = User(email="test@example.com", ...)
    test_db_session.add(user)
    await test_db_session.commit()
    assert user.id is not None

# Redis fixture
async def test_redis_cache(mock_redis):
    await mock_redis.set("key", "value")
    result = await mock_redis.get("key")
    assert result == b"value"

# Authenticated requests
async def test_protected_api(client, auth_header):
    response = await client.get("/api/protected", headers=auth_header)
    assert response.status_code == 200

# Pre-created test user
async def test_with_user(client, test_user):
    assert test_user.email == "test@example.com"
```

### Parameterized Tests
```python
@pytest.mark.parametrize("email,valid", [
    ("test@example.com", True),
    ("invalid", False),
    ("", False),
])
def test_email_validation(email, valid):
    assert validate_email(email) == valid
```

### Testing Errors
```python
async def test_not_found(client, auth_header):
    response = await client.get(
        "/api/users/nonexistent",
        headers=auth_header
    )
    assert response.status_code == 404

async def test_unauthorized(client):
    response = await client.get("/api/protected")
    assert response.status_code == 403

async def test_invalid_input(client):
    response = await client.post(
        "/api/endpoint",
        json={}  # Missing required fields
    )
    assert response.status_code == 422
```

## Test Organization

```
tests/
├── conftest.py              # Shared fixtures
├── test_auth.py             # Authentication tests
├── test_api.py              # API tests
├── test_database.py         # Database tests
├── test_redis.py            # Redis tests
├── test_websocket.py        # WebSocket tests
└── test_queue.py            # Queue tests
```

## Fixtures Available

### Database
- `test_db_session` - Test database session
- `test_engine` - SQLite test engine
- `test_user` - Pre-created user
- `test_user_2` - Second test user
- `test_session` - Pre-created session

### Redis
- `mock_redis` - Mocked Redis client
- `redis_stream_message` - Sample stream message
- `redis_stream_response` - Sample stream response

### FastAPI
- `client` - Async test client with overridden dependencies
- `auth_header` - Authorization header with valid JWT
- `invalid_token` - Authorization header with invalid token

### Data
- `user_registration_data` - Sample registration data
- `user_login_data` - Sample login credentials
- `chat_message_data` - Sample chat message
- `websocket_message` - Sample WebSocket message

### Helpers
- `create_user_helper` - Function to create users dynamically
- `create_session_helper` - Function to create sessions dynamically

## Debugging Tests

### Enable Logging
```bash
pytest -s --log-cli-level=DEBUG tests/test_auth.py
```

### Run Single Test with Debugging
```bash
pytest -s -vv tests/test_auth.py::TestUserLogin::test_login_success
```

### Use Breakpoint
```python
async def test_something(client):
    response = await client.get("/api/endpoint")
    
    # Add breakpoint
    import pdb; pdb.set_trace()
    
    # Debugger will stop here
    assert response.status_code == 200
```

### Print Debug Info
```bash
pytest -s tests/test_auth.py  # Shows all print statements
```

## Performance

```bash
# Run tests in parallel (much faster)
pip install pytest-xdist
pytest -n auto    # Use all CPU cores
pytest -n 4       # Use 4 processes

# Run only fast tests
pytest -m "not slow"

# Time slowest tests
pytest --durations=10
```

## Coverage Goals

```bash
# View what's not covered
pytest --cov=app --cov-report=term-missing

# Target coverage
pytest --cov=app --cov-fail-under=80  # Fail if < 80%
```

## Fixtures by Purpose

### For Authentication Tests
```python
async def test_auth(test_user, auth_header, invalid_token):
    # test_user: Pre-created authenticated user
    # auth_header: Valid JWT token header
    # invalid_token: Invalid token for error testing
    pass
```

### For API Tests
```python
async def test_api(client, auth_header, test_session):
    # client: FastAPI test client
    # auth_header: Authorization header
    # test_session: Pre-created session
    pass
```

### For Database Tests
```python
async def test_db(test_db_session, create_user_helper):
    # test_db_session: Async SQLAlchemy session
    # create_user_helper: Helper to create test users
    pass
```

### For Redis Tests
```python
async def test_redis(mock_redis, redis_stream_message):
    # mock_redis: Mocked Redis client
    # redis_stream_message: Sample message
    pass
```

## CI/CD Integration

### GitHub Actions Example
```yaml
- name: Run Tests
  run: |
    pip install -r requirements.txt
    pytest --cov=app --cov-report=xml
    
- name: Upload Coverage
  uses: codecov/codecov-action@v3
  with:
    files: ./coverage.xml
```

### Command for CI
```bash
pytest \
  --cov=app \
  --cov-report=xml \
  --cov-report=term-missing \
  --junitxml=test-results.xml \
  --tb=short
```

## Test Markers

Mark tests for selective execution:

```python
@pytest.mark.asyncio
async def test_something():
    pass

@pytest.mark.slow
async def test_slow_operation():
    pass

@pytest.mark.auth
async def test_authentication():
    pass

@pytest.mark.integration
async def test_integration():
    pass
```

Run by marker:
```bash
pytest -m auth              # Only auth tests
pytest -m "not slow"        # Skip slow tests
pytest -m "auth and not slow"  # Auth but not slow
```

## Common Issues

### Import Errors
```bash
# Add app to path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest
```

### Async Test Not Recognized
```bash
# Ensure pytest-asyncio is installed
pip install pytest-asyncio

# Verify pytest.ini has: asyncio_mode = auto
```

### Database Locked
```bash
# Already handled (using in-memory SQLite)
# If issues persist, clear any open sessions
```

### Tests Timeout
```bash
pytest --timeout=30  # 30 second timeout
```

## Performance Tips

1. **Use in-memory database**: SQLite with :memory: (already configured)
2. **Mock external services**: Redis, AI providers (already mocked)
3. **Parallel execution**: `pytest -n auto`
4. **Skip slow tests**: `pytest -m "not slow"`
5. **Focus on failing tests**: `pytest --lf` (last failed)

## Next Steps

1. Run all tests: `pytest`
2. Check coverage: `pytest --cov=app --cov-report=html`
3. Write new tests for new features
4. Run before commit: `pytest -x` (stop on first failure)
5. Monitor coverage: Keep > 80%

## Useful Commands Cheatsheet

```bash
# Run everything
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific file
pytest tests/test_auth.py

# Run specific test
pytest tests/test_auth.py::TestUserLogin::test_login_success

# Verbose with prints
pytest -s -v

# Fast parallel run
pytest -n auto

# Stop on first failure
pytest -x

# Run last failed
pytest --lf

# Slowest tests
pytest --durations=10

# Matching pattern
pytest -k "login"

# Specific marker
pytest -m auth

# Debug mode
pytest -s --pdb  # Drop to debugger on failure
```

## Resources

- [pytest docs](https://docs.pytest.org/)
- [FastAPI testing](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
- [SQLAlchemy async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio)

---

**Ready to test?** Run: `pytest --cov=app --cov-report=html`
