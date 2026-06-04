import uuid
import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.jwt import create_access_token, create_refresh_token, verify_refresh_token
from app.schemas.auth import TokenRequest, TokenResponse, UserCreate, UserResponse, RefreshRequest
from app.services.auth_service import authenticate_user, create_user, get_user_by_email
from app.services.redis_service import register_active_session
from app.utils.rate_limiter import check_rate_limit

router = APIRouter()
settings = get_settings()
logger = logging.getLogger("security")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(request: UserCreate, req: Request, db: AsyncSession = Depends(get_db)):
    """Register a new user with rate limiting and validation."""
    client_ip = req.client.host if req.client else "unknown"

    # Apply rate limiting
    rate_limit = await check_rate_limit(client_ip, "register")
    if not rate_limit.allowed:
        logger.warning("Registration rate limit exceeded for IP: %s", client_ip)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many registration attempts. Please try again later.",
            headers={"Retry-After": str(rate_limit.retry_after)},
        )

    existing_user = await get_user_by_email(db, request.email)
    if existing_user:
        logger.warning("Registration attempt with existing email: %s", request.email)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    try:
        user = await create_user(db, email=request.email, password=request.password, full_name=request.full_name)
        logger.info("New user registered: %s", user.email)
        return UserResponse.from_orm(user)
    except ValueError as exc:
        logger.warning("User creation validation error: %s", str(exc))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/login", response_model=TokenResponse)
async def login(request: TokenRequest, req: Request, db: AsyncSession = Depends(get_db)):
    """Login user with rate limiting and token generation."""
    client_ip = req.client.host if req.client else "unknown"

    # Apply rate limiting
    rate_limit = await check_rate_limit(client_ip, "login")
    if not rate_limit.allowed:
        logger.warning("Login rate limit exceeded for IP: %s", client_ip)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": str(rate_limit.retry_after)},
        )

    user = await authenticate_user(db, request.email, request.password)
    if not user:
        logger.warning("Failed login attempt for email: %s", request.email)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    session_id = str(uuid.uuid4())
    await register_active_session(
        user_id=str(user.id),
        session_id=session_id,
        metadata={"status": "active"},
    )

    access_token = create_access_token(
        subject=str(user.id), expires_delta=timedelta(minutes=settings.access_token_expire_minutes)
    )
    refresh_token = create_refresh_token(subject=str(user.id))

    logger.info("User logged in successfully: %s", user.email)

    return TokenResponse(
        access_token=access_token,
        session_id=session_id,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Refresh access token using refresh token."""
    try:
        payload = verify_refresh_token(request.refresh_token)
        user_id = payload.get("sub")

        # Verify user still exists and is active
        from app.services.auth_service import get_user_by_id

        user = await get_user_by_id(db, user_id)
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User is inactive")

        new_access_token = create_access_token(
            subject=user_id, expires_delta=timedelta(minutes=settings.access_token_expire_minutes)
        )

        logger.info("Token refreshed for user: %s", user_id)

        return TokenResponse(
            access_token=new_access_token,
            session_id=str(uuid.uuid4()),
            expires_in=settings.access_token_expire_minutes * 60,
        )

    except ValueError as exc:
        logger.warning("Token refresh failed: %s", str(exc))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc
