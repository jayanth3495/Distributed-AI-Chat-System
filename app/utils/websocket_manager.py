import asyncio
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections_by_session: dict[str, list[WebSocket]] = defaultdict(list)
        self.user_sessions: dict[str, set[str]] = defaultdict(set)
        self.session_user: dict[str, str] = {}
        self._lock = asyncio.Lock()

    async def connect(self, session_id: str, user_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            if websocket not in self.active_connections_by_session[session_id]:
                self.active_connections_by_session[session_id].append(websocket)
            self.session_user[session_id] = user_id
            self.user_sessions[user_id].add(session_id)

    async def disconnect(self, session_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            connections = self.active_connections_by_session.get(session_id, [])
            if websocket in connections:
                connections.remove(websocket)
            if not connections:
                self.active_connections_by_session.pop(session_id, None)
                user_id = self.session_user.pop(session_id, None)
                if user_id:
                    self.user_sessions[user_id].discard(session_id)
                    if not self.user_sessions[user_id]:
                        self.user_sessions.pop(user_id, None)

    def get_session_connections(self, session_id: str) -> list[WebSocket]:
        return list(self.active_connections_by_session.get(session_id, []))

    def get_user_sessions(self, user_id: str) -> set[str]:
        return set(self.user_sessions.get(user_id, set()))

    def is_session_active(self, session_id: str) -> bool:
        return bool(self.active_connections_by_session.get(session_id))

    async def send_message_to_session(self, session_id: str, message: str) -> None:
        connections = self.get_session_connections(session_id)
        if not connections:
            return
        for websocket in connections:
            try:
                await websocket.send_text(message)
            except RuntimeError:
                continue

    async def broadcast(self, message: str) -> None:
        async with self._lock:
            for connection in [ws for conns in self.active_connections_by_session.values() for ws in conns]:
                try:
                    await connection.send_text(message)
                except RuntimeError:
                    continue


manager = ConnectionManager()
