"""Loopback relay to the VoxCPM2 process in the ty1 container."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4

from flask import Flask, Response, jsonify, request

from tools.ty1_render import CONTAINER, REMOTE, run_transfer

app = Flask(__name__)
REMOTE_SCRIPT = """import sys
from pathlib import Path
from urllib.request import Request, urlopen
job = Path(sys.argv[1])
req = Request('http://127.0.0.1:8420/v1/audio/speech',
              data=(job / 'request.json').read_bytes(),
              headers={'Content-Type': 'application/json'})
with urlopen(req, timeout=100) as response:
    (job / 'audio.wav').write_bytes(response.read())
"""


@app.post("/v1/audio/speech")
def speech():
    body = request.get_json(silent=True)
    text = body.get("input") if isinstance(body, dict) else None
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 2000:
        return jsonify(error="input must contain 1–2000 characters"), 400
    try:
        return Response(synthesize_ty1(text), mimetype="audio/wav")
    except (subprocess.SubprocessError, OSError):
        return jsonify(error="Voice relay unavailable"), 502


def synthesize_ty1(text):
    job_id = uuid4()
    remote_dir = f"{REMOTE}/phase1_voice/requests/{job_id}"
    container_dir = f"{CONTAINER}/phase1_voice/requests/{job_id}"
    default = Path(os.environ["LOCALAPPDATA"]) / "Programs/WinSCP/WinSCP.com"
    with TemporaryDirectory() as temporary:
        directory = Path(temporary)
        payload = directory / "request.json"
        payload.write_text(json.dumps({"input": text}), encoding="utf-8")
        runner = directory / "request_voice.py"
        runner.write_text(REMOTE_SCRIPT, encoding="utf-8")
        audio = directory / "audio.wav"
        commands = directory / "request.txt"
        run_transfer(commands, [
            "option batch abort", "option confirm off",
            "open node4 -timeout=150 -rawsettings SendBuf=0",
            f"call mkdir -p {remote_dir}",
            f'put "{payload}" "{remote_dir}/request.json"',
            f'put "{runner}" "{remote_dir}/request_voice.py"',
            f"call docker exec lahm-gpu-priv-test {CONTAINER}/phase1_voice/venv/bin/python "
            f"{container_dir}/request_voice.py {container_dir}",
            f'get "{remote_dir}/audio.wav" "{audio}"',
            "exit", "",
        ], timeout=170)
        return audio.read_bytes()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8421, threaded=True)
