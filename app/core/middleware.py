import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.logging import APILogger
from app.core.monitoring import (
    record_http_request,
    record_http_error,
    record_unhandled_exception,
)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for structured API request/response logging."""

    async def dispatch(self, request: Request, call_next) -> Response:
        # Generate request ID for tracing
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        
        # Extract user ID from token if available
        user_id = None
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            # Log will use bearer token presence to indicate authenticated request
            user_id = "authenticated"

        # Extract client IP
        client_ip = request.client.host if request.client else "unknown"

        # Log incoming request
        APILogger.log_request(
            method=request.method,
            path=request.url.path,
            user_id=user_id,
            ip_address=client_ip,
        )

        # Measure response time
        start_time = time.time()
        try:
            response = await call_next(request)
            duration_ms = (time.time() - start_time) * 1000
            
            # Get response size (estimate)
            response_size = response.headers.get("Content-Length")
            if response_size:
                response_size = int(response_size)

            # Log successful response
            APILogger.log_response(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
                user_id=user_id,
                response_size=response_size,
            )
            
            # Record metrics
            record_http_request(
                method=request.method,
                endpoint=request.url.path,
                status_code=response.status_code,
                duration=duration_ms / 1000.0,
            )

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            return response

        except Exception as exc:
            duration_ms = (time.time() - start_time) * 1000
            
            # Log error
            APILogger.log_error(
                method=request.method,
                path=request.url.path,
                error=str(exc),
                status_code=500,
                user_id=user_id,
            )
            
            # Record error metrics
            record_http_error(
                method=request.method,
                endpoint=request.url.path,
                status_code=500,
                error_type=type(exc).__name__,
            )
            record_unhandled_exception(type(exc).__name__)
            raise

