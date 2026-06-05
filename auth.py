"""API key store with disk persistence — keys survive server restarts."""
import json
import os
import threading
from pathlib import Path
from fastapi import Header, HTTPException, status, Depends
from typing import Optional, Set
from config import settings
import secrets


TIER_LIMITS = {
    "free":       {"tasks_per_day": 10,  "repos": 1,  "team_agents": 0},
    "pro":        {"tasks_per_day": 500, "repos": 10, "team_agents": 3},
    "team":       {"tasks_per_day": 2000,"repos": 50, "team_agents": 10},
    "enterprise": {"tasks_per_day": -1,  "repos": -1, "team_agents": -1},
}

_KEYS_FILE = Path(settings.data_dir) / "keys.json"


def _load_keys_from_disk() -> dict:
    """Load persisted keys from disk. Returns {key: {tier, label}} dict."""
    if _KEYS_FILE.exists():
        try:
            with open(_KEYS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_keys_to_disk(keys_data: dict):
    """Persist keys to disk."""
    _KEYS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(_KEYS_FILE, "w", encoding="utf-8") as f:
        json.dump(keys_data, f, indent=2)


class APIKeyStore:
    def __init__(self, initial_keys: Set[str]):
        self._lock = threading.Lock()
        # Load persisted keys
        persisted = _load_keys_from_disk()
        self._keys: dict[str, str] = {k: v.get("tier", "free") for k, v in persisted.items()}
        self._labels: dict[str, str] = {k: v.get("label", "") for k, v in persisted.items()}

        # Add initial keys (don't overwrite persisted tier if already present)
        for k in initial_keys:
            k = k.strip()
            if k and k not in self._keys:
                self._keys[k] = "free"
                self._labels[k] = "initial"

        # Persist the merged set
        self._persist()

    def _persist(self):
        data = {
            k: {"tier": self._keys[k], "label": self._labels.get(k, "")}
            for k in self._keys
        }
        try:
            _save_keys_to_disk(data)
        except Exception:
            pass  # Non-fatal — keys still work in memory

    def exists(self, key: str) -> bool:
        return key in self._keys

    def tier(self, key: str) -> str:
        return self._keys.get(key, "free")

    def add(self, key: str, tier: str = "free", label: str = "") -> None:
        with self._lock:
            self._keys[key] = tier
            self._labels[key] = label
            self._persist()

    def revoke(self, key: str) -> None:
        with self._lock:
            self._keys.pop(key, None)
            self._labels.pop(key, None)
            self._persist()

    def generate(self, tier: str = "free", label: str = "") -> str:
        key = "cx-" + secrets.token_urlsafe(32)
        self.add(key, tier, label)
        return key

    def all_keys(self):
        return [
            {"key": k[:8] + "****", "tier": t, "label": self._labels.get(k, "")}
            for k, t in self._keys.items()
        ]

    def count(self) -> int:
        return len(self._keys)


def require_api_key(x_api_key: Optional[str] = Header(None)):
    from main import app
    store: APIKeyStore = app.state.key_store
    if not x_api_key or not store.exists(x_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key. Include X-API-Key header.",
        )
    return x_api_key


def require_admin(x_admin_secret: Optional[str] = Header(None)):
    if x_admin_secret != settings.admin_secret:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )
    return True


def get_tier(api_key: str = Depends(require_api_key)) -> str:
    from main import app
    return app.state.key_store.tier(api_key)
