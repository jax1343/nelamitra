"""Optional, consent-gated dictation. No recording is persisted by the app."""
import io
import os
import wave

import requests

from .cases import InputError, clean


def transcribe(data, language, *, consent=False, limit=180):
    key = os.environ.get("SARVAM_API_KEY")
    if not consent or not key or language not in ("kn-IN", "en-IN"):
        raise InputError("Speech needs consent, a configured key and a supported language.")
    try:
        if len(data) > 2000000:
            raise ValueError()
        with wave.open(io.BytesIO(data), "rb") as wav:
            if not 0 < wav.getnframes() / wav.getframerate() <= 30:
                raise ValueError()
    except (ValueError, wave.Error, EOFError) as exc:
        raise InputError("Record a WAV clip of up to 30 seconds.") from exc
    try:
        response = requests.post("https://api.sarvam.ai/speech-to-text",
                                 headers={"api-subscription-key": key},
                                 files={"file": ("answer.wav", data, "audio/wav")},
                                 data={"model": "saaras:v4", "mode": "transcribe", "language_code": language},
                                 timeout=(4, 35), allow_redirects=False)
        response.raise_for_status()
        transcript = clean(response.json()["transcript"], limit)
        if not transcript:
            raise ValueError()
        return transcript
    except (requests.RequestException, TypeError, KeyError, ValueError) as exc:
        raise InputError("Dictation failed. Retry or type the answer.") from exc
