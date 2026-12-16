"""Exercise the actual knowledge, TTS and ty1 route and save its result."""
import json
from pathlib import Path
import time

from backend.app import app

QUESTION = "快板有哪些基本动作？"


def main():
    started = time.monotonic()
    with app.test_client() as client:
        knowledge = client.post("/api/teaching/ask", json={"question": QUESTION, "audience": "child"})
        if knowledge.status_code != 200 or not knowledge.json["sources"]:
            raise SystemExit(f"Knowledge API returned {knowledge.status_code} without approved sources")
        answer = knowledge.json["answer"]
        print(f"Knowledge ready in {time.monotonic() - started:.2f}s", flush=True)
        reply = client.post("/api/avatar/reply", json={"text": answer})
        if reply.status_code != 200:
            raise SystemExit(f"Avatar API returned {reply.status_code}: {reply.get_json()}")
        result = dict(reply.json, question=QUESTION, knowledge=knowledge.json,
                      total_seconds=round(time.monotonic() - started, 2))
        job = Path("runtime/avatar-replies") / result["request_id"]
        (job / "acceptance.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
