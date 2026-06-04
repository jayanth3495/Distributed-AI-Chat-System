import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Dict, List, Tuple

from redis.asyncio import Redis
from sqlalchemy import exc as sa_exc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import (
    CHAT_INBOUND_STREAM,
    INBOUND_CONSUMER_GROUP,
    STREAM_BLOCK_MS,
    STREAM_RETRY_LIMIT,
    STREAM_MAXLEN,
)
from app.db.session import AsyncSessionLocal
from app.services.ai_service import AIResponse, AIService, AIServiceError
from app.services.memory_service import (
    build_session_context,
    create_or_get_chat_session,
    persist_conversation_message,
    summarize_session,
)
from app.services.stream_service import (
    ack_inbound_message,
    ensure_stream_group,
    get_pending_inbound_messages,
    move_to_dead_letter_queue,
    publish_outbound_message,
    requeue_inbound_message,
)
from app.utils.fault_tolerance import RetryPolicy, retry_operation
from app.utils.redis_client import get_redis_client

logger = logging.getLogger("ai_worker")


@dataclass
class WorkerMetrics:
    total_received: int = 0
    total_processed: int = 0
    total_success: int = 0
    total_failed: int = 0
    total_requeued: int = 0
    total_dead_lettered: int = 0
    total_acked: int = 0
    active_workers: int = 0
    queue_sizes: List[int] = field(default_factory=list)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "total_received": self.total_received,
            "total_processed": self.total_processed,
            "total_success": self.total_success,
            "total_failed": self.total_failed,
            "total_requeued": self.total_requeued,
            "total_dead_lettered": self.total_dead_lettered,
            "total_acked": self.total_acked,
            "active_workers": self.active_workers,
            "queue_size": self.queue_sizes[-1] if self.queue_sizes else 0,
        }

    def update_queue_size(self, value: int) -> None:
        self.queue_sizes.append(value)
        if len(self.queue_sizes) > 50:
            self.queue_sizes.pop(0)


class AIWorkerService:
    def __init__(self, settings: Any | None = None) -> None:
        self.settings = settings or get_settings()
        self.metrics = WorkerMetrics()
        self.ai_service = AIService(self.settings)
        self.queue: asyncio.Queue[Tuple[str, dict[str, str]]] = asyncio.Queue(maxsize=self.settings.worker_queue_size)
        self.stop_event = asyncio.Event()
        self.redis: Redis | None = None
        self.consumer_name = f"worker-{uuid.uuid4().hex[:8]}"
        self.fetch_task: asyncio.Task | None = None
        self.worker_tasks: List[asyncio.Task] = []
        self.recovery_task: asyncio.Task | None = None
        self.monitor_task: asyncio.Task | None = None
        self.db_retry_policy = RetryPolicy(
            attempts=self.settings.db_retry_attempts,
            initial_delay=self.settings.db_retry_backoff_base,
            max_delay=self.settings.db_retry_backoff_max,
            retry_exceptions=(sa_exc.OperationalError,),
        )

    async def _ensure_stream_group(self) -> None:
        self.redis = await get_redis_client()
        await ensure_stream_group(CHAT_INBOUND_STREAM, INBOUND_CONSUMER_GROUP)

    async def _enqueue_message(self, message_id: str, fields: dict[str, str]) -> None:
        try:
            await asyncio.wait_for(self.queue.put((message_id, fields)), timeout=1.0)
            self.metrics.total_received += 1
            self.metrics.update_queue_size(self.queue.qsize())
            logger.debug("Queued inbound message %s for processing; queue_size=%s", message_id, self.queue.qsize())
        except asyncio.TimeoutError:
            logger.warning("Worker queue full or blocked; leaving message %s pending for later recovery", message_id)

    async def _fetch_loop(self) -> None:
        assert self.redis is not None
        logger.info("AI worker fetch loop started")

        while not self.stop_event.is_set():
            try:
                entries = await self.redis.xreadgroup(
                    groupname=INBOUND_CONSUMER_GROUP,
                    consumername=self.consumer_name,
                    streams={CHAT_INBOUND_STREAM: ">"},
                    count=10,
                    block=STREAM_BLOCK_MS,
                )
            except Exception as exc:
                logger.exception("Stream fetch failed: %s", exc)
                await asyncio.sleep(1.0)
                continue

            if not entries:
                await asyncio.sleep(0.1)
                continue

            for _, items in entries:
                for message_id, fields in items:
                    await self._enqueue_message(message_id, fields)

    async def _retry_db_operation(self, operation: Callable[[], Coroutine[Any, Any, Any]]) -> Any:
        return await retry_operation(
            operation,
            policy=self.db_retry_policy,
            retry_exceptions=(sa_exc.OperationalError,),
        )

    async def _worker_loop(self, worker_index: int) -> None:
        logger.info("AI worker %s started", worker_index)
        self.metrics.active_workers += 1
        try:
            async with AsyncSessionLocal() as db:
                while not self.stop_event.is_set():
                    message_id, fields = await self.queue.get()
                    self.metrics.total_processed += 1
                    self.metrics.update_queue_size(self.queue.qsize())
                    try:
                        await self._process_message(db, message_id, fields)
                    except Exception as exc:
                        logger.exception("Unhandled worker error on message %s: %s", message_id, exc)
                    finally:
                        self.queue.task_done()
        finally:
            self.metrics.active_workers -= 1
            logger.info("AI worker %s stopped", worker_index)

    async def _process_message(self, db: AsyncSession, message_id: str, fields: dict[str, str]) -> None:
        user_id = fields.get("user_id", "")
        if not user_id:
            logger.warning("Inbound message %s missing user_id; acking and skipping", message_id)
            await ack_inbound_message(INBOUND_CONSUMER_GROUP, message_id)
            self.metrics.total_failed += 1
            return

        conversation_id = fields.get("conversation_id") or None
        chat_session = await self._retry_db_operation(lambda: create_or_get_chat_session(db, user_id, conversation_id))
        await self._retry_db_operation(
            lambda: persist_conversation_message(db, chat_session, sender="user", role="user", content=fields.get("content", ""))
        )

        context_history = await self._retry_db_operation(
            lambda: build_session_context(
                db,
                str(chat_session.id),
                include_summary=True,
                max_messages=self.settings.memory_window_messages,
                token_budget=self.settings.memory_max_context_tokens,
            )
        )

        try:
            ai_response = await self.ai_service.create_response(
                user_input=fields.get("content", ""),
                history=context_history,
                additional_context=(
                    "Use the conversation summary and recent history to return a context-aware reply. "
                    "Preserve the user's intent, preferences, and ongoing tasks."
                ),
                max_tokens=self.settings.ai_max_tokens,
                temperature=self.settings.ai_temperature,
                stream=False,
            )
        except AIServiceError as exc:
            logger.warning("AI generation failed for message %s; retrying or dead-lettering: %s", message_id, exc)
            await self._handle_failed_message(message_id, fields, exc)
            self.metrics.total_failed += 1
            return

        response_text = ai_response.text if isinstance(ai_response, AIResponse) else str(ai_response)
        await self._retry_db_operation(
            lambda: persist_conversation_message(db, chat_session, sender="assistant", role="assistant", content=response_text)
        )

        try:
            await publish_outbound_message(
                session_id=fields.get("session_id", ""),
                user_id=user_id,
                conversation_id=str(chat_session.id),
                content=response_text,
                metadata={"source": "ai_worker", "provider": ai_response.provider, "original_id": message_id},
            )
        except Exception as exc:
            logger.exception("Failed to publish outbound message for %s: %s", message_id, exc)
            await self._handle_failed_message(message_id, fields, exc)
            self.metrics.total_failed += 1
            return

        try:
            await self._retry_db_operation(lambda: summarize_session(db, str(chat_session.id), self.ai_service))
        except Exception as exc:
            logger.warning("Summary update failed for session %s: %s", chat_session.id, exc)

        await ack_inbound_message(INBOUND_CONSUMER_GROUP, message_id)
        self.metrics.total_success += 1
        self.metrics.total_acked += 1
        logger.info("Processed inbound message %s successfully", message_id)

    async def _handle_failed_message(self, message_id: str, fields: dict[str, str], exc: Exception) -> None:
        retry_count = int(fields.get("retry_count", "0"))
        if retry_count >= STREAM_RETRY_LIMIT:
            try:
                await move_to_dead_letter_queue(message_id, fields, reason=str(exc))
                await ack_inbound_message(INBOUND_CONSUMER_GROUP, message_id)
                self.metrics.total_dead_lettered += 1
                logger.error("Moved message %s to dead letter queue after %s retries", message_id, retry_count)
            except Exception as inner:
                logger.exception("Failed to move message %s to DLQ: %s", message_id, inner)
        else:
            try:
                await requeue_inbound_message(fields, error=str(exc), retry_count=retry_count + 1)
                await ack_inbound_message(INBOUND_CONSUMER_GROUP, message_id)
                self.metrics.total_requeued += 1
                logger.info("Requeued message %s for retry %s", message_id, retry_count + 1)
            except Exception as inner:
                logger.exception("Failed to requeue message %s: %s", message_id, inner)

    async def _recover_pending_loop(self) -> None:
        logger.info("AI worker pending recovery loop started")
        assert self.redis is not None

        while not self.stop_event.is_set():
            try:
                pending_messages = await get_pending_inbound_messages(
                    INBOUND_CONSUMER_GROUP,
                    self.consumer_name,
                    min_idle_ms=60000,
                    count=50,
                )
                for message_id, fields in pending_messages:
                    await self._enqueue_message(message_id, fields)
            except Exception as exc:
                logger.exception("Pending recovery failed: %s", exc)

            await asyncio.sleep(self.settings.worker_recovery_interval_seconds)

    async def _monitor_loop(self) -> None:
        logger.info("AI worker monitor loop started")
        while not self.stop_event.is_set():
            self.metrics.update_queue_size(self.queue.qsize())
            logger.info("AI worker metrics: %s", self.metrics.snapshot())
            await asyncio.sleep(self.settings.worker_monitor_interval_seconds)

    async def run(self) -> None:
        await self._ensure_stream_group()
        assert self.redis is not None

        self.fetch_task = asyncio.create_task(self._fetch_loop())
        self.recovery_task = asyncio.create_task(self._recover_pending_loop())
        self.monitor_task = asyncio.create_task(self._monitor_loop())
        self.worker_tasks = [asyncio.create_task(self._worker_loop(i)) for i in range(self.settings.worker_concurrency)]

        logger.info("AI worker service started with %s workers", self.settings.worker_concurrency)

        try:
            await asyncio.gather(self.fetch_task, self.recovery_task, self.monitor_task, *self.worker_tasks)
        except asyncio.CancelledError:
            logger.info("AI worker service cancellation triggered")
        finally:
            await self.shutdown()

    async def shutdown(self) -> None:
        if self.stop_event.is_set():
            return
        self.stop_event.set()

        logger.info("Shutting down AI worker service")
        if self.fetch_task:
            self.fetch_task.cancel()
        if self.recovery_task:
            self.recovery_task.cancel()
        if self.monitor_task:
            self.monitor_task.cancel()
        for task in self.worker_tasks:
            task.cancel()

        await asyncio.gather(*(task for task in [self.fetch_task, self.recovery_task, self.monitor_task, *self.worker_tasks] if task), return_exceptions=True)
        logger.info("AI worker service stopped")
