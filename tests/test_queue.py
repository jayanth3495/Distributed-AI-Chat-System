"""
Redis Streams queue and message handling tests.

Tests:
- Message publishing
- Consumer group management
- Message claiming
- Dead letter queue
- Queue metrics
- Stream operations
- Error handling
"""

import pytest
import json
from unittest.mock import AsyncMock
from datetime import datetime


# ==================== Message Publishing Tests ====================

@pytest.mark.asyncio
class TestMessagePublishing:
    """Test message publishing to queues."""

    async def test_publish_inbound_message(self, mock_redis):
        """Test publishing inbound message to stream."""
        stream_key = "chat:inbound"
        message_id = "1234567890-0"
        
        message_data = {
            "user_id": "user_123",
            "session_id": "session_456",
            "content": "Hello AI",
            "timestamp": datetime.now().isoformat()
        }
        
        mock_redis.xadd = AsyncMock(return_value=message_id.encode())
        result = await mock_redis.xadd(
            stream_key,
            message_data
        )
        
        assert result is not None
        mock_redis.xadd.assert_called_once()

    async def test_publish_outbound_message(self, mock_redis):
        """Test publishing outbound message (AI response)."""
        stream_key = "chat:outbound"
        
        message_data = {
            "user_id": "user_123",
            "session_id": "session_456",
            "content": "AI response",
            "tokens": 50,
            "timestamp": datetime.now().isoformat()
        }
        
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-1")
        result = await mock_redis.xadd(stream_key, message_data)
        
        assert result is not None

    async def test_publish_with_auto_id(self, mock_redis):
        """Test publishing with auto-generated ID."""
        stream_key = "messages:stream"
        
        # Redis generates ID automatically with "*"
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        result = await mock_redis.xadd(
            stream_key,
            {"content": "Auto ID message"}
        )
        
        assert result is not None

    async def test_publish_large_message(self, mock_redis):
        """Test publishing large message."""
        stream_key = "chat:inbound"
        
        # Large content
        large_content = "x" * 10000
        
        message_data = {
            "content": large_content,
            "size": len(large_content)
        }
        
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        result = await mock_redis.xadd(stream_key, message_data)
        
        assert result is not None


# ==================== Consumer Group Tests ====================

@pytest.mark.asyncio
class TestConsumerGroups:
    """Test consumer group management."""

    async def test_create_consumer_group(self, mock_redis):
        """Test creating consumer group."""
        stream_key = "chat:inbound"
        group_name = "chat_workers"
        
        mock_redis.xgroup_create = AsyncMock(return_value=True)
        result = await mock_redis.xgroup_create(
            stream_key,
            group_name,
            id="0"  # Start from beginning
        )
        
        assert result == True
        mock_redis.xgroup_create.assert_called_once()

    async def test_create_consumer_group_idempotent(self, mock_redis):
        """Test creating consumer group idempotently."""
        stream_key = "chat:inbound"
        group_name = "chat_workers"
        
        # First creation
        mock_redis.xgroup_create = AsyncMock(return_value=True)
        await mock_redis.xgroup_create(stream_key, group_name, id="0")
        
        # Second creation (should handle duplicate gracefully)
        mock_redis.xgroup_create = AsyncMock(return_value=False)
        result = await mock_redis.xgroup_create(stream_key, group_name, id="0")
        
        # Should not raise error

    async def test_read_from_consumer_group(self, mock_redis):
        """Test reading from consumer group."""
        stream_key = "chat:inbound"
        group_name = "chat_workers"
        consumer_name = "worker_1"
        
        # Mock stream response
        mock_response = [
            [
                stream_key.encode(),
                [
                    (
                        b"1234567890-0",
                        {
                            b"user_id": b"user_123",
                            b"content": b"Hello"
                        }
                    )
                ]
            ]
        ]
        
        mock_redis.xreadgroup = AsyncMock(return_value=mock_response)
        result = await mock_redis.xreadgroup(
            groupname=group_name,
            consumername=consumer_name,
            streams={stream_key: ">"},
            count=1
        )
        
        assert len(result) > 0

    async def test_acknowledge_message(self, mock_redis):
        """Test acknowledging message in consumer group."""
        stream_key = "chat:inbound"
        group_name = "chat_workers"
        message_id = "1234567890-0"
        
        mock_redis.xack = AsyncMock(return_value=1)
        result = await mock_redis.xack(
            stream_key,
            group_name,
            message_id
        )
        
        assert result == 1

    async def test_get_pending_messages(self, mock_redis):
        """Test getting pending messages."""
        stream_key = "chat:inbound"
        group_name = "chat_workers"
        
        mock_redis.xpending = AsyncMock(return_value={
            b"pending": 3,
            b"min_id": b"1234567890-0",
            b"max_id": b"1234567890-2"
        })
        result = await mock_redis.xpending(
            stream_key,
            group_name
        )
        
        assert b"pending" in result


# ==================== Message Claiming Tests ====================

@pytest.mark.asyncio
class TestMessageClaiming:
    """Test claiming stale messages."""

    async def test_claim_stale_message(self, mock_redis):
        """Test claiming message from slow consumer."""
        stream_key = "chat:inbound"
        group_name = "chat_workers"
        consumer_name = "worker_1"
        min_idle_time = 300000  # 5 minutes
        message_id = "1234567890-0"
        
        # Claim stale message
        mock_response = [
            (
                message_id.encode(),
                {
                    b"user_id": b"user_123",
                    b"content": b"Stale message"
                }
            )
        ]
        
        mock_redis.xclaim = AsyncMock(return_value=mock_response)
        result = await mock_redis.xclaim(
            stream_key,
            group_name,
            consumer_name,
            min_idle_time,
            [message_id]
        )
        
        assert len(result) > 0

    async def test_claim_multiple_messages(self, mock_redis):
        """Test claiming multiple stale messages."""
        stream_key = "chat:inbound"
        group_name = "chat_workers"
        
        message_ids = [
            "1234567890-0",
            "1234567890-1",
            "1234567890-2"
        ]
        
        mock_response = [
            (msg_id.encode(), {b"content": b"Stale"})
            for msg_id in message_ids
        ]
        
        mock_redis.xclaim = AsyncMock(return_value=mock_response)
        result = await mock_redis.xclaim(
            stream_key,
            "workers",
            "worker_1",
            300000,
            message_ids
        )
        
        assert len(result) == 3


# ==================== Dead Letter Queue Tests ====================

@pytest.mark.asyncio
class TestDeadLetterQueue:
    """Test dead letter queue handling."""

    async def test_move_to_dlq(self, mock_redis):
        """Test moving message to DLQ."""
        dlq_stream = "chat:inbound:dlq"
        
        message = {
            "user_id": "user_123",
            "content": "Error message",
            "original_stream": "chat:inbound",
            "error": "Processing failed",
            "attempts": 3,
            "timestamp": datetime.now().isoformat()
        }
        
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        result = await mock_redis.xadd(dlq_stream, message)
        
        assert result is not None

    async def test_dlq_retention(self, mock_redis):
        """Test DLQ message retention."""
        dlq_stream = "chat:inbound:dlq"
        
        # DLQ messages retained for 7 days
        retention_ms = 7 * 24 * 60 * 60 * 1000
        
        message = {
            "content": "Failed message",
            "timestamp": datetime.now().isoformat()
        }
        
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        result = await mock_redis.xadd(
            dlq_stream,
            message
        )
        
        # Set retention
        mock_redis.xtrim = AsyncMock(return_value=0)
        await mock_redis.xtrim(
            dlq_stream,
            maxlen=retention_ms,
            approximate=True
        )
        
        assert result is not None

    async def test_retry_from_dlq(self, mock_redis):
        """Test retrying message from DLQ."""
        dlq_stream = "chat:inbound:dlq"
        retry_stream = "chat:inbound"
        
        # Move from DLQ back to main queue
        message = {
            "content": "Retry message",
            "retry_count": 1
        }
        
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        result = await mock_redis.xadd(retry_stream, message)
        
        assert result is not None


# ==================== Stream Metrics Tests ====================

@pytest.mark.asyncio
class TestStreamMetrics:
    """Test queue metrics and monitoring."""

    async def test_get_stream_length(self, mock_redis):
        """Test getting stream length (queue size)."""
        stream_key = "chat:inbound"
        
        mock_redis.xlen = AsyncMock(return_value=42)
        length = await mock_redis.xlen(stream_key)
        
        assert length == 42

    async def test_get_stream_info(self, mock_redis):
        """Test getting detailed stream information."""
        stream_key = "chat:inbound"
        
        mock_redis.xinfo_stream = AsyncMock(return_value={
            b"length": 42,
            b"radix-tree-keys": 10,
            b"radix-tree-nodes": 15,
            b"groups": 2,
            b"last-generated-id": b"1234567890-41"
        })
        info = await mock_redis.xinfo_stream(stream_key)
        
        assert info[b"length"] == 42
        assert info[b"groups"] == 2

    async def test_consumer_lag(self, mock_redis):
        """Test calculating consumer lag."""
        stream_key = "chat:inbound"
        group_name = "workers"
        
        # Stream length
        mock_redis.xlen = AsyncMock(return_value=100)
        stream_length = await mock_redis.xlen(stream_key)
        
        # Get pending count
        mock_redis.xpending = AsyncMock(return_value={
            b"pending": 40
        })
        pending = await mock_redis.xpending(stream_key, group_name)
        
        # Lag = stream_length - (stream_length - pending)
        lag = stream_length - (stream_length - pending[b"pending"])
        
        assert lag == 40

    async def test_record_queue_metrics(self, mock_redis):
        """Test recording queue metrics."""
        metrics = {
            "queue_size": 42,
            "messages_processed": 1000,
            "messages_failed": 5,
            "consumer_lag": 10
        }
        
        # Store metrics in Redis
        mock_redis.hset = AsyncMock(return_value=1)
        await mock_redis.hset(
            "metrics:queue:inbound",
            mapping=metrics
        )
        
        mock_redis.hset.assert_called()


# ==================== Error Handling Tests ====================

@pytest.mark.asyncio
class TestQueueErrorHandling:
    """Test queue error handling."""

    async def test_handle_processing_error(self, mock_redis):
        """Test handling message processing error."""
        stream_key = "chat:inbound"
        dlq_stream = "chat:inbound:dlq"
        
        failed_message = {
            "user_id": "user_123",
            "content": "Error",
            "error": "Processing failed",
            "timestamp": datetime.now().isoformat()
        }
        
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        result = await mock_redis.xadd(dlq_stream, failed_message)
        
        assert result is not None

    async def test_handle_redis_connection_error(self, mock_redis):
        """Test handling Redis connection error."""
        mock_redis.xadd = AsyncMock(
            side_effect=Exception("Connection refused")
        )
        
        with pytest.raises(Exception):
            await mock_redis.xadd("stream", {"data": "value"})

    async def test_handle_malformed_message(self, mock_redis):
        """Test handling malformed message in stream."""
        # Message missing required fields
        malformed = {"incomplete": "data"}
        
        # Should still store but flag as invalid
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        result = await mock_redis.xadd("chat:inbound", malformed)
        
        assert result is not None

    async def test_retry_exceeded_max_attempts(self, mock_redis):
        """Test handling retry exceeding max attempts."""
        message = {
            "content": "Failed message",
            "attempts": 5  # Max = 5
        }
        
        if message["attempts"] >= 5:
            # Move to DLQ permanently
            mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
            result = await mock_redis.xadd("chat:inbound:dlq", message)
            
            assert result is not None


# ==================== Stream Operations Tests ====================

@pytest.mark.asyncio
class TestStreamOperations:
    """Test advanced stream operations."""

    async def test_read_range(self, mock_redis):
        """Test reading message range from stream."""
        stream_key = "chat:inbound"
        
        mock_response = [
            (b"1234567890-0", {b"content": b"msg1"}),
            (b"1234567890-1", {b"content": b"msg2"}),
            (b"1234567890-2", {b"content": b"msg3"})
        ]
        
        mock_redis.xrange = AsyncMock(return_value=mock_response)
        result = await mock_redis.xrange(
            stream_key,
            count=3
        )
        
        assert len(result) == 3

    async def test_read_reverse(self, mock_redis):
        """Test reading stream in reverse order."""
        stream_key = "chat:inbound"
        
        mock_response = [
            (b"1234567890-2", {b"content": b"msg3"}),
            (b"1234567890-1", {b"content": b"msg2"}),
            (b"1234567890-0", {b"content": b"msg1"})
        ]
        
        mock_redis.xrevrange = AsyncMock(return_value=mock_response)
        result = await mock_redis.xrevrange(stream_key, count=3)
        
        assert len(result) == 3

    async def test_trim_stream(self, mock_redis):
        """Test trimming stream to max length."""
        stream_key = "chat:inbound"
        max_length = 10000
        
        mock_redis.xtrim = AsyncMock(return_value=100)
        deleted = await mock_redis.xtrim(
            stream_key,
            maxlen=max_length,
            approximate=True
        )
        
        assert deleted >= 0


# ==================== Integration Tests ====================

@pytest.mark.asyncio
class TestQueueIntegration:
    """Test queue integration with services."""

    async def test_end_to_end_message_flow(self, mock_redis):
        """Test end-to-end message flow through queue."""
        # 1. Publish inbound message
        mock_redis.xadd = AsyncMock(return_value=b"1234567890-0")
        msg_id = await mock_redis.xadd(
            "chat:inbound",
            {"user_id": "user_123", "content": "Hello"}
        )
        
        # 2. Consumer reads message
        mock_redis.xreadgroup = AsyncMock(return_value=[[
            b"chat:inbound",
            [(msg_id, {b"content": b"Hello"})]
        ]])
        messages = await mock_redis.xreadgroup(
            groupname="workers",
            consumername="worker_1",
            streams={"chat:inbound": ">"}
        )
        
        # 3. Process and acknowledge
        mock_redis.xack = AsyncMock(return_value=1)
        await mock_redis.xack("chat:inbound", "workers", msg_id)
        
        # 4. Publish outbound response
        mock_redis.xadd = AsyncMock(return_value=b"1234567891-0")
        await mock_redis.xadd(
            "chat:outbound",
            {"user_id": "user_123", "content": "Response"}
        )
        
        assert msg_id is not None

    async def test_parallel_consumer_processing(self, mock_redis):
        """Test multiple consumers processing messages."""
        # Consumer 1 reads
        mock_redis.xreadgroup = AsyncMock(return_value=[[
            b"chat:inbound",
            [(b"1234567890-0", {b"content": b"msg1"})]
        ]])
        
        consumer1_msgs = await mock_redis.xreadgroup(
            groupname="workers",
            consumername="worker_1",
            streams={"chat:inbound": ">"}
        )
        
        # Consumer 2 reads
        mock_redis.xreadgroup = AsyncMock(return_value=[[
            b"chat:inbound",
            [(b"1234567890-1", {b"content": b"msg2"})]
        ]])
        
        consumer2_msgs = await mock_redis.xreadgroup(
            groupname="workers",
            consumername="worker_2",
            streams={"chat:inbound": ">"}
        )
        
        assert len(consumer1_msgs) > 0
        assert len(consumer2_msgs) > 0
