"""Session memory, project memory, and persistent task store."""
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
from config import settings


class SessionMemory:
    """In-memory conversation history for a single agent session."""

    MAX_MESSAGES = 40  # compress when conversation exceeds this

    def __init__(self, task_id: str):
        self.task_id = task_id
        self.messages: List[Dict] = []
        self.created_at = datetime.utcnow()
        self.metadata: Dict = {}

    def add_user(self, content: str):
        self.messages.append({"role": "user", "content": content})
        self._maybe_compress()

    def add_assistant(self, content):
        self.messages.append({"role": "assistant", "content": content})

    def add_tool_result(self, tool_use_id: str, result: str):
        self.messages.append({
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": tool_use_id, "content": result}]
        })

    def _maybe_compress(self):
        """Compress old messages when conversation grows too long."""
        if len(self.messages) <= self.MAX_MESSAGES:
            return
        # Keep first 2 messages (original task) and last 20 messages (recent context)
        keep_tail = 20
        head = self.messages[:2]
        tail = self.messages[-keep_tail:]
        dropped = len(self.messages) - 2 - keep_tail
        summary_msg = {
            "role": "user",
            "content": f"[CONTEXT COMPRESSED: {dropped} earlier messages omitted to save context. "
                       f"Continue with the current task based on recent context above.]"
        }
        self.messages = head + [summary_msg] + tail

    @property
    def message_count(self) -> int:
        return len(self.messages)


class ProjectMemory:
    """Persistent memory stored in CORTEX.md — coding standards, patterns, decisions."""

    def __init__(self, repo_path: Optional[str] = None):
        self.repo_path = repo_path or os.getcwd()
        self.memory_file = os.path.join(self.repo_path, "CORTEX.md")

    def read(self) -> str:
        if os.path.exists(self.memory_file):
            with open(self.memory_file, "r", encoding="utf-8") as f:
                return f.read()
        return ""

    def write(self, content: str):
        with open(self.memory_file, "w", encoding="utf-8") as f:
            f.write(content)

    def append(self, section: str, content: str):
        existing = self.read()
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M")
        new_content = f"{existing}\n\n## {section} ({timestamp})\n{content}"
        self.write(new_content)

    def system_prompt(self) -> str:
        memory = self.read()
        if memory:
            return f"\n\n# Project Memory (CORTEX.md)\n{memory[:3000]}"
        return ""


class TaskStore:
    """Stores active and completed agent tasks to disk with automatic cleanup."""

    MAX_TASKS_IN_MEMORY = 200
    TASK_TTL_DAYS = 7

    def __init__(self):
        self.data_dir = Path(settings.data_dir) / "tasks"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, dict] = {}

    def save(self, task_id: str, data: dict):
        self._cache[task_id] = data
        path = self.data_dir / f"{task_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, default=str)

        # Prune cache if too large
        if len(self._cache) > self.MAX_TASKS_IN_MEMORY:
            oldest_keys = list(self._cache.keys())[:50]
            for k in oldest_keys:
                self._cache.pop(k, None)

    def load(self, task_id: str) -> Optional[dict]:
        if task_id in self._cache:
            return self._cache[task_id]
        path = self.data_dir / f"{task_id}.json"
        if path.exists():
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                self._cache[task_id] = data
                return data
            except Exception:
                return None
        return None

    def list_all(self) -> List[dict]:
        tasks = []
        for f in sorted(self.data_dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
            try:
                with open(f, encoding="utf-8") as fp:
                    tasks.append(json.load(fp))
            except Exception:
                pass
        return tasks[:50]

    def cleanup_old_tasks(self, days: int = None) -> int:
        """Remove tasks older than TTL. Returns number of files removed."""
        ttl = days or self.TASK_TTL_DAYS
        cutoff = datetime.utcnow() - timedelta(days=ttl)
        removed = 0
        for f in self.data_dir.glob("*.json"):
            try:
                mtime = datetime.utcfromtimestamp(f.stat().st_mtime)
                if mtime < cutoff:
                    f.unlink()
                    self._cache.pop(f.stem, None)
                    removed += 1
            except Exception:
                pass
        return removed

    def stats(self) -> dict:
        all_tasks = self.list_all()
        statuses = {}
        for t in all_tasks:
            s = t.get("status", "unknown")
            statuses[s] = statuses.get(s, 0) + 1
        return {
            "total": len(all_tasks),
            "by_status": statuses,
            "cached": len(self._cache),
        }
