import os
from functools import lru_cache

from pydantic import BaseSettings, PostgresDsn, RedisDsn


class Settings(BaseSettings):
    app_name: str = "Distributed AI Chat"
    debug: bool = False
    database_url: PostgresDsn
    redis_url: RedisDsn
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    allowed_origins: list[str] = ["http://localhost:3000", "http://localhost:8000"]

    # Security settings
    enable_https: bool = os.getenv("ENABLE_HTTPS", "false").lower() == "true"
    max_request_size: int = int(os.getenv("MAX_REQUEST_SIZE", "1048576"))  # 1MB
    max_websocket_message_size: int = int(os.getenv("MAX_WEBSOCKET_MESSAGE_SIZE", "10240"))  # 10KB
    websocket_connection_timeout: int = int(os.getenv("WEBSOCKET_CONNECTION_TIMEOUT", "30"))  # seconds
    
    # Input validation
    max_message_length: int = int(os.getenv("MAX_MESSAGE_LENGTH", "10000"))
    max_session_title_length: int = int(os.getenv("MAX_SESSION_TITLE_LENGTH", "255"))
    max_user_full_name_length: int = int(os.getenv("MAX_USER_FULL_NAME_LENGTH", "255"))
    min_password_length: int = int(os.getenv("MIN_PASSWORD_LENGTH", "8"))
    max_password_length: int = int(os.getenv("MAX_PASSWORD_LENGTH", "256"))

    # AI provider configuration
    ai_provider: str = os.getenv("AI_PROVIDER", "openai")
    ai_system_prompt: str = os.getenv(
        "AI_SYSTEM_PROMPT",
        "You are a helpful assistant. Answer clearly, stay concise, and preserve conversation context.",
    )
    ai_max_tokens: int = int(os.getenv("AI_MAX_TOKENS", "1024"))
    ai_temperature: float = float(os.getenv("AI_TEMPERATURE", "0.7"))

    openai_api_key: str | None = os.getenv("OPENAI_API_KEY", "")
    openai_api_base: str = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama2")
    ollama_max_tokens: int = int(os.getenv("OLLAMA_MAX_TOKENS", "1024"))
    ollama_temperature: float = float(os.getenv("OLLAMA_TEMPERATURE", "0.7"))

    # Conversation memory and summarization settings
    memory_window_messages: int = int(os.getenv("MEMORY_WINDOW_MESSAGES", "40"))
    memory_max_context_tokens: int = int(os.getenv("MEMORY_MAX_CONTEXT_TOKENS", "1500"))
    memory_summary_trigger_messages: int = int(os.getenv("MEMORY_SUMMARY_TRIGGER_MESSAGES", "40"))
    memory_summary_update_every: int = int(os.getenv("MEMORY_SUMMARY_UPDATE_EVERY", "20"))
    memory_summary_max_tokens: int = int(os.getenv("MEMORY_SUMMARY_MAX_TOKENS", "256"))
    memory_summary_temperature: float = float(os.getenv("MEMORY_SUMMARY_TEMPERATURE", "0.5"))

    # Retry and fault tolerance configuration
    redis_retry_attempts: int = int(os.getenv("REDIS_RETRY_ATTEMPTS", "3"))
    redis_retry_backoff_base: float = float(os.getenv("REDIS_RETRY_BACKOFF_BASE", "0.25"))
    redis_retry_backoff_max: float = float(os.getenv("REDIS_RETRY_BACKOFF_MAX", "5.0"))

    db_retry_attempts: int = int(os.getenv("DB_RETRY_ATTEMPTS", "3"))
    db_retry_backoff_base: float = float(os.getenv("DB_RETRY_BACKOFF_BASE", "0.1"))
    db_retry_backoff_max: float = float(os.getenv("DB_RETRY_BACKOFF_MAX", "5.0"))

    ai_retry_attempts: int = int(os.getenv("AI_RETRY_ATTEMPTS", "3"))
    ai_retry_backoff_base: float = float(os.getenv("AI_RETRY_BACKOFF_BASE", "0.5"))
    ai_retry_backoff_max: float = float(os.getenv("AI_RETRY_BACKOFF_MAX", "10.0"))

    circuit_breaker_failure_threshold: int = int(os.getenv("CIRCUIT_BREAKER_FAILURE_THRESHOLD", "5"))
    circuit_breaker_recovery_timeout_seconds: int = int(os.getenv("CIRCUIT_BREAKER_RECOVERY_TIMEOUT_SECONDS", "60"))
    circuit_breaker_min_calls: int = int(os.getenv("CIRCUIT_BREAKER_MIN_CALLS", "2"))

    # Worker configuration
    worker_concurrency: int = int(os.getenv("WORKER_CONCURRENCY", "4"))
    worker_queue_size: int = int(os.getenv("WORKER_QUEUE_SIZE", "200"))
    worker_recovery_interval_seconds: int = int(os.getenv("WORKER_RECOVERY_INTERVAL_SECONDS", "30"))
    worker_monitor_interval_seconds: int = int(os.getenv("WORKER_MONITOR_INTERVAL_SECONDS", "30"))

    # Logging configuration
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_to_file: bool = os.getenv("LOG_TO_FILE", "true").lower() == "true"
    log_dir: str = os.getenv("LOG_DIR", "./logs")
    log_max_size: int = int(os.getenv("LOG_MAX_SIZE", "10485760"))  # 10MB
    log_backup_count: int = int(os.getenv("LOG_BACKUP_COUNT", "5"))
    log_format: str = os.getenv("LOG_FORMAT", "json")  # json or text

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL"),
        redis_url=os.getenv("REDIS_URL"),
        jwt_secret_key=os.getenv("JWT_SECRET_KEY"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")),
        allowed_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000").split(","),
    )
