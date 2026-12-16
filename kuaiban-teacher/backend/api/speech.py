import json
import os
from urllib.request import Request, urlopen
import re
from uuid import uuid4
from flask import Blueprint, Response, current_app, jsonify, stream_with_context
from backend import config
from backend.services.avatar_reply import render_reply
from backend.api.validation import json_object, text_field
from backend.services.speech import generate_speech

bp = Blueprint("speech", __name__)

def local_clip(text):
    from uuid import UUID
    try:
        rows = json.loads((config.ROOT / "runtime/classroom.json").read_text(encoding="utf8"))
        for row in rows:
            if row["text"] != text.strip():
                continue
            uid = str(UUID(row["uid"]))
            folder = config.ROOT / "runtime/avatar-replies" / uid
            if (folder / "answer.txt").read_text(encoding="utf8").strip() != text.strip():
                break
            url = "/media/avatar-replies/" + uid
            return {key+"_url": url+"/"+name if row[key] and (folder/name).is_file() else None
                    for key,name in (("audio","audio.wav"),("video","reply.mp4"))}
    except (OSError, ValueError, KeyError):
        pass
    return {"audio_url":None,"video_url":None}

@bp.post("/api/speech/synthesize")
def speech():
    text = text_field(json_object(), "text", 2000, "语音文本")
    try:
        if config.OFFLINE:
            audio = local_clip(text)["audio_url"]
            return jsonify(provider="recording" if audio else "browser",audio_url=audio,face_status="not_connected")
        return jsonify(**generate_speech(text))
    except Exception:
        current_app.logger.warning("Speech generation failed")
        return jsonify(error="角色语音生成失败，可使用普通朗读。"), 502

@bp.post("/api/avatar/reply")
def avatar_reply():
    text = text_field(json_object(), "text", 2000, "语音文本")
    if config.OFFLINE:
        return jsonify(**local_clip(text),cached=True)
    if not config.VOXCPM2_API_URL or not config.AVATAR_RENDER_COMMAND:
        return jsonify(error="数字人回答服务尚未配置。"), 503
    try:
        return jsonify(**render_reply(text))
    except BlockingIOError:
        return jsonify(error="数字人正在处理另一条回答，请稍后重试。"), 429
    except Exception:
        current_app.logger.exception("Avatar reply failed")
        return jsonify(error="数字人回答生成失败，可继续阅读文字。"), 502

@bp.post("/api/avatar/segments")
def avatar_segments():
    text = text_field(json_object(), "text", 2000, "语音文本")
    if not config.VOXCPM2_API_URL or not config.AVATAR_RENDER_COMMAND:
        return jsonify(error="数字人回答服务尚未配置。"), 503
    sentences = [part.strip() for part in re.findall(r"[^。！？；\n]+[。！？；]*", text) if part.strip()]
    if not sentences:
        return jsonify(error="没有可播报的句子。"), 400
    request_id = str(uuid4())

    @stream_with_context
    def events():
        offset = 0
        try:
            yield json.dumps({"type":"start", "request_id":request_id}) + "\n"
            for index, sentence in enumerate(sentences):
                result = render_reply(sentence, frames_only=True)
                yield json.dumps({"type":"segment", "request_id":request_id, "index":index,
                                  "start_sample":offset, "sample_rate":48000, **result}) + "\n"
                offset += result["samples"]
            yield json.dumps({"type":"done", "request_id":request_id}) + "\n"
        except Exception:
            current_app.logger.exception("Avatar segment generation failed")
            yield json.dumps({"type":"error", "request_id":request_id, "message":"音频或口型生成失败。"}) + "\n"

    return Response(events(), mimetype="application/x-ndjson",
                    headers={"Cache-Control":"no-store", "X-Accel-Buffering":"no"})

@bp.post("/api/speech/pcm")
def speech_pcm():
    text = text_field(json_object(), "text", 2000, "语音文本")
    import wave
    from backend.services.recordings import match
    recorded = match(text)
    if recorded:
        with wave.open(str(recorded[0]), "rb") as source:
            return Response(source.readframes(source.getnframes()), mimetype="application/octet-stream",
                            headers={"X-Sample-Rate": str(source.getframerate())})
    url = os.getenv("VOXCPM2_STREAM_URL", "").rstrip("/")
    if not url:
        return jsonify(error="流式语音服务尚未配置。"), 503
    headers = {"Content-Type": "application/json"}
    if config.VOXCPM2_PROTOCOL == "v1.1" and config.VOICE_API_KEY and url == config.VOXCPM2_API_URL:
        headers["X-API-Key"] = config.VOICE_API_KEY
    request = Request(url + "/v1/audio/stream", data=json.dumps({"input":text}).encode(),
                      headers=headers)
    try:
        upstream = urlopen(request, timeout=45)
    except OSError:
        return jsonify(error="流式语音服务不可用。"), 502

    def chunks():
        with upstream:
            while data := upstream.read1(8192):
                yield data

    response = Response(chunks(), mimetype="application/octet-stream",
                        headers={"X-Sample-Rate":upstream.headers["X-Sample-Rate"],
                                 "Cache-Control":"no-store","X-Accel-Buffering":"no"})
    response.call_on_close(upstream.close)
    return response
