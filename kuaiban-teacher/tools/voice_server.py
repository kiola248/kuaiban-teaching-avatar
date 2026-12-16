"""Loopback VoxCPM2 service for the classroom's fixed reference voice."""
import argparse
from io import BytesIO
from pathlib import Path
from threading import Lock

import numpy as np
import soundfile as sf
from flask import Flask, Response, jsonify, request, send_file
from voxcpm import VoxCPM


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--model", default="openbmb/VoxCPM2")
    parser.add_argument("--port", type=int, default=8420)
    args = parser.parse_args()
    reference = args.reference.resolve(strict=True)
    model = VoxCPM.from_pretrained(args.model, load_denoiser=False, optimize=False, device="cuda")
    app = Flask(__name__)
    lock = Lock()

    @app.get("/health")
    def health():
        return jsonify(ok=True, model=args.model, sample_rate=model.tts_model.sample_rate)

    @app.post("/v1/audio/speech")
    def speech():
        body = request.get_json(silent=True)
        text = body.get("input") if isinstance(body, dict) else None
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 2000:
            return jsonify(error="input must contain 1–2000 characters"), 400
        if not lock.acquire(blocking=False):
            return jsonify(error="Voice service is busy"), 429
        try:
            samples = np.asarray(model.generate(
                text=text.strip(), reference_wav_path=str(reference),
                cfg_value=2.0, inference_timesteps=10,
            ))
            if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all():
                raise ValueError("Invalid model audio")
            wav = BytesIO()
            sf.write(wav, samples, model.tts_model.sample_rate, format="WAV", subtype="PCM_16")
            wav.seek(0)
            return send_file(wav, mimetype="audio/wav")
        finally:
            lock.release()

    @app.post("/v1/audio/stream")
    def stream():
        body = request.get_json(silent=True)
        text = body.get("input") if isinstance(body, dict) else None
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 2000:
            return jsonify(error="Invalid input"), 400

        def chunks():
            with lock:
                for chunk in model.generate_streaming(
                    text=text.strip(), reference_wav_path=str(reference),
                    cfg_value=2.0, inference_timesteps=10,
                ):
                    samples = np.asarray(chunk)
                    if samples.ndim != 1 or not np.isfinite(samples).all():
                        raise ValueError("Invalid PCM chunk")
                    yield np.clip(samples * 32768, -32768, 32767).astype("<i2").tobytes()

        return Response(chunks(), mimetype="application/octet-stream",
                        headers={"X-Sample-Rate":str(model.tts_model.sample_rate),
                                 "Cache-Control":"no-store","X-Accel-Buffering":"no"})

    app.run(host="127.0.0.1", port=args.port, threaded=True)


if __name__ == "__main__":
    main()
