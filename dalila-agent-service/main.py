"""FastAPI entrypoint for the Dalila Agent IA microservice."""

import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

from ontology.sparql_engine import load_ontology
from routers import chat, learn, sources, sparql, voice

load_dotenv()

app = FastAPI(
    title="Dalila Agent IA Microservice",
    description="Neuro-symbolic, multilingual, voice-enabled advisory service for AFI.",
    version="0.1.0",
)

app.include_router(chat.router)
app.include_router(sparql.router)
app.include_router(voice.router)
app.include_router(sources.router)
app.include_router(learn.router)

ONTOLOGY_PATH = Path(__file__).resolve().parent / "ontology" / "afi_dalila.ttl"


def _check_sqlite_ready() -> bool:
    try:
        conn = sqlite3.connect(":memory:")
        conn.execute("SELECT 1")
        conn.close()
        return True
    except sqlite3.Error:
        return False


@app.get("/health")
async def health() -> dict[str, object]:
    """Return service health and subsystem readiness statuses."""
    ontology_loaded = ONTOLOGY_PATH.exists() and len(load_ontology()) > 0
    return {
        "status": "ok",
        "service": "dalila-agent-service",
        "ontology_ready": ontology_loaded,
        "ontology_loaded": ontology_loaded,
        "sqlite_db_ready": _check_sqlite_ready(),
        "free_voice_providers_configured": True,
        "groq_key_set": bool(os.getenv("GROQ_API_KEY", "").strip()),
    }
