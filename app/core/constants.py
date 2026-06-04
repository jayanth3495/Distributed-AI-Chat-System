from datetime import timedelta

ACTIVE_SESSION_KEY = "session:{session_id}"
ACTIVE_SESSION_ZSET = "active_sessions"
CONVERSATION_CACHE_KEY = "conversation:{conversation_id}:cache"
USER_PRESENCE_KEY = "presence:user:{user_id}"
TEMP_BUFFER_KEY = "buffer:session:{session_id}"
RATE_LIMIT_KEY = "rate_limit:{user_id}:{action}"

ACTIVE_SESSION_TTL = int(timedelta(hours=2).total_seconds())
CONVERSATION_CACHE_TTL = int(timedelta(minutes=5).total_seconds())
USER_PRESENCE_TTL = int(timedelta(minutes=1).total_seconds())
TEMP_BUFFER_TTL = int(timedelta(minutes=10).total_seconds())
RATE_LIMIT_TTL = int(timedelta(minutes=1).total_seconds())

CHAT_INBOUND_STREAM = "chat.inbound"
CHAT_OUTBOUND_STREAM = "chat.outbound"
DLQ_INBOUND_STREAM = "chat.inbound.dlq"
INBOUND_CONSUMER_GROUP = "chat_workers"
OUTBOUND_CONSUMER_GROUP = "ws_consumers"
STREAM_MAXLEN = 50000
DLQ_MAXLEN = 50000
STREAM_BLOCK_MS = 2000
STREAM_RETRY_LIMIT = 5
STREAM_RETRY_DELAY_MS = 30000
