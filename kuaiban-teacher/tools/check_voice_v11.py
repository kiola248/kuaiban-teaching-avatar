"""Check the bundled recordings or run a live classroom round trip."""
import io
import os
import wave
import sys
from pathlib import Path
from backend import config
from backend.app import app


def check_audio(data):
    with wave.open(io.BytesIO(data)) as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (48000, 1, 2):
            raise ValueError("Expected mono PCM16 at 48 kHz")
        frames = wav.getnframes()
        raw = wav.readframes(frames)
        if len(raw) != frames * 2 or not any(raw):
            raise ValueError("Empty or truncated recording")
        return frames / 48000


def main():
    client = app.test_client()
    config.KNOWLEDGE_USE_MODEL = False
    config.KNOWLEDGE_API_URL = ""
    result = client.post("/api/teaching/ask", json={
        "question": "小板由哪些部分组成？", "audience": "general",
        "conversation_id": "voice-check"}).get_json()
    if not result.get("sources") or not result.get("answer"):
        raise RuntimeError("No local knowledge answer")
    print("Knowledge:", result["sources"][0]["entry_id"])
    if "--offline" in sys.argv:
        root = config.ROOT / "runtime/voice-package/v1.1/samples"
        for name in ("01_short", "02_pronunciation", "03_knowledge_answer"):
            print(name, check_audio((root / name / "audio.wav").read_bytes()), "seconds")
        return
    if config.VOXCPM2_PROTOCOL != "v1.1" or not config.VOXCPM2_API_URL:
        raise RuntimeError("Use run-voice-v11.ps1")
    payload = {"text": result["answer"]}
    reply = client.post("/api/speech/synthesize", json=payload)
    if reply.status_code != 200:
        raise RuntimeError(reply.get_json())
    path = config.ROOT / "runtime/speech" / Path(reply.json["audio_url"]).name
    print("Synthesized:", path, check_audio(path.read_bytes()), "seconds")
    with client.post("/api/speech/pcm", json={"text": "大家好，今天学习快板。"}) as pcm:
        if pcm.status_code != 200 or pcm.headers.get("X-Sample-Rate") != "48000" or not any(pcm.data) or len(pcm.data)%2:
            raise RuntimeError("Invalid PCM stream")
        print("PCM seconds:", len(pcm.data)/96000)
    if "--avatar" in sys.argv:
        video = client.post("/api/avatar/reply", json=payload)
        if video.status_code != 200:
            raise RuntimeError(video.get_json())
        print("Rendered:", video.json["video_url"])


if __name__ == "__main__":
    main()
