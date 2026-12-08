"""Teaching orchestrator: real knowledge is always the factual provider."""
from backend.adapters.knowledge import ask_local, ask_remote
AUDIENCES = {"child", "general", "professional"}

def answer(question, audience, remote_url="", history=None):
    if remote_url:
        return ask_remote(remote_url, question, audience, history=history)
    return ask_local(question, audience, history=history)
