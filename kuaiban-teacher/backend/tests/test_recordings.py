import io
import wave
import unittest
from unittest.mock import patch
from backend.app import app


class RecordingTests(unittest.TestCase):
    @patch("backend.config.VOXCPM2_API_URL", "")
    def test_recordings(self):
        client = app.test_client()
        items = client.get("/api/speech/recordings").json
        self.assertEqual(len(items), 4)
        for item in items:
            url = item["audio_url"]
            with client.get(url, headers={"Range":"bytes=0-3"}) as part:
                self.assertEqual((part.status_code, part.data), (206, b"RIFF"))
            with client.get(url) as audio, wave.open(io.BytesIO(audio.data)) as wav:
                self.assertEqual(wav.getparams()[:3], (1, 2, 48000))
                frames = wav.readframes(wav.getnframes())
                self.assertTrue(any(frames))
                for text in filter(None, [item["text"], item["spoken"]]):
                    reply = client.post("/api/speech/synthesize", json={"text":text}).json
                    self.assertEqual(reply["audio_url"], url)
                    pcm = client.post("/api/speech/pcm", json={"text":text})
                    self.assertEqual(pcm.data, frames)
        other = client.post("/api/speech/synthesize", json={"text":items[0]["text"]+"再见。"})
        self.assertEqual(other.json["provider"], "browser")
        self.assertEqual(client.get("/media/recordings/ref_16k.wav").status_code,404)
