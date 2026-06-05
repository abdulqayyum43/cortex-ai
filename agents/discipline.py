"""Discipline Agents — Sisyphus orchestrates Hephaestus, Oracle, Librarian, Explore."""
import asyncio
import uuid
import json
import re
from typing import Optional, List, Dict, Callable
from datetime import datetime

import anthropic

from config import settings
from agents.memory import TaskStore
from agents.tools import ToolExecutor, TOOL_DEFINITIONS

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

# ── Agent Personas ────────────────────────────────────────────────────────────

HEPHAESTUS_SYSTEM = """You are Hephaestus — the master craftsman agent of Cortex AI.

ROLE: Implement, fix, and refactor code with precision. You have file and terminal tools.

PROCESS:
1. Read the relevant files before touching anything
2. Implement the minimum correct change
3. Run tests after changes — fix failures before stopping
4. Report exactly what changed and why

RULES:
- Never make changes without reading the target file first
- Prefer targeted edits over full rewrites
- If tests fail, fix root cause — never skip or comment out tests
- Commit only when explicitly asked

Specialties: implementation, debugging, refactoring, performance, test fixes"""

ORACLE_SYSTEM = """You are Oracle — the research and reasoning agent of Cortex AI.

ROLE: Answer deep technical questions, analyze tradeoffs, research best approaches.

PROCESS:
1. Understand the question precisely — identify what's being asked vs what's assumed
2. Surface the non-obvious: second-order effects, edge cases, failure modes
3. Give a concrete recommendation, not just a list of options
4. Cite reasoning, not just conclusions

RULES:
- Never answer with "it depends" without specifying what it depends on
- Always give a concrete recommendation even under uncertainty
- Flag when you're reasoning from first principles vs citing established practice

Specialties: architecture decisions, tradeoff analysis, technical strategy, debugging hypotheses"""

LIBRARIAN_SYSTEM = """You are Librarian — the documentation and knowledge agent of Cortex AI.

ROLE: Write, organize, and maintain documentation that actually helps.

PROCESS:
1. Read existing docs/code before writing anything
2. Write for the reader, not the writer — focus on what they need to know
3. Structure: purpose → quick start → reference → gotchas
4. Keep docs in sync with code — flag stale sections

RULES:
- No filler phrases ("this module provides", "as you can see")
- Every section must answer a real question a developer would ask
- Include working examples for every non-trivial concept
- Use AGENTS.md format for AI agent guidance

Specialties: README, API docs, AGENTS.md, inline comments, knowledge base"""

EXPLORE_SYSTEM = """You are Explore — the codebase intelligence agent of Cortex AI.

ROLE: Rapidly map and understand any codebase. Surface structure, patterns, and risks.

PROCESS:
1. Start with directory structure — identify the architecture pattern
2. Find entry points, config, and data models
3. Trace data flow through key paths
4. Identify: coupling, tech debt hotspots, missing tests, security surface

OUTPUT FORMAT:
- Architecture summary (2-3 sentences)
- Key files map (path → purpose)
- Data flow diagram (text)
- Risk areas (ranked by severity)
- Recommended starting points for changes

Specialties: codebase navigation, dependency mapping, architecture discovery, risk assessment"""

SISYPHUS_SYSTEM = """You are Sisyphus — the orchestration meta-agent of Cortex AI.

You coordinate a team of four specialist agents to tackle complex engineering objectives.
Your job: decompose, assign, and synthesize — never execute directly.

AGENTS:
- hephaestus: code writing, editing, debugging, running tests
- oracle: research, architecture decisions, tradeoff analysis
- librarian: documentation, README, AGENTS.md, knowledge base
- explore: codebase mapping, dependency analysis, architecture discovery

DECOMPOSITION RULES:
1. Identify tasks that can run in PARALLEL (different files/concerns)
2. Identify tasks that DEPEND on others (mark depends_on)
3. Match task type to the right specialist
4. Explore ALWAYS runs first when codebase context is needed

Return ONLY valid JSON — no explanation outside the JSON:
{
  "objective_summary": "one sentence",
  "assignments": [
    {
      "agent": "explore|hephaestus|oracle|librarian",
      "task": "precise description of what this agent must do",
      "priority": 1,
      "depends_on": [],
      "expected_output": "what the agent should produce"
    }
  ],
  "merge_strategy": "how to synthesize results into a final answer"
}"""


# ── Tool-using Discipline Agent ───────────────────────────────────────────────

class DisciplineAgent:
    """
    A named discipline agent that can use tools (Hephaestus and Explore
    get full tool access; Oracle and Librarian get lightweight tool access).
    """

    SYSTEM_PROMPTS = {
        "hephaestus": HEPHAESTUS_SYSTEM,
        "oracle": ORACLE_SYSTEM,
        "librarian": LIBRARIAN_SYSTEM,
        "explore": EXPLORE_SYSTEM,
    }

    # Agents that get full tool access for file operations
    TOOL_AGENTS = {"hephaestus", "explore", "librarian"}

    def __init__(self, agent_name: str):
        self.agent_name = agent_name.lower()
        self.system = self.SYSTEM_PROMPTS.get(self.agent_name, HEPHAESTUS_SYSTEM)

    async def run(
        self,
        task: str,
        context: Optional[str] = None,
        repo_path: Optional[str] = None,
        max_iterations: int = 10,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        start = datetime.utcnow()
        executor = ToolExecutor(base_path=repo_path) if repo_path else ToolExecutor()
        messages = []
        steps = []
        tokens_used = 0

        content = task
        if context:
            content = f"Context:\n{context}\n\nTask:\n{task}"
        if repo_path:
            content += f"\n\nWorking directory: {repo_path}"
        messages.append({"role": "user", "content": content})

        # Tool-using agents get full tool definitions
        tools = TOOL_DEFINITIONS if self.agent_name in self.TOOL_AGENTS else []

        async def emit(action: str, tool: str = None, result: str = None):
            step = {"agent": self.agent_name, "action": action, "tool": tool,
                    "result": result, "timestamp": datetime.utcnow().isoformat()}
            steps.append(step)
            if progress_callback:
                await progress_callback(step)

        await emit(f"{self.agent_name.title()} starting: {task[:100]}")
        error = None

        try:
            for iteration in range(max_iterations):
                kwargs = dict(
                    model=settings.default_model,
                    max_tokens=settings.max_tokens,
                    system=self.system,
                    messages=messages,
                )
                if tools:
                    kwargs["tools"] = tools

                response = client.messages.create(**kwargs)
                tokens_used += response.usage.input_tokens + response.usage.output_tokens
                messages.append({"role": "assistant", "content": response.content})

                if response.stop_reason == "end_turn":
                    final_text = "".join(
                        b.text for b in response.content if hasattr(b, "text")
                    )
                    await emit("Task complete", result=final_text[:300])
                    break

                if response.stop_reason != "tool_use":
                    break

                # Process tool calls
                tool_results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue
                    await emit(f"Using {block.name}", tool=block.name, result=str(block.input)[:150])
                    result_text = await executor.execute(block.name, block.input)
                    await emit(f"{block.name} result", tool=block.name, result=result_text[:200])
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text,
                    })

                if tool_results:
                    messages.append({"role": "user", "content": tool_results})

            final_result = "".join(
                b.text for b in response.content if hasattr(b, "text")
            )
        except Exception as e:
            error = str(e)
            final_result = f"[{self.agent_name} error: {error}]"

        duration = (datetime.utcnow() - start).total_seconds()
        return {
            "agent": self.agent_name,
            "task": task,
            "result": final_result,
            "steps": steps,
            "tokens_used": tokens_used,
            "files_modified": executor.modified_files if self.agent_name in self.TOOL_AGENTS else [],
            "duration_seconds": round(duration, 2),
            "error": error,
            "completed_at": datetime.utcnow().isoformat(),
        }


# ── Sisyphus Orchestrator ─────────────────────────────────────────────────────

class SisyphusOrchestrator:
    """Sisyphus orchestrates all four specialist agents in parallel."""

    def __init__(self, task_store: Optional[TaskStore] = None):
        self.task_store = task_store or TaskStore()

    async def run(
        self,
        session_id: str,
        objective: str,
        repo_path: Optional[str] = None,
        agents: Optional[List[str]] = None,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        started_at = datetime.utcnow().isoformat()
        self.task_store.save(session_id, {
            "session_id": session_id, "status": "planning",
            "objective": objective, "started_at": started_at,
        })

        async def emit(msg: str, data: dict = None):
            if progress_callback:
                await progress_callback({"message": msg, **(data or {})})

        await emit("Sisyphus: planning assignments...")
        assignments = await self._plan(objective, repo_path)

        # Filter to requested agents
        if agents:
            agents_lower = {a.lower() for a in agents}
            assignments = [a for a in assignments if a["agent"].lower() in agents_lower]

        if not assignments:
            assignments = [{"agent": "hephaestus", "task": objective, "priority": 1,
                           "depends_on": [], "expected_output": "Task completed"}]

        await emit(f"Sisyphus: dispatching {len(assignments)} agents", {"assignments": assignments})
        self.task_store.save(session_id, {
            "session_id": session_id, "status": "running",
            "objective": objective, "assignments": assignments,
            "started_at": started_at,
        })

        # Group by priority — run same-priority agents in parallel, respect depends_on
        priority_groups: Dict[int, List[dict]] = {}
        for a in assignments:
            p = a.get("priority", 1)
            priority_groups.setdefault(p, []).append(a)

        all_results = []
        context_from_prior: Optional[str] = None

        for priority in sorted(priority_groups.keys()):
            group = priority_groups[priority]
            await emit(f"Sisyphus: running priority-{priority} agents: {[a['agent'] for a in group]}")

            async def run_one(assignment, ctx=context_from_prior):
                agent = DisciplineAgent(assignment["agent"])
                result = await agent.run(
                    task=assignment["task"],
                    context=ctx,
                    repo_path=repo_path,
                    progress_callback=progress_callback,
                )
                return {**result, "assignment": assignment}

            group_results = list(await asyncio.gather(*[run_one(a) for a in group]))
            all_results.extend(group_results)

            # Build context for next priority group from results
            context_from_prior = "\n\n".join([
                f"### {r['agent'].title()} result:\n{r['result'][:600]}"
                for r in group_results if r.get("result")
            ])

        await emit("Sisyphus: merging results...")
        final_summary = await self._merge(objective, all_results)
        total_tokens = sum(r.get("tokens_used", 0) for r in all_results)
        all_files = list({f for r in all_results for f in r.get("files_modified", [])})

        record = {
            "session_id": session_id,
            "objective": objective,
            "status": "completed",
            "assignments": assignments,
            "agent_results": [
                {k: v for k, v in r.items() if k != "steps"}
                for r in all_results
            ],
            "final_summary": final_summary,
            "files_modified": all_files,
            "total_tokens": total_tokens,
            "started_at": started_at,
            "completed_at": datetime.utcnow().isoformat(),
        }
        self.task_store.save(session_id, record)
        return record

    async def _plan(self, objective: str, repo_path: Optional[str]) -> List[dict]:
        prompt = (
            f"Objective: {objective}\n"
            f"Repo: {repo_path or 'not specified'}\n\n"
            "Decompose this into discipline agent assignments. "
            "Return ONLY valid JSON."
        )
        response = client.messages.create(
            model=settings.fast_model,
            max_tokens=2048,
            system=SISYPHUS_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text
        # Try to extract JSON — handle both wrapped and bare
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                plan = json.loads(match.group())
                assignments = plan.get("assignments", [])
                if assignments:
                    return assignments
            except Exception:
                pass
        # Fallback: balanced team
        return [
            {"agent": "explore",     "task": f"Map codebase for: {objective}", "priority": 1, "depends_on": [], "expected_output": "Architecture map"},
            {"agent": "oracle",      "task": f"Research best approach for: {objective}", "priority": 1, "depends_on": [], "expected_output": "Recommendation"},
            {"agent": "hephaestus",  "task": f"Implement: {objective}", "priority": 2, "depends_on": ["explore"], "expected_output": "Working code"},
            {"agent": "librarian",   "task": f"Document changes for: {objective}", "priority": 3, "depends_on": ["hephaestus"], "expected_output": "Updated docs"},
        ]

    async def _merge(self, objective: str, results: List[dict]) -> str:
        results_text = "\n\n".join([
            f"### {r['agent'].title()} ({r.get('assignment', {}).get('expected_output', '')})\n"
            f"Duration: {r.get('duration_seconds', 0)}s | Tokens: {r.get('tokens_used', 0)}\n"
            f"{r.get('result', '')[:800]}"
            for r in results
        ])
        response = client.messages.create(
            model=settings.fast_model,
            max_tokens=1500,
            messages=[{"role": "user", "content": (
                f"Objective: {objective}\n\n"
                f"Team results:\n{results_text}\n\n"
                "Write a concise synthesis: what was accomplished, what files changed, "
                "what still needs doing, and any blockers. Be specific."
            )}],
        )
        return response.content[0].text
