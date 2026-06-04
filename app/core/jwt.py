from datetime import datetime, timedelta
import logging

import jwt
from jwt import PyJWTError

from app.core.config import get_settings

logger = logging.getLogger("security")
settings = get_settings()


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token with security validations."""
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    logger.debug("Access token created for subject: %s", subject)
    return token


def verify_access_token(token: str) -> dict[str, str]:
    """Verify and validate JWT access token with comprehensive checks."""
    if not token or not isinstance(token, str):
        raise ValueError("Token must be a non-empty string")

    if len(token) > 10000:  # JWT should never be this large
        raise ValueError("Token is suspiciously large")

    try:
        # Decode and verify signature
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )

        # Verify token type
        if payload.get("type") != "access":
            raise ValueError("Invalid token type")

        # Verify subject (user_id) exists
        subject = payload.get("sub")
        if not subject:
            raise ValueError("Token missing subject claim")

        # Verify token is not expired (jwt library checks this automatically)
        return payload

    except jwt.ExpiredSignatureError:
        logger.warning("Access token has expired")
        raise ValueError("Token has expired") from None
    except jwt.InvalidTokenError as exc:
        logger.warning("Invalid access token: %s", str(exc))
        raise ValueError("Could not validate credentials") from exc
    except PyJWTError as exc:
        logger.warning("JWT validation error: %s", str(exc))
        raise ValueError("Could not validate credentials") from exc


def create_refresh_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Create a refresh token with longer expiration."""
    refresh_delta = expires_delta or timedelta(days=7)
    expire = datetime.utcnow() + refresh_delta
    payload = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh",
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    logger.debug("Refresh token created for subject: %s", subject)
    return token


def verify_refresh_token(token: str) -> dict[str, str]:
    """Verify and validate JWT refresh token."""
    if not token or not isinstance(token, str):
        raise ValueError("Token must be a non-empty string")

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )

        if payload.get("type") != "refresh":
            raise ValueError("Invalid token type")

        subject = payload.get("sub")
        if not subject:
            raise ValueError("Token missing subject claim")

        return payload

    except jwt.ExpiredSignatureError:
        logger.warning("Refresh token has expired")
        raise ValueError("Refresh token has expired") from None
    except jwt.InvalidTokenError as exc:
        logger.warning("Invalid refresh token: %s", str(exc))
        raise ValueError("Could not validate refresh token") from exc
