# API Documentation

Complete API reference for the Distributed AI Chat System including authentication, chat, WebSocket, and monitoring endpoints.

## Table of Contents

- [Base URL & Authentication](#base-url--authentication)
- [Authentication APIs](#authentication-apis)
- [Chat APIs](#chat-apis)
- [WebSocket API](#websocket-api)
- [Health Check APIs](#health-check-apis)
- [Error Responses](#error-responses)
- [Rate Limiting](#rate-limiting)
- [Security Considerations](#security-considerations)

---

## Base URL & Authentication

### Base URL

```
http://localhost:8000/api
ws://localhost:8000/ws
```

For production environments, use HTTPS and WSS protocols.

### Authentication

All protected endpoints require JWT authentication via the `Authorization` header:

```
Authorization: Bearer <access_token>
```

**Token Details:**
- **Type:** JWT (JSON Web Token)
- **Algorithm:** HS256
- **Expiration:** Configurable (default: 60 minutes)
- **Issued by:** `/api/auth/login` and `/api/auth/refresh`
- **Contains:** User ID (`sub` claim) and token type

---

## Authentication APIs

### 1. User Registration

Register a new user account.

**Endpoint:** `POST /api/auth/register`

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "full_name": "John Doe"
}
```

**Request Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| email | string | Yes | Valid email address (must be unique) |
| password | string | Yes | Minimum 8 characters. Must contain: uppercase, lowercase, digit, special character |
| full_name | string | No | User's full name (max 255 characters) |

**Response (201 Created):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "full_name": "John Doe",
  "username": "johndoe",
  "created_at": "2026-06-03T10:30:45.123456",
  "is_active": true,
  "is_verified": false
}
```

**Error Responses:**
- `400 Bad Request` - Email already registered, invalid email format, or weak password
- `422 Unprocessable Entity` - Validation error
- `429 Too Many Requests` - Rate limit exceeded

**Example cURL:**
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!",
    "full_name": "John Doe"
  }'
```

---

### 2. User Login

Authenticate user and receive access token.

**Endpoint:** `POST /api/auth/login`

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Request Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| email | string | Yes | Registered email address |
| password | string | Yes | Account password |

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "session_id": "550e8400-e29b-41d4-a716-446655440001",
  "expires_in": 3600
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| access_token | string | JWT token for API requests |
| token_type | string | Always "bearer" |
| session_id | string | Unique session identifier |
| expires_in | integer | Token expiration time in seconds |

**Error Responses:**
- `401 Unauthorized` - Invalid credentials or inactive user
- `429 Too Many Requests` - Too many login attempts
- `422 Unprocessable Entity` - Validation error

**Example cURL:**
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!"
  }'
```

---

### 3. Refresh Token

Refresh access token using previous token.

**Endpoint:** `POST /api/auth/refresh`

**Request Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Error Responses:**
- `401 Unauthorized` - Invalid or expired token
- `422 Unprocessable Entity` - Validation error

---

## Chat APIs

### 1. Get Current User

Retrieve current authenticated user's profile.

**Endpoint:** `GET /api/chat/me`

**Request Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200 OK):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "full_name": "John Doe"
}
```

**Error Responses:**
- `401 Unauthorized` - Missing or invalid token
- `404 Not Found` - User not found

**Example cURL:**
```bash
curl -X GET http://localhost:8000/api/chat/me \
  -H "Authorization: Bearer <access_token>"
```

---

### 2. List Sessions

Get all chat sessions for current user.

**Endpoint:** `GET /api/chat/sessions`

**Request Headers:**
```
Authorization: Bearer <access_token>
```

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| skip | integer | No | Number of sessions to skip (default: 0) |
| limit | integer | No | Maximum sessions to return (default: 50, max: 100) |

**Response (200 OK):**
```json
[
  {
    "id": "session-001",
    "title": "General Chat",
    "status": "active",
    "summary": "Discussion about AI",
    "created_at": "2026-06-03T10:30:45.123456",
    "updated_at": "2026-06-03T10:35:45.123456"
  },
  {
    "id": "session-002",
    "title": "Technical Questions",
    "status": "archived",
    "summary": null,
    "created_at": "2026-06-02T15:20:30.123456",
    "updated_at": "2026-06-02T16:45:30.123456"
  }
]
```

**Error Responses:**
- `401 Unauthorized` - Missing or invalid token

**Example cURL:**
```bash
curl -X GET "http://localhost:8000/api/chat/sessions?limit=50" \
  -H "Authorization: Bearer <access_token>"
```

---

### 3. Create Session

Create a new chat session.

**Endpoint:** `POST /api/chat/session`

**Request Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "title": "My New Chat"
}
```

**Request Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| title | string | No | Session title (max 255 characters) |

**Response (201 Created):**
```json
{
  "id": "session-003",
  "title": "My New Chat",
  "status": "active",
  "summary": null,
  "created_at": "2026-06-03T11:00:00.123456",
  "updated_at": "2026-06-03T11:00:00.123456"
}
```

**Error Responses:**
- `400 Bad Request` - Invalid title format
- `401 Unauthorized` - Missing or invalid token
- `422 Unprocessable Entity` - Validation error

**Example cURL:**
```bash
curl -X POST http://localhost:8000/api/chat/session \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My New Chat"
  }'
```

---

### 4. Get Session

Retrieve specific chat session details.

**Endpoint:** `GET /api/chat/session/{session_id}`

**Request Headers:**
```
Authorization: Bearer <access_token>
```

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| session_id | string | The session identifier |

**Response (200 OK):**
```json
{
  "id": "session-001",
  "title": "General Chat",
  "status": "active",
  "summary": "Discussion about AI and machine learning",
  "created_at": "2026-06-03T10:30:45.123456",
  "updated_at": "2026-06-03T10:35:45.123456"
}
```

**Error Responses:**
- `401 Unauthorized` - Missing or invalid token
- `404 Not Found` - Session not found or unauthorized access

**Example cURL:**
```bash
curl -X GET http://localhost:8000/api/chat/session/session-001 \
  -H "Authorization: Bearer <access_token>"
```

---

### 5. Recover Session

Recover a session with history and active status information.

**Endpoint:** `GET /api/chat/session/{session_id}/recover`

**Request Headers:**
```
Authorization: Bearer <access_token>
```

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| limit | integer | No | Message history limit (1-100, default: 20) |

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| session_id | string | The session identifier |

**Response (200 OK):**
```json
{
  "session": {
    "id": "session-001",
    "title": "General Chat",
    "status": "active",
    "summary": "Discussion about AI",
    "created_at": "2026-06-03T10:30:45.123456",
    "updated_at": "2026-06-03T10:35:45.123456"
  },
  "active_session": {
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "session_id": "session-001",
    "status": "active",
    "created_at": "2026-06-03T10:30:45.123456",
    "last_seen_at": "2026-06-03T10:35:45.123456",
    "last_outbound_id": "1717425345123-0"
  },
  "pending_inbound": 2,
  "recent_messages": [
    {
      "id": "msg-001",
      "sender": "user",
      "role": "user",
      "content": "Hello, how are you?",
      "content_type": "text/plain",
      "created_at": "2026-06-03T10:31:00.123456",
      "updated_at": "2026-06-03T10:31:00.123456"
    }
  ]
}
```

**Error Responses:**
- `401 Unauthorized` - Missing or invalid token
- `404 Not Found` - Session not found

---

### 6. Get Message History

Retrieve message history for a session.

**Endpoint:** `GET /api/chat/history/{session_id}`

**Request Headers:**
```
Authorization: Bearer <access_token>
```

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| limit | integer | No | Messages to return (1-200, default: 50) |
| offset | integer | No | Number to skip (default: 0) |

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| session_id | string | The session identifier |

**Response (200 OK):**
```json
{
  "session_id": "session-001",
  "messages": [
    {
      "id": "msg-001",
      "sender": "user",
      "role": "user",
      "content": "What is machine learning?",
      "content_type": "text/plain",
      "created_at": "2026-06-03T10:31:00.123456",
      "updated_at": "2026-06-03T10:31:00.123456"
    },
    {
      "id": "msg-002",
      "sender": "assistant",
      "role": "assistant",
      "content": "Machine learning is a subset of artificial intelligence...",
      "content_type": "text/plain",
      "created_at": "2026-06-03T10:31:15.123456",
      "updated_at": "2026-06-03T10:31:15.123456"
    }
  ]
}
```

**Error Responses:**
- `401 Unauthorized` - Missing or invalid token
- `404 Not Found` - Session not found

**Example cURL:**
```bash
curl -X GET "http://localhost:8000/api/chat/history/session-001?limit=50&offset=0" \
  -H "Authorization: Bearer <access_token>"
```

---

### 7. Send Message

Send a message to chat session (REST endpoint).

**Endpoint:** `POST /api/chat/message`

**Request Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| session_id | string | Yes | Target session ID |

**Request Body:**
```json
{
  "content": "What is artificial intelligence?"
}
```

**Request Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| content | string | Yes | Message content (1-10000 characters) |

**Response (200 OK):**
```json
{
  "status": "queued",
  "session_id": "session-001",
  "conversation_id": "conv-123",
  "cached": false
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| status | string | Message status (queued, processing, completed) |
| session_id | string | Target session ID |
| conversation_id | string | Associated conversation ID |
| cached | boolean | Whether response was cached |

**Error Responses:**
- `400 Bad Request` - Invalid message content
- `401 Unauthorized` - Missing or invalid token
- `404 Not Found` - Session not found
- `429 Too Many Requests` - Rate limit exceeded
- `422 Unprocessable Entity` - Validation error

**Example cURL:**
```bash
curl -X POST "http://localhost:8000/api/chat/message?session_id=session-001" \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "What is artificial intelligence?"
  }'
```

---

### 8. Delete Session

Delete a chat session.

**Endpoint:** `DELETE /api/chat/session/{session_id}`

**Request Headers:**
```
Authorization: Bearer <access_token>
```

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| session_id | string | The session identifier |

**Response (200 OK):**
```json
{
  "deleted": true,
  "session_id": "session-001"
}
```

**Error Responses:**
- `401 Unauthorized` - Missing or invalid token
- `404 Not Found` - Session not found

**Example cURL:**
```bash
curl -X DELETE http://localhost:8000/api/chat/session/session-001 \
  -H "Authorization: Bearer <access_token>"
```

---

## WebSocket API

### WebSocket Connection

Establish real-time bidirectional communication for chat.

**Endpoint:** `WS /ws`

**Connection Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| token | string | Yes (query) | JWT access token as query parameter OR Authorization header |
| session_id | string | Yes (query) | Target session ID |
| last_id | string | No (query) | Last message ID to resume from (default: "$" for new) |
| recover | string | No (query) | "true" to recover session history (default: "false") |

**Connection Methods:**

**Method 1: Bearer Token in Header**
```
Authorization: Bearer <access_token>
ws://localhost:8000/ws?session_id=session-001&last_id=$&recover=true
```

**Method 2: Token in Query Parameter**
```
ws://localhost:8000/ws?token=<access_token>&session_id=session-001&last_id=$&recover=true
```

---

### WebSocket Message Types

#### Outgoing Messages (Server → Client)

**1. User Message Response**
```json
{
  "type": "user_message",
  "id": "msg-001",
  "session_id": "session-001",
  "content": "What is AI?",
  "created_at": "2026-06-03T10:31:00.123456"
}
```

**2. Assistant Message Response**
```json
{
  "type": "assistant_message",
  "id": "msg-002",
  "session_id": "session-001",
  "content": "Artificial Intelligence (AI) is...",
  "created_at": "2026-06-03T10:31:15.123456"
}
```

**3. Session Recovery History**
```json
{
  "type": "session_recovery_history",
  "session_id": "session-001",
  "messages": [
    {
      "id": "msg-001",
      "sender": "user",
      "role": "user",
      "content": "Previous message...",
      "content_type": "text/plain",
      "created_at": "2026-06-03T10:30:00.123456",
      "updated_at": "2026-06-03T10:30:00.123456"
    }
  ]
}
```

**4. Session Recovery Status**
```json
{
  "type": "session_recovery",
  "session_id": "session-001",
  "recovered": true,
  "pending_inbound": 2,
  "active_session": {
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "session_id": "session-001",
    "status": "active",
    "created_at": "2026-06-03T10:30:45.123456",
    "last_seen_at": "2026-06-03T10:35:45.123456",
    "last_outbound_id": "1717425345123-0"
  }
}
```

**5. Heartbeat/Ping**
```json
{
  "type": "ping",
  "timestamp": "2026-06-03T10:35:00.123456"
}
```

#### Incoming Messages (Client → Server)

**Send User Message:**
```json
{
  "type": "message",
  "content": "What is machine learning?",
  "session_id": "session-001"
}
```

**Required Fields:**

| Field | Type | Description |
|-------|------|-------------|
| type | string | Message type (usually "message") |
| content | string | Message content (1-10000 characters) |
| session_id | string | Target session ID |

---

### WebSocket Error Responses

**Authentication Failure:**
```
Connection rejected with code: 1008 (Policy Violation)
Reason: Missing authentication token | Invalid token | User inactive
```

**Session Not Found:**
```
Connection rejected with code: 1008 (Policy Violation)
Reason: Missing session_id | Invalid session_id
```

**Message Too Large:**
```json
{
  "type": "error",
  "code": "message_too_large",
  "message": "Message exceeds maximum size of 1MB"
}
```

**Rate Limit Exceeded:**
```json
{
  "type": "error",
  "code": "rate_limit_exceeded",
  "message": "Too many messages. Please wait before sending another."
}
```

---

### WebSocket Connection Example

**JavaScript/Node.js:**

```javascript
// Connect with authentication header
const token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...";
const sessionId = "session-001";
const ws = new WebSocket(
  `ws://localhost:8000/ws?session_id=${sessionId}&last_id=$&recover=true`,
  {
    headers: {
      "Authorization": `Bearer ${token}`
    }
  }
);

// Connection established
ws.onopen = () => {
  console.log("Connected to WebSocket");
  
  // Send a message
  ws.send(JSON.stringify({
    type: "message",
    content: "Hello, AI!",
    session_id: sessionId
  }));
};

// Receive messages
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log("Received:", message);
};

// Handle errors
ws.onerror = (error) => {
  console.error("WebSocket error:", error);
};

// Connection closed
ws.onclose = () => {
  console.log("Disconnected from WebSocket");
};
```

**Python:**

```python
import asyncio
import json
import websockets

async def chat():
    token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    session_id = "session-001"
    uri = f"ws://localhost:8000/ws?session_id={session_id}&token={token}"
    
    async with websockets.connect(uri) as websocket:
        # Send message
        await websocket.send(json.dumps({
            "type": "message",
            "content": "Hello, AI!",
            "session_id": session_id
        }))
        
        # Receive messages
        async for message in websocket:
            print("Received:", json.loads(message))

asyncio.run(chat())
```

---

## Health Check APIs

### 1. Live Probe

Health check for pod/process liveness.

**Endpoint:** `GET /api/health/live`

**Response (200 OK):**
```json
{
  "status": "ok",
  "detail": "alive"
}
```

**Use Case:** Kubernetes liveness probe

**Example cURL:**
```bash
curl http://localhost:8000/api/health/live
```

---

### 2. Ready Probe

Health check for pod/process readiness.

**Endpoint:** `GET /api/health/ready`

**Response (200 OK):**
```json
{
  "status": "ok",
  "detail": "ready"
}
```

**Use Case:** Kubernetes readiness probe

**Example cURL:**
```bash
curl http://localhost:8000/api/health/ready
```

---

### 3. Metrics Endpoint

Prometheus metrics for monitoring.

**Endpoint:** `GET /metrics`

**Response:** Text format (Prometheus format)

```
# HELP http_requests_total Total HTTP requests
# TYPE http_requests_total counter
http_requests_total{method="GET",endpoint="/chat/me",status="200"} 42.0

# HELP http_request_duration_seconds HTTP request duration in seconds
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{endpoint="/chat/me",le="0.1"} 35.0
```

**Example cURL:**
```bash
curl http://localhost:8000/metrics
```

---

## Error Responses

### Error Response Format

All error responses follow a consistent format:

```json
{
  "detail": "Error message describing what went wrong",
  "status": "error_type"
}
```

### Common HTTP Status Codes

| Status | Code | Description |
|--------|------|-------------|
| 200 | OK | Request succeeded |
| 201 | Created | Resource created successfully |
| 400 | Bad Request | Invalid request format or parameters |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 422 | Unprocessable Entity | Validation error in request body |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |

---

### Error Response Examples

**400 Bad Request - Invalid Email:**
```json
{
  "detail": "Email already registered",
  "status": "bad_request"
}
```

**401 Unauthorized - Invalid Token:**
```json
{
  "detail": "Invalid token",
  "status": "unauthorized"
}
```

**404 Not Found - Session Missing:**
```json
{
  "detail": "Chat session not found",
  "status": "not_found"
}
```

**422 Unprocessable Entity - Validation:**
```json
{
  "detail": [
    {
      "loc": ["body", "password"],
      "msg": "Password must contain at least one uppercase letter",
      "type": "value_error"
    }
  ],
  "status": "validation_error"
}
```

**429 Too Many Requests:**
```json
{
  "detail": "Rate limit exceeded. Please wait before sending another message.",
  "status": "rate_limit_exceeded",
  "retry_after": 30
}
```

---

## Rate Limiting

### Rate Limit Headers

All responses include rate limit information:

| Header | Description |
|--------|-------------|
| X-RateLimit-Limit | Maximum requests allowed in time window |
| X-RateLimit-Remaining | Remaining requests in current window |
| X-RateLimit-Reset | Unix timestamp when limit resets |
| Retry-After | Seconds to wait before retrying (on 429) |

**Example Response Headers:**
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1717428000
```

### Rate Limit Policies

| Endpoint | Limit | Window |
|----------|-------|--------|
| Registration | 5 | per 15 minutes |
| Login | 10 | per 15 minutes |
| Send Message | 20 | per 60 seconds |
| WebSocket Messages | 100 | per 60 seconds |

---

## Security Considerations

### Password Requirements

Passwords must meet the following criteria:

- **Minimum length:** 8 characters
- **Maximum length:** 256 characters
- **Must include:**
  - At least one uppercase letter (A-Z)
  - At least one lowercase letter (a-z)
  - At least one digit (0-9)
  - At least one special character (!@#$%^&*()_+-=[]{}|;:,.<>?)

### Input Validation

- Email addresses validated per RFC 5321
- Message content limited to 10,000 characters
- Session titles limited to 255 characters
- All inputs sanitized for injection attacks

### HTTPS/TLS

- Always use HTTPS in production
- TLS 1.2 or higher required
- Valid SSL certificate required
- HTTP to HTTPS redirect enforced

### JWT Token Security

- Tokens issued with signed expiration
- Tokens cannot be renewed indefinitely
- Token validation on every protected request
- Refresh tokens have longer expiration than access tokens

### CORS Configuration

Cross-Origin Resource Sharing (CORS) configured with:
- Whitelisted origins only
- Credentials allowed
- Specific HTTP methods permitted
- Security headers enforced

---

## API Usage Patterns

### Typical Authentication Flow

```
1. POST /api/auth/register          → Create account
2. POST /api/auth/login             → Get access_token
3. GET /api/chat/me (with token)    → Verify authentication
4. POST /api/chat/session           → Create chat session
5. WS /ws (with token)              → Connect to WebSocket
6. Send messages via WebSocket      → Real-time chat
```

### Session Recovery Flow

```
1. WS /ws?recover=true&last_id=<id> → Connect and request recovery
2. Receive session_recovery_history  → Get recent messages
3. Receive session_recovery          → Session state
4. Receive pending messages          → Messages sent while offline
5. Ready for new messages            → Fully recovered
```

### Error Handling Best Practices

```python
import asyncio
import httpx

async def safe_api_call():
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8000/api/chat/message",
                json={"content": "Hello"},
                params={"session_id": "session-001"},
                headers={"Authorization": f"Bearer {token}"},
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
    
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            # Handle rate limit
            retry_after = e.response.headers.get("Retry-After", 60)
            print(f"Rate limited. Retry after {retry_after} seconds")
        elif e.response.status_code == 401:
            # Handle authentication error
            print("Authentication failed. Please re-login.")
        else:
            print(f"API error: {e.response.status_code}")
    
    except asyncio.TimeoutError:
        print("Request timeout")
    except Exception as e:
        print(f"Unexpected error: {e}")
```

---

## Testing the API

### Using cURL

```bash
# Register
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email":"test@example.com",
    "password":"Test123!@#",
    "full_name":"Test User"
  }'

# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email":"test@example.com",
    "password":"Test123!@#"
  }'

# Get current user (replace TOKEN with actual token)
curl -X GET http://localhost:8000/api/chat/me \
  -H "Authorization: Bearer TOKEN"

# Create session
curl -X POST http://localhost:8000/api/chat/session \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"My Chat"}'
```

### Using Postman

1. Create collection "AI Chat API"
2. Add environment variable: `base_url` = `http://localhost:8000`
3. Add environment variable: `token` = (empty initially)
4. Create requests:
   - POST `/api/auth/register` (body: raw JSON)
   - POST `/api/auth/login` (body: raw JSON, set `token` from response)
   - GET `/api/chat/me` (header: `Authorization: Bearer {{token}}`)
   - POST `/api/chat/session` (header: auth, body: JSON)

### Using OpenAPI/Swagger

Access interactive API documentation:
```
http://localhost:8000/docs              (Swagger UI)
http://localhost:8000/redoc             (ReDoc)
http://localhost:8000/openapi.json      (OpenAPI spec)
```

---

## API Versioning

**Current API Version:** 1.0

**Version Strategy:**
- Breaking changes → Major version increment (v2, v3)
- New features (backward compatible) → Minor version increment
- Bug fixes → Patch version increment

**Future versions will be accessible at:**
```
/api/v2/...
/api/v3/...
```

---

## Support & Monitoring

### Request Logging

All API requests are logged with:
- Request ID (correlation ID)
- User ID
- IP address
- HTTP method and path
- Response status and duration
- Error details (if applicable)

View logs in structured JSON format in `logs/api.log`

### Metrics Available

Access Prometheus metrics at `/metrics`:
- HTTP request duration (latency)
- Request counts by endpoint
- Error rates by status code
- WebSocket connection counts
- AI processing metrics
- Queue processing metrics

---

## Changelog

### Version 1.0 (Current)

**Initial Release**
- User authentication (register, login, refresh)
- Chat session management (CRUD)
- Message history retrieval
- WebSocket real-time communication
- Session recovery mechanism
- Health check endpoints
- Rate limiting
- Comprehensive error handling

---

**Last Updated:** June 3, 2026

**Documentation Maintainers:** Development Team

For questions or bug reports, contact: support@aichat.local
