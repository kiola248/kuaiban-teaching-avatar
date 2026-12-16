"""Export timestamped ARTalk frames and their original audio for browser playback."""
import argparse
import ast
import json
import math
from pathlib import Path
import shutil
import struct
import wave
from zipfile import ZipFile


def read_rows(archive, name, dtype, width):
    content = archive.read(name + ".npy")
    if content[:8] != b"\x93NUMPY\x01\x00":
        raise ValueError("Expected NPY version 1")
    offset = 10 + struct.unpack_from("<H", content, 8)[0]
    header = ast.literal_eval(content[10:offset].decode("ascii").strip())
    shape = header["shape"]
    expected = (shape[0], width) if width > 1 else (shape[0],)
    if header["descr"] not in dtype or header["fortran_order"] or shape != expected:
        raise ValueError(f"Unexpected layout for {name}")
    rows = list(struct.iter_unpack("<" + {"<f4": "f", "<f8": "d"}[header["descr"]] * width, content[offset:]))
    if len(rows) != shape[0]:
        raise ValueError(f"Unexpected frame count for {name}")
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audio = args.source / "audio.wav"
    with wave.open(str(audio)) as source:
        duration = source.getnframes() / source.getframerate()
    with ZipFile(args.source / "face_motion.npz") as archive:
        times = read_rows(archive, "time_seconds", ("<f8",), 1)
        jaws = read_rows(archive, "jaw_pose", ("<f4",), 3)
        expressions = read_rows(archive, "expr", ("<f4", "<f8"), 100)
    if len(times) != math.ceil(duration * 25 - 1e-9):
        raise ValueError("Face frames and audio duration disagree")
    frames = []
    for index, ((time,), jaw, expression) in enumerate(zip(times, jaws, expressions, strict=True)):
        if not math.isclose(time, index / 25, abs_tol=1e-8):
            raise ValueError("Invalid frame timestamp")
        weights = {"jaw_x": jaw[0]}
        weights.update({f"expr_{i}": value for i, value in enumerate(expression)})
        frames.append({"time": time, "weights": weights})
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "frames.json").write_text(json.dumps({"fps": 25, "frames": frames}, allow_nan=False), encoding="utf-8")
    shutil.copy2(audio, args.output / "audio.wav")
    print(f"{len(frames)} frames, {duration:.2f}s")


if __name__ == "__main__":
    main()
