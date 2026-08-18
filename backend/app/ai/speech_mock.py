"""
Speech-to-text interface + mock implementation. Not wired to any API route
yet in this pass (voice intake is deferred) -- this exists so the interface
is ready and callers/tests can already depend on it.
"""
from typing import Any

from app.ai.base import SpeechProvider


class MockSpeechProvider(SpeechProvider):
    def transcribe(self, audio_bytes: bytes, language_hint: str = "en") -> dict[str, Any]:
        return {
            "text": "",
            "language": language_hint,
            "confidence": 0.0,
            "note": "Voice transcription is not available in this demo pass.",
        }
