"""Team knowledge base — store coding standards, patterns, decisions."""
import json
import threading
from typing import List, Optional
from pathlib import Path
from models import KnowledgeEntry
from config import settings


class KnowledgeBase:
    def __init__(self):
        self._entries: dict[str, KnowledgeEntry] = {}
        self._lock = threading.Lock()
        self._data_file = Path(settings.data_dir) / "knowledge_base.json"
        self._data_file.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self):
        if self._data_file.exists():
            try:
                with open(self._data_file) as f:
                    for item in json.load(f):
                        e = KnowledgeEntry(**item)
                        self._entries[e.id] = e
            except Exception:
                pass

    def _save(self):
        with open(self._data_file, "w") as f:
            json.dump([e.model_dump() for e in self._entries.values()], f, default=str)

    def add(self, entry: KnowledgeEntry) -> KnowledgeEntry:
        with self._lock:
            self._entries[entry.id] = entry
            self._save()
        return entry

    def remove(self, entry_id: str) -> bool:
        with self._lock:
            if entry_id in self._entries:
                del self._entries[entry_id]
                self._save()
                return True
            return False

    def list(self, category: Optional[str] = None, tag: Optional[str] = None) -> List[KnowledgeEntry]:
        entries = list(self._entries.values())
        if category:
            entries = [e for e in entries if e.category == category]
        if tag:
            entries = [e for e in entries if tag in e.tags]
        return sorted(entries, key=lambda e: e.created_at, reverse=True)

    def search(self, query: str) -> List[KnowledgeEntry]:
        q = query.lower()
        return [
            e for e in self._entries.values()
            if q in e.title.lower() or q in e.content.lower() or any(q in t for t in e.tags)
        ]

    def to_context(self) -> str:
        """Format knowledge base as context string for agents."""
        if not self._entries:
            return ""
        lines = ["# Team Knowledge Base\n"]
        for e in self._entries.values():
            lines.append(f"## {e.title} ({e.category})\n{e.content}\n")
        return "\n".join(lines)
