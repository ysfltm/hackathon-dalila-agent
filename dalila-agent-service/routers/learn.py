"""Autonomous learning router (/v1/learn)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from learning.learner import (
    list_learning_audit,
    rollback_learning_entry,
    submit_learning_candidate,
)

router = APIRouter(prefix="/v1/learn", tags=["learn"])


class LearningCandidateRequest(BaseModel):
    """Request payload for POST /v1/learn/candidate."""

    candidate_term: str = Field(..., min_length=1, max_length=300)
    target_concept: str = Field(..., min_length=1, max_length=120)
    session_id: str = Field(..., min_length=1, max_length=120)
    lang: str = Field(default="ar-TN")
    source: str = Field(default="user_feedback")


@router.get("/status")
async def learn_status() -> dict[str, str]:
    """Status endpoint for learning module."""
    return {"module": "learn", "status": "ready"}


@router.post("/candidate")
async def post_candidate(payload: LearningCandidateRequest) -> dict[str, object]:
    """Submit a learning candidate through the 4-gate autonomous learning pipeline."""
    return submit_learning_candidate(
        candidate_term=payload.candidate_term,
        target_concept=payload.target_concept,
        session_id=payload.session_id,
        lang=payload.lang,
        source=payload.source,
    )


@router.post("/rollback/{entry_id}")
async def post_rollback(entry_id: str) -> dict[str, object]:
    """Rollback a previously published learning entry to its pre-publish snapshot."""
    res = rollback_learning_entry(entry_id)
    if not res.get("rolled_back"):
        raise HTTPException(status_code=404, detail=res.get("status", "Rollback failed"))
    return res


@router.get("/audit")
async def get_audit() -> dict[str, object]:
    """Return provenance audit log for AdminLTE review."""
    return {"entries": list_learning_audit()}
