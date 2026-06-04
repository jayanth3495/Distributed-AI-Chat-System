"""
Authentication and authorization tests.

Tests:
- User registration
- User login
- Token validation
- Password hashing
- JWT token management
- Permission checks
- Session management
"""

import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta
from jose import jwt, JWTError

from app.core.security import (
    create_access_token,
    verify_password,
    hash_password,
    decode_token,
    verify_token
)


# ==================== User Registration Tests ====================

@pytest.mark.asyncio
class TestUserRegistration:
    """Test user registration endpoints."""

    async def test_register_success(
        self,
        client: AsyncClient,
        user_registration_data: dict
    ):
        """Test successful user registration."""
        response = await client.post(
            "/api/auth/register",
            json=user_registration_data
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == user_registration_data["email"]
        assert data["username"] == user_registration_data["username"]
        assert "id" in data
        assert "created_at" in data
        assert data["is_verified"] == False  # Not verified by default

    async def test_register_duplicate_email(
        self,
        client: AsyncClient,
        test_user,
        user_registration_data: dict
    ):
        """Test registration with duplicate email."""
        user_registration_data["email"] = test_user.email
        
        response = await client.post(
            "/api/auth/register",
            json=user_registration_data
        )
        
        assert response.status_code == 400
        assert "email" in response.json()["detail"].lower()

    async def test_register_invalid_email(self, client: AsyncClient):
        """Test registration with invalid email."""
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "invalid-email",
                "username": "newuser",
                "password": "SecurePass123!",
                "password_confirm": "SecurePass123!"
            }
        )
        
        assert response.status_code == 422

    async def test_register_weak_password(self, client: AsyncClient):
        """Test registration with weak password."""
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": "newuser",
                "password": "weak",
                "password_confirm": "weak"
            }
        )
        
        assert response.status_code == 422

    async def test_register_password_mismatch(self, client: AsyncClient):
        """Test registration with mismatched passwords."""
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": "newuser",
                "password": "SecurePass123!",
                "password_confirm": "DifferentPass123!"
            }
        )
        
        assert response.status_code == 422

    async def test_register_missing_fields(self, client: AsyncClient):
        """Test registration with missing required fields."""
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com"
                # Missing username and password
            }
        )
        
        assert response.status_code == 422


# ==================== User Login Tests ====================

@pytest.mark.asyncio
class TestUserLogin:
    """Test user login endpoints."""

    async def test_login_success(
        self,
        client: AsyncClient,
        test_user,
        user_login_data: dict
    ):
        """Test successful login."""
        response = await client.post(
            "/api/auth/login",
            json=user_login_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["id"] == str(test_user.id)
        assert data["user"]["email"] == test_user.email

    async def test_login_invalid_email(
        self,
        client: AsyncClient,
        user_login_data: dict
    ):
        """Test login with non-existent email."""
        user_login_data["email"] = "nonexistent@example.com"
        
        response = await client.post(
            "/api/auth/login",
            json=user_login_data
        )
        
        assert response.status_code == 401
        assert "Invalid credentials" in response.json()["detail"]

    async def test_login_wrong_password(
        self,
        client: AsyncClient,
        user_login_data: dict
    ):
        """Test login with wrong password."""
        user_login_data["password"] = "wrongpassword"
        
        response = await client.post(
            "/api/auth/login",
            json=user_login_data
        )
        
        assert response.status_code == 401
        assert "Invalid credentials" in response.json()["detail"]

    async def test_login_inactive_user(
        self,
        client: AsyncClient,
        test_db_session,
        user_login_data: dict
    ):
        """Test login with inactive user."""
        from app.models.user import User
        from app.core.security import hash_password
        
        # Create inactive user
        user = User(
            email="inactive@example.com",
            username="inactive",
            hashed_password=hash_password("password123"),
            is_active=False
        )
        test_db_session.add(user)
        await test_db_session.commit()
        
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "inactive@example.com",
                "password": "password123"
            }
        )
        
        assert response.status_code == 401
        assert "User account is inactive" in response.json()["detail"]

    async def test_login_unverified_user(
        self,
        client: AsyncClient,
        test_db_session,
        user_login_data: dict
    ):
        """Test login with unverified user (if email verification is required)."""
        from app.models.user import User
        from app.core.security import hash_password
        
        # Create unverified user
        user = User(
            email="unverified@example.com",
            username="unverified",
            hashed_password=hash_password("password123"),
            is_active=True,
            is_verified=False
        )
        test_db_session.add(user)
        await test_db_session.commit()
        
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "unverified@example.com",
                "password": "password123"
            }
        )
        
        # Allow login even if unverified (or return 403 if email verification required)
        assert response.status_code in [200, 403]

    async def test_login_missing_fields(self, client: AsyncClient):
        """Test login with missing required fields."""
        response = await client.post(
            "/api/auth/login",
            json={"email": "test@example.com"}
            # Missing password
        )
        
        assert response.status_code == 422


# ==================== Token Tests ====================

@pytest.mark.asyncio
class TestTokenManagement:
    """Test JWT token creation and validation."""

    def test_create_access_token(self, test_user):
        """Test access token creation."""
        token = create_access_token(
            data={"sub": str(test_user.id), "email": test_user.email}
        )
        
        assert isinstance(token, str)
        assert len(token.split(".")) == 3  # JWT has 3 parts

    def test_create_access_token_with_expiration(self, test_user):
        """Test token creation with custom expiration."""
        expires_delta = timedelta(hours=24)
        token = create_access_token(
            data={"sub": str(test_user.id)},
            expires_delta=expires_delta
        )
        
        assert isinstance(token, str)

    def test_decode_valid_token(self, test_user):
        """Test decoding valid token."""
        token = create_access_token(
            data={"sub": str(test_user.id), "email": test_user.email}
        )
        
        payload = jwt.decode(
            token,
            "test-secret-key-for-testing-only",
            algorithms=["HS256"]
        )
        
        assert payload["sub"] == str(test_user.id)
        assert payload["email"] == test_user.email
        assert "exp" in payload

    def test_decode_expired_token(self, test_user):
        """Test decoding expired token."""
        # Create token that expires immediately
        expires_delta = timedelta(seconds=-1)
        token = create_access_token(
            data={"sub": str(test_user.id)},
            expires_delta=expires_delta
        )
        
        with pytest.raises(JWTError):
            jwt.decode(
                token,
                "test-secret-key-for-testing-only",
                algorithms=["HS256"]
            )

    def test_decode_invalid_token(self):
        """Test decoding invalid token."""
        with pytest.raises(JWTError):
            jwt.decode(
                "invalid.token.format",
                "test-secret-key-for-testing-only",
                algorithms=["HS256"]
            )

    async def test_protected_endpoint_with_valid_token(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test accessing protected endpoint with valid token."""
        response = await client.get(
            "/api/auth/me",
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"

    async def test_protected_endpoint_without_token(
        self,
        client: AsyncClient
    ):
        """Test accessing protected endpoint without token."""
        response = await client.get("/api/auth/me")
        
        assert response.status_code == 403
        assert "Not authenticated" in response.json()["detail"]

    async def test_protected_endpoint_with_invalid_token(
        self,
        client: AsyncClient
    ):
        """Test accessing protected endpoint with invalid token."""
        response = await client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid.token"}
        )
        
        assert response.status_code == 403

    async def test_protected_endpoint_with_expired_token(
        self,
        client: AsyncClient,
        test_user
    ):
        """Test accessing protected endpoint with expired token."""
        expires_delta = timedelta(seconds=-1)
        token = create_access_token(
            data={"sub": str(test_user.id)},
            expires_delta=expires_delta
        )
        
        response = await client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403


# ==================== Password Tests ====================

@pytest.mark.asyncio
class TestPasswordManagement:
    """Test password hashing and verification."""

    def test_hash_password(self):
        """Test password hashing."""
        password = "SecurePassword123!"
        hashed = hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 0
        assert isinstance(hashed, str)

    def test_hash_password_different_each_time(self):
        """Test that hashing produces different results each time."""
        password = "SecurePassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        
        # Hashes should be different (due to salt)
        assert hash1 != hash2

    def test_verify_password_success(self):
        """Test successful password verification."""
        password = "SecurePassword123!"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) == True

    def test_verify_password_failure(self):
        """Test failed password verification."""
        password = "SecurePassword123!"
        hashed = hash_password(password)
        
        assert verify_password("WrongPassword123!", hashed) == False

    async def test_change_password(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test changing user password."""
        response = await client.post(
            "/api/auth/change-password",
            json={
                "current_password": "password123",
                "new_password": "NewPassword123!",
                "new_password_confirm": "NewPassword123!"
            },
            headers=auth_header
        )
        
        assert response.status_code == 200
        assert "message" in response.json()

    async def test_change_password_wrong_current(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test changing password with wrong current password."""
        response = await client.post(
            "/api/auth/change-password",
            json={
                "current_password": "wrongpassword",
                "new_password": "NewPassword123!",
                "new_password_confirm": "NewPassword123!"
            },
            headers=auth_header
        )
        
        assert response.status_code == 401

    async def test_forgot_password(self, client: AsyncClient, test_user):
        """Test password reset request."""
        response = await client.post(
            "/api/auth/forgot-password",
            json={"email": test_user.email}
        )
        
        assert response.status_code == 200
        assert "email" in response.json()


# ==================== Authorization Tests ====================

@pytest.mark.asyncio
class TestAuthorization:
    """Test authorization and permission checks."""

    async def test_access_own_profile(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_user
    ):
        """Test user can access own profile."""
        response = await client.get(
            f"/api/users/{test_user.id}",
            headers=auth_header
        )
        
        assert response.status_code == 200

    async def test_cannot_access_other_profile(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_user_2
    ):
        """Test user cannot access other user's profile."""
        response = await client.get(
            f"/api/users/{test_user_2.id}",
            headers=auth_header
        )
        
        # Should be 403 Forbidden or 404
        assert response.status_code in [403, 404]

    async def test_access_own_sessions(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test user can access own sessions."""
        response = await client.get(
            f"/api/sessions/{test_session.id}",
            headers=auth_header
        )
        
        assert response.status_code == 200

    async def test_cannot_access_other_sessions(
        self,
        client: AsyncClient,
        test_db_session,
        test_user,
        test_user_2
    ):
        """Test user cannot access other user's sessions."""
        from app.models.session import Session as UserSession
        
        # Create session for user_2
        other_session = UserSession(
            user_id=test_user_2.id,
            title="Other User's Session"
        )
        test_db_session.add(other_session)
        await test_db_session.commit()
        
        token = create_access_token(
            data={"sub": str(test_user.id)}
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = await client.get(
            f"/api/sessions/{other_session.id}",
            headers=headers
        )
        
        assert response.status_code in [403, 404]
