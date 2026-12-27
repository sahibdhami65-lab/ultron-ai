"""Modular voice/speech status and interface (push-to-talk, TTS)."""
from __future__ import annotations

import importlib.util
from typing import Any


class SpeechService:
    """Reports real availability of optional local STT/TTS engines."""

    def get_status(self) -> dict[str, Any]:
        vosk_available = importlib.util.find_spec("vosk") is not None
        whisper_available = importlib.util.find_spec("faster_whisper") is not None
        tts_available = importlib.util.find_spec("pyttsx3") is not None
        return {
            "status": "WORKING" if (vosk_available or whisper_available or tts_available) else "PARTIAL",
            "push_to_talk": True,
            "continuous_recording": False,
            "languages": ["en"],
            "extensible_languages": ["hi"],
            "engines": {
                "vosk_stt": vosk_available,
                "faster_whisper_stt": whisper_available,
                "pyttsx3_tts": tts_available,
            },
            "note": (
                "Optional local speech engines can be installed on Windows via pip (vosk, faster-whisper, pyttsx3). "
                "Browser Web Speech API fallback is available in the UI when supported."
            ),
        }


speech_service = SpeechService()
