import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

from backend import config
from backend.app import app


class VoiceV11Test(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.wav = (config.ROOT / "runtime/voice-package/v1.1/samples/01_short/audio.wav").read_bytes()
        self.url = "http://127.0.0.1:8420"
        settings = patch.multiple(config, VOXCPM2_PROTOCOL="v1.1", VOXCPM2_API_URL=self.url,
                                  VOICE_API_KEY="test-key", REFERENCE_AUDIO="old.wav")
        settings.start()
        self.addCleanup(settings.stop)

    def test_wav(self):
        upstream = io.BytesIO(self.wav)
        upstream.headers = {"Content-Type": "audio/wav"}
        with tempfile.TemporaryDirectory() as root, patch.object(config, "ROOT", Path(root)),              patch("backend.adapters.voxcpm2.urlopen", return_value=upstream) as send:
            response = self.client.post("/api/speech/synthesize", json={"text": "快板"})
            self.assertEqual(response.status_code, 200)
            req = send.call_args.args[0]
            self.assertEqual(req.full_url, self.url + "/api/v1/tts")
            self.assertEqual(json.loads(req.data), {"text": "快板"})
            self.assertEqual(req.get_header("X-api-key"), "test-key")
            saved = Path(root) / "runtime/speech" / Path(response.json["audio_url"]).name
            self.assertEqual(saved.read_bytes(), self.wav)

    def test_pcm(self):
        with wave.open(io.BytesIO(self.wav)) as audio:
            pcm = audio.readframes(audio.getnframes())
            rate = str(audio.getframerate())
        upstream = io.BytesIO(pcm)
        upstream.headers = {"X-Sample-Rate": rate}
        with patch.dict(os.environ, VOXCPM2_STREAM_URL=self.url),              patch("backend.api.speech.urlopen", return_value=upstream) as send:
            response = self.client.post("/api/speech/pcm", json={"text": "快板"})
            self.assertEqual(response.data, pcm)
            self.assertEqual(response.headers["X-Sample-Rate"], rate)
            self.assertEqual(send.call_args.args[0].full_url, self.url + "/v1/audio/stream")
