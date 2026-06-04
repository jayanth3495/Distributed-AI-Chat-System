"""
Shared test fixtures and configuration for pytest.

Provides:
- Database fixtures (engine, session)
- Redis fixtures (client, streams)
- FastAPI test client
- Authentication helpers
- Mock data factories
"""

import asyncio
import json
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# Import app components
import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app, get_db, get_redis
from app.core.database import Base
from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.db.models import ChatSession as UserSession


# ==================== Configuration ====================

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ==================== Database Fixtures ====================

@pytest_asyncio.fixture
async def test_engine():
    """Create test database engine with SQLite."""
    # Use SQLite in-memory for fast tests
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        connect_args={"check_same_thread": False}
    )
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Cleanup
    await engine.dispose()


@pytest_asyncio.fixture
async def test_db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    async_session = sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session


@pytest.fixture
def override_get_db(test_db_session):
    """Override FastAPI dependency for database."""
    async def get_test_db():
        yield test_db_session
    return get_test_db


# ==================== Redis Fixtures ====================

@pytest.fixture
def mock_redis():
    """Mock Redis client for testing."""
    redis_mock = AsyncMock()
    redis_mock.ping = AsyncMock(return_value=True)
    redis_mock.get = AsyncMock()
    redis_mock.set = AsyncMock()
    redis_mock.delete = AsyncMock()
    redis_mock.exists = AsyncMock()
    redis_mock.incr = AsyncMock()
    redis_mock.expire = AsyncMock()
    redis_mock.ttl = AsyncMock(return_value=-1)
    
    # Stream commands
    redis_mock.xadd = AsyncMock(return_value=b"1234567890-0")
    redis_mock.xread = AsyncMock(return_value=[])
    redis_mock.xgroup_create = AsyncMock()
    redis_mock.xreadgroup = AsyncMock(return_value=[])
    redis_mock.xack = AsyncMock()
    redis_mock.xpending = AsyncMock(return_value={})
    redis_mock.xclaim = AsyncMock(return_value=[])
    redis_mock.xlen = AsyncMock(return_value=0)
    redis_mock.xinfo_stream = AsyncMock(return_value={
        "first-entry": None,
        "last-entry": None,
        "length": 0,
        "radix-tree-keys": 0,
        "radix-tree-nodes": 0,
        "groups": 0,
        "last-generated-id": "0-0"
    })
    
    # Pub/Sub commands
    redis_mock.publish = AsyncMock(return_value=0)
    redis_mock.subscribe = AsyncMock()
    redis_mock.unsubscribe = AsyncMock()
    
    return redis_mock


@pytest.fixture
def override_get_redis(mock_redis):
    """Override FastAPI dependency for Redis."""
    async def get_test_redis():
        return mock_redis
    return get_test_redis


# ==================== FastAPI Client Fixtures ====================

@pytest_asyncio.fixture
async def client(test_db_session, mock_redis):
    """Create test client with overridden dependencies."""
    app.dependency_overrides[get_db] = lambda: test_db_session
    app.dependency_overrides[get_redis] = lambda: mock_redis
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
    
    app.dependency_overrides.clear()


# ==================== User/Auth Fixtures ====================

@pytest_asyncio.fixture
async def test_user(test_db_session):
    """Create test user in database."""
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash=hash_password("password123"),
        is_active=True,
        is_verified=True
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_user_2(test_db_session):
    """Create second test user."""
    user = User(
        email="test2@example.com",
        username="testuser2",
        password_hash=hash_password("password456"),
        is_active=True,
        is_verified=True
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    return user


@pytest.fixture
def test_user_data():
    """Provide test user credentials."""
    return {
        "email": "newuser@example.com",
        "username": "newuser",
        "password": "SecurePass123!"
    }


@pytest.fixture
def auth_header(test_user):
    """Create authorization header with JWT token."""
    token = create_access_token(
        data={"sub": str(test_user.id), "email": test_user.email}
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def invalid_token():
    """Create invalid JWT token header."""
    return {"Authorization": "Bearer invalid.token.here"}


# ==================== Session Fixtures ====================

@pytest_asyncio.fixture
async def test_session(test_db_session, test_user):
    """Create test user session."""
    session = UserSession(
        user_id=test_user.id,
        title="Test Conversation"
    )
    test_db_session.add(session)
    await test_db_session.commit()
    await test_db_session.refresh(session)
    return session


# ==================== Mock Data Fixtures ====================

@pytest.fixture
def user_registration_data():
    """Sample user registration data."""
    return {
        "email": "register@example.com",
        "username": "newregister",
        "password": "NewPass123!",
        "password_confirm": "NewPass123!"
    }


@pytest.fixture
def user_login_data():
    """Sample login data."""
    return {
        "email": "test@example.com",
        "password": "password123"
    }


@pytest.fixture
def invalid_login_data():
    """Invalid login credentials."""
    return {
        "email": "test@example.com",
        "password": "wrongpassword"
    }


@pytest.fixture
def websocket_message():
    """Sample WebSocket message."""
    return {
        "type": "message",
        "content": "Hello, AI!",
        "session_id": "test-session-id"
    }


@pytest.fixture
def chat_message_data():
    """Sample chat message data."""
    return {
        "content": "What is machine learning?",
        "session_id": "test-session-123"
    }


# ==================== Redis Stream Fixtures ====================

@pytest.fixture
def redis_stream_message():
    """Sample Redis stream message."""
    return {
        "id": "1234567890-0",
        "user_id": "user-123",
        "session_id": "session-123",
        "content": "Test message",
        "timestamp": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def redis_stream_response():
    """Sample Redis stream response."""
    return [
        [
            b"chat:inbound",
            [
                (
                    b"1234567890-0",
                    {
                        b"user_id": b"user-123",
                        b"content": b"Test message",
                        b"timestamp": b"2024-01-01T00:00:00Z"
                    }
                )
            ]
        ]
    ]


# ==================== AI Provider Fixtures ====================

@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response."""
    return {
        "id": "chatcmpl-123",
        "object": "text_completion",
        "created": 1234567890,
        "model": "gpt-3.5-turbo",
        "choices": [
            {
                "text": "This is a test response from OpenAI.",
                "index": 0,
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 15,
            "total_tokens": 25
        }
    }


@pytest.fixture
def mock_ollama_response():
    """Mock Ollama API response."""
    return {
        "model": "llama2",
        "created_at": "2024-01-01T00:00:00Z",
        "response": "This is a test response from Ollama.",
        "done": True,
        "total_duration": 1000000000,
        "load_duration": 500000000,
        "prompt_eval_count": 10,
        "prompt_eval_duration": 300000000,
        "eval_count": 15,
        "eval_duration": 200000000
    }


# ==================== Monitoring/Metrics Fixtures ====================

@pytest.fixture
def mock_prometheus_registry():
    """Mock Prometheus registry."""
    registry = MagicMock()
    registry.collect = MagicMock(return_value=[])
    return registry


# ==================== Utility Functions ====================

@pytest.fixture
def create_user_helper(test_db_session):
    """Helper to create users in tests."""
    async def _create_user(
        email: str = "test@example.com",
        username: str = "testuser",
        password: str = "password123",
        is_active: bool = True,
        is_verified: bool = True
    ) -> User:
        user = User(
            email=email,
            username=username,
            password_hash=hash_password(password),
            is_active=is_active,
            is_verified=is_verified
        )
        test_db_session.add(user)
        await test_db_session.commit()
        await test_db_session.refresh(user)
        return user
    
    return _create_user


@pytest.fixture
def create_session_helper(test_db_session):
    """Helper to create sessions in tests."""
    async def _create_session(
        user_id: str,
        title: str = "Test Session"
    ) -> UserSession:
        session = UserSession(
            user_id=user_id,
            title=title
        )
        test_db_session.add(session)
        await test_db_session.commit()
        await test_db_session.refresh(session)
        return session
    
    return _create_session


# ==================== Configuration Settings ====================

@pytest.fixture
def test_config(monkeypatch):
    """Override configuration for testing."""
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-testing-only")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_EXPIRATION_HOURS", "24")
    monkeypatch.setenv("AI_PROVIDER", "ollama")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")


# ==================== Async Helper ====================

@pytest.fixture
def run_async():
    """Helper to run async functions in tests."""
    def _run_async(coro):
        return asyncio.run(coro)
    return _run_async
