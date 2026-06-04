import json
import time
from typing import Any

from redis.exceptions import RedisError
from redis.exceptions import ResponseError

from app.core.config import get_settings
from app.core.constants import (
    CHAT_INBOUND_STREAM,
    CHAT_OUTBOUND_STREAM,
    DLQ_INBOUND_STREAM,
    INBOUND_CONSUMER_GROUP,
    OUTBOUND_CONSUMER_GROUP,
    STREAM_BLOCK_MS,
    STREAM_MAXLEN,
    STREAM_RETRY_LIMIT,
    DLQ_MAXLEN,
)
from app.services.redis_service import get_redis, update_session_last_outbound_id
from app.utils.fault_tolerance import RetryPolicy, retry_async
from app.core.logging import APILogger
from app.core.monitoring import (
    record_queue_message_published,
    record_queue_message_read,
    record_queue_message_claimed,
    record_queue_message_dlq,
    record_queue_processing_time,
    record_queue_metrics,
)


settings = get_settings()
redis_retry_policy = RetryPolicy(
    attempts=settings.redis_retry_attempts,
    initial_delay=settings.redis_retry_backoff_base,
    max_delay=settings.redis_retry_backoff_max,
    retry_exceptions=(RedisError,),
)


def redis_retry(func):
    return retry_async(policy=redis_retry_policy, retry_exceptions=(RedisError,))(func)


@redis_retry
async def ensure_stream_group(stream: str, group: str) -> None:
    redis = await get_redis()
    try:
        await redis.xgroup_create(stream, group, id="$", mkstream=True)
    except ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise


@redis_retry
async def ensure_core_streams() -> None:
    await ensure_stream_group(CHAT_INBOUND_STREAM, INBOUND_CONSUMER_GROUP)
    await ensure_stream_group(CHAT_OUTBOUND_STREAM, OUTBOUND_CONSUMER_GROUP)
    await ensure_stream_group(DLQ_INBOUND_STREAM, INBOUND_CONSUMER_GROUP)


@redis_retry
async def publish_inbound_message(
    session_id: str,
    user_id: str,
    conversation_id: str | None,
    content: str,
    metadata: dict[str, Any] | None = None,
) -> str:
    redis = await get_redis()
    fields: dict[str, str] = {
        "session_id": session_id,
        "user_id": user_id,
        "conversation_id": conversation_id or "",
        "content": content,
        "role": "user",
        "type": "user_message",
        "created_at": str(time.time()),
        "retry_count": "0",
    }
    if metadata:
        fields.update({k: json.dumps(v) if not isinstance(v, str) else v for k, v in metadata.items()})
    entry_id = await redis.xadd(CHAT_INBOUND_STREAM, fields, maxlen=STREAM_MAXLEN, approximate=True)
    APILogger.log_queue("publish_inbound", stream=CHAT_INBOUND_STREAM, message_id=entry_id, details={"user_id": user_id, "conversation_id": conversation_id})
    record_queue_message_published(CHAT_INBOUND_STREAM, "inbound")
    return entry_id


@redis_retry
async def publish_outbound_message(
    session_id: str,
    user_id: str,
    conversation_id: str | None,
    content: str,
    metadata: dict[str, Any] | None = None,
) -> str:
    redis = await get_redis()
    fields: dict[str, str] = {
        "session_id": session_id,
        "user_id": user_id,
        "conversation_id": conversation_id or "",
        "content": content,
        "role": "assistant",
        "type": "assistant_message",
        "created_at": str(time.time()),
    }
    if metadata:
        fields.update({k: json.dumps(v) if not isinstance(v, str) else v for k, v in metadata.items()})
    entry_id = await redis.xadd(CHAT_OUTBOUND_STREAM, fields, maxlen=STREAM_MAXLEN, approximate=True)
    await update_session_last_outbound_id(session_id, entry_id)
    APILogger.log_queue("publish_outbound", stream=CHAT_OUTBOUND_STREAM, message_id=entry_id, details={"user_id": user_id, "conversation_id": conversation_id})
    record_queue_message_published(CHAT_OUTBOUND_STREAM, "outbound")
    return entry_id


@redis_retry
async def read_inbound_messages(
    group: str,
    consumer: str,
    last_id: str = ">",
    block: int = STREAM_BLOCK_MS,
    count: int = 10,
) -> list[tuple[str, dict[str, str]]]:
    redis = await get_redis()
    await ensure_stream_group(CHAT_INBOUND_STREAM, group)
    entries = await redis.xreadgroup(
        groupname=group,
        consumername=consumer,
        streams={CHAT_INBOUND_STREAM: last_id},
        count=count,
        block=block,
    )
    if not entries:
        return []
    _, items = entries[0]
    # Log read activity
    APILogger.log_queue("read_inbound", stream=CHAT_INBOUND_STREAM, details={"count": len(items), "consumer": consumer})
    record_queue_message_read(CHAT_INBOUND_STREAM, len(items))
    return [(item_id, fields) for item_id, fields in items]


@redis_retry
async def get_pending_entries(
    group: str,
    start: str = "-",
    end: str = "+",
    count: int = 100,
) -> list[tuple[str, str, int, int]]:
    redis = await get_redis()
    await ensure_stream_group(CHAT_INBOUND_STREAM, group)
    return await redis.xpending(CHAT_INBOUND_STREAM, group, start, end, count)


@redis_retry
async def claim_stale_messages(
    group: str,
    consumer: str,
    min_idle_ms: int = 60000,
    count: int = 10,
) -> list[tuple[str, dict[str, str]]]:
    redis = await get_redis()
    await ensure_stream_group(CHAT_INBOUND_STREAM, group)
    stale_entries = await redis.xpending(CHAT_INBOUND_STREAM, group, "-", "+", count)
    claimed: list[tuple[str, dict[str, str]]] = []

    for item_id, _, idle, _ in stale_entries:
        if idle < min_idle_ms:
            continue
        claimed_entries = await redis.xclaim(
            CHAT_INBOUND_STREAM,
            group,
            consumer,
            min_idle_ms,
            [item_id],
            justid=False,
        )
        for claimed_id, fields in claimed_entries:
            claimed.append((claimed_id, fields))

    if claimed:
        APILogger.log_queue("claim_stale", stream=CHAT_INBOUND_STREAM, details={"claimed_count": len(claimed), "consumer": consumer})
        record_queue_message_claimed(CHAT_INBOUND_STREAM, len(claimed))

    return claimed


@redis_retry
async def ack_inbound_message(group: str, message_id: str) -> None:
    redis = await get_redis()
    await redis.xack(CHAT_INBOUND_STREAM, group, message_id)


@redis_retry
async def move_to_dead_letter_queue(
    message_id: str,
    fields: dict[str, str],
    reason: str,
) -> str:
    redis = await get_redis()
    payload = dict(fields)
    payload["dead_letter_reason"] = reason
    payload["failed_at"] = str(time.time())
    entry_id = await redis.xadd(DLQ_INBOUND_STREAM, payload, maxlen=DLQ_MAXLEN, approximate=True)
    APILogger.log_queue("move_to_dlq", stream=DLQ_INBOUND_STREAM, message_id=entry_id, details={"message_id": message_id, "reason": reason})
    record_queue_message_dlq(CHAT_INBOUND_STREAM, reason)
    return entry_id


@redis_retry
async def get_dlq_entries(
    start: str = "-",
    end: str = "+",
    count: int = 100,
) -> list[tuple[str, dict[str, str]]]:
    redis = await get_redis()
    entries = await redis.xrange(DLQ_INBOUND_STREAM, min=start, max=end, count=count)
    return [(item_id, fields) for item_id, fields in entries]


@redis_retry
async def get_stream_info(stream_key: str) -> dict[str, Any] | None:
    redis = await get_redis()
    try:
        return await redis.xinfo_stream(stream_key)
    except ResponseError:
        return None


@redis_retry
async def get_group_info(stream_key: str, group: str) -> dict[str, Any] | None:
    redis = await get_redis()
    try:
        groups = await redis.xinfo_groups(stream_key)
        for entry in groups:
            if entry.get("name") == group:
                return entry
    except ResponseError:
        return None


@redis_retry
async def get_consumer_info(stream_key: str, group: str) -> list[dict[str, Any]]:
    redis = await get_redis()
    try:
        return await redis.xinfo_consumers(stream_key, group)
    except ResponseError:
        return []


@redis_retry
async def get_delivery_count(message_id: str, group: str) -> int:
    pending = await get_pending_entries(group, message_id, message_id, count=1)
    if not pending:
        return 0
    _, _, _, deliveries = pending[0]
    return deliveries


@redis_retry
async def get_pending_inbound_messages(
    group: str,
    consumer: str,
    min_idle_ms: int = 60000,
    count: int = 100,
) -> list[tuple[str, dict[str, str]]]:
    redis = await get_redis()
    await ensure_stream_group(CHAT_INBOUND_STREAM, group)
    pending = await redis.xpending(CHAT_INBOUND_STREAM, group, "-", "+", count)
    claimed: list[tuple[str, dict[str, str]]] = []

    for item_id, _, idle, _ in pending:
        if idle < min_idle_ms:
            continue
        entries = await redis.xclaim(
            CHAT_INBOUND_STREAM,
            group,
            consumer,
            min_idle_ms,
            [item_id],
            justid=False,
        )
        for claimed_id, fields in entries:
            claimed.append((claimed_id, fields))

    return claimed


@redis_retry
async def requeue_inbound_message(
    fields: dict[str, str],
    error: str,
    retry_count: int,
) -> str:
    redis = await get_redis()
    payload = dict(fields)
    payload["retry_count"] = str(retry_count)
    payload["last_error"] = error
    payload["requeued_at"] = str(time.time())
    entry_id = await redis.xadd(CHAT_INBOUND_STREAM, payload, maxlen=STREAM_MAXLEN, approximate=True)
    APILogger.log_queue("requeue_inbound", stream=CHAT_INBOUND_STREAM, message_id=entry_id, details={"retry_count": retry_count, "error": error})
    record_queue_message_published(CHAT_INBOUND_STREAM, "requeue")
    return entry_id


@redis_retry
async def get_stream_metrics() -> dict[str, Any]:
    inbound_info = await get_stream_info(CHAT_INBOUND_STREAM)
    outbound_info = await get_stream_info(CHAT_OUTBOUND_STREAM)
    dlq_info = await get_stream_info(DLQ_INBOUND_STREAM)
    group_info = await get_group_info(CHAT_INBOUND_STREAM, INBOUND_CONSUMER_GROUP)
    consumers = await get_consumer_info(CHAT_INBOUND_STREAM, INBOUND_CONSUMER_GROUP)
    pending = await get_pending_entries(INBOUND_CONSUMER_GROUP, "-", "+", count=100)

    # Record stream metrics to Prometheus
    if inbound_info:
        inbound_size = inbound_info.get("length", 0)
        record_queue_metrics(CHAT_INBOUND_STREAM, inbound_size, consumer_lag=len(pending))
    if outbound_info:
        outbound_size = outbound_info.get("length", 0)
        record_queue_metrics(CHAT_OUTBOUND_STREAM, outbound_size)
    if dlq_info:
        dlq_size = dlq_info.get("length", 0)
        record_queue_metrics(DLQ_INBOUND_STREAM, dlq_size)

    return {
        "inbound_stream": inbound_info,
        "outbound_stream": outbound_info,
        "dlq_stream": dlq_info,
        "consumer_group": group_info,
        "consumers": consumers,
        "pending_count": len(pending),
    }
