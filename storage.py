import json
from pathlib import Path
from .models import Character

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CUSTOM_FILE = DATA_DIR / "custom_characters.json"
SAVE_FILE = DATA_DIR / "last_save.json"

def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default

def load_custom_characters():
    return [Character.from_dict(x) for x in _read(CUSTOM_FILE, [])]

def save_custom_characters(characters):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CUSTOM_FILE.write_text(json.dumps([c.to_dict() for c in characters], ensure_ascii=False, indent=2), encoding="utf-8")

def save_game(state):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SAVE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

def load_game():
    return _read(SAVE_FILE, None)
