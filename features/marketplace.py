"""Marketplace — publish and discover slash commands, agent templates, hooks."""
import json
import threading
from typing import List, Optional
from pathlib import Path
from models import MarketplaceItem
from config import settings


class Marketplace:
    def __init__(self):
        self._items: dict[str, MarketplaceItem] = {}
        self._lock = threading.Lock()
        self._data_file = Path(settings.data_dir) / "marketplace.json"
        self._data_file.parent.mkdir(parents=True, exist_ok=True)
        self._load()
        self._seed_featured()

    def _load(self):
        if self._data_file.exists():
            try:
                with open(self._data_file) as f:
                    for item in json.load(f):
                        m = MarketplaceItem(**item)
                        self._items[m.id] = m
            except Exception:
                pass

    def _seed_featured(self):
        if self._items:
            return
        featured = [
            MarketplaceItem(name="Django REST Generator", description="Generate full Django REST API from model definitions",
                           type="agent_template", content="Generate a complete Django REST API with serializers, views, URLs, and tests for: {model}", author="cortex-team", price=0.0, downloads=234, tags=["django", "python", "rest"]),
            MarketplaceItem(name="React Component Builder", description="Build React components with TypeScript and tests",
                           type="agent_template", content="Create a React TypeScript component for: {description}", author="cortex-team", price=0.0, downloads=189, tags=["react", "typescript", "frontend"]),
            MarketplaceItem(name="AWS Lambda Deployer", description="Deploy Python function to AWS Lambda with Terraform",
                           type="agent_template", content="Deploy this function to AWS Lambda: {code}", author="cortex-team", price=4.99, downloads=87, tags=["aws", "lambda", "terraform"]),
            MarketplaceItem(name="Daily Dependency Audit", description="Run nightly dependency vulnerability audit",
                           type="hook", content='{"trigger": "schedule", "command": "cortex audit --auto-fix"}', author="cortex-team", price=0.0, downloads=156, tags=["security", "automation"]),
            MarketplaceItem(name="PR Quality Gate", description="Block PRs with critical security issues",
                           type="hook", content='{"trigger": "before_commit", "command": "cortex security-scan --fail-on-critical"}', author="cortex-team", price=0.0, downloads=203, tags=["ci", "security", "quality"]),
        ]
        for item in featured:
            self._items[item.id] = item
        self._save()

    def _save(self):
        with open(self._data_file, "w") as f:
            json.dump([i.model_dump() for i in self._items.values()], f, default=str)

    def publish(self, item: MarketplaceItem) -> MarketplaceItem:
        with self._lock:
            self._items[item.id] = item
            self._save()
        return item

    def remove(self, item_id: str) -> bool:
        with self._lock:
            if item_id in self._items:
                del self._items[item_id]
                self._save()
                return True
            return False

    def list(self, item_type: Optional[str] = None, tag: Optional[str] = None, free_only: bool = False) -> List[MarketplaceItem]:
        items = list(self._items.values())
        if item_type:
            items = [i for i in items if i.type == item_type]
        if tag:
            items = [i for i in items if tag in i.tags]
        if free_only:
            items = [i for i in items if i.price == 0.0]
        return sorted(items, key=lambda i: i.downloads, reverse=True)

    def install(self, item_id: str) -> Optional[MarketplaceItem]:
        with self._lock:
            item = self._items.get(item_id)
            if item:
                item.downloads += 1
                self._save()
            return item
