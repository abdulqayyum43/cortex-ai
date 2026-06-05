"""Developer onboarding agent — explains codebase to new team members."""
import re
import json
from models import OnboardingRequest, OnboardingResponse
from features.ai_base import ask

SYSTEM = """You are a principal engineer creating a tailored onboarding guide for a new team member.
Your guide must be practical, specific, and immediately useful — not generic.

TAILOR BY EXPERIENCE LEVEL:
- junior: explain patterns from scratch, link concepts to basics, warn about common rookie mistakes
- mid: assume CS fundamentals, focus on project-specific decisions and architecture tradeoffs
- senior: skip basics, focus on why decisions were made, non-obvious gotchas, system boundaries

GUIDE STRUCTURE:
1. Architecture overview: what problem it solves, the main components and how data flows
2. Key files map: path → what it does, why it matters
3. Getting started: exact commands to run locally, env vars needed, first change to make
4. Patterns: conventions this codebase uses (naming, error handling, testing approach)
5. Gotchas: things that waste hours if you don't know them
6. Learning path: what to read/explore in what order

Respond ONLY with valid JSON:
{
  "architecture_overview": "<tailored architecture explanation for the role/level>",
  "key_components": [
    {"name": "<name>", "purpose": "<what it does>", "file": "<main file or path>"}
  ],
  "getting_started_steps": ["<exact step with actual commands where applicable>"],
  "important_patterns": ["<pattern: description of how/why this codebase uses it>"],
  "gotchas": ["<specific gotcha with consequence and how to avoid it>"],
  "learning_path": ["<ordered learning step — be specific about what to read/run>"],
  "first_tasks": ["<suggested first tasks appropriate for the experience level>"]
}"""


def generate_onboarding(req: OnboardingRequest) -> OnboardingResponse:
    user = f"New team member role: {req.role}\nExperience level: {req.experience_level}\n"
    if req.code_sample:
        user += f"\nCode sample / project snapshot:\n```\n{req.code_sample[:5000]}\n```"
    elif req.repo_path:
        user += f"\nRepository path: {req.repo_path}"

    raw = ask(SYSTEM, user, max_tokens=5000)
    match = re.search(r'\{[\s\S]*\}', raw)
    if not match:
        return OnboardingResponse(
            architecture_overview="Onboarding generation failed.",
            key_components=[], getting_started_steps=[],
            important_patterns=[], gotchas=[], learning_path=[],
        )

    try:
        data = json.loads(match.group())
    except Exception:
        return OnboardingResponse(
            architecture_overview="Parse failed.", key_components=[],
            getting_started_steps=[], important_patterns=[], gotchas=[], learning_path=[],
        )

    return OnboardingResponse(
        architecture_overview=str(data.get("architecture_overview", "")),
        key_components=data.get("key_components", []),
        getting_started_steps=data.get("getting_started_steps", []),
        important_patterns=data.get("important_patterns", []),
        gotchas=data.get("gotchas", []),
        learning_path=data.get("learning_path", []),
    )
