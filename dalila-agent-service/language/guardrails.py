"""Deterministic numeric and UI tag integrity guardrails (BNF1, BF5, BNF13)."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Matches integers and decimals (e.g. 120, 45.5, 120,5, 25%)
_NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)?%?")
# Matches all 4 AFI UI/map tags: [[ZONE:id:nom]], [[LOT:id:nom]], [[CHOIX:texte]], [[PDF:url:libelle]]
_UI_TAG_RE = re.compile(r"\[\[(?:ZONE|LOT|CHOIX|PDF):[^\]]+\]\]")


class GuardrailViolationError(ValueError):
    """Raised when LLM output alters/drops source numbers or drops UI tags."""

    def __init__(self, message: str, missing_numbers: list[str] | None = None, missing_tags: list[str] | None = None) -> None:
        super().__init__(message)
        self.missing_numbers = missing_numbers or []
        self.missing_tags = missing_tags or []


@dataclass(frozen=True)
class IntegrityReport:
    """Extracted numbers and UI tags verified in generated text."""

    numbers: list[str]
    tags: list[str]


def _normalize_number(num_str: str) -> str:
    """Normalize comma/dot decimal separators for comparison."""
    return num_str.replace(",", ".").strip()


def extract_numbers(text: str) -> list[str]:
    """Extract all numeric values (surfaces, prices/m², fees, percentages) outside UI tag IDs."""
    text_no_tags = _UI_TAG_RE.sub(" ", text)
    return [_normalize_number(m.group(0)) for m in _NUMBER_RE.finditer(text_no_tags)]


def extract_ui_tags(text: str) -> list[str]:
    """Extract all [[ZONE:...]], [[LOT:...]], [[CHOIX:...]], [[PDF:...]] tags."""
    return [m.group(0) for m in _UI_TAG_RE.finditer(text)]


def verify_numeric_and_tag_integrity(source_facts: str, generated_text: str) -> IntegrityReport:
    """Verify every number and UI tag from source_facts is preserved verbatim in generated_text.

    Raises GuardrailViolationError if any number is altered/missing or any UI tag is dropped.
    """
    src_numbers = extract_numbers(source_facts)
    gen_numbers = extract_numbers(generated_text)

    missing_numbers = [n for n in src_numbers if n not in gen_numbers]
    # Also ensure no fabricated numbers were introduced by the LLM
    extra_numbers = [n for n in gen_numbers if n not in src_numbers]

    src_tags = extract_ui_tags(source_facts)
    gen_tags = extract_ui_tags(generated_text)
    missing_tags = [t for t in src_tags if t not in gen_tags]

    if missing_numbers or extra_numbers or missing_tags:
        reasons: list[str] = []
        if missing_numbers:
            reasons.append(f"missing/altered numbers: {missing_numbers}")
        if extra_numbers:
            reasons.append(f"ungrounded numbers: {extra_numbers}")
        if missing_tags:
            reasons.append(f"dropped UI tags: {missing_tags}")
        raise GuardrailViolationError(
            "Guardrail violation: " + "; ".join(reasons),
            missing_numbers=missing_numbers,
            missing_tags=missing_tags,
        )

    return IntegrityReport(numbers=src_numbers, tags=src_tags)


def enforce_or_fallback(
    source_facts: str,
    generated_text: str,
    fallback_template: str | None = None,
) -> tuple[str, bool]:
    """Validate generated_text against source_facts, returning deterministic fallback on violation."""
    try:
        verify_numeric_and_tag_integrity(source_facts, generated_text)
        return generated_text, False
    except GuardrailViolationError:
        return (fallback_template or source_facts), True
