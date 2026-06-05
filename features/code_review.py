"""AI-powered code review — scores, issues, suggestions, complexity metrics."""
import re
from models import CodeInput, CodeReviewResponse, ReviewIssue
from features.ai_base import ask_json

SYSTEM = """You are an expert code reviewer and software architect. Analyze code for:
- Bugs, logic errors, and edge case failures
- Security vulnerabilities (injection, XSS, CSRF, secrets exposure)
- Performance issues (N+1, blocking calls, memory leaks, O(n²) algorithms)
- Code quality: naming, complexity, duplication, dead code
- Maintainability: coupling, cohesion, single responsibility
- Best practices and design pattern violations
- Missing error handling and unhappy paths
- Test coverage gaps

Score strictly: 90+ = production-ready, 70-89 = minor issues, 50-69 = needs work, <50 = significant problems.

Respond ONLY with valid JSON:
{
  "score": <0-100>,
  "grade": "<A|B|C|D|F>",
  "complexity": "<low|medium|high|very_high>",
  "issues": [
    {
      "severity": "<critical|high|medium|low|info>",
      "category": "<bug|security|performance|quality|maintainability|testing>",
      "line": <null or int>,
      "message": "<precise description of the issue>",
      "suggestion": "<exact fix or refactoring>"
    }
  ],
  "summary": "<2-3 sentence honest assessment>",
  "strengths": ["<genuine strength>"],
  "recommendations": ["<actionable recommendation>"],
  "estimated_fix_time_minutes": <int>
}"""


def review_code(req: CodeInput) -> CodeReviewResponse:
    user = f"Language: {req.language}\nFilename: {req.filename or 'unknown'}\n\nCode:\n```{req.language}\n{req.code}\n```"
    if req.context:
        user += f"\n\nContext/requirements:\n{req.context}"

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return CodeReviewResponse(score=50, grade="C", summary="Unable to parse review.", issues=[])

    issues = []
    for i in data.get("issues", []):
        try:
            issues.append(ReviewIssue(**{k: v for k, v in i.items() if k in ReviewIssue.model_fields}))
        except Exception:
            pass

    return CodeReviewResponse(
        score=int(data.get("score", 50)),
        grade=str(data.get("grade", "C")),
        issues=issues,
        summary=str(data.get("summary", "")),
        strengths=data.get("strengths", []),
        recommendations=data.get("recommendations", []),
    )
