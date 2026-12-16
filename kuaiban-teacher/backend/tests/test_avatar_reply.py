import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from backend.app import app


class AvatarReplyTest(unittest.TestCase):
    def test_disabled_without_render_service(self):
        with patch("backend.config.AVATAR_RENDER_COMMAND", ""):
            response = app.test_client().post("/api/avatar/reply", json={"text": "小板"})
        self.assertEqual(response.status_code, 503)

    def test_render_receives_exact_wav_and_keeps_reply_artifacts(self):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(9600))
        source = buffer.getvalue()
        text = "小板用于节奏伴奏。"
        stub = (
            'from pathlib import Path;import sys;'
            'p=Path(sys.argv[1]);'
            'assert (p/"audio.wav").read_bytes().startswith(b"RIFF");'
            '(p/"reply.mp4").write_bytes(b"test video")'
        )
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            with (patch("backend.config.ROOT", root),
                  patch("backend.config.VOXCPM2_API_URL", "http://localhost:8420"),
                  patch("backend.config.AVATAR_RENDER_COMMAND", json.dumps([sys.executable, "-c", stub])),
                  patch("backend.services.avatar_reply.synthesize", return_value=(source, "audio/wav")) as tts):
                client = app.test_client()
                response = client.post("/api/avatar/reply", json={"text": text})
                self.assertEqual(response.status_code, 200, response.get_json())
                tts.assert_called_once()
                self.assertEqual(tts.call_args.args[1], text)
                self.assertEqual(response.json["duration_seconds"], 0.1)
                audio = client.get(response.json["audio_url"])
                self.assertEqual(audio.data, source)
                audio.close()
                video = client.get(response.json["video_url"], headers={"Range": "bytes=0-3"})
                self.assertEqual(video.status_code, 206)
                self.assertEqual(video.data, b"test")
                video.close()
                self.assertEqual((root / "runtime/avatar-replies" / response.json["request_id"] / "answer.txt")
                                 .read_text(encoding="utf-8"), text)

class AvatarCacheTest(unittest.TestCase):
    def test_node4_matches_entire_sentence_only(self):
        with TemporaryDirectory() as temp, patch("backend.config.ROOT", Path(temp)),              patch("backend.config.VOXCPM2_API_URL","ty1://node4"),              patch("backend.config.AVATAR_RENDER_COMMAND","configured"),              patch("backend.services.avatar_reply._render") as render:
            from backend.services.avatar_reply import render_reply
            folder = Path(temp)/"runtime/avatar-replies/aa5e589d-2d73-4c8e-886f-f0576c6c7451"
            folder.mkdir(parents=True)
            (folder/"answer.txt").write_text("小板和大板。", encoding="utf-8")
            (folder/"reply.mp4").write_bytes(b"movie")
            with wave.open(str(folder/"audio.wav"), "wb") as audio:
                audio.setparams((1,2,48000,0,"NONE",""))
                audio.writeframes(bytes(96000))
            result = render_reply("小板和大板。")
            self.assertTrue(result["cached"])
            self.assertEqual(result["duration_seconds"], 1)
            render.assert_not_called()
            render_reply("小板。")
            render.assert_called_once_with("小板。",False)
            render.reset_mock()
            render_reply("小板和大板。",frames_only=True)
            render.assert_called_once_with("小板和大板。",True)
