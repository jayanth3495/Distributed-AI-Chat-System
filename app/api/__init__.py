from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.api.websocket import router as websocket_router

router = APIRouter()
router.include_router(auth_router, tags=["auth"])
router.include_router(chat_router, prefix="/chat", tags=["chat"])
router.include_router(health_router, prefix="/health", tags=["health"])
router.include_router(websocket_router, prefix="/ws", tags=["websocket"])
