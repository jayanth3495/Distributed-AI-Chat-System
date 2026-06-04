import time
import logging
from dataclasses import dataclass
from typing import Optional

from redis.asyncio import Redis
from app.utils.redis_client import get_redis_client

logger = logging.getLogger("security")


@dataclass
class RateLimitConfig:
    """Rate limit configuration per action."""

    action: str
    limit: int  # Number of requests
    period: int  # Time period in seconds
    burst_multiplier: float = 1.5  # Allow temporary burst up to this multiplier


@dataclass
class RateLimitStatus:
    allowed: bool
    limit: int
    remaining: int
    reset_in: int
    retry_after: Optional[int] = None


# Default rate limit configurations
DEFAULT_RATE_LIMITS = {
    "login": RateLimitConfig("login", limit=5, period=300),  # 5 per 5 minutes
    "register": RateLimitConfig("register", limit=3, period=3600),  # 3 per hour
    "message": RateLimitConfig("message", limit=30, period=60),  # 30 per minute
    "message_burst": RateLimitConfig("message_burst", limit=45, period=60),  # Burst: 45 per minute
    "ai_generation": RateLimitConfig("ai_generation", limit=10, period=60),  # 10 per minute
    "token_refresh": RateLimitConfig("token_refresh", limit=10, period=3600),  # 10 per hour
    "password_reset": RateLimitConfig("password_reset", limit=3, period=3600),  # 3 per hour
    "api_call": RateLimitConfig("api_call", limit=100, period=60),  # 100 per minute
}


class RateLimiter:
    def __init__(self, redis: Optional[Redis] = None):
        self.redis = redis
        self.local_cache: dict[str, dict] = {}

    async def _get_redis(self) -> Redis:
        if self.redis is None:
            self.redis = await get_redis_client()
        return self.redis

    async def check_rate_limit(
        self,
        identifier: str,
        config: RateLimitConfig,
        use_burst: bool = False,
    ) -> RateLimitStatus:
        """
        Check if request is within rate limit.

        Args:
            identifier: User ID or IP address
            config: Rate limit configuration
            use_burst: Whether to allow burst limit (1.5x normal limit)
        """
        redis = await self._get_redis()
        key = f"ratelimit:{config.action}:{identifier}"

        try:
            count = await redis.incr(key)
            ttl = await redis.ttl(key)

            # Initialize TTL on first request
            if count == 1:
                await redis.expire(key, config.period)
                ttl = config.period

            # Determine effective limit
            effective_limit = int(config.limit * config.burst_multiplier) if use_burst else config.limit

            allowed = count <= effective_limit
            remaining = max(0, effective_limit - count)
            reset_in = max(0, ttl) if ttl >= 0 else config.period
            retry_after = None if allowed else reset_in

            if not allowed:
                logger.warning(
                    "Rate limit exceeded for %s (%s): %s/%s requests in %s seconds",
                    identifier,
                    config.action,
                    count,
                    effective_limit,
                    config.period,
                )

            return RateLimitStatus(
                allowed=allowed,
                limit=effective_limit,
                remaining=remaining,
                reset_in=reset_in,
                retry_after=retry_after,
            )

        except Exception as exc:
            logger.exception("Rate limit check failed: %s", exc)
            # Fail open: allow request if rate limiter is down
            return RateLimitStatus(allowed=True, limit=config.limit, remaining=config.limit, reset_in=0)

    async def get_rate_limit_status(
        self,
        identifier: str,
        config: RateLimitConfig,
    ) -> RateLimitStatus:
        """Get current rate limit status without incrementing counter."""
        redis = await self._get_redis()
        key = f"ratelimit:{config.action}:{identifier}"

        try:
            count = await redis.get(key)
            count = int(count) if count else 0
            ttl = await redis.ttl(key)

            remaining = max(0, config.limit - count)
            reset_in = max(0, ttl) if ttl >= 0 else config.period

            return RateLimitStatus(
                allowed=count <= config.limit,
                limit=config.limit,
                remaining=remaining,
                reset_in=reset_in,
            )

        except Exception as exc:
            logger.exception("Failed to get rate limit status: %s", exc)
            return RateLimitStatus(
                allowed=True,
                limit=config.limit,
                remaining=config.limit,
                reset_in=0,
            )

    async def reset_rate_limit(self, identifier: str, action: str) -> None:
        """Reset rate limit for specific action and identifier."""
        redis = await self._get_redis()
        key = f"ratelimit:{action}:{identifier}"
        try:
            await redis.delete(key)
            logger.info("Rate limit reset for %s (%s)", identifier, action)
        except Exception as exc:
            logger.exception("Failed to reset rate limit: %s", exc)

    async def reset_user_rate_limits(self, user_id: str) -> None:
        """Reset all rate limits for a user."""
        redis = await self._get_redis()
        pattern = f"ratelimit:*:{user_id}"
        try:
            cursor = 0
            while True:
                cursor, keys = await redis.scan(cursor, match=pattern, count=100)
                for key in keys:
                    await redis.delete(key)
                if cursor == 0:
                    break
            logger.info("All rate limits reset for user %s", user_id)
        except Exception as exc:
            logger.exception("Failed to reset user rate limits: %s", exc)


# Global rate limiter instance
_rate_limiter: Optional[RateLimiter] = None


async def get_rate_limiter() -> RateLimiter:
    """Get or create global rate limiter."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


async def check_rate_limit(
    identifier: str,
    action: str,
    use_burst: bool = False,
) -> RateLimitStatus:
    """Convenience function to check rate limit using default configurations."""
    if action not in DEFAULT_RATE_LIMITS:
        logger.warning("Unknown rate limit action: %s", action)
        return RateLimitStatus(allowed=True, limit=0, remaining=0, reset_in=0)

    limiter = await get_rate_limiter()
    config = DEFAULT_RATE_LIMITS[action]
    return await limiter.check_rate_limit(identifier, config, use_burst=use_burst)
