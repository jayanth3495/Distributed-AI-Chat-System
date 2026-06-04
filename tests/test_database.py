"""
Database and ORM tests.

Tests:
- Model creation and validation
- Database operations (CRUD)
- Relationships
- Constraints
- Migrations
- Transaction handling
"""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.models.session import Session as UserSession
from app.models.message import Message
from app.core.security import hash_password


# ==================== User Model Tests ====================

@pytest.mark.asyncio
class TestUserModel:
    """Test User model and operations."""

    async def test_create_user(self, test_db_session):
        """Test creating a user."""
        user = User(
            email="newuser@example.com",
            username="newuser",
            hashed_password=hash_password("password123"),
            is_active=True
        )
        
        test_db_session.add(user)
        await test_db_session.commit()
        
        assert user.id is not None
        assert user.email == "newuser@example.com"
        assert user.created_at is not None

    async def test_user_email_unique(self, test_db_session, test_user):
        """Test email uniqueness constraint."""
        duplicate_user = User(
            email=test_user.email,  # Duplicate
            username="different",
            hashed_password=hash_password("password123")
        )
        
        test_db_session.add(duplicate_user)
        
        with pytest.raises(IntegrityError):
            await test_db_session.commit()

    async def test_user_username_unique(self, test_db_session, test_user):
        """Test username uniqueness constraint."""
        duplicate_user = User(
            email="different@example.com",
            username=test_user.username,  # Duplicate
            hashed_password=hash_password("password123")
        )
        
        test_db_session.add(duplicate_user)
        
        with pytest.raises(IntegrityError):
            await test_db_session.commit()

    async def test_user_required_fields(self, test_db_session):
        """Test required field validation."""
        user = User(
            email="test@example.com"
            # Missing username and hashed_password
        )
        
        test_db_session.add(user)
        
        with pytest.raises(IntegrityError):
            await test_db_session.commit()

    async def test_read_user(self, test_db_session, test_user):
        """Test reading user from database."""
        stmt = select(User).where(User.id == test_user.id)
        result = await test_db_session.execute(stmt)
        user = result.scalar_one()
        
        assert user.email == test_user.email
        assert user.username == test_user.username

    async def test_update_user(self, test_db_session, test_user):
        """Test updating user."""
        test_user.is_verified = True
        test_user.is_active = False
        
        await test_db_session.commit()
        
        # Fetch from DB to verify
        stmt = select(User).where(User.id == test_user.id)
        result = await test_db_session.execute(stmt)
        user = result.scalar_one()
        
        assert user.is_verified == True
        assert user.is_active == False

    async def test_delete_user(self, test_db_session, test_user):
        """Test deleting user."""
        user_id = test_user.id
        
        await test_db_session.delete(test_user)
        await test_db_session.commit()
        
        stmt = select(User).where(User.id == user_id)
        result = await test_db_session.execute(stmt)
        user = result.scalar_one_or_none()
        
        assert user is None

    async def test_user_timestamps(self, test_db_session):
        """Test created_at and updated_at timestamps."""
        user = User(
            email="timestamp@example.com",
            username="timestamp",
            hashed_password=hash_password("password123")
        )
        
        test_db_session.add(user)
        await test_db_session.commit()
        
        assert user.created_at is not None
        assert user.updated_at is not None
        assert user.created_at == user.updated_at


# ==================== Session Model Tests ====================

@pytest.mark.asyncio
class TestSessionModel:
    """Test Session model and operations."""

    async def test_create_session(self, test_db_session, test_user):
        """Test creating a session."""
        session = UserSession(
            user_id=test_user.id,
            title="Test Session",
            description="A test session"
        )
        
        test_db_session.add(session)
        await test_db_session.commit()
        
        assert session.id is not None
        assert session.user_id == test_user.id
        assert session.is_archived == False

    async def test_session_user_relationship(
        self,
        test_db_session,
        test_user,
        test_session
    ):
        """Test session-user relationship."""
        stmt = select(UserSession).where(UserSession.id == test_session.id)
        result = await test_db_session.execute(stmt)
        session = result.scalar_one()
        
        assert session.user_id == test_user.id

    async def test_session_deletion_cascade(
        self,
        test_db_session,
        test_user,
        test_session
    ):
        """Test cascade delete when user is deleted."""
        session_id = test_session.id
        
        # Delete user (should cascade delete session)
        await test_db_session.delete(test_user)
        await test_db_session.commit()
        
        stmt = select(UserSession).where(UserSession.id == session_id)
        result = await test_db_session.execute(stmt)
        session = result.scalar_one_or_none()
        
        assert session is None

    async def test_archive_session(self, test_db_session, test_session):
        """Test archiving a session."""
        test_session.is_archived = True
        
        await test_db_session.commit()
        
        stmt = select(UserSession).where(UserSession.id == test_session.id)
        result = await test_db_session.execute(stmt)
        session = result.scalar_one()
        
        assert session.is_archived == True

    async def test_multiple_sessions_per_user(
        self,
        test_db_session,
        test_user
    ):
        """Test user can have multiple sessions."""
        session1 = UserSession(
            user_id=test_user.id,
            title="Session 1"
        )
        session2 = UserSession(
            user_id=test_user.id,
            title="Session 2"
        )
        
        test_db_session.add_all([session1, session2])
        await test_db_session.commit()
        
        stmt = select(UserSession).where(UserSession.user_id == test_user.id)
        result = await test_db_session.execute(stmt)
        sessions = result.scalars().all()
        
        assert len(sessions) == 2


# ==================== Message Model Tests ====================

@pytest.mark.asyncio
class TestMessageModel:
    """Test Message model and operations."""

    async def test_create_message(self, test_db_session, test_session, test_user):
        """Test creating a message."""
        message = Message(
            session_id=test_session.id,
            user_id=test_user.id,
            role="user",
            content="Hello AI!",
            tokens_used=5
        )
        
        test_db_session.add(message)
        await test_db_session.commit()
        
        assert message.id is not None
        assert message.session_id == test_session.id
        assert message.role == "user"

    async def test_message_cascade_delete_session(
        self,
        test_db_session,
        test_session
    ):
        """Test cascade delete when session is deleted."""
        message = Message(
            session_id=test_session.id,
            user_id=test_session.user_id,
            role="user",
            content="Test message"
        )
        
        test_db_session.add(message)
        await test_db_session.commit()
        
        message_id = message.id
        
        # Delete session
        await test_db_session.delete(test_session)
        await test_db_session.commit()
        
        stmt = select(Message).where(Message.id == message_id)
        result = await test_db_session.execute(stmt)
        msg = result.scalar_one_or_none()
        
        assert msg is None

    async def test_message_roles(self, test_db_session, test_session, test_user):
        """Test different message roles."""
        roles = ["user", "assistant", "system"]
        
        for role in roles:
            message = Message(
                session_id=test_session.id,
                user_id=test_user.id,
                role=role,
                content=f"Message with role: {role}"
            )
            test_db_session.add(message)
        
        await test_db_session.commit()
        
        stmt = select(Message).where(Message.session_id == test_session.id)
        result = await test_db_session.execute(stmt)
        messages = result.scalars().all()
        
        assert len(messages) == 3

    async def test_message_timestamps(self, test_db_session, test_session, test_user):
        """Test message timestamps."""
        message = Message(
            session_id=test_session.id,
            user_id=test_user.id,
            role="user",
            content="Timestamped message"
        )
        
        test_db_session.add(message)
        await test_db_session.commit()
        
        assert message.created_at is not None
        assert message.updated_at is not None


# ==================== Query Tests ====================

@pytest.mark.asyncio
class TestDatabaseQueries:
    """Test complex database queries."""

    async def test_get_user_sessions(
        self,
        test_db_session,
        test_user,
        test_session
    ):
        """Test querying user sessions."""
        stmt = (
            select(UserSession)
            .where(UserSession.user_id == test_user.id)
        )
        result = await test_db_session.execute(stmt)
        sessions = result.scalars().all()
        
        assert len(sessions) >= 1
        assert all(s.user_id == test_user.id for s in sessions)

    async def test_get_session_messages(
        self,
        test_db_session,
        test_session,
        test_user
    ):
        """Test querying session messages."""
        # Create messages
        for i in range(3):
            message = Message(
                session_id=test_session.id,
                user_id=test_user.id,
                role="user" if i % 2 == 0 else "assistant",
                content=f"Message {i}"
            )
            test_db_session.add(message)
        
        await test_db_session.commit()
        
        stmt = (
            select(Message)
            .where(Message.session_id == test_session.id)
        )
        result = await test_db_session.execute(stmt)
        messages = result.scalars().all()
        
        assert len(messages) == 3

    async def test_filter_by_role(
        self,
        test_db_session,
        test_session,
        test_user
    ):
        """Test filtering messages by role."""
        # Create mixed messages
        for i in range(4):
            role = "user" if i % 2 == 0 else "assistant"
            message = Message(
                session_id=test_session.id,
                user_id=test_user.id,
                role=role,
                content=f"Message {i}"
            )
            test_db_session.add(message)
        
        await test_db_session.commit()
        
        # Query user messages
        stmt = (
            select(Message)
            .where(
                (Message.session_id == test_session.id) &
                (Message.role == "user")
            )
        )
        result = await test_db_session.execute(stmt)
        user_messages = result.scalars().all()
        
        assert all(m.role == "user" for m in user_messages)

    async def test_pagination(
        self,
        test_db_session,
        test_session,
        test_user
    ):
        """Test query pagination."""
        # Create 10 messages
        for i in range(10):
            message = Message(
                session_id=test_session.id,
                user_id=test_user.id,
                role="user",
                content=f"Message {i}"
            )
            test_db_session.add(message)
        
        await test_db_session.commit()
        
        # Get first page (limit 5)
        stmt = (
            select(Message)
            .where(Message.session_id == test_session.id)
            .limit(5)
            .offset(0)
        )
        result = await test_db_session.execute(stmt)
        page1 = result.scalars().all()
        
        assert len(page1) == 5

    async def test_order_by(
        self,
        test_db_session,
        test_session,
        test_user
    ):
        """Test ordering query results."""
        # Create messages
        for i in range(3):
            message = Message(
                session_id=test_session.id,
                user_id=test_user.id,
                role="user",
                content=f"Message {i}"
            )
            test_db_session.add(message)
        
        await test_db_session.commit()
        
        # Query ordered by created_at desc
        stmt = (
            select(Message)
            .where(Message.session_id == test_session.id)
            .order_by(Message.created_at.desc())
        )
        result = await test_db_session.execute(stmt)
        messages = result.scalars().all()
        
        # Verify order
        for i in range(len(messages) - 1):
            assert messages[i].created_at >= messages[i + 1].created_at


# ==================== Transaction Tests ====================

@pytest.mark.asyncio
class TestTransactions:
    """Test transaction handling."""

    async def test_transaction_rollback(self, test_db_session, test_user):
        """Test transaction rollback on error."""
        original_count = (
            await test_db_session.execute(select(User))
        ).scalars().all()
        
        try:
            # Create user (should rollback)
            user = User(
                email="rollback@example.com",
                username="rollback",
                hashed_password=hash_password("password123")
            )
            test_db_session.add(user)
            
            # Force error
            raise ValueError("Test error")
        except ValueError:
            await test_db_session.rollback()
        
        # Verify user not added
        result = await test_db_session.execute(
            select(User).where(User.email == "rollback@example.com")
        )
        user = result.scalar_one_or_none()
        
        assert user is None

    async def test_transaction_commit(self, test_db_session):
        """Test successful transaction commit."""
        user = User(
            email="commit@example.com",
            username="commit",
            hashed_password=hash_password("password123")
        )
        test_db_session.add(user)
        await test_db_session.commit()
        
        # Verify user exists
        result = await test_db_session.execute(
            select(User).where(User.email == "commit@example.com")
        )
        found_user = result.scalar_one_or_none()
        
        assert found_user is not None
        assert found_user.email == "commit@example.com"


# ==================== Data Validation Tests ====================

@pytest.mark.asyncio
class TestDataValidation:
    """Test data validation at database level."""

    async def test_email_not_null(self, test_db_session):
        """Test email not null constraint."""
        user = User(
            email=None,
            username="noemail",
            hashed_password=hash_password("password123")
        )
        
        test_db_session.add(user)
        
        with pytest.raises(IntegrityError):
            await test_db_session.commit()

    async def test_negative_tokens(self, test_db_session, test_session, test_user):
        """Test validation of token counts."""
        message = Message(
            session_id=test_session.id,
            user_id=test_user.id,
            role="user",
            content="Negative tokens",
            tokens_used=-1  # Invalid
        )
        
        test_db_session.add(message)
        await test_db_session.commit()
        
        # Should either be prevented or default to 0
        assert message.tokens_used >= 0
