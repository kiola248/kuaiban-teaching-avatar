"""VoxCPM2 HTTP adapter. Reference path must be visible to the TTS server."""
import json
from urllib.request import Request, urlopen

def synthesize(base_url, text, reference_audio=""):
    payload = {"input": text}
    if reference_audio:
        payload["reference_audio_path"] = reference_audio
    request = Request(base_url + "/v1/audio/speech", data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
    with urlopen(request, timeout=90) as response:
        content_type = response.headers.get("Content-Type", "")
        audio = response.read(25 * 1024 * 1024 + 1)
    if len(audio) > 25 * 1024 * 1024:
        raise ValueError("语音文件超过大小限制")
    if not audio or not ("audio" in content_type or audio.startswith(b"RIFF")):
        raise ValueError("语音服务未返回音频")
    return audio, content_type if "audio" in content_type else "audio/wav"
