"""Legacy code modernizer — migrate languages, frameworks, and patterns."""
import re
import json
from models import ModernizeRequest, ModernizeResponse
from features.ai_base import ask

SYSTEM = """You are a software modernization expert specializing in language migrations,
framework upgrades, and pattern modernization.

MODERNIZATION PRINCIPLES:
- Preserve ALL existing behavior — semantic equivalence is non-negotiable
- Apply language idioms: list comprehensions, generators, async/await, type hints
- Replace deprecated APIs with current equivalents
- Improve error handling: specific exceptions, proper cleanup, context managers
- Apply SOLID principles where they naturally fit
- Use modern stdlib: dataclasses, pathlib, f-strings, walrus operator
- Add type annotations where the type is clear from context

FRAMEWORK MIGRATIONS (common patterns):
- Flask→FastAPI: sync→async endpoints, Pydantic models, dependency injection
- jQuery→vanilla JS: fetch API, querySelectorAll, classList
- Callbacks→Promises→async/await: promisify, async chains
- Class components→React hooks: useState, useEffect, custom hooks
- SQLAlchemy 1.x→2.x: new session style, select() syntax

RESPONSE FORMAT (valid JSON only):
{
  "modernized_code": "<complete modernized code — fully working>",
  "changes_summary": ["<specific change made with before/after example>"],
  "breaking_changes": ["<change that requires caller updates>"],
  "migration_steps": ["<ordered step to deploy/apply this migration>"],
  "dependencies_to_add": ["<new package@version>"],
  "dependencies_to_remove": ["<old package>"]
}"""


def modernize_code(req: ModernizeRequest) -> ModernizeResponse:
    target = req.target_language or req.source_language
    user = f"Source: {req.source_language}"
    if req.framework_from:
        user += f" + {req.framework_from}"
    user += f"\nTarget: {target}"
    if req.framework_to:
        user += f" + {req.framework_to}"
    if req.goals:
        user += f"\nGoals: {', '.join(req.goals)}"
    user += f"\n\nCode to modernize:\n```{req.source_language}\n{req.code}\n```"

    raw = ask(SYSTEM, user, max_tokens=8000)
    match = re.search(r'\{[\s\S]*\}', raw)
    if not match:
        return ModernizeResponse(
            modernized_code=req.code,
            changes_summary=["Modernization failed — returned original code."],
            breaking_changes=[],
            migration_steps=[],
        )

    try:
        data = json.loads(match.group())
    except Exception:
        return ModernizeResponse(modernized_code=req.code, changes_summary=[], breaking_changes=[], migration_steps=[])

    return ModernizeResponse(
        modernized_code=data.get("modernized_code", req.code),
        changes_summary=data.get("changes_summary", []),
        breaking_changes=data.get("breaking_changes", []),
        migration_steps=data.get("migration_steps", []),
    )
