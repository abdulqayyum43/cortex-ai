"""Task scheduler — cron-based recurring agent tasks."""
import json
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from models import ScheduledJob
from config import settings


class SchedulerService:
    def __init__(self):
        self._jobs: dict[str, ScheduledJob] = {}
        self._lock = threading.Lock()
        self._data_file = Path(settings.data_dir) / "scheduled_jobs.json"
        self._data_file.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self):
        if self._data_file.exists():
            try:
                with open(self._data_file) as f:
                    data = json.load(f)
                for item in data:
                    job = ScheduledJob(**item)
                    self._jobs[job.id] = job
            except Exception:
                pass

    def _save(self):
        with open(self._data_file, "w") as f:
            json.dump([j.model_dump() for j in self._jobs.values()], f, default=str)

    def add(self, job: ScheduledJob) -> ScheduledJob:
        with self._lock:
            self._jobs[job.id] = job
            self._save()
        return job

    def remove(self, job_id: str) -> bool:
        with self._lock:
            if job_id in self._jobs:
                del self._jobs[job_id]
                self._save()
                return True
            return False

    def toggle(self, job_id: str) -> Optional[ScheduledJob]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                job.enabled = not job.enabled
                self._save()
            return job

    def list(self) -> List[ScheduledJob]:
        return list(self._jobs.values())

    def get(self, job_id: str) -> Optional[ScheduledJob]:
        return self._jobs.get(job_id)

    def update_last_run(self, job_id: str):
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                job.last_run = datetime.utcnow()
                self._save()
