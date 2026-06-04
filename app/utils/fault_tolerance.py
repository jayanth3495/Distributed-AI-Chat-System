import asyncio
import logging
import random
import time
from dataclasses import dataclass
from functools import wraps
from typing import Any, Callable, Coroutine, Type, TypeVar

import httpx
import redis
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError

logger = logging.getLogger("fault_tolerance")
T = TypeVar("T")

TRANSIENT_EXCEPTIONS: tuple[Type[BaseException], ...] = (
    httpx.TransportError,
    httpx.HTTPError,
    RedisError,
    OperationalError,
)


@dataclass
class RetryPolicy:
    attempts: int = 3
    initial_delay: float = 0.25
    backoff_factor: float = 2.0
    max_delay: float = 10.0
    jitter: float = 0.2
    retry_exceptions: tuple[Type[BaseException], ...] = TRANSIENT_EXCEPTIONS


class CircuitOpenError(Exception):
    pass


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        minimum_requests: int = 2,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.minimum_requests = minimum_requests
        self.failure_count = 0
        self.success_count = 0
        self.state = "closed"
        self.opened_at = 0.0

    def _current_time(self) -> float:
        return time.time()

    def allow_request(self) -> bool:
        if self.state == "open":
            if self._current_time() - self.opened_at >= self.recovery_timeout:
                self.state = "half_open"
                logger.warning("Circuit breaker entering half-open state")
                return True
            return False
        return True

    def record_success(self) -> None:
        self.success_count += 1
        if self.state in ("half_open", "open"):
            self._reset()

    def record_failure(self) -> None:
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold and self.state != "open":
            self.state = "open"
            self.opened_at = self._current_time()
            logger.error(
                "Circuit breaker opened after %s failures; recovery timeout=%ss",
                self.failure_count,
                self.recovery_timeout,
            )

    def _reset(self) -> None:
        self.failure_count = 0
        self.success_count = 0
        self.state = "closed"
        self.opened_at = 0.0
        logger.info("Circuit breaker reset to closed state")

    def decorator(self, func: Callable[..., Coroutine[Any, Any, T]]) -> Callable[..., Coroutine[Any, Any, T]]:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            if not self.allow_request():
                raise CircuitOpenError("Circuit breaker is open")
            try:
                result = await func(*args, **kwargs)
            except Exception as exc:
                self.record_failure()
                raise
            self.record_success()
            return result

        return wrapper

    async def call(self, func: Callable[..., Coroutine[Any, Any, T]], *args: Any, **kwargs: Any) -> T:
        if not self.allow_request():
            raise CircuitOpenError("Circuit breaker is open")
        try:
            result = await func(*args, **kwargs)
        except Exception as exc:
            self.record_failure()
            raise
        self.record_success()
        return result


def circuit_breaker(breaker: CircuitBreaker) -> Callable[[Callable[..., Coroutine[Any, Any, T]]], Callable[..., Coroutine[Any, Any, T]]]:
    return breaker.decorator


def retry_async(
    policy: RetryPolicy | None = None,
    retry_exceptions: tuple[Type[BaseException], ...] | None = None,
) -> Callable[[Callable[..., Coroutine[Any, Any, T]]], Callable[..., Coroutine[Any, Any, T]]]:
    policy = policy or RetryPolicy()
    retry_exceptions = retry_exceptions or policy.retry_exceptions

    def decorator(func: Callable[..., Coroutine[Any, Any, T]]) -> Callable[..., Coroutine[Any, Any, T]]:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            attempt = 0
            delay = policy.initial_delay
            while True:
                try:
                    return await func(*args, **kwargs)
                except retry_exceptions as exc:
                    attempt += 1
                    if attempt >= policy.attempts:
                        logger.error(
                            "Retry failed after %s attempts for %s: %s",
                            policy.attempts,
                            func.__qualname__,
                            exc,
                        )
                        raise
                    jitter = delay * policy.jitter * random.uniform(-1.0, 1.0)
                    sleep_time = min(policy.max_delay, max(0.0, delay + jitter))
                    logger.warning(
                        "Retry %s/%s for %s after %.2fs: %s",
                        attempt,
                        policy.attempts,
                        func.__qualname__,
                        sleep_time,
                        exc,
                    )
                    await asyncio.sleep(sleep_time)
                    delay = min(policy.max_delay, delay * policy.backoff_factor)
                except Exception:
                    raise

        return wrapper

    return decorator


async def retry_operation(
    operation: Callable[[], Coroutine[Any, Any, T]],
    policy: RetryPolicy | None = None,
    retry_exceptions: tuple[Type[BaseException], ...] | None = None,
) -> T:
    policy = policy or RetryPolicy()
    retry_exceptions = retry_exceptions or policy.retry_exceptions
    attempt = 0
    delay = policy.initial_delay
    while True:
        try:
            return await operation()
        except retry_exceptions as exc:
            attempt += 1
            if attempt >= policy.attempts:
                logger.error(
                    "Retry failed after %s attempts for operation %s: %s",
                    policy.attempts,
                    getattr(operation, "__name__", str(operation)),
                    exc,
                )
                raise
            jitter = delay * policy.jitter * random.uniform(-1.0, 1.0)
            sleep_time = min(policy.max_delay, max(0.0, delay + jitter))
            logger.warning(
                "Retry %s/%s for operation %s after %.2fs: %s",
                attempt,
                policy.attempts,
                getattr(operation, "__name__", str(operation)),
                sleep_time,
                exc,
            )
            await asyncio.sleep(sleep_time)
            delay = min(policy.max_delay, delay * policy.backoff_factor)
        except Exception:
            raise
