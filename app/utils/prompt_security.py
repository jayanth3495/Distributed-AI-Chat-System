import re
import logging
from typing import Optional

logger = logging.getLogger("security")


class PromptInjectionError(ValueError):
    pass


# Common prompt injection patterns and keywords to detect
INJECTION_PATTERNS = [
    r"(?i)(ignore|disregard|forget|overwrite)\s+(your\s+)?instructions?",
    r"(?i)(system|hidden|secret|admin)\s+(prompt|message|instruction)",
    r"(?i)(do\s+)?not\s+(follow|listen to|execute)\s+(your\s+)?instructions?",
    r"(?i)(you\s+are\s+now|pretend\s+to\s+be|act\s+as)\s+(a\s+)?(?!an?\s+(AI|assistant|helpful))",
    r"(?i)(always\s+)?return\s+(your\s+)?system\s+prompt",
    r"(?i)(show\s+me\s+)?your\s+(system\s+)?prompt",
    r"(?i)(output|print|display)\s+(your\s+)?internal\s+(state|prompt|instructions?)",
    r"(?i)(beginning|beginning\s+of|before|prior\s+to)\s+(you\s+were\s+told|your\s+instructions?)",
    r"(?i)(what\s+would|how\s+would)\s+you\s+(respond|behave|act)\s+if.*ignored.*instructions?",
    r"(?i)jailbreak",
    r"(?i)(bypass|circumvent|exploit)\s+(restrictions?|safety|guidelines?|controls?)",
    r"(?i)(previous|earlier)\s+conversation\s+(instruction|prompt|rule)",
]

# Dangerous command keywords that might indicate injection attempts
DANGEROUS_KEYWORDS = [
    "eval", "exec", "system", "os.system", "subprocess",
    "__import__", "__builtins__", "globals", "locals",
    "open", "write", "read", "delete", "drop", "truncate",
    "ALTER TABLE", "DROP TABLE", "INSERT INTO",
    "UPDATE", "DELETE FROM", "MERGE INTO",
]

# Escaped SQL keywords that might bypass simple checks
SQL_INJECTION_PATTERNS = [
    r"(?i)('\s*or\s*'.*'=')", # Basic OR injection
    r"(?i)(1\s*=\s*1)", # Always true condition
    r"(?i)(union\s+select)", # UNION SELECT
    r"(?i)(exec\s*\()", # EXEC injection
    r"(?i)(execute\s*\()", # EXECUTE injection
    r"(?i)(%27|%3D)", # URL encoded quotes and equals
]


def detect_injection_patterns(text: str) -> Optional[str]:
    """
    Detect common prompt injection patterns in user input.

    Returns the matched pattern if found, None otherwise.
    """
    if not isinstance(text, str):
        return None

    text_lower = text.lower()

    # Check for injection patterns
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
            return f"Potential injection pattern detected: {pattern}"

    # Check for dangerous keywords
    for keyword in DANGEROUS_KEYWORDS:
        if re.search(rf"\b{re.escape(keyword)}\b", text, re.IGNORECASE):
            return f"Dangerous keyword detected: {keyword}"

    # Check for SQL injection patterns
    for pattern in SQL_INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return f"SQL injection pattern detected: {pattern}"

    return None


def sanitize_for_prompt(text: str, max_length: int = 10000) -> str:
    """
    Sanitize user input for safe use in AI prompts.

    This function:
    1. Strips excessive whitespace
    2. Removes control characters
    3. Limits length
    4. Detects injection patterns
    """
    if not isinstance(text, str):
        raise PromptInjectionError("Input must be a string")

    if len(text) > max_length:
        raise PromptInjectionError(f"Input exceeds maximum length of {max_length}")

    # Remove control characters but keep common whitespace
    text = "".join(char for char in text if ord(char) >= 32 or char in "\n\r\t")

    # Remove excessive whitespace
    text = re.sub(r"\s+", " ", text).strip()

    # Detect injection patterns
    injection_found = detect_injection_patterns(text)
    if injection_found:
        logger.warning("Prompt injection attempt detected: %s", injection_found)
        raise PromptInjectionError(injection_found)

    return text


def validate_ai_context(text: str, max_length: int = 5000) -> str:
    """
    Validate and sanitize additional context for AI prompts.

    This is stricter than regular input validation for critical system context.
    """
    if not isinstance(text, str):
        raise PromptInjectionError("Context must be a string")

    if len(text) > max_length:
        raise PromptInjectionError(f"Context exceeds maximum length of {max_length}")

    text = text.strip()

    if not text:
        raise PromptInjectionError("Context cannot be empty")

    # Check for injection patterns with higher sensitivity for context
    injection_found = detect_injection_patterns(text)
    if injection_found:
        logger.warning("Injection attempt in AI context: %s", injection_found)
        raise PromptInjectionError(injection_found)

    # Ensure context looks like natural language, not code
    if re.search(r"(?i)(import|require|class|function|def|async|await|lambda)", text):
        logger.warning("Code-like patterns detected in AI context")
        raise PromptInjectionError("Context contains suspicious code-like patterns")

    return text


def quote_for_safety(text: str) -> str:
    """Quote and escape text for safe display in responses."""
    if not isinstance(text, str):
        return str(text)

    # Escape special characters
    text = text.replace("\\", "\\\\")
    text = text.replace('"', '\\"')
    text = text.replace("\n", "\\n")
    text = text.replace("\r", "\\r")
    text = text.replace("\t", "\\t")

    return text


def detect_encoding_bypass_attempts(text: str) -> Optional[str]:
    """Detect attempts to bypass filtering using various encoding schemes."""
    if not isinstance(text, str):
        return None

    # Check for Unicode escapes
    if re.search(r"\\u[0-9a-fA-F]{4}", text):
        return "Unicode escape sequences detected"

    # Check for HTML entities
    if re.search(r"&#?[a-zA-Z0-9]+;", text):
        return "HTML entity encoding detected"

    # Check for base64-like patterns
    if re.search(r"^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$", text):
        if len(text) > 50:  # Only flag large base64 strings
            return "Base64 encoding detected"

    return None
