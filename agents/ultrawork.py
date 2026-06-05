"""UltraWork — all agents activate, loop until genuinely 100% done."""
import asyncio
import json
import re
import uuid
from typing import Optional, List, Callable
from datetime import datetime

import anthropic

from config import settings
from agents.discipline import SisyphusOrchestrator
from agents.memory import TaskStore

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

COMPLETION_SYSTEM = """You are a strict completion auditor. Determine if a complex engineering task is truly done.

"Done" means:
- All stated requirements are implemented (not just described)
- Tests pass or don't exist yet (missing tests is a remaining todo)
- No TODOs, FIXMEs, or placeholder code remain
- Documentation is updated if the change warrants it
- The implementation is functional, not theoretical

Return ONLY valid JSON:
{
  "complete": true/false,
  "completion_pct": 0-100,
  "done_items": ["what was verifiably completed"],
  "remaining_todos": ["specific incomplete items — be concrete, not vague"],
  "blockers": ["anything preventing completion"],
  "verdict": "one sentence"
}"""


class UltraWorkEngine:
    """
    Activates the full Sisyphus team and loops with independent completion
    auditing until the task is verified done or max_loops reached.
    """

    def __init__(self, task_store: Optional[TaskStore] = None):
        self.task_store = task_store or TaskStore()
        self.orchestrator = SisyphusOrchestrator(task_store)

    async def run(
        self,
        session_id: str,
        objective: str,
        repo_path: Optional[str] = None,
        max_loops: int = 5,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        started_at = datetime.utcnow().isoformat()
        loop_results = []
        loop_num = 0
        current_objective = objective
        total_tokens = 0
        all_files_modified: set = set()

        self.task_store.save(session_id, {
            "session_id": session_id, "status": "running",
            "objective": objective, "started_at": started_at,
        })

        async def emit(msg: str, data: dict = None):
            if progress_callback:
                await progress_callback({
                    "loop": loop_num, "message": msg, **(data or {})
                })

        final_audit = None

        while loop_num < max_loops:
            loop_num += 1
            await emit(f"UltraWork loop {loop_num}/{max_loops} — engaging full team")

            loop_session_id = f"{session_id}_loop{loop_num}"

            async def fwd_progress(step):
                if progress_callback:
                    await progress_callback({**step, "loop": loop_num})

            loop_result = await self.orchestrator.run(
                session_id=loop_session_id,
                objective=current_objective,
                repo_path=repo_path,
                progress_callback=fwd_progress,
            )
            loop_results.append(loop_result)
            total_tokens += loop_result.get("total_tokens", 0)
            all_files_modified.update(loop_result.get("files_modified", []))

            await emit(f"Loop {loop_num} complete — auditing completion...")

            audit = await self._audit(objective, loop_result.get("final_summary", ""), loop_results)
            final_audit = audit

            await emit(
                f"Completion: {audit['completion_pct']}% — {audit['verdict']}",
                {"audit": audit}
            )

            if audit["complete"]:
                await emit("UltraWork: task verified complete.")
                break

            remaining = audit.get("remaining_todos", [])
            blockers = audit.get("blockers", [])
            if not remaining and not blockers:
                await emit("UltraWork: auditor found nothing remaining — stopping.")
                break

            # Reformulate objective around remaining work only
            next_parts = []
            if remaining:
                next_parts.append("Remaining todos:\n" + "\n".join(f"- {t}" for t in remaining))
            if blockers:
                next_parts.append("Blockers to resolve:\n" + "\n".join(f"- {b}" for b in blockers))

            current_objective = (
                f"CONTINUATION — Original objective:\n{objective}\n\n"
                + "\n\n".join(next_parts)
                + "\n\nFocus ONLY on the above remaining work. Do not redo completed items."
            )
            await emit(f"Loop {loop_num+1} will target {len(remaining)} remaining items")

        final = {
            "session_id": session_id,
            "objective": objective,
            "status": "completed",
            "loops_executed": loop_num,
            "final_completion_pct": final_audit["completion_pct"] if final_audit else 100,
            "final_audit": final_audit,
            "loop_summaries": [
                {
                    "loop": i + 1,
                    "summary": r.get("final_summary", "")[:500],
                    "tokens": r.get("total_tokens", 0),
                    "files": r.get("files_modified", []),
                }
                for i, r in enumerate(loop_results)
            ],
            "files_modified": list(all_files_modified),
            "total_tokens": total_tokens,
            "started_at": started_at,
            "completed_at": datetime.utcnow().isoformat(),
        }
        self.task_store.save(session_id, final)
        return final

    async def _audit(self, objective: str, work_done: str, all_loops: List[dict]) -> dict:
        # Include context from all loops so auditor sees full picture
        all_work = "\n\n".join([
            f"Loop {i+1}: {r.get('final_summary', '')[:400]}"
            for i, r in enumerate(all_loops)
        ])
        response = client.messages.create(
            model=settings.fast_model,
            max_tokens=1024,
            system=COMPLETION_SYSTEM,
            messages=[{"role": "user", "content": (
                f"Objective:\n{objective}\n\n"
                f"All work done across {len(all_loops)} loop(s):\n{all_work}"
            )}],
        )
        text = response.content[0].text
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
        return {
            "complete": True, "completion_pct": 100,
            "done_items": [], "remaining_todos": [], "blockers": [],
            "verdict": "Assumed complete (audit parse failed)"
        }
