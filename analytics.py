"""Usage analytics with disk persistence — stats survive server restarts."""
import json
import threading
from collections import defaultdict
from datetime import datetime, date
from pathlib import Path
from typing import Dict

from config import settings

_ANALYTICS_FILE = Path(settings.data_dir) / "analytics.json"
_PERSIST_EVERY = 10  # persist every N records


def _load_from_disk() -> dict:
    if _ANALYTICS_FILE.exists():
        try:
            with open(_ANALYTICS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_to_disk(data: dict):
    _ANALYTICS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(_ANALYTICS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class UsageTracker:
    def __init__(self):
        self._lock = threading.Lock()
        self._ops_since_persist = 0

        saved = _load_from_disk()
        self._total_tasks: int = saved.get("total_tasks", 0)
        self._tasks_by_date: Dict[str, int] = defaultdict(int, saved.get("tasks_by_date", {}))
        self._tokens_total: int = saved.get("tokens_total", 0)
        self._tokens_by_date: Dict[str, int] = defaultdict(int, saved.get("tokens_by_date", {}))
        self._feature_counts: Dict[str, int] = defaultdict(int, saved.get("feature_counts", {}))
        self._success: int = saved.get("success", 0)
        self._failure: int = saved.get("failure", 0)
        self._durations: list = saved.get("durations", [])[-500:]  # keep last 500

    def record(self, feature: str, tokens: int = 0, success: bool = True, duration_seconds: float = 0):
        today = str(date.today())
        with self._lock:
            self._total_tasks += 1
            self._tasks_by_date[today] += 1
            self._tokens_total += tokens
            self._tokens_by_date[today] += tokens
            self._feature_counts[feature] += 1
            if success:
                self._success += 1
            else:
                self._failure += 1
            if duration_seconds > 0:
                self._durations.append(round(duration_seconds, 2))
                if len(self._durations) > 500:
                    self._durations = self._durations[-500:]

            self._ops_since_persist += 1
            if self._ops_since_persist >= _PERSIST_EVERY:
                self._ops_since_persist = 0
                self._persist_unlocked()

    def _persist_unlocked(self):
        try:
            _save_to_disk({
                "total_tasks": self._total_tasks,
                "tasks_by_date": dict(self._tasks_by_date),
                "tokens_total": self._tokens_total,
                "tokens_by_date": dict(self._tokens_by_date),
                "feature_counts": dict(self._feature_counts),
                "success": self._success,
                "failure": self._failure,
                "durations": self._durations[-500:],
            })
        except Exception:
            pass  # Non-fatal

    def persist(self):
        """Force persist to disk (call on shutdown)."""
        with self._lock:
            self._persist_unlocked()

    def stats(self) -> dict:
        today = str(date.today())
        total_ops = self._success + self._failure
        avg_duration = (sum(self._durations) / len(self._durations)) if self._durations else 0
        top_features = dict(sorted(self._feature_counts.items(), key=lambda x: x[1], reverse=True)[:10])

        # Last 7 days breakdown
        last_7 = {}
        for dt, count in sorted(self._tasks_by_date.items(), reverse=True)[:7]:
            last_7[dt] = count

        return {
            "total_tasks": self._total_tasks,
            "tasks_today": self._tasks_by_date.get(today, 0),
            "tokens_used": self._tokens_total,
            "tokens_today": self._tokens_by_date.get(today, 0),
            "top_features": top_features,
            "success_rate": round(self._success / total_ops * 100, 1) if total_ops else 0.0,
            "avg_task_duration_seconds": round(avg_duration, 2),
            "last_7_days": last_7,
        }
