import asyncio
import logging

from app.services.worker_service import AIWorkerService

logger = logging.getLogger("ai_worker")


async def main() -> None:
    worker = AIWorkerService()
    try:
        await worker.run()
    except asyncio.CancelledError:
        logger.info("AI worker service cancelled")
    except Exception as exc:
        logger.exception("AI worker service failed: %s", exc)


if __name__ == "__main__":
    asyncio.run(main())
