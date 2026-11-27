import json
import re
import urllib.request
import urllib.error
from pathlib import Path
from .models import Character

BASE_URL = "https://genshin.jmp.blue"
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PORTRAIT_DIR = DATA_DIR / "portraits"
CATALOG_FILE = DATA_DIR / "catalog_cache.json"

def _request_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "ChroniclesRPG/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def _slug(value):
    return re.sub(r"[^a-z0-9-]", "", str(value).lower().replace(" ", "-"))

def _safe_text(value, fallback="Unknown"):
    if isinstance(value, (str, int, float)):
        return str(value)
    return fallback

def _rarity(data):
    value = data.get("rarity", 4)
    try:
        return max(1, min(5, int(value)))
    except (TypeError, ValueError):
        return 4

def _portrait(slug):
    PORTRAIT_DIR.mkdir(parents=True, exist_ok=True)
    # The API's card endpoint returns the image; keep its original bytes.
    for ext in (".png", ".webp", ".jpg", ".jpeg"):
        candidate = PORTRAIT_DIR / f"{slug}{ext}"
        if candidate.exists() and candidate.stat().st_size:
            return str(candidate)
    url = f"{BASE_URL}/characters/{slug}/card"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ChroniclesRPG/1.0"})
        with urllib.request.urlopen(req, timeout=15) as response:
            content_type = response.headers.get("Content-Type", "").lower()
            suffix = ".webp" if "webp" in content_type else ".jpg" if "jpeg" in content_type else ".png"
            path = PORTRAIT_DIR / f"{slug}{suffix}"
            path.write_bytes(response.read())
            return str(path)
    except Exception:
        return ""

def _to_character(slug, data):
    name = _safe_text(data.get("name"), slug.replace("-", " ").title())
    return Character(
        id=slug,
        name=name,
        element=_safe_text(data.get("vision") or data.get("element")),
        weapon=_safe_text(data.get("weapon")),
        nation=_safe_text(data.get("nation")),
        rarity=_rarity(data),
        description=_safe_text(data.get("description"), ""),
        portrait="",
        custom=False
    )

def fetch_catalog():
    """Fetch the complete character dataset and cache JSON locally."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        raw = _request_json(f"{BASE_URL}/characters/all?lang=en")
        if isinstance(raw, dict):
            entries = []
            for slug, data in raw.items():
                if isinstance(data, dict):
                    entries.append(_to_character(_slug(slug), data).to_dict())
        elif isinstance(raw, list):
            entries = []
            for item in raw:
                if isinstance(item, dict):
                    slug = _slug(item.get("id") or item.get("name") or "")
                    entries.append(_to_character(slug, item).to_dict())
        else:
            raise ValueError("Unexpected API response")
        if not entries:
            raise ValueError("The API returned an empty catalog")
        CATALOG_FILE.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
        return [Character.from_dict(x) for x in entries], "Online catalog loaded"
    except Exception as error:
        if CATALOG_FILE.exists():
            try:
                cached = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
                return [Character.from_dict(x) for x in cached], f"Offline cache used ({error})"
            except Exception:
                pass
        # Fallback: list slugs, then request each character separately.
        try:
            slugs = _request_json(f"{BASE_URL}/characters")
            entries = []
            for slug in slugs:
                try:
                    data = _request_json(f"{BASE_URL}/characters/{slug}?lang=en")
                    entries.append(_to_character(slug, data).to_dict())
                except Exception:
                    continue
            if entries:
                CATALOG_FILE.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
                return [Character.from_dict(x) for x in entries], "Catalog loaded using individual API requests"
        except Exception:
            pass
        return [], f"Could not load catalog: {error}"

def ensure_portrait(character):
    if character.custom:
        return character.portrait
    path = _portrait(character.id)
    character.portrait = path
    return path
