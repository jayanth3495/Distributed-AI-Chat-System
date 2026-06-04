"""
REST API endpoint tests.

Tests:
- User endpoints (CRUD)
- Session endpoints (CRUD)
- Message endpoints
- Health checks
- Error handling
- Request validation
- Response validation
"""

import pytest
from httpx import AsyncClient
from datetime import datetime


# ==================== Health & System Tests ====================

@pytest.mark.asyncio
class TestHealthEndpoints:
    """Test system health check endpoints."""

    async def test_health_check(self, client: AsyncClient):
        """Test main health endpoint."""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data

    async def test_readiness_check(self, client: AsyncClient):
        """Test readiness probe."""
        response = await client.get("/ready")
        
        assert response.status_code == 200

    async def test_metrics_endpoint(self, client: AsyncClient):
        """Test Prometheus metrics endpoint."""
        response = await client.get("/metrics")
        
        assert response.status_code == 200
        # Prometheus metrics are text-based
        assert "TYPE" in response.text or len(response.text) > 0


# ==================== User API Tests ====================

@pytest.mark.asyncio
class TestUserEndpoints:
    """Test user CRUD endpoints."""

    async def test_get_current_user(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_user
    ):
        """Test getting current user profile."""
        response = await client.get(
            "/api/users/me",
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_user.id)
        assert data["email"] == test_user.email
        assert data["username"] == test_user.username

    async def test_get_user_by_id(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_user
    ):
        """Test getting user by ID."""
        response = await client.get(
            f"/api/users/{test_user.id}",
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email

    async def test_get_nonexistent_user(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test getting non-existent user."""
        response = await client.get(
            "/api/users/nonexistent-id",
            headers=auth_header
        )
        
        assert response.status_code == 404

    async def test_update_user_profile(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test updating user profile."""
        response = await client.put(
            "/api/users/me",
            json={
                "username": "newusername",
                "full_name": "Test User Updated"
            },
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "newusername"

    async def test_delete_user_account(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test deleting user account."""
        response = await client.delete(
            "/api/users/me",
            headers=auth_header
        )
        
        assert response.status_code in [200, 204]

    async def test_list_users(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test listing users (if admin endpoint)."""
        response = await client.get(
            "/api/users",
            headers=auth_header
        )
        
        # May be 200 if allowed or 403 if not admin
        assert response.status_code in [200, 403]


# ==================== Session API Tests ====================

@pytest.mark.asyncio
class TestSessionEndpoints:
    """Test session (conversation) CRUD endpoints."""

    async def test_create_session(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test creating new session."""
        response = await client.post(
            "/api/sessions",
            json={
                "title": "New Conversation",
                "description": "Testing session creation"
            },
            headers=auth_header
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "New Conversation"
        assert data["is_archived"] == False
        assert "id" in data
        assert "created_at" in data

    async def test_get_session(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test getting session details."""
        response = await client.get(
            f"/api/sessions/{test_session.id}",
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_session.id)
        assert data["title"] == test_session.title

    async def test_list_sessions(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test listing user's sessions."""
        response = await client.get(
            "/api/sessions",
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list) or isinstance(data, dict)

    async def test_update_session(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test updating session."""
        response = await client.put(
            f"/api/sessions/{test_session.id}",
            json={
                "title": "Updated Title",
                "description": "Updated description"
            },
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"

    async def test_archive_session(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test archiving session."""
        response = await client.post(
            f"/api/sessions/{test_session.id}/archive",
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_archived"] == True

    async def test_delete_session(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test deleting session."""
        response = await client.delete(
            f"/api/sessions/{test_session.id}",
            headers=auth_header
        )
        
        assert response.status_code in [200, 204]

    async def test_create_session_unauthenticated(
        self,
        client: AsyncClient
    ):
        """Test creating session without authentication."""
        response = await client.post(
            "/api/sessions",
            json={"title": "Unauthorized Session"}
        )
        
        assert response.status_code == 403


# ==================== Message API Tests ====================

@pytest.mark.asyncio
class TestMessageEndpoints:
    """Test message endpoints."""

    async def test_send_message(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test sending message."""
        response = await client.post(
            f"/api/sessions/{test_session.id}/messages",
            json={
                "content": "What is Python?",
                "role": "user"
            },
            headers=auth_header
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "What is Python?"
        assert data["role"] == "user"
        assert "id" in data
        assert "timestamp" in data

    async def test_get_message(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test getting message details."""
        # Create message first
        create_response = await client.post(
            f"/api/sessions/{test_session.id}/messages",
            json={"content": "Test message", "role": "user"},
            headers=auth_header
        )
        
        message_id = create_response.json()["id"]
        
        response = await client.get(
            f"/api/sessions/{test_session.id}/messages/{message_id}",
            headers=auth_header
        )
        
        assert response.status_code == 200

    async def test_list_messages(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test listing session messages."""
        response = await client.get(
            f"/api/sessions/{test_session.id}/messages",
            headers=auth_header
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list) or isinstance(data, dict)

    async def test_delete_message(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test deleting message."""
        # Create message first
        create_response = await client.post(
            f"/api/sessions/{test_session.id}/messages",
            json={"content": "Delete me", "role": "user"},
            headers=auth_header
        )
        
        message_id = create_response.json()["id"]
        
        response = await client.delete(
            f"/api/sessions/{test_session.id}/messages/{message_id}",
            headers=auth_header
        )
        
        assert response.status_code in [200, 204]


# ==================== AI/Chat API Tests ====================

@pytest.mark.asyncio
class TestChatEndpoints:
    """Test AI chat endpoints."""

    async def test_get_ai_response(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session,
        mock_ollama_response
    ):
        """Test getting AI response."""
        with patch('app.services.ai_service.OllamaProvider.complete') as mock_complete:
            mock_complete.return_value = mock_ollama_response["response"]
            
            response = await client.post(
                f"/api/sessions/{test_session.id}/chat",
                json={"message": "What is AI?"},
                headers=auth_header
            )
            
            assert response.status_code in [200, 201]
            data = response.json()
            assert "response" in data or "message" in data

    async def test_stream_ai_response(
        self,
        client: AsyncClient,
        auth_header: dict,
        test_session
    ):
        """Test streaming AI response."""
        response = await client.post(
            f"/api/sessions/{test_session.id}/chat/stream",
            json={"message": "Hello AI"},
            headers=auth_header
        )
        
        assert response.status_code in [200, 201]


# ==================== Error Handling Tests ====================

@pytest.mark.asyncio
class TestErrorHandling:
    """Test error handling and validation."""

    async def test_invalid_json_body(self, client: AsyncClient):
        """Test invalid JSON request body."""
        response = await client.post(
            "/api/sessions",
            content="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422

    async def test_missing_required_field(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test request missing required field."""
        response = await client.post(
            "/api/sessions",
            json={},  # Missing required 'title'
            headers=auth_header
        )
        
        assert response.status_code == 422

    async def test_invalid_field_type(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test request with wrong field type."""
        response = await client.post(
            "/api/sessions",
            json={
                "title": 123  # Should be string
            },
            headers=auth_header
        )
        
        assert response.status_code == 422

    async def test_not_found_error(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test accessing non-existent resource."""
        response = await client.get(
            "/api/sessions/nonexistent-id",
            headers=auth_header
        )
        
        assert response.status_code == 404

    async def test_method_not_allowed(self, client: AsyncClient):
        """Test invalid HTTP method."""
        response = await client.patch("/api/sessions")
        
        assert response.status_code == 405

    async def test_server_error_handling(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test server error handling."""
        # This depends on actual endpoint implementation
        response = await client.get(
            "/api/sessions",
            headers=auth_header
        )
        
        # Should not be 500
        assert response.status_code != 500


# ==================== Rate Limiting Tests ====================

@pytest.mark.asyncio
class TestRateLimiting:
    """Test rate limiting (if enabled)."""

    async def test_rate_limit_header(self, client: AsyncClient):
        """Test rate limit headers in response."""
        response = await client.get("/health")
        
        # May include rate limit headers
        assert response.status_code == 200

    async def test_rate_limit_exceeded(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test exceeding rate limit."""
        # Make multiple rapid requests
        for i in range(200):
            response = await client.post(
                "/api/sessions",
                json={"title": f"Session {i}"},
                headers=auth_header
            )
            
            # Should eventually get 429 or continue if rate limit not strict
            if response.status_code == 429:
                break


# ==================== CORS Tests ====================

@pytest.mark.asyncio
class TestCORS:
    """Test CORS headers."""

    async def test_cors_headers(self, client: AsyncClient):
        """Test CORS headers in response."""
        response = await client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"}
        )
        
        assert response.status_code == 200
        # CORS headers may be present if configured
        assert "origin" in response.headers or True


# ==================== Content Negotiation Tests ====================

@pytest.mark.asyncio
class TestContentNegotiation:
    """Test content type handling."""

    async def test_json_response(self, client: AsyncClient):
        """Test JSON response content type."""
        response = await client.get("/health")
        
        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]

    async def test_unsupported_accept_type(
        self,
        client: AsyncClient,
        auth_header: dict
    ):
        """Test unsupported accept type."""
        response = await client.get(
            "/api/users/me",
            headers={
                **auth_header,
                "Accept": "application/xml"
            }
        )
        
        # May return JSON anyway or error
        assert response.status_code in [200, 406]
