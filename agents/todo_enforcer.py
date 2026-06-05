"""Todo Enforcer — detects idle agents and yanks them back to unfinished work."""
import re
from typing import Optional, List, Callable, Awaitable
from datetime import datetime

import anthropic
from config import settings

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

# ── Slop signal detection ────────────────────────────────────────────────────

_OPEN_TODOS = re.compile(r'- \[ \] .+', re.MULTILINE)
_INLINE_TODOS = re.compile(r'(TODO|FIXME|HACK|XXX)\s*[:：]?\s*.+', re.IGNORECASE)
_PLACEHOLDER = re.compile(r'(pass\s*#|raise NotImplementedError|# TODO|\.{3}\s*$)', re.MULTILINE)

# Phrases that signal the agent stopped early without doing the work
_IDLE_PHRASES = [
    r'\blet me know\b',
    r'\bfeel free to\b',
    r'\bif you (need|want|have)\b',
    r'\bhope (this|that) helps?\b',
    r'\bI\'ve (outlined|described|explained|noted|mentioned)\b',
    r'\bhere\'s (a |an |the )?plan\b',
    r'\bwe (could|can|should|might|would) (then|next|also|additionally)\b',
    r'\bthat said\b.*\bI\'d (recommend|suggest)\b',
    r'\bwould you like me to\b',
    r'\bshall I\b',
    r'\blet me know if you\'d like\b',
    r'\bhere is (a |an )?(?:summary|overview|breakdown|outline)\b',
]
_IDLE_RE = re.compile("|".join(_IDLE_PHRASES), re.IGNORECASE)

# Phrases indicating genuine completion
_DONE_SIGNALS = re.compile(
    r'(tests? (pass|passed)|all (tests?|checks?) (pass|passed|green)|'
    r'successfully (implemented|completed|deployed)|'
    r'commit (was |has been )?created|'
    r'## DONE\b)',
    re.IGNORECASE,
)


def scan_for_issues(text: str) -> dict:
    """Return all idle/incomplete signals found in agent output."""
    open_todos = _OPEN_TODOS.findall(text)
    inline_todos = _INLINE_TODOS.findall(text)
    placeholders = _PLACEHOLDER.findall(text)
    idle_phrases = _IDLE_RE.findall(text)
    has_done_signal = bool(_DONE_SIGNALS.search(text))

    severity = "none"
    if open_todos or placeholders:
        severity = "high"
    elif inline_todos or (idle_phrases and not has_done_signal):
        severity = "medium"
    elif idle_phrases:
        severity = "low"

    return {
        "open_todos": [t.strip() for t in open_todos],
        "inline_todos": [f"{t[0]}: {t[1].strip()}" if isinstance(t, tuple) else t for t in inline_todos],
        "placeholders": list(set(p.strip() for p in placeholders)),
        "idle_phrases": list(set(idle_phrases)),
        "has_done_signal": has_done_signal,
        "severity": severity,
        "should_enforce": severity in ("high", "medium") and not has_done_signal,
    }


def _build_re_prompt(original_objective: str, issues: dict) -> str:
    """Build the prompt to re-trigger an idle agent."""
    parts = [f"Original objective: {original_objective}\n"]
    parts.append("DO NOT produce a plan or description. Execute now using your tools.\n")

    if issues["open_todos"]:
        parts.append("Unfinished todos:\n" + "\n".join(f"- [ ] {t}" for t in issues["open_todos"]))
    if issues["placeholders"]:
        parts.append("Placeholder code that must be replaced:\n" + "\n".join(issues["placeholders"]))
    if issues["idle_phrases"]:
        parts.append(
            "You stopped with phrases like: " + ", ".join(f'"{p}"' for p in issues["idle_phrases"][:3]) +
            "\nThis is NOT acceptable. Complete the work."
        )
    if issues["inline_todos"]:
        parts.append("In-code TODOs to implement:\n" + "\n".join(f"- {t}" for t in issues["inline_todos"]))

    parts.append("\nComplete ALL of the above right now.")
    return "\n\n".join(parts)


class TodoEnforcer:
    """
    Wraps any async agent runner. After each run, checks the output for
    idle signals, pending todos, or placeholder code and re-triggers.
    """

    def __init__(self, max_enforce_rounds: int = 3):
        self.max_enforce_rounds = max_enforce_rounds

    async def enforce(
        self,
        run_fn: Callable[[str, Optional[str]], Awaitable[dict]],
        objective: str,
        repo_path: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> dict:
        """
        Run `run_fn(objective, repo_path)` repeatedly until output is clean.
        run_fn must return a dict with 'result' or 'final_summary' key.
        """
        round_num = 0
        last_result = {}
        enforcement_log = []

        async def emit(msg: str):
            if progress_callback:
                await progress_callback({"enforcer": True, "round": round_num, "message": msg})

        current_objective = objective

        while round_num <= self.max_enforce_rounds:
            result = await run_fn(current_objective, repo_path)
            last_result = result
            round_num += 1

            output = (
                result.get("result") or
                result.get("final_summary") or
                result.get("final_response") or ""
            )

            issues = scan_for_issues(output)
            enforcement_log.append({
                "round": round_num,
                "issues": issues,
                "output_preview": output[:200],
            })

            if not issues["should_enforce"]:
                await emit(f"Enforcer: output clean after round {round_num}.")
                break

            await emit(
                f"Enforcer: severity={issues['severity']}, "
                f"todos={len(issues['open_todos'])}, "
                f"placeholders={len(issues['placeholders'])}, "
                f"idle_phrases={len(issues['idle_phrases'])} — re-triggering"
            )

            current_objective = _build_re_prompt(objective, issues)

        last_result["enforcer_rounds"] = round_num
        last_result["enforcer_log"] = enforcement_log
        return last_result
