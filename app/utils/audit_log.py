import logging
import json
from datetime import datetime
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger("audit")


class AuditEventType(str, Enum):
    """Types of security-related audit events."""

    AUTH_LOGIN_SUCCESS = "auth_login_success"
    AUTH_LOGIN_FAILURE = "auth_login_failure"
    AUTH_REGISTER_SUCCESS = "auth_register_success"
    AUTH_REGISTER_FAILURE = "auth_register_failure"
    AUTH_LOGOUT = "auth_logout"
    TOKEN_REFRESH = "token_refresh"
    TOKEN_VALIDATION_FAILURE = "token_validation_failure"

    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    VALIDATION_FAILURE = "validation_failure"
    INJECTION_ATTEMPT = "injection_attempt"
    SECURITY_ERROR = "security_error"

    WEBSOCKET_CONNECT = "websocket_connect"
    WEBSOCKET_DISCONNECT = "websocket_disconnect"
    WEBSOCKET_AUTH_FAILURE = "websocket_auth_failure"
    WEBSOCKET_MESSAGE_VIOLATION = "websocket_message_violation"

    CIRCUIT_BREAKER_OPEN = "circuit_breaker_open"
    CIRCUIT_BREAKER_HALF_OPEN = "circuit_breaker_half_open"
    CIRCUIT_BREAKER_CLOSED = "circuit_breaker_closed"

    API_ERROR = "api_error"
    DATABASE_ERROR = "database_error"
    EXTERNAL_SERVICE_ERROR = "external_service_error"


class AuditSeverity(str, Enum):
    """Severity levels for audit events."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditLogger:
    """Centralized security audit logging."""

    @staticmethod
    def log_event(
        event_type: AuditEventType,
        severity: AuditSeverity,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        error: Optional[str] = None,
    ) -> None:
        """
        Log a security audit event.

        Args:
            event_type: Type of security event
            severity: Severity level of event
            user_id: User ID associated with event (if applicable)
            ip_address: Client IP address (if applicable)
            details: Additional event details
            error: Error message if applicable
        """
        event_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type.value,
            "severity": severity.value,
            "user_id": user_id,
            "ip_address": ip_address,
            "details": details or {},
            "error": error,
        }

        # Log at appropriate level
        log_level = {
            AuditSeverity.INFO: logging.INFO,
            AuditSeverity.WARNING: logging.WARNING,
            AuditSeverity.ERROR: logging.ERROR,
            AuditSeverity.CRITICAL: logging.CRITICAL,
        }[severity]

        logger.log(log_level, json.dumps(event_data))

    @staticmethod
    def log_auth_attempt(
        success: bool,
        user_id: Optional[str] = None,
        email: Optional[str] = None,
        ip_address: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> None:
        """Log authentication attempt."""
        event_type = AuditEventType.AUTH_LOGIN_SUCCESS if success else AuditEventType.AUTH_LOGIN_FAILURE
        severity = AuditSeverity.INFO if success else AuditSeverity.WARNING
        AuditLogger.log_event(
            event_type,
            severity,
            user_id=user_id,
            ip_address=ip_address,
            details={"email": email, "reason": reason},
        )

    @staticmethod
    def log_rate_limit(
        action: str,
        identifier: str,
        limit: int,
        period: int,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log rate limit violation."""
        AuditLogger.log_event(
            AuditEventType.RATE_LIMIT_EXCEEDED,
            AuditSeverity.WARNING,
            ip_address=ip_address,
            details={
                "action": action,
                "identifier": identifier,
                "limit": limit,
                "period": period,
            },
        )

    @staticmethod
    def log_injection_attempt(
        attack_type: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        pattern: Optional[str] = None,
    ) -> None:
        """Log potential injection attack attempt."""
        AuditLogger.log_event(
            AuditEventType.INJECTION_ATTEMPT,
            AuditSeverity.WARNING,
            user_id=user_id,
            ip_address=ip_address,
            details={
                "attack_type": attack_type,
                "pattern": pattern,
            },
        )

    @staticmethod
    def log_validation_error(
        field: str,
        reason: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        details: Optional[dict] = None,
    ) -> None:
        """Log validation error."""
        AuditLogger.log_event(
            AuditEventType.VALIDATION_FAILURE,
            AuditSeverity.WARNING,
            user_id=user_id,
            ip_address=ip_address,
            details={
                "field": field,
                "reason": reason,
                **(details or {}),
            },
        )

    @staticmethod
    def log_websocket_event(
        event_type: AuditEventType,
        session_id: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> None:
        """Log WebSocket-related event."""
        severity = AuditSeverity.INFO if "success" in event_type.value else AuditSeverity.WARNING
        AuditLogger.log_event(
            event_type,
            severity,
            user_id=user_id,
            ip_address=ip_address,
            details={
                "session_id": session_id,
                "reason": reason,
            },
        )

    @staticmethod
    def log_circuit_breaker_change(
        service: str,
        state: str,
        failure_count: int,
        threshold: int,
    ) -> None:
        """Log circuit breaker state change."""
        event_mapping = {
            "open": AuditEventType.CIRCUIT_BREAKER_OPEN,
            "half_open": AuditEventType.CIRCUIT_BREAKER_HALF_OPEN,
            "closed": AuditEventType.CIRCUIT_BREAKER_CLOSED,
        }
        AuditLogger.log_event(
            event_mapping.get(state, AuditEventType.CIRCUIT_BREAKER_CLOSED),
            AuditSeverity.WARNING if state == "open" else AuditSeverity.INFO,
            details={
                "service": service,
                "state": state,
                "failure_count": failure_count,
                "threshold": threshold,
            },
        )

    @staticmethod
    def log_security_error(
        error_type: str,
        message: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log general security error."""
        AuditLogger.log_event(
            AuditEventType.SECURITY_ERROR,
            AuditSeverity.ERROR,
            user_id=user_id,
            ip_address=ip_address,
            details={"error_type": error_type},
            error=message,
        )
