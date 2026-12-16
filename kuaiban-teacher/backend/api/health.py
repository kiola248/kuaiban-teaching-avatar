from flask import Blueprint, jsonify
from backend import config
from backend.adapters.knowledge import local_status
from backend.services.assets import available_media

bp = Blueprint("health", __name__)

@bp.get("/api/health")
def health():
    try:
        knowledge_status = {"transport":"remote"} if config.KNOWLEDGE_API_URL else {"transport":"local", **local_status()}
    except Exception:
        return jsonify(ok=False, error="项目知识库未就绪，请检查知识库目录。", media_available=available_media()),503
    return jsonify(ok=True, knowledge="knowledge", knowledge_status=knowledge_status,
        speech="voxcpm2" if config.VOXCPM2_API_URL else "browser",
        offline=config.OFFLINE, avatar_reply=config.OFFLINE or bool(config.VOXCPM2_API_URL and config.AVATAR_RENDER_COMMAND),
        gaussian={"enabled":False,"manifest_url":config.GAUSSIAN_MANIFEST_URL or None},
        media_available=available_media())
