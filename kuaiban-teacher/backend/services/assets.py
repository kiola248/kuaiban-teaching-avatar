"""Versioned catalog shared by action discovery and media delivery."""
import json
from backend import config

CATALOG = json.loads((config.ROOT / "assets/manifests/actions.json").read_text(encoding="utf-8"))
MEDIA = CATALOG["media"]
ACTIONS = CATALOG["actions"]

def available_media():
    return {name: (config.MEDIA_ROOT / filename).is_file() for name, filename in MEDIA.items()}
