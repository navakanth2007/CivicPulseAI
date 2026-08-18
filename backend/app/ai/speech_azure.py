"""
Real (if unexercised) Azure Speech-to-Text implementation. Requires
AZURE_SPEECH_KEY / AZURE_SPEECH_REGION. Uses the azure-cognitiveservices-speech
SDK's one-shot recognizer against an in-memory push stream so it can accept
raw audio bytes rather than requiring a file on disk.
"""
import io
from typing import Any

from app.ai.base import SpeechProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AzureSpeechProvider(SpeechProvider):
    def __init__(self) -> None:
        if not (settings.AZURE_SPEECH_KEY and settings.AZURE_SPEECH_REGION):
            raise RuntimeError("Azure Speech is not configured (missing key/region).")
        import azure.cognitiveservices.speech as speechsdk  # local import: optional dependency

        self._speechsdk = speechsdk

    def transcribe(self, audio_bytes: bytes, language_hint: str = "en") -> dict[str, Any]:
        speechsdk = self._speechsdk
        speech_config = speechsdk.SpeechConfig(
            subscription=settings.AZURE_SPEECH_KEY, region=settings.AZURE_SPEECH_REGION
        )
        speech_config.speech_recognition_language = language_hint or "en-US"

        push_stream = speechsdk.audio.PushAudioInputStream()
        audio_config = speechsdk.audio.AudioConfig(stream=push_stream)
        recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)

        push_stream.write(audio_bytes)
        push_stream.close()

        try:
            result = recognizer.recognize_once()
        except Exception:
            logger.exception("Azure Speech recognition failed.")
            raise

        if result.reason == speechsdk.ResultReason.RecognizedSpeech:
            return {"text": result.text, "language": language_hint, "confidence": 0.9, "note": None}
        return {
            "text": "",
            "language": language_hint,
            "confidence": 0.0,
            "note": f"Azure Speech did not recognize any speech (reason={result.reason}).",
        }
