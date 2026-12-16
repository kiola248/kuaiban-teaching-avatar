"""Start a separate loopback classroom with the existing node4 pipeline."""
import os
import sys
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
winscp = Path(os.getenv("WINSCP_COM", Path.home()/"AppData/Local/Programs/WinSCP/WinSCP.com"))
ffmpeg = next(root.parent.glob("ffmpeg*/bin/ffmpeg.exe"), None) or shutil.which("ffmpeg")
if not winscp.is_file() or not ffmpeg:
    raise SystemExit("WinSCP or FFmpeg missing")
site = root/"runtime/node4-site.txt"
if site.is_file():
    os.environ.setdefault("TY1_WINSCP_SITE_FILE", str(site))
os.environ.update(WINSCP_COM=str(winscp), FFMPEG=str(ffmpeg),
    VOXCPM2_API_URL="ty1://node4", VOXCPM2_STREAM_URL="", KNOWLEDGE_USE_MODEL="0",
    AVATAR_RENDER_COMMAND=json.dumps([sys.executable,str(root/"tools/ty1_render.py")]))
from backend.app import app

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=8788,threaded=True,debug=False)
