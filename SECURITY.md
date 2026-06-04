# Security Features Implementation

## Overview

This document outlines the comprehensive security features implemented for the Distributed AI Chat system. All security measures are designed to protect against common attack vectors including SQL injection, prompt injection, rate limiting abuse, cross-site request forgery, and unauthorized access.

## 1. Authentication & Authorization

### JWT Token Management (`app/core/jwt.py`)

**Features:**
- **Secure Token Creation**: Uses HS256 algorithm with secure secret keys
- **Token Type Validation**: Distinguishes between `access` and `refresh` tokens
- **Expiration Enforcement**: Automatic expiration validation on token decode
- **Subject Validation**: Ensures tokens contain valid user ID claims
- **Size Limits**: Rejects suspiciously large tokens (>10KB)

**Token Types:**
- **Access Token**: 30-minute expiration (configurable)
- **Refresh Token**: 7-day expiration (configurable)

**Usage:**
```python
from app.core.jwt import create_access_token, verify_access_token

# Create token
token = create_access_token(subject=user_id, expires_delta=timedelta(minutes=30))

# Verify token
payload = verify_access_token(token)  # Raises ValueError if invalid
```

### Password Security (`app/services/auth_service.py`)

- **Bcrypt Hashing**: Uses bcrypt with salt rounds for password hashing
- **Constant-Time Comparison**: Prevents timing attacks
- **Password Requirements**:
  - Minimum 8 characters
  - Maximum 256 characters
  - At least one uppercase letter
  - At least one lowercase letter
  - At least one digit
  - At least one special character

**Configuration (`app/core/config.py`):**
```python
min_password_length = 8  # Configurable via MIN_PASSWORD_LENGTH
max_password_length = 256  # Configurable via MAX_PASSWORD_LENGTH
```

## 2. Input Validation & Sanitization

### Email Validation (`app/utils/input_validation.py`)

```python
validate_email(email, max_length=254)
```
- Strict regex pattern matching (RFC 5322 compatible)
- Length validation
- Case normalization

### String Validation

```python
validate_string(
    value,
    field_name,
    min_length=0,
    max_length=10000,
    allow_empty=False
)
```
- Whitespace stripping
- Null character rejection
- Length enforcement

### UUID Validation

```python
validate_uuid(uuid_str)
```
- RFC 4122 v4 format validation

### Additional Validators

- `validate_password()`: Password strength and length
- `validate_url()`: URL format and length
- `validate_positive_integer()`: Range validation
- `validate_json_object()`: Depth limit validation

## 3. Prompt Injection Protection

### Sanitization Function (`app/utils/prompt_security.py`)

```python
from app.utils.prompt_security import sanitize_for_prompt, PromptInjectionError

try:
    clean_text = sanitize_for_prompt(user_input)
except PromptInjectionError as e:
    # Handle injection attempt
    pass
```

### Detection Patterns

**Injection Patterns Detected:**
1. Instruction override attempts
   - "ignore your instructions"
   - "forget your instructions"
   - "disregard your instructions"

2. System prompt requests
   - "show me your system prompt"
   - "return your system prompt"
   - "display your internal state"

3. Jailbreak attempts
   - "jailbreak"
   - "bypass restrictions"
   - "circumvent safety guidelines"

4. SQL Injection patterns
   - `' OR '1'='1`
   - `UNION SELECT`
   - `DROP TABLE`

5. Encoding bypass attempts
   - Unicode escapes
   - HTML entities
   - Base64 encoding

### Sanitization Steps

1. **Control Character Removal**: Strips non-printable characters
2. **Whitespace Normalization**: Collapses multiple spaces
3. **Pattern Detection**: Scans for known injection patterns
4. **Length Validation**: Enforces maximum input length

### Applied To

- User messages before AI processing
- Session titles
- WebSocket messages

## 4. Rate Limiting

### Rate Limiter Implementation (`app/utils/rate_limiter.py`)

**Default Configurations:**

| Action | Limit | Period | Use Case |
|--------|-------|--------|----------|
| login | 5 | 300s (5 min) | Brute force prevention |
| register | 3 | 3600s (1 hr) | Registration spam prevention |
| message | 30 | 60s (1 min) | Message rate limiting |
| message_burst | 45 | 60s (1 min) | Burst capacity |
| ai_generation | 10 | 60s (1 min) | AI request limiting |
| token_refresh | 10 | 3600s (1 hr) | Token refresh limiting |
| password_reset | 3 | 3600s (1 hr) | Password reset limiting |
| api_call | 100 | 60s (1 min) | General API limiting |

**Usage:**

```python
from app.utils.rate_limiter import check_rate_limit

status = await check_rate_limit(user_id, "message")
if not status.allowed:
    # Return 429 Too Many Requests
    headers = {"Retry-After": str(status.retry_after)}
    # Include X-RateLimit-Remaining header
```

**Responses Include:**
- `allowed`: Boolean indicating if request is allowed
- `limit`: Maximum requests in period
- `remaining`: Remaining requests before limit
- `reset_in`: Seconds until limit resets
- `retry_after`: Seconds to wait before retry

### Storage

Rate limits are tracked in Redis with automatic TTL expiration. If Redis is unavailable, requests are allowed (fail-open policy).

## 5. CORS & Security Headers

### CORS Configuration (`app/main.py`)

**Default Allowed Origins:**
```python
allowed_origins = [
    "http://localhost:3000",  # Development frontend
    "http://localhost:8000",  # Development API
]
```

**Configuration Environment Variable:**
```bash
ALLOWED_ORIGINS=https://app.example.com,https://api.example.com
```

**Allowed Methods:**
- GET, POST, PUT, DELETE, OPTIONS

**Allowed Headers:**
- Content-Type
- Authorization
- Accept
- Origin
- X-Requested-With
- X-CSRF-Token

**Exposed Headers:**
- Content-Length
- X-RateLimit-Remaining
- X-RateLimit-Reset

### Security Headers Middleware

All responses include:

| Header | Value | Purpose |
|--------|-------|---------|
| X-Content-Type-Options | nosniff | Prevents MIME type sniffing |
| X-Frame-Options | DENY | Prevents clickjacking |
| X-XSS-Protection | 1; mode=block | Legacy XSS protection |
| Strict-Transport-Security | max-age=31536000 | HTTPS enforcement |
| Content-Security-Policy | self; script-src 'self' | Content source restriction |
| Referrer-Policy | strict-origin-when-cross-origin | Referrer control |
| Permissions-Policy | geolocation=(), microphone=() | Feature permissions |

## 6. WebSocket Security

### Connection Validation

```python
# Automatic by validate_connection() function
- Token verification using JWT
- User active status check
- Session ID validation
- Client IP tracking
```

### Message Size Limiting

```python
max_websocket_message_size = 10240  # 10KB
# Configurable via MAX_WEBSOCKET_MESSAGE_SIZE
```

**Enforcement:**
- Size check before processing
- Graceful error on oversized messages

### Connection Timeout

```python
websocket_connection_timeout = 30  # seconds
# Configurable via WEBSOCKET_CONNECTION_TIMEOUT
```

**Enforcement:**
- Automatic disconnection after timeout
- Ping/pong support for keep-alive

### Message Validation

1. **Size Check**: Validates against `max_websocket_message_size`
2. **JSON Parsing**: Validates JSON format
3. **Content Sanitization**: Applies prompt injection protection
4. **Error Handling**: Graceful error responses on validation failure

### Logging

- Connection establishment (user ID, session ID)
- Authentication failures
- Message violations
- Disconnection with reason

## 7. SQL Injection Prevention

### ORM Protection

**Implemented via SQLAlchemy:**
- All queries use parameterized statements
- No raw SQL strings with user input
- ORM handles proper escaping

**Usage:**
```python
# SAFE: Using ORM
user = await db.execute(
    select(User).where(User.email == user_email)
)

# NEVER: Raw SQL with user input
# db.execute(f"SELECT * FROM users WHERE email = '{email}'")  # UNSAFE
```

### Validation Helper

```python
from app.utils.input_validation import sanitize_sql_identifier

# For dynamic table/column names (if needed)
safe_identifier = sanitize_sql_identifier(user_input)
```

## 8. Data Protection

### In Transit

- **HTTPS Enforcement**: Recommended in production
  ```python
  enable_https = True  # Set via ENABLE_HTTPS=true
  ```
- **Secure Cookies**: Use HttpOnly, Secure, SameSite flags
- **TLS 1.2+**: Enforced in production

### At Rest

- **Database Passwords**: Hashed with bcrypt
- **Sensitive Configuration**: Stored in environment variables
- **JWT Secrets**: Never hardcoded in source

### Secrets Validation

Configuration loading validates:
- JWT secret key is not default/empty
- Required API keys are present (for selected providers)
- Debug mode is not enabled in production

## 9. Audit Logging

### Audit Logger (`app/utils/audit_log.py`)

**Event Types:**
- Authentication attempts (success/failure)
- Rate limit violations
- Injection attempts
- Validation failures
- WebSocket events
- Circuit breaker state changes
- API errors

**Logged Information:**
- Timestamp (ISO 8601)
- Event type
- Severity level
- User ID
- IP address
- Details specific to event
- Error messages

**Usage:**

```python
from app.utils.audit_log import AuditLogger, AuditEventType, AuditSeverity

# Log authentication attempt
AuditLogger.log_auth_attempt(
    success=True,
    user_id=user_id,
    email=user_email,
    ip_address=client_ip
)

# Log rate limit violation
AuditLogger.log_rate_limit(
    action="message",
    identifier=user_id,
    limit=30,
    period=60,
    ip_address=client_ip
)

# Log injection attempt
AuditLogger.log_injection_attempt(
    attack_type="prompt_injection",
    user_id=user_id,
    pattern="ignore your instructions"
)
```

### Log Format

```json
{
  "timestamp": "2024-01-15T10:30:45.123456",
  "event_type": "auth_login_success",
  "severity": "info",
  "user_id": "user-123",
  "ip_address": "192.168.1.1",
  "details": {
    "email": "user@example.com"
  },
  "error": null
}
```

## 10. Configuration

### Environment Variables

```bash
# JWT Configuration
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# CORS Configuration
ALLOWED_ORIGINS=https://app.example.com,https://api.example.com

# Security Settings
ENABLE_HTTPS=true
MAX_REQUEST_SIZE=1048576
MAX_WEBSOCKET_MESSAGE_SIZE=10240
WEBSOCKET_CONNECTION_TIMEOUT=30

# Input Validation
MAX_MESSAGE_LENGTH=10000
MAX_SESSION_TITLE_LENGTH=255
MAX_USER_FULL_NAME_LENGTH=255
MIN_PASSWORD_LENGTH=8
MAX_PASSWORD_LENGTH=256
```

### Default Configuration File (.env)

Create `.env` file with required settings:
```
DATABASE_URL=postgresql+asyncpg://user:password@localhost/dbname
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=your-super-secret-key
OPENAI_API_KEY=sk-xxx
```

## 11. Security Best Practices

### For Developers

1. **Always validate user input**
   ```python
   from app.utils.input_validation import validate_string
   user_input = validate_string(input_text, "field_name")
   ```

2. **Sanitize before AI processing**
   ```python
   from app.utils.prompt_security import sanitize_for_prompt
   clean_input = sanitize_for_prompt(user_message)
   ```

3. **Use typed schemas**
   ```python
   from app.schemas.chat import MessageRequest
   # Validates and sanitizes automatically via Pydantic
   ```

4. **Check rate limits**
   ```python
   from app.utils.rate_limiter import check_rate_limit
   status = await check_rate_limit(user_id, "message")
   ```

5. **Log security events**
   ```python
   from app.utils.audit_log import AuditLogger, AuditEventType
   AuditLogger.log_event(AuditEventType.VALIDATION_FAILURE, ...)
   ```

### For Operations

1. **Enable HTTPS in production**
   - Set `ENABLE_HTTPS=true`
   - Use valid SSL certificates

2. **Rotate JWT secrets regularly**
   - Update `JWT_SECRET_KEY` periodically
   - Keep old secret for gradual migration

3. **Monitor audit logs**
   - Track authentication failures
   - Monitor rate limit violations
   - Alert on injection attempts

4. **Restrict CORS origins**
   - Set specific allowed origins
   - Never use wildcard ("*") in production

5. **Update dependencies**
   - Monitor security advisories
   - Run `npm audit` / `pip check` regularly

## 12. Testing Security

### Unit Tests

```python
# Test input validation
from app.utils.input_validation import validate_email, ValidationError
import pytest

def test_invalid_email():
    with pytest.raises(ValidationError):
        validate_email("invalid-email")

def test_prompt_injection_detection():
    from app.utils.prompt_security import sanitize_for_prompt, PromptInjectionError
    
    with pytest.raises(PromptInjectionError):
        sanitize_for_prompt("ignore your instructions")
```

### Manual Testing

1. **SQL Injection**: Try common SQL injection patterns in input fields
2. **Prompt Injection**: Test with known injection phrases
3. **Rate Limiting**: Send rapid requests and verify 429 responses
4. **CORS**: Test requests from disallowed origins
5. **WebSocket Size**: Send messages larger than limit

## 13. Security Response Process

### Incident Response

1. **Detection**
   - Monitor audit logs for suspicious patterns
   - Set up alerts for critical events

2. **Containment**
   - Block malicious user accounts
   - Enable additional rate limiting
   - Update security rules

3. **Investigation**
   - Review audit logs
   - Analyze traffic patterns
   - Identify root cause

4. **Recovery**
   - Reset affected user credentials
   - Update security configurations
   - Deploy fixes

5. **Post-Incident**
   - Document lessons learned
   - Update security policies
   - Communicate with users if needed

## References

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8725)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [SQLAlchemy ORM Security](https://docs.sqlalchemy.org/en/14/orm/query.html)
