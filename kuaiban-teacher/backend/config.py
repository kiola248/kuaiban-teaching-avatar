import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", str(ROOT / "assets" / "media")))
KNOWLEDGE_API_URL = os.getenv("KNOWLEDGE_API_URL", "").rstrip("/")
VOXCPM2_API_URL = os.getenv("VOXCPM2_API_URL", "").rstrip("/")
REFERENCE_AUDIO = os.getenv("VOXCPM2_REFERENCE_AUDIO_PATH", "")
GAUSSIAN_MANIFEST_URL = os.getenv("GAUSSIAN_MANIFEST_URL", "")

KNOWLEDGE_ROOT = Path(os.getenv("KNOWLEDGE_ROOT", str(WORKSPACE / "知识库问答" / "案例实践二_知识库问答_C部分" / "案例实践二_知识库问答_C部分")))
KNOWLEDGE_USE_MODEL = os.getenv("KNOWLEDGE_USE_MODEL", "1").lower() in {"1", "true", "yes"}
