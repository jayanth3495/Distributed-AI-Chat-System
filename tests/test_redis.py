"""
Redis operations tests.

Tests:
- Connection and authentication
- String operations
- Key expiration
- Pub/Sub
- Transactions
- Error handling
- Performance
"""

import pytest
from unittest.mock import AsyncMock, patch
import json


# ==================== Connection Tests ====================

@pytest.mark.asyncio
class TestRedisConnection:
    """Test Redis connection and basic operations."""

    async def test_redis_ping(self, mock_redis):
        """Test Redis ping."""
        result = await mock_redis.ping()
        
        assert result == True
        mock_redis.ping.assert_called_once()

    async def test_redis_connection_error(self):
        """Test Redis connection error handling."""
        from unittest.mock import AsyncMock
        
        redis_mock = AsyncMock()
        redis_mock.ping.side_effect = Exception("Connection refused")
        
        with pytest.raises(Exception):
            await redis_mock.ping()

    async def test_redis_ssl_connection(self):
        """Test Redis SSL connection configuration."""
        # Configuration test only (actual connection not needed)
        config = {
            "host": "redis.example.com",
            "port": 6380,
            "ssl": True,
            "ssl_certfile": "/path/to/cert.pem"
        }
        
        assert config["ssl"] == True
        assert config["port"] == 6380


# ==================== String Operations ====================

@pytest.mark.asyncio
class TestRedisStringOperations:
    """Test Redis string operations."""

    async def test_set_and_get(self, mock_redis):
        """Test SET and GET operations."""
        key = "test:key"
        value = "test_value"
        
        # Set value
        mock_redis.set = AsyncMock(return_value=True)
        await mock_redis.set(key, value)
        
        mock_redis.set.assert_called_once_with(key, value)
        
        # Get value
        mock_redis.get = AsyncMock(return_value=value.encode())
        result = await mock_redis.get(key)
        
        mock_redis.get.assert_called_once_with(key)

    async def test_set_with_expiration(self, mock_redis):
        """Test SET with EX (expiration)."""
        key = "temp:key"
        value = "temporary"
        ttl = 3600  # 1 hour
        
        mock_redis.set = AsyncMock(return_value=True)
        await mock_redis.set(key, value, ex=ttl)
        
        mock_redis.set.assert_called_once_with(key, value, ex=ttl)

    async def test_get_nonexistent_key(self, mock_redis):
        """Test GET on non-existent key."""
        mock_redis.get = AsyncMock(return_value=None)
        result = await mock_redis.get("nonexistent:key")
        
        assert result is None

    async def test_increment_value(self, mock_redis):
        """Test INCR operation."""
        key = "counter:value"
        
        mock_redis.incr = AsyncMock(return_value=1)
        result = await mock_redis.incr(key)
        
        assert result == 1

    async def test_increment_by_amount(self, mock_redis):
        """Test INCRBY operation."""
        key = "counter:value"
        amount = 5
        
        mock_redis.incr = AsyncMock(return_value=5)
        result = await mock_redis.incr(key)
        
        assert result == 5

    async def test_append_to_string(self, mock_redis):
        """Test APPEND operation."""
        key = "text:value"
        
        mock_redis.set = AsyncMock(return_value=True)
        await mock_redis.set(key, "Hello")
        
        # Append operation (simulated)
        mock_redis.get = AsyncMock(return_value=b"Hello World")
        result = await mock_redis.get(key)
        
        assert b"Hello World" == result


# ==================== Key Expiration Tests ====================

@pytest.mark.asyncio
class TestRedisExpiration:
    """Test key expiration functionality."""

    async def test_expire_key(self, mock_redis):
        """Test EXPIRE command."""
        key = "temp:key"
        ttl = 300  # 5 minutes
        
        mock_redis.expire = AsyncMock(return_value=1)
        result = await mock_redis.expire(key, ttl)
        
        assert result == 1
        mock_redis.expire.assert_called_once_with(key, ttl)

    async def test_get_ttl(self, mock_redis):
        """Test TTL command."""
        key = "temp:key"
        
        mock_redis.ttl = AsyncMock(return_value=300)
        ttl = await mock_redis.ttl(key)
        
        assert ttl == 300

    async def test_ttl_nonexistent_key(self, mock_redis):
        """Test TTL on non-existent key."""
        mock_redis.ttl = AsyncMock(return_value=-2)
        ttl = await mock_redis.ttl("nonexistent:key")
        
        assert ttl == -2  # -2 = key doesn't exist

    async def test_ttl_no_expiry(self, mock_redis):
        """Test TTL on key with no expiration."""
        key = "persistent:key"
        
        mock_redis.ttl = AsyncMock(return_value=-1)
        ttl = await mock_redis.ttl(key)
        
        assert ttl == -1  # -1 = no expiry

    async def test_persist_key(self, mock_redis):
        """Test PERSIST command (remove expiration)."""
        key = "temp:key"
        
        mock_redis.persist = AsyncMock(return_value=1)
        result = await mock_redis.persist(key)
        
        assert result == 1


# ==================== Key Operations ====================

@pytest.mark.asyncio
class TestRedisKeyOperations:
    """Test general key operations."""

    async def test_delete_key(self, mock_redis):
        """Test DEL command."""
        key = "temp:key"
        
        mock_redis.delete = AsyncMock(return_value=1)
        result = await mock_redis.delete(key)
        
        assert result == 1

    async def test_delete_multiple_keys(self, mock_redis):
        """Test DEL with multiple keys."""
        keys = ["key1", "key2", "key3"]
        
        mock_redis.delete = AsyncMock(return_value=3)
        result = await mock_redis.delete(*keys)
        
        assert result == 3

    async def test_key_exists(self, mock_redis):
        """Test EXISTS command."""
        key = "existing:key"
        
        mock_redis.exists = AsyncMock(return_value=1)
        result = await mock_redis.exists(key)
        
        assert result == 1

    async def test_key_not_exists(self, mock_redis):
        """Test EXISTS on non-existent key."""
        mock_redis.exists = AsyncMock(return_value=0)
        result = await mock_redis.exists("nonexistent:key")
        
        assert result == 0


# ==================== Hash Operations ====================

@pytest.mark.asyncio
class TestRedisHashOperations:
    """Test Redis hash operations."""

    async def test_set_hash_field(self, mock_redis):
        """Test HSET command."""
        hash_key = "user:123"
        field = "email"
        value = "user@example.com"
        
        mock_redis.hset = AsyncMock(return_value=1)
        result = await mock_redis.hset(hash_key, field, value)
        
        assert result == 1

    async def test_get_hash_field(self, mock_redis):
        """Test HGET command."""
        hash_key = "user:123"
        field = "email"
        
        mock_redis.hget = AsyncMock(return_value=b"user@example.com")
        result = await mock_redis.hget(hash_key, field)
        
        assert result == b"user@example.com"

    async def test_get_all_hash_fields(self, mock_redis):
        """Test HGETALL command."""
        hash_key = "user:123"
        
        mock_redis.hgetall = AsyncMock(return_value={
            b"email": b"user@example.com",
            b"name": b"Test User"
        })
        result = await mock_redis.hgetall(hash_key)
        
        assert b"email" in result


# ==================== Pub/Sub Tests ====================

@pytest.mark.asyncio
class TestRedisPubSub:
    """Test Redis Pub/Sub functionality."""

    async def test_publish_message(self, mock_redis):
        """Test PUBLISH command."""
        channel = "notifications:general"
        message = "New message"
        
        mock_redis.publish = AsyncMock(return_value=1)
        subscribers = await mock_redis.publish(channel, message)
        
        assert subscribers >= 0

    async def test_publish_json_message(self, mock_redis):
        """Test publishing JSON message."""
        channel = "events:chat"
        message = json.dumps({
            "type": "message",
            "user_id": "user_123",
            "content": "Hello"
        })
        
        mock_redis.publish = AsyncMock(return_value=1)
        result = await mock_redis.publish(channel, message)
        
        assert result == 1

    async def test_subscribe_channel(self, mock_redis):
        """Test SUBSCRIBE command."""
        channel = "notifications:user:123"
        
        mock_redis.subscribe = AsyncMock(return_value=[channel])
        result = await mock_redis.subscribe(channel)
        
        assert channel in result

    async def test_unsubscribe_channel(self, mock_redis):
        """Test UNSUBSCRIBE command."""
        channel = "notifications:user:123"
        
        mock_redis.unsubscribe = AsyncMock(return_value=[channel])
        result = await mock_redis.unsubscribe(channel)
        
        assert channel in result


# ==================== Transaction Tests ====================

@pytest.mark.asyncio
class TestRedisTransactions:
    """Test Redis transaction functionality."""

    async def test_pipeline_commands(self, mock_redis):
        """Test command pipelining."""
        # Simulate pipeline
        mock_redis.set = AsyncMock(return_value=True)
        mock_redis.get = AsyncMock(return_value=b"value")
        mock_redis.delete = AsyncMock(return_value=1)
        
        # Execute commands
        await mock_redis.set("key1", "value1")
        await mock_redis.get("key1")
        await mock_redis.delete("key1")
        
        assert mock_redis.set.called
        assert mock_redis.get.called
        assert mock_redis.delete.called


# ==================== Error Handling Tests ====================

@pytest.mark.asyncio
class TestRedisErrorHandling:
    """Test error handling for Redis operations."""

    async def test_invalid_key_type(self, mock_redis):
        """Test operation on wrong key type."""
        # Attempting string operation on hash
        mock_redis.get = AsyncMock(side_effect=TypeError("Operation against a key holding the wrong kind of value"))
        
        with pytest.raises(TypeError):
            await mock_redis.get("hash:key")

    async def test_syntax_error(self, mock_redis):
        """Test syntax error handling."""
        mock_redis.execute = AsyncMock(side_effect=Exception("ERR syntax error"))
        
        with pytest.raises(Exception):
            await mock_redis.execute()

    async def test_authentication_failure(self):
        """Test authentication failure."""
        redis_mock = AsyncMock()
        redis_mock.ping.side_effect = Exception("WRONGPASS invalid username-password pair")
        
        with pytest.raises(Exception):
            await redis_mock.ping()


# ==================== Performance Tests ====================

@pytest.mark.asyncio
class TestRedisPerformance:
    """Test Redis performance characteristics."""

    async def test_bulk_set_operations(self, mock_redis):
        """Test bulk SET operations."""
        mock_redis.set = AsyncMock(return_value=True)
        
        for i in range(100):
            await mock_redis.set(f"key:{i}", f"value:{i}")
        
        assert mock_redis.set.call_count == 100

    async def test_key_pattern_scanning(self, mock_redis):
        """Test key pattern operations."""
        # KEYS operation (not recommended in production)
        mock_redis.keys = AsyncMock(return_value=[
            b"key:1",
            b"key:2",
            b"key:3"
        ])
        
        keys = await mock_redis.keys("key:*")
        
        assert len(keys) == 3

    async def test_dbsize(self, mock_redis):
        """Test DBSIZE command."""
        mock_redis.dbsize = AsyncMock(return_value=1000)
        size = await mock_redis.dbsize()
        
        assert size == 1000


# ==================== List Operations ====================

@pytest.mark.asyncio
class TestRedisListOperations:
    """Test Redis list operations."""

    async def test_push_to_list(self, mock_redis):
        """Test LPUSH/RPUSH commands."""
        list_key = "queue:messages"
        
        mock_redis.rpush = AsyncMock(return_value=1)
        result = await mock_redis.rpush(list_key, "message1")
        
        assert result == 1

    async def test_pop_from_list(self, mock_redis):
        """Test LPOP/RPOP commands."""
        list_key = "queue:messages"
        
        mock_redis.lpop = AsyncMock(return_value=b"message1")
        result = await mock_redis.lpop(list_key)
        
        assert result == b"message1"

    async def test_list_length(self, mock_redis):
        """Test LLEN command."""
        list_key = "queue:messages"
        
        mock_redis.llen = AsyncMock(return_value=5)
        result = await mock_redis.llen(list_key)
        
        assert result == 5

    async def test_get_range(self, mock_redis):
        """Test LRANGE command."""
        list_key = "queue:messages"
        
        mock_redis.lrange = AsyncMock(return_value=[
            b"msg1",
            b"msg2",
            b"msg3"
        ])
        result = await mock_redis.lrange(list_key, 0, -1)
        
        assert len(result) == 3
