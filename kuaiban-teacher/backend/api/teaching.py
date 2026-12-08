import uuid
from flask import Blueprint, current_app, jsonify
from backend import config
from backend.api.validation import json_object, text_field
from backend.services import teaching
from backend.services.assets import ACTIONS

bp = Blueprint("teaching", __name__)

@bp.post("/api/teaching/ask")
def ask():
    data = json_object()
    question = text_field(data, "question", 500, "问题")
    audience = data.get("audience", "general")
    if not isinstance(audience, str) or audience not in teaching.AUDIENCES:
        raise ValueError("受众模式无效")
    history = data.get("history", [])
    if not isinstance(history, list) or len(history) > 5 or any(not isinstance(item, str) or len(item) > 500 for item in history):
        raise ValueError("追问上下文最多包含 5 条问题，每条不超过 500 字")
    conversation_id = data.get("conversation_id")
    if conversation_id is not None and (not isinstance(conversation_id, str) or len(conversation_id) > 100):
        raise ValueError("会话编号无效")
    try:
        result = teaching.answer(question, audience, config.KNOWLEDGE_API_URL, history=history)
    except Exception:
        current_app.logger.warning("Knowledge request failed")
        return jsonify(error="知识库暂时不可用，请稍后重试。"), 502
    known_actions = {action["id"] for action in ACTIONS}
    result["action_ids"] = [item for item in result.get("action_ids", []) if isinstance(item,str) and item in known_actions]
    return jsonify(**result, audience=audience, question=question, message_id=str(uuid.uuid4()), conversation_id=conversation_id or str(uuid.uuid4()))
