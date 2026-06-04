import asyncio
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.logging import configure_logging
from app.core.monitoring import get_metrics_snapshot

from app.api import router as api_router
from app.core.config import get_settings
from app.core.middleware import RequestLoggingMiddleware
from app.services.outbound_dispatcher import outbound_dispatcher
from app.services.stream_service import ensure_core_streams
from app.utils.redis_client import close_redis_client
from app.core.logging import get_logger, APILogger
from fastapi.responses import JSONResponse, Response
from fastapi.requests import Request as FastAPIRequest
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response


settings = get_settings()

# Initialize structured logging early
configure_logging(level=logging.DEBUG if settings.debug else logging.INFO)

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    docs_url="/api/docs" if not settings.debug else "/docs",
    redoc_url="/api/redoc" if not settings.debug else "/redoc",
)

# Security middleware stack
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.allowed_origins if settings.allowed_origins != ["*"] else ["*"],
)

# CORS configuration
cors_origins = (
    settings.allowed_origins
    if settings.allowed_origins != ["*"]
    else ["http://localhost:3000", "http://localhost:8000"]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "Accept",
        "Origin",
        "X-Requested-With",
        "X-CSRF-Token",
    ],
    expose_headers=["Content-Length", "X-RateLimit-Remaining", "X-RateLimit-Reset"],
    max_age=600,
)
app.add_middleware(RequestLoggingMiddleware)

app.include_router(api_router)


@app.get("/metrics", tags=["monitoring"])
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(content=get_metrics_snapshot(), media_type="text/plain")


@app.exception_handler(Exception)
async def global_exception_handler(request: FastAPIRequest, exc: Exception):
    APILogger.log_exception("unhandled_exception", context={"path": str(request.url), "error": str(exc)})
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})



@app.on_event("startup")
async def on_startup():
    await ensure_core_streams()
    app.state.outbound_task = asyncio.create_task(outbound_dispatcher())


@app.on_event("shutdown")
async def on_shutdown():
    outbound_task = getattr(app.state, "outbound_task", None)
    if outbound_task:
        outbound_task.cancel()
        try:
            await outbound_task
        except asyncio.CancelledError:
            pass
    await close_redis_client()
