"""
AI Worker entrypoint - processes messages from Redis Streams queue.

Starts the async message consumer that:
1. Reads messages from Redis inbound stream
2. Calls AI providers (OpenAI/Ollama)
3. Publishes responses to outbound stream
"""

import asyncio
import logging
import signal
import sys

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.workers.stream_consumer import StreamConsumer
from app.utils.redis_client import get_redis_client, close_redis_client

logger = logging.getLogger(__name__)
settings = get_settings()

# Global consumer reference for graceful shutdown
_consumer = None


async def main():
    """Initialize and start worker."""
    global _consumer
    
    # Configure logging
    configure_logging(level=logging.DEBUG if settings.debug else logging.INFO)
    logger.info("🚀 Starting AI Worker")
    logger.info(f"  Concurrency: {settings.worker_concurrency}")
    logger.info(f"  Queue size: {settings.worker_queue_size}")
    
    try:
        # Initialize Redis connection
        redis = await get_redis_client()
        logger.info("✓ Redis connected")
        
        # Create consumer
        _consumer = StreamConsumer(redis, settings)
        
        # Handle graceful shutdown
        def signal_handler(signum, frame):
            logger.info("⏹️ Received shutdown signal")
            asyncio.create_task(_shutdown())
        
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
        
        # Start consuming messages
        logger.info("📡 Starting message consumer...")
        await _consumer.start()
        
    except KeyboardInterrupt:
        logger.info("⏹️ Keyboard interrupt")
    except Exception as e:
        logger.error(f"❌ Worker error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        await _shutdown()


async def _shutdown():
    """Graceful shutdown."""
    global _consumer
    
    try:
        if _consumer:
            await _consumer.stop()
        await close_redis_client()
        logger.info("✓ Worker shutdown complete")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
