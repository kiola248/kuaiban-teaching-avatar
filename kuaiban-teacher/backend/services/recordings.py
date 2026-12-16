from backend import config


def recordings():
    root = config.ROOT / "runtime/voice-package/v1.1"
    for key, folder, label in [
        ("intro", "01_short", "课堂开场"),
        ("practice", "02_pronunciation", "发音练习"),
        ("example", "03_knowledge_answer", "王派快板 · 资料试读"),
        ("preview", "", "单音色试听"),
    ]:
        directory = root / "samples" / folder
        audio = directory / "audio.wav" if folder else root / "试听_单音色实测.wav"
        if not audio.is_file():
            continue
        def read(name):
            path = directory / name
            return path.read_text(encoding="utf-8-sig").strip() if path.is_file() else ""
        yield key, audio, dict(label=label, audio_url=f"/media/recordings/{key}.wav",
                               text=read("text_raw.txt"), question=read("question.txt"),
                               spoken=read("answer_spoken.txt"))


def match(text):
    for _, path, item in recordings():
        if text.strip() and text.strip() in (item["text"], item["spoken"]):
            return path, item
    return None
