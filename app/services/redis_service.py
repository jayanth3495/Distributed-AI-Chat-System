import json
import time
from dataclasses import dataclass
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.constants import (
    ACTIVE_SESSION_KEY,
    ACTIVE_SESSION_ZSET,
    CHAT_INBOUND_STREAM,
    INBOUND_CONSUMER_GROUP,
    CONVERSATION_CACHE_KEY,
    RATE_LIMIT_KEY,
    TEMP_BUFFER_KEY,
    USER_PRESENCE_KEY,
    ACTIVE_SESSION_TTL,
    CONVERSATION_CACHE_TTL,
    TEMP_BUFFER_TTL,
    USER_PRESENCE_TTL,
)
from app.utils.fault_tolerance import CircuitBreaker, RetryPolicy, circuit_breaker, retry_async
from app.utils.redis_client import get_redis_client


settings = get_settings()
redis_retry_policy = RetryPolicy(
    attempts=settings.redis_retry_attempts,
    initial_delay=settings.redis_retry_backoff_base,
    max_delay=settings.redis_retry_backoff_max,
    retry_exceptions=(RedisError,),
)
redis_circuit_breaker = CircuitBreaker(
    failure_threshold=settings.circuit_breaker_failure_threshold,
    recovery_timeout=settings.circuit_breaker_recovery_timeout_seconds,
    minimum_requests=settings.circuit_breaker_min_calls,
)


def redis_retry(func):
    return retry_async(policy=redis_retry_policy, retry_exceptions=(RedisError,))(func)


def redis_circuit(func):
    return circuit_breaker(redis_circuit_breaker)(func)


@dataclass
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_in: int


@redis_circuit
@redis_retry
async def get_redis() -> Redis:
    return await get_redis_client()


@redis_circuit
@redis_retry
async def register_active_session(user_id: str, session_id: str, metadata: dict[str, Any] | None = None, ttl: int = ACTIVE_SESSION_TTL) -> None:
    redis = await get_redis()
    key = ACTIVE_SESSION_KEY.format(session_id=session_id)
    payload = {
        "user_id": user_id,
        "session_id": session_id,
        "status": metadata.get("status", "active") if metadata else "active",
        "created_at": metadata.get("created_at") if metadata else str(time.time()),
        "last_seen_at": metadata.get("last_seen_at") if metadata else str(time.time()),
    }
    if metadata:
        payload.update(metadata)
    await redis.hset(key, mapping={k: str(v) for k, v in payload.items()})
    await redis.expire(key, ttl)
    await redis.zadd(ACTIVE_SESSION_ZSET, {session_id: time.time()})


@redis_circuit
@redis_retry
async def update_active_session(session_id: str, ttl: int = ACTIVE_SESSION_TTL) -> None:
    redis = await get_redis()
    key = ACTIVE_SESSION_KEY.format(session_id=session_id)
    exists = await redis.exists(key)
    if not exists:
        return
    await redis.hset(key, mapping={"last_seen_at": str(time.time())})
    await redis.expire(key, ttl)
    await redis.zadd(ACTIVE_SESSION_ZSET, {session_id: time.time()})


@redis_circuit
@redis_retry
async def get_active_session(session_id: str) -> dict[str, str] | None:
    redis = await get_redis()
    key = ACTIVE_SESSION_KEY.format(session_id=session_id)
    payload = await redis.hgetall(key)
    return payload or None


@redis_circuit
@redis_retry
async def list_active_sessions(limit: int = 100) -> list[dict[str, str]]:
    redis = await get_redis()
    session_ids = await redis.zrevrange(ACTIVE_SESSION_ZSET, 0, limit - 1)
    if not session_ids:
        return []
    pipe = redis.pipeline()
    for session_id in session_ids:
        pipe.hgetall(ACTIVE_SESSION_KEY.format(session_id=session_id))
    results = await pipe.execute()
    return [r for r in results if r]


@redis_circuit
@redis_retry
async def remove_active_session(session_id: str) -> None:
    redis = await get_redis()
    await redis.delete(ACTIVE_SESSION_KEY.format(session_id=session_id))
    await redis.zrem(ACTIVE_SESSION_ZSET, session_id)


@redis_circuit
@redis_retry
async def update_session_last_outbound_id(session_id: str, outbound_id: str) -> None:
    redis = await get_redis()
    key = ACTIVE_SESSION_KEY.format(session_id=session_id)
    exists = await redis.exists(key)
    if not exists:
        return
    await redis.hset(key, mapping={"last_outbound_id": outbound_id, "last_seen_at": str(time.time())})


@redis_circuit
@redis_retry
async def get_session_recovery_info(session_id: str) -> dict[str, str] | None:
    return await get_active_session(session_id)


@redis_circuit
@redis_retry
async def count_pending_inbound_session(session_id: str, limit: int = 500) -> int:
    redis = await get_redis()
    pending = await redis.xpending(CHAT_INBOUND_STREAM, INBOUND_CONSUMER_GROUP, "-", "+", limit)
    count = 0
    for item in pending:
        if len(item) < 4:
            continue
        entry_id = item[0]
        stream_items = await redis.xrange(CHAT_INBOUND_STREAM, min=entry_id, max=entry_id, count=1)
        if not stream_items:
            continue
        _, fields = stream_items[0]
        if fields.get("session_id") == session_id:
            count += 1
    return count


@redis_circuit
@redis_retry
async def cache_conversation(conversation_id: str, payload: dict[str, Any], ttl: int = CONVERSATION_CACHE_TTL) -> None:
    redis = await get_redis()
    key = CONVERSATION_CACHE_KEY.format(conversation_id=conversation_id)
    await redis.set(key, json.dumps(payload), ex=ttl)


@redis_circuit
@redis_retry
async def get_cached_conversation(conversation_id: str) -> dict[str, Any] | None:
    redis = await get_redis()
    key = CONVERSATION_CACHE_KEY.format(conversation_id=conversation_id)
    value = await redis.get(key)
    return json.loads(value) if value else None


@redis_circuit
@redis_retry
async def invalidate_conversation_cache(conversation_id: str) -> None:
    redis = await get_redis()
    await redis.delete(CONVERSATION_CACHE_KEY.format(conversation_id=conversation_id))


@redis_circuit
@redis_retry
async def set_user_presence(user_id: str, session_id: str, status: str = "online", ttl: int = USER_PRESENCE_TTL) -> None:
    redis = await get_redis()
    key = USER_PRESENCE_KEY.format(user_id=user_id)
    await redis.hset(key, session_id, status)
    await redis.expire(key, ttl)


@redis_circuit
@redis_retry
async def get_user_presence(user_id: str) -> dict[str, str]:
    redis = await get_redis()
    key = USER_PRESENCE_KEY.format(user_id=user_id)
    return await redis.hgetall(key)


@redis_circuit
@redis_retry
async def remove_user_presence(user_id: str, session_id: str) -> None:
    redis = await get_redis()
    key = USER_PRESENCE_KEY.format(user_id=user_id)
    await redis.hdel(key, session_id)


@redis_circuit
@redis_retry
async def allow_rate_limit(user_id: str, action: str, limit: int, period: int) -> RateLimitResult:
    redis = await get_redis()
    key = RATE_LIMIT_KEY.format(user_id=user_id, action=action)
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, period)
    ttl = await redis.ttl(key)
    allowed = count <= limit
    return RateLimitResult(
        allowed=allowed,
        limit=limit,
        remaining=max(limit - count, 0),
        reset_in=ttl if ttl >= 0 else period,
    )


@redis_circuit
@redis_retry
async def get_rate_limit_status(user_id: str, action: str) -> RateLimitResult:
    redis = await get_redis()
    key = RATE_LIMIT_KEY.format(user_id=user_id, action=action)
    count = await redis.get(key) or 0
    ttl = await redis.ttl(key)
    count_int = int(count)
    return RateLimitResult(
        allowed=True,
        limit=0,
        remaining=0,
        reset_in=ttl if ttl >= 0 else 0,
    )


@redis_circuit
@redis_retry
async def buffer_message(session_id: str, payload: dict[str, Any], ttl: int = TEMP_BUFFER_TTL) -> None:
    redis = await get_redis()
    key = TEMP_BUFFER_KEY.format(session_id=session_id)
    await redis.rpush(key, json.dumps(payload))
    await redis.expire(key, ttl)


@redis_circuit
@redis_retry
async def pop_buffered_message(session_id: str) -> dict[str, Any] | None:
    redis = await get_redis()
    key = TEMP_BUFFER_KEY.format(session_id=session_id)
    raw = await redis.lpop(key)
    return json.loads(raw) if raw else None


@redis_circuit
@redis_retry
async def peek_buffered_messages(session_id: str, count: int = 50) -> list[dict[str, Any]]:
    redis = await get_redis()
    key = TEMP_BUFFER_KEY.format(session_id=session_id)
    raw_messages = await redis.lrange(key, 0, count - 1)
    return [json.loads(item) for item in raw_messages if item]
