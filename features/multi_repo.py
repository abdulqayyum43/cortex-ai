"""Multi-repo orchestration — run agent tasks across multiple repositories."""
import asyncio
import uuid
from typing import List, Dict, Optional


async def run_across_repos(
    task: str,
    repo_paths: List[str],
    agent_runner,  # CoreAgent instance
) -> dict:
    """Run the same task across multiple repos in parallel."""

    async def run_one(repo_path: str) -> dict:
        task_id = str(uuid.uuid4())
        result = await agent_runner.run(
            task_id=task_id,
            task=task,
            repo_path=repo_path,
            max_iterations=15,
        )
        return {
            "repo": repo_path,
            "task_id": task_id,
            "status": result.get("status"),
            "result": result.get("result", "")[:500],
            "files_modified": result.get("files_modified", []),
            "tokens_used": result.get("tokens_used", 0),
        }

    results = await asyncio.gather(*[run_one(r) for r in repo_paths], return_exceptions=True)
    cleaned = []
    for i, r in enumerate(results):
        if isinstance(r, Exception):
            cleaned.append({"repo": repo_paths[i], "status": "failed", "error": str(r)})
        else:
            cleaned.append(r)

    return {
        "task": task,
        "repos_count": len(repo_paths),
        "completed": sum(1 for r in cleaned if r.get("status") == "completed"),
        "failed": sum(1 for r in cleaned if r.get("status") == "failed"),
        "results": cleaned,
        "total_tokens": sum(r.get("tokens_used", 0) for r in cleaned),
    }
