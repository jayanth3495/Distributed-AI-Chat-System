from fastapi import APIRouter

router = APIRouter()


@router.get("/live")
async def live():
    return {"status": "ok", "detail": "alive"}


@router.get("/ready")
async def ready():
    return {"status": "ok", "detail": "ready"}
