"""Prompt-injection-hardened URL & PDF scraper with cached fallback (BF14-BF15, BNF14)."""

from __future__ import annotations

import html
import io
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

DEFAULT_SOURCES_DB = Path(__file__).resolve().parent.parent / "dalila_sources.db"

_SCRIPT_STYLE_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_CAPTCHA_MARKERS = (
    "captcha",
    "recaptcha",
    "hcaptcha",
    "cf-turnstile",
    "verify you are human",
    "access denied",
)


def _init_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS source_cache (
            url TEXT PRIMARY KEY,
            wrapped_content TEXT NOT NULL,
            status TEXT NOT NULL,
            last_fetched_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _clean_html_text(raw_html: str) -> str:
    """Strip scripts, styles, and HTML tags to extract clean readable text."""
    no_scripts = _SCRIPT_STYLE_RE.sub(" ", raw_html)
    no_tags = _HTML_TAG_RE.sub(" ", no_scripts)
    unescaped = html.unescape(no_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract text from PDF bytes if pypdf is available, else return empty string."""
    try:
        from pypdf import PdfReader  # type: ignore import-not-found

        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return re.sub(r"\s+", " ", " ".join(pages)).strip()
    except Exception:
        return ""


def wrap_untrusted_content(url: str, clean_text: str) -> str:
    """Wrap external content in <untrusted_source_data> delimiters (BNF14)."""
    # Neutralize any embedded closing tag to prevent delimiter breakout
    safe_text = clean_text.replace("</untrusted_source_data>", "[/untrusted_source_data]")
    safe_url = url.replace('"', "%22")
    return f'<untrusted_source_data url="{safe_url}">{safe_text}</untrusted_source_data>'


def _detect_captcha(text: str, status_code: int) -> bool:
    low = text.lower()
    if status_code in (403, 429) and any(m in low for m in _CAPTCHA_MARKERS):
        return True
    return any(m in low for m in ("g-recaptcha", "h-captcha", "cf-turnstile", "verify you are human"))


async def fetch_and_cache_source(
    url: str,
    db_path: Path = DEFAULT_SOURCES_DB,
    transport: httpx.AsyncBaseTransport | None = None,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Fetch URL/PDF, wrap in untrusted delimiters, and retain cached extract on failure."""
    now = datetime.now(timezone.utc).isoformat()
    conn = _init_db(db_path)
    try:
        prev_row = conn.execute(
            "SELECT wrapped_content, status, last_fetched_at FROM source_cache WHERE url = ?",
            (url,),
        ).fetchone()

        client_kwargs: dict[str, Any] = {"timeout": timeout, "follow_redirects": True}
        if transport is not None:
            client_kwargs["transport"] = transport

        try:
            async with httpx.AsyncClient(**client_kwargs) as client:
                resp = await client.get(url)

            content_type = resp.headers.get("content-type", "").lower()
            is_pdf = "application/pdf" in content_type or url.lower().endswith(".pdf")

            if is_pdf and resp.status_code == 200:
                clean_text = _extract_pdf_text(resp.content)
                status = "ok" if clean_text else "error"
            else:
                raw_text = resp.text
                if _detect_captcha(raw_text, resp.status_code):
                    status = "captcha_blocked"
                    clean_text = ""
                elif resp.status_code >= 400:
                    status = "error"
                    clean_text = ""
                else:
                    status = "ok"
                    clean_text = _clean_html_text(raw_text)

            if status == "ok":
                wrapped = wrap_untrusted_content(url, clean_text)
                conn.execute(
                    """
                    INSERT INTO source_cache (url, wrapped_content, status, last_fetched_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(url) DO UPDATE SET
                        wrapped_content = excluded.wrapped_content,
                        status = excluded.status,
                        last_fetched_at = excluded.last_fetched_at
                    """,
                    (url, wrapped, status, now),
                )
                conn.commit()
                return {
                    "url": url,
                    "status": status,
                    "last_fetched_at": now,
                    "cached_fallback": False,
                    "content": wrapped,
                }

            # Non-ok status (captcha_blocked or HTTP error): retain previous cached extract if any
            if prev_row is not None:
                conn.execute(
                    "UPDATE source_cache SET status = ?, last_fetched_at = ? WHERE url = ?",
                    (status, now, url),
                )
                conn.commit()
                return {
                    "url": url,
                    "status": status,
                    "last_fetched_at": now,
                    "cached_fallback": True,
                    "content": prev_row[0],
                }

            return {
                "url": url,
                "status": status,
                "last_fetched_at": now,
                "cached_fallback": False,
                "content": "",
            }

        except httpx.HTTPError:
            if prev_row is not None:
                conn.execute(
                    "UPDATE source_cache SET status = ?, last_fetched_at = ? WHERE url = ?",
                    ("error", now, url),
                )
                conn.commit()
                return {
                    "url": url,
                    "status": "error",
                    "last_fetched_at": now,
                    "cached_fallback": True,
                    "content": prev_row[0],
                }
            return {
                "url": url,
                "status": "error",
                "last_fetched_at": now,
                "cached_fallback": False,
                "content": "",
            }
    finally:
        conn.close()


def list_cached_sources(db_path: Path = DEFAULT_SOURCES_DB) -> list[dict[str, str]]:
    """Return status metadata for all cached sources."""
    conn = _init_db(db_path)
    try:
        rows = conn.execute(
            "SELECT url, status, last_fetched_at FROM source_cache ORDER BY last_fetched_at DESC"
        ).fetchall()
        return [
            {"url": r[0], "status": r[1], "last_fetched_at": r[2]}
            for r in rows
        ]
    finally:
        conn.close()
