"""Tests for 8-language/Arabizi NLU/NLG, numeric/tag guardrails, and voice gateway."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from language.arabizi import (
    arabic_to_arabizi,
    arabizi_to_arabic,
    normalize_to_canonical,
    prepare_for_tts,
)
from language.detector import detect_language
from language.guardrails import (
    GuardrailViolationError,
    enforce_or_fallback,
    verify_numeric_and_tag_integrity,
)
from main import app
from voice.gateway import (
    EDGE_TTS_VOICES,
    GROQ_STT_MODEL,
    LOCAL_WHISPER_MODEL,
    STT_TIMEOUT_SECONDS,
    resolve_tts_voice,
)


@pytest.mark.parametrize(
    ("text", "expected_lang", "expected_script"),
    [
        ("n7eb 9at3a f Sfax", "tn", "arabizi"),
        ("3andi machrou3 sardine win najem nel9a ardh", "tn", "arabizi"),
        ("b قداش el 9at3a f Sfax", "tn", "arabizi"),
        ("wach khoya bghit ardh f oran bezzaf", "dz", "arabizi"),
        ("nibi qit3a tawa f tripoli libya", "ly", "arabizi"),
        ("أريد شراء قطعة أرض صناعية في صفاقس", "ar", "arabic"),
        ("Je souhaite acquérir un terrain dans une zone industrielle.", "fr", "latin"),
        ("I want to acquire an industrial plot for my project.", "en", "latin"),
        ("Ich möchte ein Industriegrundstück für mein Projekt kaufen.", "de", "latin"),
        ("Sanayi bölgesinde bir arsa satın almak istiyorum.", "tr", "latin"),
    ],
)
def test_eight_language_and_script_detection(
    text: str, expected_lang: str, expected_script: str
) -> None:
    """Verify 8-language classification and script detection (arabizi, arabic, latin)."""
    res = detect_language(text)
    assert res.lang == expected_lang
    assert res.script == expected_script


def test_arabizi_and_arabic_canonical_equivalence() -> None:
    """Verify '3andi projet sardine' and 'عندي مشروع سردين' map to identical canonical queries."""
    canon_arabizi = normalize_to_canonical("3andi projet sardine")
    canon_arabic = normalize_to_canonical("عندي مشروع سردين")
    assert canon_arabizi == canon_arabic == ["avoir", "projet", "sardine"]


def test_arabizi_bidirectional_and_tts_prep() -> None:
    """Verify Arabizi<->Arabic conversion and prepare_for_tts markup stripping."""
    ar = arabizi_to_arabic("3andi 9at3a")
    assert "عندي" in ar and "قطعة" in ar

    az = arabic_to_arabizi("عندي منحة")
    assert "3andi" in az and "min7a" in az

    tts_ready = prepare_for_tts(
        "n7eb 9at3a f [[ZONE:12:Sfax]] [[LOT:45:Lot 45]] [[CHOIX:Oui]] [[PDF:https://afi.nat.tn/g.pdf:Guide]]",
        is_arabizi=True,
    )
    assert "[[" not in tts_ready and "]]" not in tts_ready
    assert "نحب" in tts_ready and "قطعة" in tts_ready


def test_guardrails_preserve_numbers_and_tags() -> None:
    """Verify numeric lock and UI tag preservation (BNF1, BF5, BNF13)."""
    source = (
        "[[ZONE:12:ZI Sfax]] [[LOT:88:Lot 88]] "
        "Surface: 2500 m², Prix: 85.5 DT/m², Subvention: 15%. "
        "[[CHOIX:Voir fiche]] [[PDF:https://afi.nat.tn/doc.pdf:Fiche]]"
    )
    valid_llm = (
        "Disponible à [[ZONE:12:ZI Sfax]] sur [[LOT:88:Lot 88]] : "
        "superficie de 2500 m² à 85,5 DT/m² avec 15% de prime. "
        "[[CHOIX:Voir fiche]] [[PDF:https://afi.nat.tn/doc.pdf:Fiche]]"
    )
    report = verify_numeric_and_tag_integrity(source, valid_llm)
    assert "2500" in report.numbers
    assert len(report.tags) == 4

    # Altered price
    bad_price = valid_llm.replace("85,5", "90")
    with pytest.raises(GuardrailViolationError):
        verify_numeric_and_tag_integrity(source, bad_price)

    # Dropped tag
    bad_tag = valid_llm.replace("[[LOT:88:Lot 88]]", "Lot 88")
    with pytest.raises(GuardrailViolationError):
        verify_numeric_and_tag_integrity(source, bad_tag)

    # Deterministic fallback
    final_text, used_fallback = enforce_or_fallback(source, bad_price, fallback_template=source)
    assert used_fallback is True
    assert final_text == source


def test_voice_gateway_endpoints_and_dialect_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify $0-cost STT/TTS gateway: Groq + faster-whisper, edge-tts 8-locale voices, 3.5s timeout."""
    assert STT_TIMEOUT_SECONDS == 3.5
    assert GROQ_STT_MODEL == "whisper-large-v3-turbo"
    assert LOCAL_WHISPER_MODEL == "TheBiggyBang/whisper-small-tunisian-derja-ct2"

    expected_voices = {
        "ar-TN": "ar-TN-ReemNeural",
        "ar-DZ": "ar-DZ-AminaNeural",
        "ar-LY": "ar-LY-ImanNeural",
        "ar-SA": "ar-SA-ZariyahNeural",
        "fr-FR": "fr-FR-DeniseNeural",
        "en-US": "en-US-JennyNeural",
        "de-DE": "de-DE-KatjaNeural",
        "tr-TR": "tr-TR-EmelNeural",
    }
    assert EDGE_TTS_VOICES == expected_voices

    for loc, expected_voice in expected_voices.items():
        eff, voice_name, fb = resolve_tts_voice(loc)
        assert eff == loc and voice_name == expected_voice and fb is None

    # Unknown locale falls back to ar-SA
    eff_unk, _, fb_unk = resolve_tts_voice("es-ES")
    assert eff_unk == "ar-SA" and fb_unk == "ar-SA"

    # Mock local faster-whisper so offline unit test does not download model weights
    monkeypatch.setattr(
        "voice.gateway._run_local_faster_whisper",
        lambda audio_bytes, locale: "نحب قطعة في صفاقس",
    )

    class _FakeCommunicate:
        def __init__(self, text: str, voice: str) -> None:
            self.text = text
            self.voice = voice

        async def stream(self):
            yield {"type": "audio", "data": b"ID3FAKEAUDIO"}

    monkeypatch.setattr("voice.gateway.edge_tts.Communicate", _FakeCommunicate)

    client = TestClient(app)

    # STT endpoint with in-memory bytes (no audio file written to disk)
    r_stt = client.post(
        "/v1/voice/stt",
        files={"audio": ("sample.wav", b"RIFF0000WAVEfmt ", "audio/wav")},
        data={"locale": "ar-TN"},
    )
    assert r_stt.status_code == 200
    assert r_stt.json()["locale"] == "ar-TN"
    assert r_stt.json()["text"] == "نحب قطعة في صفاقس"
    assert not list(Path(".").glob("*.wav"))

    # TTS endpoint strips tags, converts Arabizi, and uses edge-tts regional voice
    r_tts = client.post(
        "/v1/voice/tts",
        json={"text": "n7eb 9at3a [[ZONE:1:Sfax]]", "locale": "ar-DZ"},
    )
    assert r_tts.status_code == 200
    body = r_tts.json()
    assert body["status"] == "ok"
    assert body["provider"] == "edge-tts"
    assert body["voice"] == "ar-DZ-AminaNeural"
    assert body["audio_base64"] is not None
    assert "[[" not in body["cleaned_text"]
