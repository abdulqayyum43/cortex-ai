"""Background Agents — fire specialists in parallel, context stays lean, results when ready."""
import asyncio
import uuid
from typing import Optional, List, Dict, Callable
from datetime import datetime

from agents.memory import TaskStore


class BackgroundAgentManager:
    """
    Manages background discipline agents. Each agent runs in its own asyncio task.
    Caller gets IDs immediately; results polled or awaited later.
    """

    def __init__(self, task_store: Optional[TaskStore] = None):
        self.task_store = task_store or TaskStore()
        self._tasks: Dict[str, asyncio.Task] = {}

    def fire(
        self,
        specialist: str,
        task: str,
        repo_path: Optional[str] = None,
        on_complete: Optional[Callable] = None,
    ) -> str:
        """Fire a single background agent. Returns agent_id immediately."""
        agent_id = str(uuid.uuid4())
        started_at = datetime.utcnow().isoformat()

        self.task_store.save(agent_id, {
            "agent_id": agent_id,
            "specialist": specialist,
            "task": task,
            "repo_path": repo_path,
            "status": "running",
            "started_at": started_at,
            "completed_at": None,
            "result": None,
            "error": None,
            "tokens_used": 0,
            "files_modified": [],
        })

        async def _run():
            try:
                from agents.discipline import DisciplineAgent
                agent = DisciplineAgent(specialist)
                result = await agent.run(task=task, repo_path=repo_path)
                record = self.task_store.load(agent_id) or {}
                record.update({
                    "status": "completed",
                    "result": result.get("result", ""),
                    "tokens_used": result.get("tokens_used", 0),
                    "files_modified": result.get("files_modified", []),
                    "duration_seconds": result.get("duration_seconds", 0),
                    "completed_at": datetime.utcnow().isoformat(),
                })
                self.task_store.save(agent_id, record)
                if on_complete:
                    try:
                        await on_complete(agent_id, record)
                    except Exception:
                        pass
            except Exception as e:
                record = self.task_store.load(agent_id) or {}
                record.update({
                    "status": "failed",
                    "error": str(e),
                    "completed_at": datetime.utcnow().isoformat(),
                })
                self.task_store.save(agent_id, record)

        task_obj = asyncio.ensure_future(_run())
        self._tasks[agent_id] = task_obj
        task_obj.add_done_callback(lambda _: self._tasks.pop(agent_id, None))
        return agent_id

    def fire_many(
        self,
        agents: List[Dict],
        repo_path: Optional[str] = None,
    ) -> List[str]:
        """Fire multiple background agents simultaneously. Returns list of agent_ids."""
        return [
            self.fire(
                specialist=a["specialist"],
                task=a["task"],
                repo_path=a.get("repo_path", repo_path),
            )
            for a in agents
        ]

    def status(self, agent_id: str) -> Optional[dict]:
        """Get current status and result of a background agent."""
        record = self.task_store.load(agent_id)
        if not record:
            return None
        record["is_running"] = agent_id in self._tasks
        # Add elapsed time for running agents
        if record["is_running"] and record.get("started_at"):
            try:
                started = datetime.fromisoformat(record["started_at"])
                elapsed = (datetime.utcnow() - started).total_seconds()
                record["elapsed_seconds"] = round(elapsed, 1)
            except Exception:
                pass
        return record

    def cancel(self, agent_id: str) -> bool:
        """Cancel a running background agent."""
        task = self._tasks.get(agent_id)
        if task and not task.done():
            task.cancel()
            record = self.task_store.load(agent_id) or {}
            record["status"] = "cancelled"
            record["completed_at"] = datetime.utcnow().isoformat()
            self.task_store.save(agent_id, record)
            return True
        return False

    def list_active(self) -> List[str]:
        """Return IDs of all currently running background agents."""
        return list(self._tasks.keys())

    def list_all(self, limit: int = 50) -> List[dict]:
        """Return status of all known agents (running + completed)."""
        all_records = self.task_store.list_all()
        result = []
        for record in all_records[:limit]:
            # Only include background agent records (have 'specialist' field)
            if isinstance(record, dict) and "specialist" in record:
                record = dict(record)
                record["is_running"] = record.get("agent_id", "") in self._tasks
                result.append(record)
        return result

    async def wait_for(self, agent_ids: List[str], timeout: float = 300.0) -> List[dict]:
        """
        Wait for multiple background agents to complete.
        Polls every second up to timeout.
        """
        async def _wait_one(agent_id: str) -> dict:
            deadline = asyncio.get_event_loop().time() + timeout
            while asyncio.get_event_loop().time() < deadline:
                record = self.task_store.load(agent_id)
                if record and record.get("status") in ("completed", "failed", "cancelled"):
                    return record
                await asyncio.sleep(1.0)
            return {"agent_id": agent_id, "status": "timeout"}

        return list(await asyncio.gather(*[_wait_one(aid) for aid in agent_ids]))

    async def fire_and_wait(
        self,
        agents: List[Dict],
        repo_path: Optional[str] = None,
        timeout: float = 300.0,
    ) -> List[dict]:
        """Fire agents and wait for all to complete. Convenience wrapper."""
        agent_ids = self.fire_many(agents, repo_path)
        return await self.wait_for(agent_ids, timeout)
