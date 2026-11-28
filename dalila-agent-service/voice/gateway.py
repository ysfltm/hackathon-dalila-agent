"""$0-cost Voice Gateway: Groq Whisper (primary) + local faster-whisper (fallback) & edge-tts."""

from __future__ import annotations

import asyncio
import base64
import io
import os
from functools import lru_cache
from typing import Any

import edge_tts
import httpx

from language.arabizi import prepare_for_tts
from language.detector import detect_script

STT_TIMEOUT_SECONDS = 3.5
GROQ_STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_STT_MODEL = "whisper-large-v3-turbo"
LOCAL_WHISPER_MODEL = "TheBiggyBang/whisper-small-tunisian-derja-ct2"

SUPPORTED_VOICE_LOCALES = {
    "ar-TN",
    "ar-DZ",
    "ar-LY",
    "ar-SA",
    "fr-FR",
    "en-US",
    "de-DE",
    "tr-TR",
}

# Free edge-tts regional neural voices (no billing key required)
EDGE_TTS_VOICES: dict[str, str] = {
    "ar-TN": "ar-TN-ReemNeural",
    "ar-DZ": "ar-DZ-AminaNeural",
    "ar-LY": "ar-LY-ImanNeural",
    "ar-SA": "ar-SA-ZariyahNeural",
    "fr-FR": "fr-FR-DeniseNeural",
    "en-US": "en-US-JennyNeural",
    "de-DE": "de-DE-KatjaNeural",
    "tr-TR": "tr-TR-EmelNeural",
}

_LOCALE_TO_WHISPER_LANG: dict[str, str] = {
    "ar-TN": "ar",
    "ar-DZ": "ar",
    "ar-LY": "ar",
    "ar-SA": "ar",
    "fr-FR": "fr",
    "en-US": "en",
    "de-DE": "de",
    "tr-TR": "tr",
}


def resolve_tts_voice(locale: str) -> tuple[str, str, str | None]:
    """Return (effective_locale, voice_name, tts_fallback_lang)."""
    if locale in EDGE_TTS_VOICES:
        return locale, EDGE_TTS_VOICES[locale], None
    return "ar-SA", EDGE_TTS_VOICES["ar-SA"], "ar-SA"


async def _groq_whisper_stt(
    audio_bytes: bytes, locale: str, content_type: str
) -> str | None:
    """Call Groq free-tier Whisper API (whisper-large-v3-turbo) strictly in-memory."""
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key:
        return None

    lang_code = _LOCALE_TO_WHISPER_LANG.get(locale, "ar")
    files = {
        "file": ("audio.wav", io.BytesIO(audio_bytes), content_type),
    }
    data = {
        "model": GROQ_STT_MODEL,
        "language": lang_code,
        "response_format": "json",
    }
    headers = {"Authorization": f"Bearer {groq_key}"}

    async with httpx.AsyncClient(timeout=STT_TIMEOUT_SECONDS) as client:
        resp = await client.post(GROQ_STT_URL, headers=headers, data=data, files=files)
        resp.raise_for_status()
        return resp.json().get("text", "")


@lru_cache(maxsize=1)
def _get_local_whisper_model() -> Any:
    """Lazy-load local faster-whisper INT8 CPU model."""
    from faster_whisper import WhisperModel

    return WhisperModel(LOCAL_WHISPER_MODEL, device="cpu", compute_type="int8")


def _run_local_faster_whisper(audio_bytes: bytes, locale: str) -> str:
    """Run local faster-whisper inference in-memory with BNF3 latency settings."""
    model = _get_local_whisper_model()
    lang_code = _LOCALE_TO_WHISPER_LANG.get(locale, "ar")
    segments, _ = model.transcribe(
        io.BytesIO(audio_bytes),
        language=lang_code,
        beam_size=1,
        vad_filter=True,
    )
    return " ".join(seg.text.strip() for seg in segments).strip()


async def transcribe_audio(
    audio_bytes: bytes,
    locale: str = "ar-TN",
    content_type: str = "audio/wav",
) -> dict[str, Any]:
    """Transcribe in-memory audio with Groq Whisper primary and faster-whisper fallback (<= 3.5s)."""
    if locale not in SUPPORTED_VOICE_LOCALES:
        locale = "ar-TN"

    # Primary: Groq free-tier whisper-large-v3-turbo
    try:
        groq_text = await _groq_whisper_stt(audio_bytes, locale, content_type)
        if groq_text is not None:
            return {
                "status": "ok",
                "provider": f"groq:{GROQ_STT_MODEL}",
                "locale": locale,
                "text": groq_text,
                "fallback_used": False,
            }
    except httpx.HTTPError:
        pass

    # Fallback: Local faster-whisper INT8 CPU (TheBiggyBang/whisper-small-tunisian-derja-ct2)
    try:
        local_text = await asyncio.wait_for(
            asyncio.to_thread(_run_local_faster_whisper, audio_bytes, locale),
            timeout=STT_TIMEOUT_SECONDS,
        )
        return {
            "status": "ok",
            "provider": f"faster-whisper:{LOCAL_WHISPER_MODEL}",
            "locale": locale,
            "text": local_text,
            "fallback_used": True,
        }
    except Exception:
        pass

    return {
        "status": "fallback",
        "provider": "none",
        "locale": locale,
        "text": "",
        "fallback_used": True,
        "message": "STT service unavailable or timed out; please use text input.",
    }


async def synthesize_speech(text: str, locale: str = "ar-TN") -> dict[str, Any]:
    """Synthesize speech via free edge-tts in-memory after Arabizi/tag preparation."""
    if locale not in SUPPORTED_VOICE_LOCALES:
        locale = "ar-TN"

    is_arabizi = detect_script(text) == "arabizi"
    cleaned_text = prepare_for_tts(text, is_arabizi=is_arabizi)
    effective_locale, voice_name, fallback_lang = resolve_tts_voice(locale)

    try:
        communicate = edge_tts.Communicate(cleaned_text, voice_name)
        audio_buffer = bytearray()
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                audio_buffer.extend(chunk["data"])

        if audio_buffer:
            return {
                "status": "ok",
                "provider": "edge-tts",
                "requested_locale": locale,
                "effective_locale": effective_locale,
                "voice": voice_name,
                "tts_fallback_lang": fallback_lang,
                "cleaned_text": cleaned_text,
                "audio_base64": base64.b64encode(bytes(audio_buffer)).decode("ascii"),
            }
    except Exception:
        pass

    # Graceful fallback (BF8, BNF4) instructing browser Web Speech / ar-SA fallback
    return {
        "status": "fallback",
        "provider": "browser_web_speech",
        "requested_locale": locale,
        "effective_locale": "ar-SA",
        "voice": EDGE_TTS_VOICES["ar-SA"],
        "tts_fallback_lang": "ar-SA",
        "cleaned_text": cleaned_text,
        "audio_base64": None,
        "message": "edge-tts unavailable; use browser Web Speech API fallback (ar-SA).",
    }
