import asyncio
import json
import logging

from app.core.constants import STREAM_BLOCK_MS
from app.services.stream_service import read_outbound_messages
from app.utils.websocket_manager import manager

logger = logging.getLogger("outbound_dispatcher")


async def outbound_dispatcher() -> None:
    last_id = "$"
    while True:
        try:
            entries = await read_outbound_messages(last_id=last_id, block=STREAM_BLOCK_MS, count=100)
            if not entries:
                continue

            for entry_id, fields in entries:
                last_id = entry_id
                session_id = fields.get("session_id")
                if not session_id:
                    continue

                payload = json.dumps(
                    {
                        "id": entry_id,
                        "type": fields.get("type", "assistant_message"),
                        "conversation_id": fields.get("conversation_id"),
                        "content": fields.get("content"),
                        "created_at": fields.get("created_at"),
                    }
                )
                await manager.send_message_to_session(session_id, payload)
        except Exception as exc:
            logger.exception("Outbound dispatcher error: %s", exc)
            await asyncio.sleep(1)
