"""Voice STT/TTS router (/v1/voice)."""

from __future__ import annotations

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel, Field

from voice.gateway import synthesize_speech, transcribe_audio

router = APIRouter(prefix="/v1/voice", tags=["voice"])


class TTSRequest(BaseModel):
    """Request payload for POST /v1/voice/tts."""

    text: str = Field(..., min_length=1, max_length=2000)
    locale: str = Field(default="ar-TN")


@router.get("/status")
async def voice_status() -> dict[str, str]:
    """Status endpoint for voice module."""
    return {"module": "voice", "status": "ready"}


@router.post("/stt")
async def voice_stt(
    audio: UploadFile = File(...),
    locale: str = Form(default="ar-TN"),
) -> dict[str, object]:
    """Transcribe uploaded audio bytes strictly in-memory (<= 3.5s timeout)."""
    audio_bytes = await audio.read()
    content_type = audio.content_type or "audio/wav; codecs=audio/pcm; samplerate=16000"
    return await transcribe_audio(audio_bytes=audio_bytes, locale=locale, content_type=content_type)


@router.post("/tts")
async def voice_tts(payload: TTSRequest) -> dict[str, object]:
    """Synthesize speech from text after stripping UI tags and converting Arabizi."""
    return await synthesize_speech(text=payload.text, locale=payload.locale)
