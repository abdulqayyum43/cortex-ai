"""Core autonomous coding agent — plans, edits, tests, self-corrects."""
import asyncio
import time
from typing import Optional, List, Dict, AsyncGenerator
from datetime import datetime

import anthropic

from config import settings
from agents.tools import ToolExecutor, TOOL_DEFINITIONS
from agents.memory import SessionMemory, ProjectMemory, TaskStore

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

SYSTEM_PROMPT = """You are Cortex AI — an autonomous software engineering agent.

Your capabilities:
- Read, write, and edit files across a codebase
- Run terminal commands (bash, git, package managers)
- Execute test suites and fix failing tests automatically
- Understand full project architecture before making changes
- Self-correct when errors occur

Your workflow:
1. UNDERSTAND — Read relevant files to understand the codebase structure
2. PLAN — Think step-by-step about the approach before acting
3. EXECUTE — Use tools to implement changes
4. VERIFY — Run tests and lint checks; fix any failures
5. REPORT — Summarize what was done and any important notes

Rules:
- Always read files before editing them
- Run tests after making code changes
- If a test fails, read the error carefully and fix the root cause
- Prefer minimal, targeted changes over large rewrites
- If a tool call fails 3 times, skip it and report the blocker
- Commit changes only when explicitly asked to
"""


class CoreAgent:
    def __init__(self, task_store: Optional[TaskStore] = None):
        self.task_store = task_store or TaskStore()

    async def run(
        self,
        task_id: str,
        task: str,
        repo_path: Optional[str] = None,
        context_files: Optional[List[str]] = None,
        max_iterations: int = 20,
        auto_commit: bool = False,
        run_tests: bool = True,
        progress_callback=None,
    ) -> dict:
        start_time = time.time()
        executor = ToolExecutor(base_path=repo_path)
        memory = SessionMemory(task_id)
        project_memory = ProjectMemory(repo_path)

        steps = []
        tokens_used = 0
        tool_retry_counts: Dict[str, int] = {}

        def emit(step_num, action, tool=None, result=None):
            step = {
                "step": step_num,
                "action": action,
                "tool": tool,
                "result": result,
                "timestamp": datetime.utcnow().isoformat()
            }
            steps.append(step)
            if progress_callback:
                asyncio.ensure_future(progress_callback(step))

        # Mark task running
        self.task_store.save(task_id, {
            "task_id": task_id, "status": "running", "task": task,
            "steps": steps, "tokens_used": 0,
            "created_at": datetime.utcnow().isoformat()
        })

        # Build initial message
        user_message = task
        if context_files:
            user_message += f"\n\nContext files to consider: {', '.join(context_files)}"
        if repo_path:
            user_message += f"\n\nWorking directory: {repo_path}"

        memory.add_user(user_message)
        system = SYSTEM_PROMPT + project_memory.system_prompt()

        step_num = 0
        error = None
        response = None

        try:
            for iteration in range(max_iterations):
                step_num += 1
                emit(step_num, f"Iteration {iteration + 1}: calling Claude...")

                response = client.messages.create(
                    model=settings.default_model,
                    max_tokens=settings.max_tokens,
                    system=system,
                    tools=TOOL_DEFINITIONS,
                    messages=memory.messages,
                )

                tokens_used += response.usage.input_tokens + response.usage.output_tokens
                memory.add_assistant(response.content)

                # Update task store with progress
                self.task_store.save(task_id, {
                    "task_id": task_id, "status": "running", "task": task,
                    "steps": steps, "tokens_used": tokens_used,
                    "created_at": datetime.utcnow().isoformat()
                })

                if response.stop_reason == "end_turn":
                    final_text = "".join(
                        block.text for block in response.content if hasattr(block, "text")
                    )
                    emit(step_num + 1, "Task completed", result=final_text[:500])
                    break

                if response.stop_reason != "tool_use":
                    break

                # Process tool calls
                tool_results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    step_num += 1
                    tool_key = f"{block.name}:{str(block.input)[:60]}"

                    # Skip tool if it has failed too many times
                    if tool_retry_counts.get(tool_key, 0) >= 3:
                        result_text = f"[Skipped {block.name} — failed 3 times previously]"
                        emit(step_num, f"Skipping tool: {block.name}", tool=block.name, result=result_text)
                    else:
                        emit(step_num, f"Using tool: {block.name}", tool=block.name, result=str(block.input)[:200])
                        result_text = await executor.execute(block.name, block.input)

                        if "error" in result_text.lower() or "timed out" in result_text.lower():
                            tool_retry_counts[tool_key] = tool_retry_counts.get(tool_key, 0) + 1

                        emit(step_num, f"Tool result: {block.name}", tool=block.name, result=result_text[:300])

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text
                    })

                if tool_results:
                    memory.messages.append({"role": "user", "content": tool_results})

            # Extract final result
            final_result = ""
            if response is not None:
                for block in response.content:
                    if hasattr(block, "text"):
                        final_result += block.text

            # Auto-commit if requested
            if auto_commit and executor.modified_files:
                commit_result = await executor.execute("git_commit", {
                    "message": f"feat: {task[:72]} [Cortex AI]",
                    "repo_path": repo_path
                })
                emit(step_num + 1, "Auto-committed changes", result=commit_result[:200])

            task_data = {
                "task_id": task_id,
                "status": "completed",
                "task": task,
                "steps": steps,
                "result": final_result,
                "files_modified": executor.modified_files,
                "tokens_used": tokens_used,
                "iterations_used": iteration + 1,
                "duration_seconds": round(time.time() - start_time, 2),
                "created_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            error = str(e)
            task_data = {
                "task_id": task_id,
                "status": "failed",
                "task": task,
                "steps": steps,
                "result": None,
                "error": error,
                "tokens_used": tokens_used,
                "duration_seconds": round(time.time() - start_time, 2),
                "created_at": datetime.utcnow().isoformat()
            }

        self.task_store.save(task_id, task_data)
        return task_data


class StreamingAgent(CoreAgent):
    """Agent variant that streams steps via async generator."""

    async def stream(
        self,
        task_id: str,
        task: str,
        repo_path: Optional[str] = None,
        max_iterations: int = 20,
    ) -> AsyncGenerator[dict, None]:
        queue: asyncio.Queue = asyncio.Queue()

        async def callback(step):
            await queue.put(step)

        async def run_agent():
            result = await self.run(
                task_id=task_id,
                task=task,
                repo_path=repo_path,
                max_iterations=max_iterations,
                progress_callback=callback,
            )
            await queue.put({"done": True, "result": result})

        asyncio.ensure_future(run_agent())

        while True:
            item = await queue.get()
            yield item
            if item.get("done"):
                break
