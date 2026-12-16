"""Render one reply from its original synthesized WAV."""
import json
import sys
from pathlib import Path
import shutil
import subprocess
from threading import Lock
import uuid
import wave

from backend import config
from backend.adapters.voxcpm2 import synthesize

_lock = Lock()


def render_reply(text, *, frames_only=False):
    if not config.VOXCPM2_API_URL or not config.AVATAR_RENDER_COMMAND:
        raise RuntimeError("Avatar reply requires both voice and render services")
    if config.VOXCPM2_API_URL == "ty1://node4" and not frames_only:
        for script in (config.ROOT / "runtime/avatar-replies").glob("*/answer.txt"):
            folder = script.parent
            try:
                uid = str(uuid.UUID(folder.name))
                if script.read_text(encoding="utf-8").strip() != text.strip() or not (folder/"reply.mp4").stat().st_size:
                    continue
                with wave.open(str(folder/"audio.wav")) as source:
                    duration = source.getnframes()/source.getframerate()
                base = f"/media/avatar-replies/{uid}"
                return dict(request_id=uid,video_url=base+"/reply.mp4",audio_url=base+"/audio.wav",
                            duration_seconds=duration,cached=True)
            except (ValueError, OSError, wave.Error, EOFError):
                continue
    if not _lock.acquire(blocking=False):
        raise BlockingIOError("Renderer is busy")
    try:
        return _render(text, frames_only)
    finally:
        _lock.release()


def _render(text, frames_only):
    command = json.loads(config.AVATAR_RENDER_COMMAND)
    if not isinstance(command, list) or not command or any(not isinstance(arg, str) for arg in command):
        raise ValueError("AVATAR_RENDER_COMMAND must be a JSON array of strings")
    reply_id = str(uuid.uuid4())
    job = config.ROOT / "runtime/avatar-jobs" / reply_id
    job.mkdir(parents=True)
    try:
        audio, _ = synthesize(config.VOXCPM2_API_URL, text, config.REFERENCE_AUDIO)
        audio_path = job / "audio.wav"
        audio_path.write_bytes(audio)
        with wave.open(str(audio_path)) as source:
            if (source.getframerate(), source.getnchannels(), source.getsampwidth()) != (48000, 1, 2):
                raise ValueError("Renderer requires 48 kHz mono PCM16 WAV")
            frames = source.getnframes()
            if not frames or len(source.readframes(frames)) != frames * 2:
                raise ValueError("Empty or truncated WAV")
            duration = frames / source.getframerate()
        (job / "answer.txt").write_text(text, encoding="utf-8")
        driver_args = ["--frames-only"] if frames_only else []
        with (job / "render.log").open("wb") as log:
            subprocess.run([*command, str(job), *driver_args], stdout=log, stderr=subprocess.STDOUT,
                           timeout=600, check=True)
        video = job / "reply.mp4"
        if frames_only:
            subprocess.run([sys.executable, "-m", "tools.export_face_preview", str(job), str(job / "preview")],
                           cwd=config.ROOT, timeout=30, check=True)
            shutil.move(job / "preview/frames.json", job / "frames.json")
        elif not video.is_file() or video.stat().st_size == 0:
            raise RuntimeError("Renderer did not write reply.mp4")
        published = config.ROOT / "runtime/avatar-replies" / reply_id
        published.parent.mkdir(parents=True, exist_ok=True)
        job.rename(published)
        if frames_only:
            base = f"/media/avatar-replies/{reply_id}"
            return {"audio_url":base + "/audio.wav", "frames_url":base + "/frames.json", "samples":frames}
        return {"request_id": reply_id, "video_url": f"/media/avatar-replies/{reply_id}/reply.mp4",
                "audio_url": f"/media/avatar-replies/{reply_id}/audio.wav", "duration_seconds": duration}
    finally:
        if job.exists():
            # Keep failed job diagnostics and its original audio for comparison.
            failed = config.ROOT / "runtime/avatar-failed"
            failed.mkdir(parents=True, exist_ok=True)
            shutil.move(str(job), failed / reply_id)
