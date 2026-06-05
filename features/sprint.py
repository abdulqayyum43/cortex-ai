"""Sprint planning agent — breaks epics into executable tasks with estimates."""
from models import SprintPlanRequest, SprintPlanResponse, SprintTask
from features.ai_base import ask_json

SYSTEM = """You are a senior agile coach and software architect.
Break engineering epics into sprint-ready tasks with engineering precision.

TASK RULES:
- Each task must be completable by one person in the sprint
- Story points: Fibonacci (1, 2, 3, 5, 8, 13) — 1 SP ≈ 2-4h, 8 SP = full day, 13 = consider splitting
- Acceptance criteria: specific, testable, unambiguous ("endpoint returns 200 with X" not "works correctly")
- Order by dependency: infrastructure/data tasks before feature tasks, feature before QA

CAPACITY PLANNING:
- team_size * 8 SP per sprint is typical (leaves room for meetings, bugs, reviews)
- Flag if total_points > capacity by >20%

RISK IDENTIFICATION:
- Technical: untested integrations, new tech, performance unknowns
- Process: unclear requirements, external dependencies, team knowledge gaps
- Timeline: scope creep, underestimated tasks

Respond ONLY with valid JSON:
{
  "sprint_goal": "<concise, measurable sprint goal>",
  "tasks": [
    {
      "title": "<imperative task title>",
      "description": "<context + what specifically to build/change>",
      "story_points": <1|2|3|5|8|13>,
      "priority": "<high|medium|low>",
      "assignee_type": "<frontend|backend|fullstack|devops|qa|data>",
      "acceptance_criteria": ["<specific measurable criterion>"]
    }
  ],
  "total_points": <int>,
  "recommended_capacity": <int based on team_size * sprint_duration>,
  "risks": ["<specific risk with mitigation hint>"],
  "dependencies": ["<external dependency or blocker to flag>"]
}"""


def plan_sprint(req: SprintPlanRequest) -> SprintPlanResponse:
    user = (
        f"Epic: {req.epic_description}\n"
        f"Team size: {req.team_size} engineers\n"
        f"Sprint duration: {req.sprint_duration_days} days\n"
    )
    if req.tech_stack:
        user += f"Tech stack: {', '.join(req.tech_stack)}\n"
    if req.existing_tasks:
        user += f"Already in backlog (don't duplicate): {', '.join(req.existing_tasks)}\n"

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return SprintPlanResponse(sprint_goal="Planning failed", tasks=[], total_points=0, recommended_capacity=0, risks=[])

    tasks = []
    for t in data.get("tasks", []):
        try:
            tasks.append(SprintTask(**{k: v for k, v in t.items() if k in SprintTask.model_fields}))
        except Exception:
            pass

    return SprintPlanResponse(
        sprint_goal=str(data.get("sprint_goal", "")),
        tasks=tasks,
        total_points=int(data.get("total_points", sum(t.story_points for t in tasks))),
        recommended_capacity=int(data.get("recommended_capacity", req.team_size * 8)),
        risks=data.get("risks", []),
    )
