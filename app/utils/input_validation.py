import re
import logging
from typing import Any

logger = logging.getLogger("security")


class ValidationError(ValueError):
    pass


def validate_email(email: str, max_length: int = 254) -> str:
    """Validate and normalize email address."""
    if not email or not isinstance(email, str):
        raise ValidationError("Email must be a non-empty string")
    if len(email) > max_length:
        raise ValidationError(f"Email exceeds maximum length of {max_length}")
    email = email.strip().lower()
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):
        raise ValidationError("Email format is invalid")
    return email


def validate_password(password: str, min_length: int = 8, max_length: int = 256) -> str:
    """Validate password strength and length."""
    if not password or not isinstance(password, str):
        raise ValidationError("Password must be a non-empty string")
    if len(password) < min_length:
        raise ValidationError(f"Password must be at least {min_length} characters long")
    if len(password) > max_length:
        raise ValidationError(f"Password must not exceed {max_length} characters")
    return password


def validate_string(
    value: str,
    field_name: str,
    min_length: int = 0,
    max_length: int = 10000,
    allow_empty: bool = False,
) -> str:
    """Validate and sanitize string input."""
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string")

    value = value.strip()

    if not value and not allow_empty:
        raise ValidationError(f"{field_name} cannot be empty")

    if len(value) > max_length:
        raise ValidationError(f"{field_name} exceeds maximum length of {max_length}")

    if len(value) < min_length:
        raise ValidationError(f"{field_name} must be at least {min_length} characters")

    if "\x00" in value:
        raise ValidationError(f"{field_name} contains invalid null characters")

    return value


def sanitize_sql_identifier(identifier: str, max_length: int = 128) -> str:
    """Sanitize SQL identifiers (table/column names)."""
    if not isinstance(identifier, str):
        raise ValidationError("SQL identifier must be a string")

    if not identifier or len(identifier) > max_length:
        raise ValidationError(f"SQL identifier invalid: must be 1-{max_length} characters")

    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", identifier):
        raise ValidationError("SQL identifier contains invalid characters")

    return identifier


def validate_uuid(uuid_str: str) -> str:
    """Validate UUID v4 format."""
    if not isinstance(uuid_str, str):
        raise ValidationError("UUID must be a string")

    uuid_pattern = r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    if not re.match(uuid_pattern, uuid_str.lower()):
        raise ValidationError("Invalid UUID v4 format")

    return uuid_str


def validate_url(url: str, max_length: int = 2048) -> str:
    """Validate URL format and length."""
    if not isinstance(url, str):
        raise ValidationError("URL must be a string")

    if len(url) > max_length:
        raise ValidationError(f"URL exceeds maximum length of {max_length}")

    url_pattern = r"^https?://[^\s/$.?#].[^\s]*$"
    if not re.match(url_pattern, url):
        raise ValidationError("Invalid URL format")

    return url


def validate_positive_integer(value: int, field_name: str, min_val: int = 1, max_val: int = 10000) -> int:
    """Validate positive integer within range."""
    if not isinstance(value, int):
        raise ValidationError(f"{field_name} must be an integer")

    if value < min_val or value > max_val:
        raise ValidationError(f"{field_name} must be between {min_val} and {max_val}")

    return value


def validate_json_object(obj: Any, max_depth: int = 10) -> dict:
    """Validate JSON object depth and structure."""
    if not isinstance(obj, dict):
        raise ValidationError("Expected a JSON object (dict)")

    def check_depth(item: Any, depth: int = 0) -> None:
        if depth > max_depth:
            raise ValidationError(f"JSON nesting exceeds maximum depth of {max_depth}")
        if isinstance(item, dict):
            for v in item.values():
                check_depth(v, depth + 1)
        elif isinstance(item, (list, tuple)):
            for v in item:
                check_depth(v, depth + 1)

    check_depth(obj)
    return obj
