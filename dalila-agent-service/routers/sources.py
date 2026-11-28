"""Sources ingestion router (/v1/sources)."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from sources.scraper import fetch_and_cache_source, list_cached_sources

router = APIRouter(prefix="/v1/sources", tags=["sources"])


class SourceFetchRequest(BaseModel):
    """Request payload for POST /v1/sources/fetch."""

    url: str = Field(..., min_length=8)


@router.get("/status")
async def sources_status() -> dict[str, str]:
    """Status endpoint for sources module."""
    return {"module": "sources", "status": "ready"}


@router.post("/fetch")
async def fetch_source(payload: SourceFetchRequest) -> dict[str, object]:
    """Fetch and sanitize a URL/PDF with cached fallback on failure."""
    return await fetch_and_cache_source(payload.url)


@router.get("/list")
async def get_sources() -> dict[str, object]:
    """List cached sources and their health statuses."""
    return {"sources": list_cached_sources()}
