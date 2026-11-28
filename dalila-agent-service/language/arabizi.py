"""Deterministic Arabizi <-> Arabic transliteration and canonical query normalization."""

from __future__ import annotations

import re

# Core Arabizi digit-to-Arabic consonant mapping (BF2)
ARABIZI_DIGIT_MAP: dict[str, str] = {
    "2": "أ",
    "3": "ع",
    "5": "خ",
    "7": "ح",
    "8": "غ",
    "9": "ق",
}

# Bidirectional dictionary for high-frequency domain & dialect terms so
# "3andi projet sardine" and "عندي مشروع سردين" map to identical canonical tokens.
ARABIC_TO_CANONICAL: dict[str, str] = {
    "عندي": "avoir",
    "نحب": "vouloir",
    "مشروع": "projet",
    "سردين": "sardine",
    "أرض": "terrain",
    "مقسم": "lot",
    "قطعة": "lot",
    "منطقة": "zone",
    "صناعية": "industrielle",
    "منحة": "subvention",
    "حافز": "incitation",
    "خدمة": "service",
    "شهادة": "attestation",
    "سعر": "prix",
    "قداش": "prix",
    "وين": "lieu",
    "صفاقس": "sfax",
    "تونس": "tunis",
    "بن عروس": "ben arous",
    "حوت": "peche",
    "صيد": "peche",
    "غذائية": "agroalimentaire",
    "نسيج": "textile",
    "مزاد": "encheres",
    "رهن": "hypotheque",
    "رفع اليد": "mainlevee",
}

ARABIZI_TO_CANONICAL: dict[str, str] = {
    "3andi": "avoir",
    "andi": "avoir",
    "n7eb": "vouloir",
    "nheb": "vouloir",
    "machrou3": "projet",
    "mashru3": "projet",
    "sardina": "sardine",
    "sardine": "sardine",
    "ardh": "terrain",
    "ard": "terrain",
    "9at3a": "lot",
    "kat3a": "lot",
    "qit3a": "lot",
    "manta9a": "zone",
    "sina3iya": "industrielle",
    "min7a": "subvention",
    "minha": "subvention",
    "khedma": "service",
    "chahada": "attestation",
    "9addech": "prix",
    "qaddech": "prix",
    "win": "lieu",
    "sfax": "sfax",
    "sfe9es": "sfax",
    "7out": "peche",
    "sayd": "peche",
    "mazad": "encheres",
    "rahn": "hypotheque",
    "raf3": "mainlevee",
}

ARABIZI_TO_ARABIC_LEXICON: dict[str, str] = {
    "3andi": "عندي",
    "n7eb": "نحب",
    "9at3a": "قطعة",
    "ardh": "أرض",
    "min7a": "منحة",
    "machrou3": "مشروع",
    "manta9a": "منطقة",
    "sina3iya": "صناعية",
    "khedma": "خدمة",
    "chahada": "شهادة",
    "9addech": "قداش",
    "win": "وين",
    "brabbi": "بربّي",
    "sfax": "صفاقس",
    "mazad": "مزاد",
    "rahn": "رهن",
    "7out": "حوت",
    "projet": "مشروع",
    "sardine": "سردين",
    "terrain": "أرض",
}

_ARABIC_TO_ARABIZI_LEXICON: dict[str, str] = {
    "عندي": "3andi",
    "نحب": "n7eb",
    "قطعة": "9at3a",
    "أرض": "ardh",
    "منحة": "min7a",
    "مشروع": "machrou3",
    "منطقة": "manta9a",
    "صناعية": "sina3iya",
    "خدمة": "khedma",
    "شهادة": "chahada",
    "قداش": "9addech",
    "وين": "win",
    "صفاقس": "Sfax",
    "سردين": "sardine",
    "حوت": "7out",
}

_ARABIC_CHAR_TO_LATIN: dict[str, str] = {
    "ا": "a", "أ": "2", "إ": "i", "آ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "7", "خ": "5", "د": "d", "ذ": "dh", "ر": "r", "ز": "z",
    "س": "s", "ش": "ch", "ص": "s", "ض": "d", "ط": "t", "ظ": "dh", "ع": "3",
    "غ": "8", "ف": "f", "ق": "9", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "و": "ou", "ي": "i", "ى": "a", "ة": "a", "ء": "2",
}

_LATIN_DIGRAPH_TO_ARABIC: list[tuple[str, str]] = [
    ("ch", "ش"), ("sh", "ش"), ("kh", "خ"), ("gh", "غ"), ("th", "ث"),
    ("dh", "ذ"), ("ou", "و"),
]

_LATIN_CHAR_TO_ARABIC: dict[str, str] = {
    "a": "ا", "b": "ب", "c": "ك", "d": "د", "e": "ا", "f": "ف", "g": "ق",
    "h": "ه", "i": "ي", "j": "ج", "k": "ك", "l": "ل", "m": "م", "n": "ن",
    "o": "و", "p": "ب", "q": "ق", "r": "ر", "s": "س", "t": "ت", "u": "و",
    "v": "ف", "w": "و", "x": "كس", "y": "ي", "z": "ز",
}

_UI_TAG_RE = re.compile(r"\[\[(?:ZONE|LOT|CHOIX|PDF):([^:\]]+)(?::([^\]]+))?\]\]")


def arabizi_word_to_arabic(word: str) -> str:
    """Convert a single Arabizi word to Arabic script using lexicon + deterministic rules."""
    low = word.lower()
    if low in ARABIZI_TO_ARABIC_LEXICON:
        return ARABIZI_TO_ARABIC_LEXICON[low]

    out = low
    for digit, ar_char in ARABIZI_DIGIT_MAP.items():
        out = out.replace(digit, ar_char)
    for digraph, ar_char in _LATIN_DIGRAPH_TO_ARABIC:
        out = out.replace(digraph, ar_char)

    chars: list[str] = []
    for ch in out:
        chars.append(_LATIN_CHAR_TO_ARABIC.get(ch, ch))
    return "".join(chars)


def arabizi_to_arabic(text: str) -> str:
    """Convert Arabizi text into Arabic script."""
    tokens = re.findall(r"[\w']+|[^\w\s]+|\s+", text)
    converted: list[str] = []
    for tok in tokens:
        if tok.isspace() or not re.match(r"^[\w']+$", tok):
            converted.append(tok)
        elif re.search(r"[a-zA-Z235789]", tok):
            converted.append(arabizi_word_to_arabic(tok))
        else:
            converted.append(tok)
    return "".join(converted)


def arabic_to_arabizi(text: str) -> str:
    """Convert Arabic script into Tunisian Arabizi for replying in kind (BF3)."""
    tokens = re.findall(r"[\u0600-\u06FF]+|[^\u0600-\u06FF]+", text)
    out: list[str] = []
    for tok in tokens:
        if not re.match(r"^[\u0600-\u06FF]+$", tok):
            out.append(tok)
            continue
        if tok in _ARABIC_TO_ARABIZI_LEXICON:
            out.append(_ARABIC_TO_ARABIZI_LEXICON[tok])
            continue
        word_out = "".join(_ARABIC_CHAR_TO_LATIN.get(ch, ch) for ch in tok)
        out.append(word_out)
    return "".join(out)


def normalize_to_canonical(text: str) -> list[str]:
    """Normalize Arabizi, Arabic, or French text into canonical query tokens (BF2)."""
    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", text.lower())
    canonical: list[str] = []
    for tok in raw_tokens:
        if tok in ARABIC_TO_CANONICAL:
            canonical.append(ARABIC_TO_CANONICAL[tok])
        elif tok in ARABIZI_TO_CANONICAL:
            canonical.append(ARABIZI_TO_CANONICAL[tok])
        else:
            canonical.append(tok)
    return canonical


def strip_ui_tags(text: str) -> str:
    """Strip [[ZONE:...]], [[LOT:...]], [[CHOIX:...]], [[PDF:...]] markup for clean TTS."""

    def _replace(match: re.Match[str]) -> str:
        first = (match.group(1) or "").strip()
        second = (match.group(2) or "").strip()
        return second if second else first

    cleaned = _UI_TAG_RE.sub(_replace, text)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def prepare_for_tts(text: str, is_arabizi: bool = True) -> str:
    """Strip UI markup and convert Arabizi tokens to Arabic script before TTS (BF8)."""
    without_tags = strip_ui_tags(text)
    if not is_arabizi:
        return without_tags
    return arabizi_to_arabic(without_tags)
