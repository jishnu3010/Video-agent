import json
import hashlib
from pathlib import Path
from config.settings import CACHE_DIR

def _get_hash(prompt: str, mode: str, language: str) -> str:
    """Generate MD5 hash for the combination of prompt, mode, and language."""
    hash_input = f"{prompt.strip().lower()}_{mode.strip().lower()}_{language.strip().lower()}"
    return hashlib.md5(hash_input.encode("utf-8")).hexdigest()

def get_cached_script(prompt: str, mode: str, language: str) -> dict:
    """Retrieve script from cache if exists."""
    script_hash = _get_hash(prompt, mode, language)
    cache_file = CACHE_DIR / f"script_{script_hash}.json"
    if cache_file.exists():
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error reading cache file {cache_file}: {e}")
    return None

def set_cached_script(prompt: str, mode: str, language: str, script_data: dict):
    """Write script data to cache."""
    script_hash = _get_hash(prompt, mode, language)
    cache_file = CACHE_DIR / f"script_{script_hash}.json"
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(script_data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error writing to cache file {cache_file}: {e}")
