import asyncio
import json
import logging
from typing import Any

from app.core.constants import (
    CHAT_INBOUND_STREAM,
    INBOUND_CONSUMER_GROUP,
    STREAM_BLOCK_MS,
    STREAM_RETRY_LIMIT,
)
from app.db.session import AsyncSessionLocal
from app.services.stream_service import (
    ack_inbound_message,
    claim_stale_messages,
    get_delivery_count,
    get_pending_entries,
    move_to_dead_letter_queue,
    publish_outbound_message,
    read_inbound_messages,
    ensure_stream_group,
    get_stream_metrics,
)
from app.utils.redis_client import get_redis_client

logger = logging.getLogger("stream_consumer")
logging.basicConfig(level=logging.INFO)


async def ai_response_for(fields: dict[str, str], db: Any) -> str:
    content = fields.get("content", "")
    return f"Assistant response for: {content}"


async def handle_entry(entry_id: str, fields: dict[str, str], db: Any) -> None:
    try:
        response_text = await ai_response_for(fields, db)
        await publish_outbound_message(
            session_id=fields.get("session_id", ""),
            user_id=fields.get("user_id", ""),
            conversation_id=fields.get("conversation_id") or None,
            content=response_text,
            metadata={"source": "stream_consumer", "inbound_id": entry_id},
        )
        await ack_inbound_message(INBOUND_CONSUMER_GROUP, entry_id)
        logger.info("Processed inbound message %s", entry_id)
    except Exception as exc:
        retry_count = await get_delivery_count(entry_id, INBOUND_CONSUMER_GROUP)
        logger.warning(
            "Processing failed for %s; delivery_count=%s; error=%s",
            entry_id,
            retry_count,
            exc,
        )
        if retry_count >= STREAM_RETRY_LIMIT:
            await move_to_dead_letter_queue(entry_id, fields, reason=str(exc))
            await ack_inbound_message(INBOUND_CONSUMER_GROUP, entry_id)
            logger.error("Sent %s to dead letter queue", entry_id)
        else:
            logger.info("Leaving %s pending for retry", entry_id)


async def process_entries(redis: Any, consumer_name: str) -> None:
    async with AsyncSessionLocal() as db:
        while True:
            entries = await read_inbound_messages(
                group=INBOUND_CONSUMER_GROUP,
                consumer=consumer_name,
                last_id=">",
                block=STREAM_BLOCK_MS,
                count=20,
            )
            if not entries:
                await asyncio.sleep(0.1)
                continue

            for entry_id, fields in entries:
                await handle_entry(entry_id, fields, db)


async def recover_stale_entries(consumer_name: str) -> None:
    redis = await get_redis_client()
    stale = await claim_stale_messages(
        group=INBOUND_CONSUMER_GROUP,
        consumer=consumer_name,
        min_idle_ms=STREAM_BLOCK_MS * 3,
        count=50,
    )
    if not stale:
        return

    async with AsyncSessionLocal() as db:
        for entry_id, fields in stale:
            await handle_entry(entry_id, fields, db)


async def monitor_loop() -> None:
    while True:
        metrics = await get_stream_metrics()
        logger.info("Stream metrics: %s", json.dumps(metrics, default=str))
        await asyncio.sleep(15)


async def main() -> None:
    redis = await get_redis_client()
    await ensure_stream_group(CHAT_INBOUND_STREAM, INBOUND_CONSUMER_GROUP)
    consumer_name = "stream-worker-1"

    await recover_stale_entries(consumer_name)

    monitor_task = asyncio.create_task(monitor_loop())
    try:
        await process_entries(redis, consumer_name)
    finally:
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.workers.stream_consumer:main", host="0.0.0.0", port=9100, reload=False)
