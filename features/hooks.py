"""Hooks — run shell commands automatically before/after agent actions."""
import json
import subprocess
import threading
from typing import List, Optional
from pathlib import Path
from models import Hook
from config import settings


class HookService:
    def __init__(self):
        self._hooks: dict[str, Hook] = {}
        self._lock = threading.Lock()
        self._data_file = Path(settings.data_dir) / "hooks.json"
        self._data_file.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self):
        if self._data_file.exists():
            try:
                with open(self._data_file) as f:
                    for item in json.load(f):
                        h = Hook(**item)
                        self._hooks[h.id] = h
            except Exception:
                pass

    def _save(self):
        with open(self._data_file, "w") as f:
            json.dump([h.model_dump() for h in self._hooks.values()], f, default=str)

    def add(self, hook: Hook) -> Hook:
        with self._lock:
            self._hooks[hook.id] = hook
            self._save()
        return hook

    def remove(self, hook_id: str) -> bool:
        with self._lock:
            if hook_id in self._hooks:
                del self._hooks[hook_id]
                self._save()
                return True
            return False

    def list(self) -> List[Hook]:
        return list(self._hooks.values())

    def fire(self, trigger: str, context: dict = None) -> List[dict]:
        """Run all hooks matching the trigger. Returns results."""
        results = []
        for hook in self._hooks.values():
            if not hook.enabled or hook.trigger != trigger:
                continue
            try:
                cmd = hook.command
                # Simple context substitution
                if context:
                    for k, v in context.items():
                        cmd = cmd.replace(f"{{{k}}}", str(v))
                proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
                results.append({
                    "hook": hook.name,
                    "trigger": trigger,
                    "exit_code": proc.returncode,
                    "stdout": proc.stdout[:500],
                    "stderr": proc.stderr[:200],
                })
            except Exception as e:
                results.append({"hook": hook.name, "trigger": trigger, "error": str(e)})
        return results
