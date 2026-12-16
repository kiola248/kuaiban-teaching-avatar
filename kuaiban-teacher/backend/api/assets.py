from flask import Blueprint, jsonify, send_file, send_from_directory
from backend import config
from backend.services.assets import ACTIONS, MEDIA

bp = Blueprint("assets", __name__)

@bp.get("/api/actions")
def actions():
    return jsonify(actions=ACTIONS)

@bp.get("/api/avatar/manifest")
def avatar():
    return jsonify(renderer="video", gaussian={"enabled":False, "manifest_url":config.GAUSSIAN_MANIFEST_URL or None,"status":"adapter_required"}, capabilities=["demonstration","pause","replay"],face_driver={"status":"not_connected","time_unit":"seconds"})

@bp.get("/media/<name>")
def media(name):
    if name not in MEDIA:
        return jsonify(error="资源不存在"),404
    path = config.MEDIA_ROOT / MEDIA[name]
    if not path.is_file():
        return jsonify(error="本地媒体文件缺失"),404
    return send_file(path, conditional=True)

@bp.get("/media/speech/<name>")
def speech_file(name):
    return send_from_directory(config.ROOT / "runtime/speech", name, conditional=True)

@bp.get("/media/avatar-replies/<uuid:reply_id>/<name>")
def avatar_reply_file(reply_id, name):
    if name not in {"audio.wav", "reply.mp4", "frames.json"}:
        return jsonify(error="资源不存在"), 404
    return send_from_directory(config.ROOT / "runtime/avatar-replies" / str(reply_id), name, conditional=True)

@bp.get("/media/face-preview/<name>")
def face_preview_file(name):
    if name not in {"audio.wav", "frames.json"}:
        return jsonify(error="资源不存在"), 404
    return send_from_directory(config.ROOT / "runtime/face-preview", name, conditional=True)

@bp.get("/api/speech/recordings")
def list_recordings():
    from backend.services.recordings import recordings
    return jsonify([item for _, _, item in recordings()])


@bp.get("/media/recordings/<name>.wav")
def recording(name):
    from backend.services.recordings import recordings
    for key, path, _ in recordings():
        if key == name:
            return send_file(path, mimetype="audio/wav", conditional=True)
    return jsonify(error="Recording not found"), 404
