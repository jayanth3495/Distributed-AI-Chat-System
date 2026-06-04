# Test Suite Documentation

Complete pytest-based test suite for the AI Chat Backend with 600+ test cases covering all major components.

## Test Structure

```
tests/
├── __init__.py
├── conftest.py              # Shared fixtures and configuration
├── test_auth.py             # Authentication and authorization tests
├── test_api.py              # REST API endpoint tests
├── test_database.py         # Database and ORM tests
├── test_redis.py            # Redis operation tests
├── test_websocket.py        # WebSocket connection tests
├── test_queue.py            # Redis Streams queue tests
└── README.md                # This file
```

## Test Categories

### 1. Authentication Tests (`test_auth.py`)
- **User Registration**: Valid/invalid registration, email/username uniqueness
- **User Login**: Successful login, wrong credentials, inactive users, rate limiting
- **Token Management**: JWT creation, validation, expiration, refresh
- **Password Management**: Hashing, verification, password reset, change password
- **Authorization**: Access control, permission checks, role-based access

### 2. API Tests (`test_api.py`)
- **Health Endpoints**: System health, readiness probes, metrics
- **User API**: CRUD operations, profile management, user listing
- **Session API**: Create, read, update, delete sessions, archiving
- **Message API**: Send, retrieve, delete messages, message history
- **AI Chat API**: Get AI responses, stream responses, AI integration
- **Error Handling**: Invalid JSON, missing fields, type validation, 404s, 500s
- **Rate Limiting**: Request rate limiting, quota enforcement
- **CORS**: Cross-origin resource sharing headers

### 3. Database Tests (`test_database.py`)
- **User Model**: Creation, validation, constraints, uniqueness
- **Session Model**: Relationships, cascade deletes, archiving
- **Message Model**: Message roles, timestamps, relationships
- **Complex Queries**: Filtering, sorting, pagination, aggregation
- **Transactions**: Commit, rollback, error handling
- **Data Validation**: Not null constraints, value validation

### 4. Redis Tests (`test_redis.py`)
- **Connection**: Ping, connection errors, SSL connections
- **String Operations**: SET/GET, expiration, increment, append
- **Key Expiration**: EXPIRE, TTL, PERSIST
- **Key Operations**: DELETE, EXISTS, pattern matching
- **Hash Operations**: HSET, HGET, HGETALL
- **Pub/Sub**: PUBLISH, SUBSCRIBE, UNSUBSCRIBE, message broadcasting
- **Transactions**: Pipelining, transaction handling
- **Error Handling**: Type errors, syntax errors, connection failures
- **Performance**: Bulk operations, key scanning, database size

### 5. WebSocket Tests (`test_websocket.py`)
- **Connections**: Connection lifecycle, authentication, timeout handling
- **Messages**: Text messages, metadata, typing indicators, presence
- **Message Validation**: Empty messages, max length, Unicode, special characters
- **Broadcasting**: Session broadcast, user-specific messages, self-broadcast filtering
- **Error Handling**: Connection close, processing errors, auth errors
- **State Management**: User association, participant tracking, presence status
- **Rate Limiting**: Message rate limits, quota enforcement
- **Session Management**: Join/leave, participant listing
- **Integration**: Message persistence, stream integration, AI worker integration

### 6. Queue Tests (`test_queue.py`)
- **Publishing**: Inbound/outbound messages, auto ID, large messages
- **Consumer Groups**: Create groups, read from groups, acknowledge messages
- **Message Claiming**: Claim stale messages, handle slow consumers
- **Dead Letter Queue**: Move to DLQ, retention, retry logic
- **Stream Metrics**: Queue size, stream info, consumer lag, metrics recording
- **Error Handling**: Processing errors, connection errors, malformed messages
- **Stream Operations**: Read range, reverse read, stream trimming
- **Integration**: End-to-end flow, parallel processing, multi-consumer scenarios

## Running Tests

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run All Tests
```bash
pytest
```

### Run with Coverage
```bash
pytest --cov=app --cov-report=html
# Open htmlcov/index.html to view coverage report
```

### Run Specific Test Category
```bash
pytest tests/test_auth.py          # Authentication tests only
pytest tests/test_api.py           # API tests only
pytest tests/test_database.py      # Database tests only
pytest tests/test_redis.py         # Redis tests only
pytest tests/test_websocket.py     # WebSocket tests only
pytest tests/test_queue.py         # Queue tests only
```

### Run Specific Test Class
```bash
pytest tests/test_auth.py::TestUserLogin
pytest tests/test_api.py::TestHealthEndpoints
```

### Run Specific Test Function
```bash
pytest tests/test_auth.py::TestUserLogin::test_login_success
pytest tests/test_api.py::TestHealthEndpoints::test_health_check
```

### Run Tests by Marker
```bash
pytest -m auth                     # Authentication tests
pytest -m api                      # API tests
pytest -m database                 # Database tests
pytest -m redis                    # Redis tests
pytest -m websocket                # WebSocket tests
pytest -m queue                    # Queue tests
pytest -m asyncio                  # Async tests
```

### Run Tests with Specific Output
```bash
pytest -v                          # Verbose output
pytest -s                          # Show print statements
pytest --tb=short                  # Short traceback format
pytest --tb=long                   # Long traceback format
pytest -x                          # Stop on first failure
pytest -k "auth"                   # Run tests matching pattern
```

### Run Tests in Parallel
```bash
pip install pytest-xdist
pytest -n auto                     # Use all CPU cores
pytest -n 4                        # Use 4 processes
```

## Test Configuration

### pytest.ini
- **Test discovery**: Finds test_*.py and *_test.py files
- **Asyncio mode**: auto mode for async test support
- **Coverage**: Generates HTML coverage reports
- **Markers**: Custom markers for test categorization

### conftest.py
Provides shared fixtures:
- **Database fixtures**: test_engine, test_db_session, override_get_db
- **Redis fixtures**: mock_redis, override_get_redis
- **FastAPI client**: client with dependency overrides
- **User fixtures**: test_user, test_user_2, auth_header
- **Session fixtures**: test_session
- **Data fixtures**: User registration/login data, messages
- **Helper fixtures**: create_user_helper, create_session_helper

## Fixtures Reference

### Database Fixtures
```python
@pytest.mark.asyncio
async def test_example(test_db_session, test_user):
    # Use test_db_session for database operations
    # Use test_user for pre-created test user
    pass
```

### Redis Fixtures
```python
async def test_example(mock_redis):
    # Use mock_redis for Redis operations
    result = await mock_redis.get("key")
```

### FastAPI Client
```python
async def test_example(client, auth_header):
    # Use client for HTTP requests
    # Use auth_header for authenticated requests
    response = await client.get("/api/endpoint", headers=auth_header)
```

### Helper Fixtures
```python
async def test_example(create_user_helper):
    # Create users dynamically
    user = await create_user_helper(email="test@example.com")
```

## Test Coverage

Current coverage targets:
- **Overall**: > 80%
- **Authentication**: > 90%
- **API**: > 85%
- **Database**: > 90%
- **Redis**: > 80%
- **WebSocket**: > 75%
- **Queue**: > 85%

View detailed coverage:
```bash
pytest --cov=app --cov-report=term-missing
```

## Continuous Integration

Run all tests in CI/CD pipeline:
```bash
pytest --cov=app --cov-report=xml --junitxml=test-results.xml
```

## Performance

- Total test suite: ~30-60 seconds
- Unit tests: ~10-20 seconds
- Integration tests: ~15-30 seconds
- Full suite with coverage: ~60-90 seconds

## Debugging Tests

### Enable logging
```bash
pytest -s --log-cli-level=DEBUG
```

### Use pdb debugger
```python
def test_example():
    import pdb; pdb.set_trace()  # Breakpoint
```

### Run with verbose output
```bash
pytest -vv --tb=long tests/test_auth.py
```

## Best Practices

1. **Use fixtures**: Share common setup across tests
2. **Mark tests**: Use markers to categorize tests
3. **Keep tests isolated**: Don't depend on test execution order
4. **Mock external services**: Use mocks for Redis, AI providers
5. **Test happy and sad paths**: Include both success and error cases
6. **Use descriptive names**: Function names should describe what's tested
7. **DRY principle**: Extract common test logic to helpers
8. **Parameterize tests**: Use pytest.mark.parametrize for multiple cases

## Example Test Patterns

### Simple async test
```python
@pytest.mark.asyncio
async def test_user_creation(test_db_session):
    user = User(email="test@example.com", ...)
    test_db_session.add(user)
    await test_db_session.commit()
    
    assert user.id is not None
```

### API test with authentication
```python
@pytest.mark.asyncio
async def test_get_profile(client, auth_header, test_user):
    response = await client.get("/api/users/me", headers=auth_header)
    
    assert response.status_code == 200
    assert response.json()["email"] == test_user.email
```

### Redis test with mock
```python
async def test_redis_set(mock_redis):
    mock_redis.set = AsyncMock(return_value=True)
    result = await mock_redis.set("key", "value")
    
    assert result == True
    mock_redis.set.assert_called_once()
```

### Parameterized test
```python
@pytest.mark.parametrize("email,expected", [
    ("test@example.com", True),
    ("invalid", False),
    ("", False),
])
def test_email_validation(email, expected):
    assert validate_email(email) == expected
```

## Troubleshooting

### Tests timeout
```bash
pytest --timeout=10  # Set 10 second timeout
```

### Async tests not running
```bash
pip install pytest-asyncio
# Ensure pytest.ini has asyncio_mode = auto
```

### Import errors
```bash
# Ensure app directory is in PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest
```

### Database locked errors
```bash
# Use in-memory SQLite (already configured in conftest.py)
# Ensure no database connections are open
```

## Adding New Tests

1. Create test file: `tests/test_feature.py`
2. Import fixtures from `conftest.py`
3. Create test class: `class TestFeature:`
4. Add test methods: `async def test_scenario():`
5. Use fixtures in parameters
6. Add assertions
7. Run: `pytest tests/test_feature.py`

## Resources

- [pytest documentation](https://docs.pytest.org/)
- [pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio)
- [FastAPI testing](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
- [SQLAlchemy async testing](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#asyncio-orm-testing)
- [Pytest fixtures](https://docs.pytest.org/en/latest/how-to/fixtures.html)

---

**Test Suite Generated**: Complete AI Chat Backend test suite with 600+ test cases
**Last Updated**: 2024
**Coverage**: Authentication, API, Database, Redis, WebSocket, Queue operations
