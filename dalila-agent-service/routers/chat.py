"""Chat router (/v1/chat)."""

from fastapi import APIRouter

router = APIRouter(prefix="/v1/chat", tags=["chat"])


@router.get("/status")
async def chat_status() -> dict[str, str]:
    """Placeholder status endpoint for chat module."""
    return {"module": "chat", "status": "ready"}
