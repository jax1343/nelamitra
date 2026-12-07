import io
import os
import unittest
import wave
from unittest.mock import patch

import requests

from nelamitra.cases import InputError
from nelamitra.speech import transcribe


def short_clip():
    data = io.BytesIO()
    with wave.open(data, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(1600))
    return data.getvalue()


@patch.dict(os.environ, {"SARVAM_API_KEY": "synthetic-test-key"})
@patch("nelamitra.speech.requests.post")
class SpeechTest(unittest.TestCase):
    def test_consent_and_valid_audio_required_before_upload(self, post):
        clip = short_clip()
        with self.assertRaises(InputError):
            transcribe(clip, "kn-IN")
        with self.assertRaises(InputError):
            transcribe(clip[:-20], "kn-IN", consent=True)
        post.assert_not_called()

    def test_mock_kannada_response_and_typed_fallback(self, post):
        clip = short_clip()
        post.return_value.json.return_value = {"transcript": "ರವಿ"}
        self.assertEqual(transcribe(clip, "kn-IN", consent=True), "ರವಿ")
        self.assertEqual(post.call_args.kwargs["data"]["language_code"], "kn-IN")
        post.side_effect = requests.Timeout()
        with self.assertRaisesRegex(InputError, "type the answer"):
            transcribe(clip, "en-IN", consent=True)
