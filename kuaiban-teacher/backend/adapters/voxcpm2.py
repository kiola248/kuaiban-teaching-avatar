"""VoxCPM2 HTTP adapter. Reference path must be visible to the TTS server."""
import json
from backend import config
from urllib.request import Request, urlopen

def synthesize(base_url, text, reference_audio=""):
    if base_url == "ty1://node4":
        from tools.ty1_voice_relay import synthesize_ty1
        return synthesize_ty1(text), "audio/wav"
    headers = {"Content-Type": "application/json"}
    if config.VOXCPM2_PROTOCOL == "v1.1":
        endpoint = "/api/v1/tts"
        payload = {"text": text}
        if config.VOICE_API_KEY:
            headers["X-API-Key"] = config.VOICE_API_KEY
    else:
        endpoint = "/v1/audio/speech"
        payload = {"input": text}
        if config.VOXCPM2_VOICE:
            payload.update(voice=config.VOXCPM2_VOICE, response_format="wav")
        if reference_audio:
            payload["reference_audio_path"] = reference_audio
    request = Request(base_url + endpoint, data=json.dumps(payload).encode(), headers=headers)
    with urlopen(request, timeout=180) as response:
        content_type = response.headers.get("Content-Type", "")
        audio = response.read(25 * 1024 * 1024 + 1)
    if len(audio) > 25 * 1024 * 1024:
        raise ValueError("语音文件超过大小限制")
    if not audio or not ("audio" in content_type or audio.startswith(b"RIFF")):
        raise ValueError("语音服务未返回音频")
    return audio, content_type if "audio" in content_type else "audio/wav"
