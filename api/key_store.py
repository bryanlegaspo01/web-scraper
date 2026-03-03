import json
import hashlib
import secrets
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List

KEYS_FILE = Path("api_keys.json")


def _load_keys() -> List[Dict[str, Any]]:
    if not KEYS_FILE.exists():
        return []
    with open(KEYS_FILE, "r") as f:
        return json.load(f)


def _save_keys(keys: List[Dict[str, Any]]) -> None:
    with open(KEYS_FILE, "w") as f:
        json.dump(keys, f, indent=2)


def _hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def generate_api_key(name: str, owner: str) -> str:
    raw_key = secrets.token_urlsafe(32)
    key_hash = _hash_key(raw_key)

    keys = _load_keys()

    keys.append(
        {
            "key_hash": key_hash,
            "name": name,
            "owner": owner,
            "created_at": datetime.utcnow().isoformat(),
            "active": True,
        }
    )

    _save_keys(keys)

    return raw_key


def revoke_api_key(raw_key: str) -> bool:
    key_hash = _hash_key(raw_key)
    keys = _load_keys()

    updated = False
    for key in keys:
        if key["key_hash"] == key_hash:
            key["active"] = False
            updated = True

    if updated:
        _save_keys(keys)

    return updated


def get_key_context(raw_key: str) -> Optional[Dict[str, Any]]:
    key_hash = _hash_key(raw_key)
    keys = _load_keys()

    for key in keys:
        if key["key_hash"] == key_hash and key["active"]:
            return key

    return None
