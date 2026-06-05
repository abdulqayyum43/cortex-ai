"""PR Autopilot™ — Generate complete pull request descriptions from git diffs."""
from models import PRAutopilotRequest, PRAutopilotResponse
from features.ai_base import ask_json

SYSTEM = """You are a senior software engineer and technical writer who writes world-class pull request descriptions.
Given a git diff and context, produce a complete, professional PR description that:
- Captures the WHY, not just the what
- Lists every meaningful change with clear impact
- Flags breaking changes and migration steps
- Generates a precise QA checklist reviewers can tick off
- Suggests meaningful commit message and PR title following Conventional Commits spec

Respond ONLY with valid JSON (no markdown, no explanation):
{
  "title": "<Conventional Commits title: type(scope): description, max 72 chars>",
  "type": "<feat|fix|refactor|perf|docs|test|chore|ci|build|revert>",
  "summary": "<2-3 sentence executive summary of what changed and why>",
  "motivation": "<Why this change was needed — business/technical context>",
  "changes": [
    {"category": "<Added|Changed|Fixed|Removed|Security|Performance|Deprecated>", "description": "<precise change>", "impact": "<low|medium|high>"}
  ],
  "breaking_changes": ["<exact breaking change with migration instruction>"],
  "testing_notes": "<how to manually test this PR>",
  "review_checklist": ["<specific thing reviewer must verify>"],
  "related_areas": ["<files/modules likely affected that reviewer should check>"],
  "risk_level": "<low|medium|high|critical>",
  "risk_reasons": ["<specific risk factor>"],
  "suggested_reviewers_skills": ["<skill/domain needed to review — e.g. 'Database migrations', 'Security'>"],
  "deploy_notes": "<any deployment steps, env vars, DB migrations needed>",
  "commit_message": "<full conventional commit message body>"
}"""


def generate_pr_description(req: PRAutopilotRequest) -> PRAutopilotResponse:
    user = f"Git Diff:\n```diff\n{req.diff}\n```"
    if req.branch_name:
        user += f"\n\nBranch: {req.branch_name}"
    if req.ticket_id:
        user += f"\nTicket/Issue: {req.ticket_id}"
    if req.context:
        user += f"\nContext: {req.context}"
    if req.base_branch:
        user += f"\nBase branch: {req.base_branch}"

    data = ask_json(SYSTEM, user, max_tokens=4096)
    if not data:
        return PRAutopilotResponse(
            title="chore: update code",
            type="chore",
            summary="Unable to generate PR description.",
            motivation="",
            changes=[],
            breaking_changes=[],
            testing_notes="",
            review_checklist=[],
            related_areas=[],
            risk_level="medium",
            risk_reasons=[],
            suggested_reviewers_skills=[],
            deploy_notes="",
            commit_message="",
        )

    changes = []
    for c in data.get("changes", []):
        if isinstance(c, dict):
            changes.append({
                "category": c.get("category", "Changed"),
                "description": c.get("description", ""),
                "impact": c.get("impact", "medium"),
            })

    return PRAutopilotResponse(
        title=str(data.get("title", "chore: update code"))[:72],
        type=str(data.get("type", "chore")),
        summary=str(data.get("summary", "")),
        motivation=str(data.get("motivation", "")),
        changes=changes,
        breaking_changes=data.get("breaking_changes", []),
        testing_notes=str(data.get("testing_notes", "")),
        review_checklist=data.get("review_checklist", []),
        related_areas=data.get("related_areas", []),
        risk_level=str(data.get("risk_level", "medium")),
        risk_reasons=data.get("risk_reasons", []),
        suggested_reviewers_skills=data.get("suggested_reviewers_skills", []),
        deploy_notes=str(data.get("deploy_notes", "")),
        commit_message=str(data.get("commit_message", "")),
    )
