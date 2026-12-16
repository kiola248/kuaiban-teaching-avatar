import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", str(WORKSPACE / "课程汇报_阶段进展_20261116" / "素材")))
KNOWLEDGE_API_URL = ""
OFFLINE = os.getenv("CLASSROOM_OFFLINE") == "1"
VOXCPM2_API_URL = os.getenv("VOXCPM2_API_URL", "").rstrip("/")
REFERENCE_AUDIO = os.getenv("VOXCPM2_REFERENCE_AUDIO_PATH", "")
GAUSSIAN_MANIFEST_URL = os.getenv("GAUSSIAN_MANIFEST_URL", "")

KNOWLEDGE_ROOT = Path(os.getenv("KNOWLEDGE_ROOT", str(WORKSPACE / "知识库问答" / "案例实践二_知识库问答_C部分" / "案例实践二_知识库问答_C部分")))
KNOWLEDGE_USE_MODEL = False
VOXCPM2_VOICE = os.getenv("VOXCPM2_VOICE", "")
AVATAR_RENDER_COMMAND = os.getenv("AVATAR_RENDER_COMMAND", "")

VOXCPM2_PROTOCOL = os.getenv("VOXCPM2_PROTOCOL", "openai")
VOICE_API_KEY = os.getenv("VOICE_API_KEY", "").strip()
