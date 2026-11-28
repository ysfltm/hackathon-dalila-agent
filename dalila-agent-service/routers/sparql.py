"""SPARQL semantic router (/v1/sparql)."""

from fastapi import APIRouter, HTTPException, Query

from ontology.sparql_engine import (
    get_service_details,
    infer_sector_requirements,
    resolve_concepts,
)

router = APIRouter(prefix="/v1/sparql", tags=["sparql"])


@router.get("/resolve")
async def sparql_resolve(
    text: str = Query(..., min_length=1),
    lang: str | None = Query(default=None),
) -> dict[str, object]:
    """Resolve multilingual/Arabizi text into ontology concepts."""
    return {"query": text, "lang": lang, "matches": resolve_concepts(text, lang)}


@router.get("/service")
async def sparql_service(uri: str = Query(..., min_length=1)) -> dict[str, object]:
    """Return structured requirements and metadata for an AFI service."""
    details = get_service_details(uri)
    if not details:
        raise HTTPException(status_code=404, detail="Service not found")
    return details


@router.get("/sector")
async def sparql_sector(uri: str = Query(..., min_length=1)) -> dict[str, object]:
    """Infer relevant organisms, commodities, and incentives for a sector."""
    reqs = infer_sector_requirements(uri)
    if not reqs:
        raise HTTPException(status_code=404, detail="Sector not found")
    return reqs
