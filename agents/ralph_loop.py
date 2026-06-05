"""Ralph Loop — self-referential agent that tracks todos and loops until none remain."""
import re
import asyncio
from typing import Optional, List, Callable
from datetime import datetime

import anthropic
from config import settings
from agents.memory import TaskStore
from agents.tools import ToolExecutor, TOOL_DEFINITIONS

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

RALPH_SYSTEM = """You are Ralph — a relentless execution agent with tool access.

You operate in a strict loop: act → mark done → list remaining → repeat.
You have access to file and terminal tools. USE THEM. Don't describe — implement.

MANDATORY FORMAT for every response:
## Completed This Iteration
- [x] item you actually finished (not just described)
- [x] another completed item

## TODO (remaining)
- [ ] next concrete item
- [ ] another remaining item

## Notes
Brief technical notes only. No conversational filler.

RULES:
- If your TODO list is empty, you are done — say "## DONE" and stop
- Every iteration MUST use at least one tool OR have a valid reason why not
- Never mark an item [x] unless you actually executed it with tools
- Prefer multiple small edits over one massive change
- After every code change, verify with a read or test run
"""

_TODO_OPEN = re.compile(r'- \[ \] (.+?)(?:\n|$)')
_TODO_DONE = re.compile(r'- \[x\] (.+?)(?:\n|$)', re.IGNORECASE)
_SECTION_DONE = re.compile(r'##\s*DONE\b', re.IGNORECASE)


def _extract_todos(text: str) -> List[str]:
    return [m.strip() for m in _TODO_OPEN.findall(text)]


def _extract_completed(text: str) -> List[str]:
    return [m.strip() for m in _TODO_DONE.findall(text)]


def _is_fully_done(text: str) -> bool:
    return bool(_SECTION_DONE.search(text)) or (
        "## todo" in text.lower() and not _extract_todos(text)
    )


class RalphLoop:
    """Self-referential tool-using loop. Stops only when TODO list is empty."""

    def __init__(self, task_store: Optional[TaskStore] = None):
        self.task_store = task_store or TaskStore()

    async def run(
        self,
        session_id: str,
        objective: str,
        repo_path: Optional[str] = None,
        max_iterations: int = 15,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        started_at = datetime.utcnow().isoformat()
        executor = ToolExecutor(base_path=repo_path)
        messages = []
        iterations_log = []
        all_completed: List[str] = []
        remaining_todos: List[str] = []
        iteration = 0
        tokens_used = 0

        self.task_store.save(session_id, {
            "session_id": session_id, "status": "running",
            "objective": objective, "started_at": started_at,
        })

        initial_prompt = (
            f"Objective: {objective}\n"
            + (f"Working directory: {repo_path}\n" if repo_path else "")
            + "\nBegin. Use your tools to implement the first steps, then show your TODO list."
        )
        messages.append({"role": "user", "content": initial_prompt})

        async def emit(msg: str, data: dict = None):
            if progress_callback:
                await progress_callback({
                    "iteration": iteration, "message": msg, **(data or {})
                })

        while iteration < max_iterations:
            iteration += 1
            await emit(f"Ralph iteration {iteration}/{max_iterations}")

            response = client.messages.create(
                model=settings.default_model,
                max_tokens=settings.max_tokens,
                system=RALPH_SYSTEM,
                tools=TOOL_DEFINITIONS,
                messages=messages,
            )
            tokens_used += response.usage.input_tokens + response.usage.output_tokens
            messages.append({"role": "assistant", "content": response.content})

            # Process tool calls if any
            tool_results = []
            tool_calls_made = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                await emit(f"Tool: {block.name}", {"input": str(block.input)[:100]})
                result_text = await executor.execute(block.name, block.input)
                tool_calls_made.append({"tool": block.name, "input": block.input, "result": result_text[:300]})
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_text,
                })

            if tool_results:
                messages.append({"role": "user", "content": tool_results})

            # Extract text response
            assistant_text = "".join(b.text for b in response.content if hasattr(b, "text"))

            completed_this = _extract_completed(assistant_text)
            todos_remaining = _extract_todos(assistant_text)
            all_completed.extend(completed_this)
            remaining_todos = todos_remaining

            iterations_log.append({
                "iteration": iteration,
                "response_preview": assistant_text[:400],
                "tool_calls": tool_calls_made,
                "completed_this_iter": completed_this,
                "todos_remaining": todos_remaining,
                "tokens": response.usage.input_tokens + response.usage.output_tokens,
            })

            await emit(
                f"Iter {iteration}: {len(completed_this)} done, {len(todos_remaining)} remaining",
                {"todos": todos_remaining}
            )

            if _is_fully_done(assistant_text) or (not todos_remaining and response.stop_reason == "end_turn"):
                await emit("Ralph: all todos cleared — done.")
                break

            if todos_remaining:
                todo_list = "\n".join(f"- [ ] {t}" for t in todos_remaining)
                messages.append({
                    "role": "user",
                    "content": (
                        f"Continue. {len(todos_remaining)} item(s) remain:\n{todo_list}\n\n"
                        "Work through as many as possible using your tools. "
                        "Mark done with [x], list what's still open with [ ]."
                    )
                })
            elif response.stop_reason == "tool_use":
                # Still processing tools — let it continue
                continue
            else:
                break

        final_text = "".join(b.text for b in response.content if hasattr(b, "text"))
        result = {
            "session_id": session_id,
            "objective": objective,
            "status": "completed",
            "iterations": iteration,
            "todos_completed": all_completed,
            "todos_remaining": remaining_todos,
            "files_modified": executor.modified_files,
            "iterations_log": iterations_log,
            "final_response": final_text[:1000],
            "tokens_used": tokens_used,
            "started_at": started_at,
            "completed_at": datetime.utcnow().isoformat(),
        }
        self.task_store.save(session_id, result)
        return result
