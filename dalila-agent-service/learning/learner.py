"""4-Gate Autonomous Learning Pipeline (BF18-BF21, BNF15-BNF18).

Gates:
  1. PII Scrubber (BNF16): strips names, Tunisian phones, CIN, RNE, emails.
  2. Multi-Session Quorum (BNF18): requires >= LEARNING_QUORUM (default 3) distinct session_ids.
  3. Source & OWL Validation (BF19): blocks unbacked price/availability claims + runs OWL 2 RL check.
  4. Versioned Snapshot (BNF15): saves afi_dalila_v{timestamp}.ttl & provenance log for rollback.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import owlrl
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, SKOS

from ontology.sparql_engine import load_ontology
from sources.scraper import DEFAULT_SOURCES_DB

AFI = Namespace("http://afi.nat.tn/ontology/dalila#")
DEFAULT_TTL_PATH = Path(__file__).resolve().parent.parent / "ontology" / "afi_dalila.ttl"
DEFAULT_LEARNING_DB = Path(__file__).resolve().parent.parent / "dalila_learning.db"
DEFAULT_SNAPSHOTS_DIR = Path(__file__).resolve().parent.parent / "ontology" / "snapshots"

# Gate 1: PII patterns (BNF16)
_PHONE_INTL_RE = re.compile(r"(?:\+216|00216)[\s.-]?\d{2}[\s.-]?\d{3}[\s.-]?\d{3}")
_PHONE_LOCAL_RE = re.compile(r"\b[234579]\d[\s.-]?\d{3}[\s.-]?\d{3}\b")
_CIN_RE = re.compile(r"\b(?:cin\s*[:#-]?\s*)?\d{8}\b", re.IGNORECASE)
_RNE_RE = re.compile(r"\b(?:rne\s*[:#-]?\s*)?\d{7}[A-Za-z]\b", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_TITLED_NAME_RE = re.compile(
    r"\b(?:M\.|Mme|Mr|Dr|Monsieur|Madame)\s+[A-ZÀ-Ÿ][a-zà-ÿ]+(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ]+)*"
)

# Gate 3: Unbacked price/availability claim detector
_PRICE_AVAIL_RE = re.compile(
    r"(?:\d+(?:[.,]\d+)?\s*(?:dt|tnd|dinars?|m2|m²|dt/m²|tnd/m²))|"
    r"\b(?:disponible|disponibilité|libre|prix\s+de|coût\s+de|سعر|متوفر)\b",
    re.IGNORECASE,
)

_NINE_FAMILIES = (
    "Lieu", "Lot", "SecteurActivite", "CommoditeProximite",
    "Demarche", "Incitation", "Organisme", "Projet", "ServiceAFI",
)


def scrub_pii(text: str) -> tuple[str, bool]:
    """Remove names, Tunisian phone numbers, CIN, RNE, and emails (BNF16)."""
    cleaned = text
    for pattern in (_EMAIL_RE, _PHONE_INTL_RE, _PHONE_LOCAL_RE, _RNE_RE, _CIN_RE, _TITLED_NAME_RE):
        cleaned = pattern.sub("[REDACTED_PII]", cleaned)
    pii_found = cleaned != text
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned, pii_found


def _init_learning_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS candidate_sessions (
            candidate_key TEXT NOT NULL,
            session_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (candidate_key, session_id)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS learning_audit (
            entry_id TEXT PRIMARY KEY,
            candidate_term TEXT NOT NULL,
            target_concept TEXT NOT NULL,
            lang TEXT NOT NULL,
            source TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            status TEXT NOT NULL,
            session_count INTEGER NOT NULL,
            snapshot_path TEXT
        )
        """
    )
    conn.commit()
    return conn


def _is_source_backed(source: str, sources_db_path: Path) -> bool:
    """Verify whether source is a carte_v_* view or a cached ok URL."""
    if source.startswith("carte_v_"):
        return True
    if not sources_db_path.exists():
        return False
    conn = sqlite3.connect(str(sources_db_path))
    try:
        row = conn.execute(
            "SELECT status FROM source_cache WHERE url = ? AND status = 'ok'",
            (source,),
        ).fetchone()
        return row is not None
    except sqlite3.OperationalError:
        return False
    finally:
        conn.close()


def _validate_owl_and_regression(
    ttl_path: Path, target_concept: str, term: str, lang: str
) -> tuple[bool, str, Graph | None]:
    """Add candidate synonym to a temp graph, run OWL 2 RL consistency + regression check."""
    g = Graph()
    g.parse(str(ttl_path), format="turtle")

    target_uri = (
        URIRef(target_concept)
        if target_concept.startswith("http")
        else AFI[target_concept]
    )
    if (target_uri, RDF.type, None) not in g:
        return False, f"Unknown target concept: {target_concept}", None

    g.add((target_uri, SKOS.altLabel, Literal(term, lang=lang)))

    # Run OWL 2 RL closure on a copy to check for contradictions
    closure_graph = Graph()
    for triple in g:
        closure_graph.add(triple)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(closure_graph)
    if list(closure_graph.subjects(RDF.type, OWL.Nothing)):
        return False, "OWL 2 RL inconsistency detected (owl:Nothing).", None

    # Regression check: all 9 concept families must remain declared as owl:Class
    for family in _NINE_FAMILIES:
        if (AFI[family], RDF.type, OWL.Class) not in g:
            return False, f"Regression check failed: missing class {family}", None

    return True, "ok", g


def submit_learning_candidate(
    candidate_term: str,
    target_concept: str,
    session_id: str,
    lang: str = "ar-TN",
    source: str = "user_feedback",
    ttl_path: Path = DEFAULT_TTL_PATH,
    db_path: Path = DEFAULT_LEARNING_DB,
    snapshots_dir: Path = DEFAULT_SNAPSHOTS_DIR,
    sources_db_path: Path = DEFAULT_SOURCES_DB,
    quorum: int | None = None,
) -> dict[str, Any]:
    """Run all 4 learning gates before publishing a candidate synonym to afi_dalila.ttl."""
    required_quorum = quorum if quorum is not None else int(os.getenv("LEARNING_QUORUM", "3"))
    now = datetime.now(timezone.utc)
    ts_iso = now.isoformat()

    # Gate 1: PII Scrubber (BNF16)
    scrubbed_term, pii_found = scrub_pii(candidate_term)
    if not scrubbed_term or scrubbed_term == "[REDACTED_PII]":
        return {
            "status": "rejected_pii_only",
            "published": False,
            "pii_scrubbed": pii_found,
            "scrubbed_term": scrubbed_term,
        }

    candidate_key = f"{target_concept}::{lang}::{scrubbed_term.lower()}"
    conn = _init_learning_db(db_path)
    try:
        # Gate 2: Multi-Session Quorum (BNF18)
        conn.execute(
            """
            INSERT OR IGNORE INTO candidate_sessions (candidate_key, session_id, created_at)
            VALUES (?, ?, ?)
            """,
            (candidate_key, session_id, ts_iso),
        )
        conn.commit()
        session_count = conn.execute(
            "SELECT COUNT(DISTINCT session_id) FROM candidate_sessions WHERE candidate_key = ?",
            (candidate_key,),
        ).fetchone()[0]

        if session_count < required_quorum:
            return {
                "status": "pending_quorum",
                "published": False,
                "pii_scrubbed": pii_found,
                "scrubbed_term": scrubbed_term,
                "session_count": session_count,
                "required_quorum": required_quorum,
            }

        # Gate 3a: Source Verification for price/availability claims (BF19)
        if _PRICE_AVAIL_RE.search(scrubbed_term) and not _is_source_backed(source, sources_db_path):
            entry_id = str(uuid.uuid4())[:8]
            conn.execute(
                """
                INSERT INTO learning_audit
                (entry_id, candidate_term, target_concept, lang, source, timestamp, status, session_count, snapshot_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (entry_id, scrubbed_term, target_concept, lang, source, ts_iso, "rejected_unverified_claim", session_count),
            )
            conn.commit()
            return {
                "status": "rejected_unverified_claim",
                "published": False,
                "entry_id": entry_id,
                "session_count": session_count,
                "reason": "Price or availability claims must be backed by carte_v_* or a verified source URL.",
            }

        # Gate 3b: OWL Consistency & Regression Check (BF19)
        is_valid, reason, updated_graph = _validate_owl_and_regression(
            ttl_path, target_concept, scrubbed_term, lang
        )
        if not is_valid or updated_graph is None:
            return {
                "status": "rejected_owl_validation",
                "published": False,
                "reason": reason,
                "session_count": session_count,
            }

        # Gate 4: Versioned Snapshot & Provenance Publish (BNF15)
        snapshots_dir.mkdir(parents=True, exist_ok=True)
        stamp = now.strftime("%Y%m%dT%H%M%S_%f")
        snapshot_path = snapshots_dir / f"afi_dalila_v{stamp}.ttl"
        shutil.copy2(ttl_path, snapshot_path)

        updated_graph.serialize(destination=str(ttl_path), format="turtle")
        load_ontology.cache_clear()

        entry_id = str(uuid.uuid4())[:8]
        conn.execute(
            """
            INSERT INTO learning_audit
            (entry_id, candidate_term, target_concept, lang, source, timestamp, status, session_count, snapshot_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (entry_id, scrubbed_term, target_concept, lang, source, ts_iso, "published", session_count, str(snapshot_path)),
        )
        conn.commit()

        return {
            "status": "published",
            "published": True,
            "entry_id": entry_id,
            "pii_scrubbed": pii_found,
            "scrubbed_term": scrubbed_term,
            "target_concept": target_concept,
            "lang": lang,
            "session_count": session_count,
            "snapshot_path": str(snapshot_path),
        }
    finally:
        conn.close()


def rollback_learning_entry(
    entry_id: str,
    ttl_path: Path = DEFAULT_TTL_PATH,
    db_path: Path = DEFAULT_LEARNING_DB,
) -> dict[str, Any]:
    """Restore afi_dalila.ttl to the exact pre-publish snapshot for entry_id (BF21)."""
    conn = _init_learning_db(db_path)
    try:
        row = conn.execute(
            "SELECT snapshot_path, status FROM learning_audit WHERE entry_id = ?",
            (entry_id,),
        ).fetchone()
        if row is None or not row[0]:
            return {"status": "not_found", "rolled_back": False, "entry_id": entry_id}

        snapshot_path = Path(row[0])
        if not snapshot_path.exists():
            return {"status": "snapshot_missing", "rolled_back": False, "entry_id": entry_id}

        shutil.copy2(snapshot_path, ttl_path)
        load_ontology.cache_clear()

        conn.execute(
            "UPDATE learning_audit SET status = 'rolled_back' WHERE entry_id = ?",
            (entry_id,),
        )
        conn.commit()
        return {
            "status": "rolled_back",
            "rolled_back": True,
            "entry_id": entry_id,
            "restored_from": str(snapshot_path),
        }
    finally:
        conn.close()


def list_learning_audit(db_path: Path = DEFAULT_LEARNING_DB) -> list[dict[str, Any]]:
    """Return provenance audit log entries."""
    conn = _init_learning_db(db_path)
    try:
        rows = conn.execute(
            """
            SELECT entry_id, candidate_term, target_concept, lang, source, timestamp, status, session_count, snapshot_path
            FROM learning_audit ORDER BY timestamp DESC
            """
        ).fetchall()
        return [
            {
                "entry_id": r[0],
                "candidate_term": r[1],
                "target_concept": r[2],
                "lang": r[3],
                "source": r[4],
                "timestamp": r[5],
                "status": r[6],
                "session_count": r[7],
                "snapshot_path": r[8],
            }
            for r in rows
        ]
    finally:
        conn.close()
