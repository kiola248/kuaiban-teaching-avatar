"""Use the existing project knowledge engine, or an explicitly configured HTTP service."""
import importlib
import json
import sys
import threading
from functools import lru_cache
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from backend import config

_LOCK = threading.RLock()
_index_stamp = None
MODE_SETTINGS = {
    "child": {"expertise":"accessible", "tone":"warm"},
    "general": {"expertise":"standard", "tone":"warm"},
    "professional": {"expertise":"expert", "tone":"scholarly"},
}

@lru_cache(maxsize=1)
def local_modules():
    source_dir = config.KNOWLEDGE_ROOT / "src"
    if not (source_dir / "kuaiban_core.py").is_file():
        raise RuntimeError("未找到项目知识库，请配置 KNOWLEDGE_ROOT")
    sys.path.insert(0, str(source_dir))
    core = importlib.import_module("kuaiban_core")
    client_module = importlib.import_module("deepseek_client")
    # Rebuild only the integration's cache; never overwrite C-module index files.
    core.INDEX_PATH = config.ROOT / "runtime/knowledge/index.json"
    return core, client_module

def local_status():
    with _LOCK:
        core, client_module = local_modules()
        items = core.load_knowledge()
        return {
            "approved":sum(item.get("source_status") == "approved" for item in items),
            "pending":sum(item.get("source_status") == "pending" for item in items),
            "retrieval":"bm25", "tokenizer":core.tokenizer_mode(),
            "model_available":config.KNOWLEDGE_USE_MODEL and client_module.DeepSeekClient(core.load_config()).available(),
        }

def normalize_source(source):
    url = str(source.get("url") or "")
    if urlparse(url).scheme not in ("https", "http"):
        url = ""
    return {
        "entry_id":str(source.get("entry_id") or source.get("id") or ""),
        "title":str(source.get("title") or "知识条目"),
        "locator":str(source.get("locator") or source.get("timecode") or source.get("section") or ""),
        "source_title":str(source.get("source_title") or ""),
        "source_type":str(source.get("source_type") or ""),
        "author":str(source.get("author") or ""),
        "source_status":str(source.get("source_status") or ""),
        "reviewed_at":str(source.get("reviewed_at") or ""),
        "excerpt":str(source.get("excerpt") or ""),
        "url":url,
    }

def source_for_hit(hit):
    item = hit["item"]
    origin = item.get("source") or {}
    return normalize_source({
        "id":item["id"], "title":item["title"],
        "source_title":origin.get("title"), "source_type":origin.get("type"),
        "author":origin.get("author"), "url":origin.get("url"),
        "timecode":origin.get("timecode"), "source_status":item["source_status"],
        "reviewed_at":item.get("last_reviewed"), "excerpt":item.get("content"),
    })

def ask_local(question, audience, history=None):
    global _index_stamp
    # Only shared index access is serialized. Slow model I/O must not hold this lock.
    with _LOCK:
        core, client_module = local_modules()
        stamp = (core.KB_PATH.stat().st_mtime_ns, core.tokenizer_mode())
        if stamp != _index_stamp:
            core.save_index()
            _index_stamp = stamp
        client = client_module.DeepSeekClient(core.load_config())
        result = core.ask(question, scenario="education", audience=audience,
                          **MODE_SETTINGS[audience], generator=None, dense=False, history=history)
        hits = [hit for hit in result["hits"] if hit["item"].get("source_status") == "approved"]
    boundary = not hits
    text = ""
    mode = "extractive"
    notice = ""
    if hits and config.KNOWLEDGE_USE_MODEL and client.available():
        try:
            generated, _usage = client.chat(result["messages"])
            text = core.strip_followup(generated).strip()
            if text:
                mode = "model"
        except Exception:
            notice = "模型暂时不可用，当前按已审核资料摘录。"
    if mode == "extractive":
        text = core.strip_followup(core.fallback_answer(hits, audience)).replace(core.DEMO_NOTE, "").strip()
        hits = hits[:2]
    return {
        "answer":text, "sources":[source_for_hit(hit) for hit in hits],
        "action_ids":result.get("action_ids") or [], "provider":"knowledge", "mode":mode,
        "boundary":boundary, "inherited":bool(result.get("inherited")), "notice":notice,
    }

def ask_remote(base_url, question, audience, history=None):
    body = {"message":question,"audience":audience,"scenario":"education", **MODE_SETTINGS[audience], "use_model":config.KNOWLEDGE_USE_MODEL, "history":history or []}
    req = Request(base_url+"/api/ask",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=75) as response:
        data = json.load(response)
    if not isinstance(data,dict) or not isinstance(data.get("answer"),str):
        raise ValueError("知识库返回格式不正确")
    return {"answer":data["answer"],"sources":[normalize_source(s) for s in data.get("sources",[]) if isinstance(s,dict)],
            "action_ids":data.get("action_ids") or [],"provider":"knowledge", "mode":data.get("mode","extractive"),
            "boundary":bool(data.get("boundary",False)),"inherited":bool(data.get("inherited",False)),"notice":""}
