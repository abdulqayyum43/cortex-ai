"""Multi-agent team — Lead Agent coordinates sub-agents working in parallel."""
import asyncio
import uuid
from typing import List, Dict, Optional
from datetime import datetime

import anthropic

from config import settings
from agents.core import CoreAgent
from agents.memory import TaskStore

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

LEAD_SYSTEM = """You are the Lead Agent for Cortex AI. Your job is to:
1. Break down a complex engineering objective into discrete, parallelizable sub-tasks
2. Assign each sub-task to a specialist sub-agent
3. Merge and review the results from all sub-agents
4. Produce a coherent final summary of what was accomplished

When breaking down tasks, think about:
- Which parts can run in parallel (different files/modules)?
- Which parts depend on others?
- What's the right granularity for each sub-task?

Return a JSON plan with this structure:
{
  "sub_tasks": [
    {"agent_name": "agent_1", "task": "detailed task description", "focus": "what this agent owns"}
  ],
  "merge_instructions": "how to combine results"
}
"""


class TeamAgent:
    def __init__(self, task_store: Optional[TaskStore] = None):
        self.task_store = task_store or TaskStore()
        self.core_agent = CoreAgent(task_store)

    async def run(
        self,
        team_task_id: str,
        objective: str,
        agents: Optional[List[Dict]] = None,
        repo_path: Optional[str] = None,
    ) -> dict:
        started_at = datetime.utcnow().isoformat()

        # If explicit agents provided, run them directly
        if agents:
            sub_tasks = [
                {"agent_name": a["name"], "task": a["task"], "focus": a["name"]}
                for a in agents
            ]
        else:
            # Use Lead Agent to auto-plan sub-tasks
            sub_tasks = await self._plan_sub_tasks(objective, repo_path)

        # Run all sub-agents in parallel
        sub_results = await self._run_parallel(sub_tasks, repo_path)

        # Lead Agent merges results
        final_summary = await self._merge_results(objective, sub_results)

        result = {
            "team_task_id": team_task_id,
            "objective": objective,
            "status": "completed",
            "sub_agents": len(sub_tasks),
            "sub_results": sub_results,
            "final_summary": final_summary,
            "started_at": started_at,
            "completed_at": datetime.utcnow().isoformat(),
        }
        self.task_store.save(team_task_id, result)
        return result

    async def _plan_sub_tasks(self, objective: str, repo_path: Optional[str]) -> List[dict]:
        import json, re
        prompt = f"Objective: {objective}\nRepo: {repo_path or 'not specified'}\n\nCreate a parallel sub-task plan."
        response = client.messages.create(
            model=settings.fast_model,
            max_tokens=2048,
            system=LEAD_SYSTEM,
            messages=[{"role": "user", "content": prompt}]
        )
        text = response.content[0].text
        # Extract JSON from response
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            try:
                plan = json.loads(match.group())
                return plan.get("sub_tasks", [])
            except Exception:
                pass
        # Fallback: single agent
        return [{"agent_name": "agent_1", "task": objective, "focus": "full objective"}]

    async def _run_parallel(self, sub_tasks: List[dict], repo_path: Optional[str]) -> List[dict]:
        async def run_one(sub_task):
            task_id = str(uuid.uuid4())
            result = await self.core_agent.run(
                task_id=task_id,
                task=sub_task["task"],
                repo_path=repo_path,
                max_iterations=15,
            )
            return {
                "agent_name": sub_task["agent_name"],
                "focus": sub_task.get("focus", ""),
                "task_id": task_id,
                "status": result.get("status"),
                "result": result.get("result", "")[:1000],
                "files_modified": result.get("files_modified", []),
                "tokens_used": result.get("tokens_used", 0),
            }

        return list(await asyncio.gather(*[run_one(t) for t in sub_tasks]))

    async def _merge_results(self, objective: str, sub_results: List[dict]) -> str:
        results_text = "\n\n".join([
            f"### {r['agent_name']} ({r['focus']})\n{r['result']}"
            for r in sub_results
        ])
        prompt = f"""Objective: {objective}

Sub-agent results:
{results_text}

Provide a concise merged summary of what was accomplished, any conflicts or issues, and the overall outcome."""

        response = client.messages.create(
            model=settings.fast_model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
