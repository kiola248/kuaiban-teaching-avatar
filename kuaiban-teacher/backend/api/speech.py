from flask import Blueprint, current_app, jsonify
from backend.api.validation import json_object, text_field
from backend.services.speech import generate_speech

bp = Blueprint("speech", __name__)

@bp.post("/api/speech/synthesize")
def speech():
    text = text_field(json_object(), "text", 2000, "语音文本")
    try:
        return jsonify(**generate_speech(text))
    except Exception:
        current_app.logger.warning("Speech generation failed")
        return jsonify(error="角色语音生成失败，可使用普通朗读。"), 502
