"""Speech generation and storage; independent from Flask routes."""
import uuid
from backend import config
from backend.adapters.voxcpm2 import synthesize

def generate_speech(text):
    from backend.services.recordings import match
    recorded = match(text)
    if recorded:
        return {"provider":"recording", "audio_url":recorded[1]["audio_url"], "face_status":"not_connected"}
    if not config.VOXCPM2_API_URL:
        return {"provider":"browser", "audio_url":None, "face_status":"not_connected"}
    audio, mime = synthesize(config.VOXCPM2_API_URL, text, config.REFERENCE_AUDIO)
    directory = config.ROOT / "runtime/speech"
    directory.mkdir(parents=True, exist_ok=True)
    extension = ".wav" if "wav" in mime or audio.startswith(b"RIFF") else ".mp3"
    name = str(uuid.uuid4()) + extension
    (directory / name).write_bytes(audio)
    return {"provider":"voxcpm2", "audio_url":"/media/speech/" + name, "face_status":"not_connected"}
