"""8-language & dialect detector (tn, dz, ly, ar, fr, en, de, tr) + script classifier."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

LangCode = Literal["tn", "dz", "ly", "ar", "fr", "en", "de", "tr"]
ScriptType = Literal["arabizi", "arabic", "latin"]


class LanguageDetectionResult(BaseModel):
    """Structured result of language and script detection."""

    lang: LangCode
    script: ScriptType
    confidence: float


_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_ARABIZI_DIGIT_WORD_RE = re.compile(
    r"\b[a-zA-Z]*[235789][a-zA-Z]+[a-zA-Z235789]*\b|\b[235789][a-zA-Z]+\b"
)

# Tunisian markers (Latin/Arabizi + Arabic script)
_TN_MARKERS = {
    "n7eb", "nheb", "3andi", "andi", "9at3a", "kat3a", "ardh", "win", "b قداش",
    "9addech", "qaddech", "f sfax", "fi sfax", "brabbi", "chnowa", "kifech",
    "bech", "mta3", "ya3tik", "min7a", "machrou3", "khedma", "chira2", "bi3",
    "قداش", "برشا", "توا", "شنوة", "كيفاش", "نحب", "عندي", "متاع",
}

# Algerian markers
_DZ_MARKERS = {
    "wach", "rabi", "bghit", "kifach", "bezzaf", "rak", "dz", "alger", "wahran",
    "oran", "constantine", "khoya", "sahbi", "بزاف", "راك", "بغيت", "واش",
}

# Libyan markers
_LY_MARKERS = {
    "nibi", "nabi", "tawa", "shin", "bahi", "libya", "tripoli", "benghazi",
    "misrata", "شنو", "باهي", "توّا", "نبي", "ليبيا",
}

_FR_STOPWORDS = {
    "je", "tu", "il", "nous", "vous", "le", "la", "les", "un", "une", "des",
    "pour", "dans", "avec", "sur", "est", "sont", "terrain", "zone", "industriel",
    "industrielle", "prix", "bonjour", "merci", "demande", "lot", "attestation",
    "acquisition", "subvention", "quel", "quelle", "combien",
}

_EN_STOPWORDS = {
    "the", "is", "are", "for", "and", "with", "plot", "land", "industrial",
    "zone", "price", "hello", "please", "thank", "need", "want", "how", "much",
    "where", "subsidy", "project", "service", "certificate", "acquire",
}

_DE_STOPWORDS = {
    "ich", "und", "der", "die", "das", "ein", "eine", "für", "mit", "auf",
    "ist", "sind", "wie", "wo", "grundstück", "industriegebiet", "preis",
    "bitte", "danke", "projekt", "förderung", "möchte", "suche",
}
_DE_CHARS = set("äöüßÄÖÜ")

_TR_STOPWORDS = {
    "ve", "bir", "için", "ile", "bu", "nedir", "nerede", "nasıl", "arsa",
    "sanayi", "bölgesi", "fiyat", "merhaba", "teşekkür", "proje", "teşvik",
    "istiyorum", "ne", "kadar",
}
_TR_CHARS = set("ğüşöçıİĞÜŞÖÇ")


def detect_script(text: str) -> ScriptType:
    """Classify the dominant script as arabic, arabizi, or latin."""
    has_arabic = bool(_ARABIC_CHAR_RE.search(text))
    has_arabizi_digits = bool(_ARABIZI_DIGIT_WORD_RE.search(text))

    # Check Latin Arabizi lexical markers even without digits (e.g. "ardh", "win", "brabbi")
    low = text.lower()
    tokens = set(re.findall(r"[a-zA-Z0-9']+", low))
    arabizi_lexical = bool(tokens & {"ardh", "win", "brabbi", "chnowa", "kifech", "bech", "wach", "bghit", "nibi", "bahi"})

    if has_arabizi_digits or arabizi_lexical:
        return "arabizi"
    if has_arabic:
        return "arabic"
    return "latin"


def detect_language(text: str) -> LanguageDetectionResult:
    """Detect one of the 8 supported languages (tn, dz, ly, ar, fr, en, de, tr) and script."""
    cleaned = text.strip()
    if not cleaned:
        return LanguageDetectionResult(lang="fr", script="latin", confidence=0.5)

    low = cleaned.lower()
    script = detect_script(cleaned)
    tokens = set(re.findall(r"[\w']+", low))

    # 1. Check explicit multi-word or single-word dialect markers first (highest priority for BF1)
    tn_hits = sum(1 for m in _TN_MARKERS if (m in low if " " in m else m in tokens))
    dz_hits = sum(1 for m in _DZ_MARKERS if (m in low if " " in m else m in tokens))
    ly_hits = sum(1 for m in _LY_MARKERS if (m in low if " " in m else m in tokens))

    if tn_hits > 0 and tn_hits >= dz_hits and tn_hits >= ly_hits:
        return LanguageDetectionResult(lang="tn", script=script, confidence=min(0.99, 0.75 + 0.1 * tn_hits))
    if dz_hits > 0 and dz_hits > tn_hits and dz_hits >= ly_hits:
        return LanguageDetectionResult(lang="dz", script=script, confidence=min(0.99, 0.75 + 0.1 * dz_hits))
    if ly_hits > 0 and ly_hits > tn_hits and ly_hits > dz_hits:
        return LanguageDetectionResult(lang="ly", script=script, confidence=min(0.99, 0.75 + 0.1 * ly_hits))

    # 2. If Arabizi script without specific DZ/LY markers, default to Tunisian Arabizi (tn)
    if script == "arabizi":
        return LanguageDetectionResult(lang="tn", script="arabizi", confidence=0.85)

    # 3. If Arabic script without dialect markers, classify as Standard Arabic (ar)
    if script == "arabic":
        return LanguageDetectionResult(lang="ar", script="arabic", confidence=0.9)

    # 4. Latin-script languages: tr, de, fr, en
    tr_score = sum(1 for t in tokens if t in _TR_STOPWORDS) + (2 if any(c in _TR_CHARS for c in cleaned) else 0)
    de_score = sum(1 for t in tokens if t in _DE_STOPWORDS) + (2 if any(c in _DE_CHARS for c in cleaned) else 0)
    fr_score = sum(1 for t in tokens if t in _FR_STOPWORDS) + (1 if any(c in "éèêàçùîô" for c in low) else 0)
    en_score = sum(1 for t in tokens if t in _EN_STOPWORDS)

    scores: dict[LangCode, int] = {
        "tr": tr_score,
        "de": de_score,
        "fr": fr_score,
        "en": en_score,
    }
    best_lang = max(scores, key=lambda k: scores[k])
    best_score = scores[best_lang]

    if best_score == 0:
        return LanguageDetectionResult(lang="fr", script=script, confidence=0.5)

    return LanguageDetectionResult(
        lang=best_lang,
        script=script,
        confidence=min(0.98, 0.65 + 0.08 * best_score),
    )
