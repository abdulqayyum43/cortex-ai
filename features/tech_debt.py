"""Tech debt analyzer — quantifies debt, complexity, and refactoring priority."""
import re
from models import TechDebtRequest, TechDebtResponse, TechDebtItem
from features.ai_base import ask_json


def _count_complexity_indicators(code: str) -> dict:
    """Quick heuristic complexity metrics without external tools."""
    lines = code.split("\n")
    non_empty = [l for l in lines if l.strip() and not l.strip().startswith("#")]
    # Count decision points (heuristic cyclomatic complexity)
    branch_keywords = r'\b(if|elif|else|for|while|case|except|catch|and|or|\|\||&&)\b'
    branches = sum(len(re.findall(branch_keywords, l)) for l in non_empty)
    # Nesting depth
    max_indent = max((len(l) - len(l.lstrip())) // 4 for l in non_empty) if non_empty else 0
    # Function count
    func_count = len(re.findall(r'\bdef \w+|\bfunction \w+|\bfunc \w+', code))
    return {
        "loc": len(non_empty),
        "estimated_cyclomatic": branches + 1,
        "max_nesting_depth": max_indent,
        "function_count": func_count,
    }


SYSTEM = """You are a software architect specializing in technical debt quantification.
Analyze code rigorously for:
- Code duplication (DRY violations, copy-paste)
- Cyclomatic and cognitive complexity
- Poor abstractions (god classes, long methods, shotgun surgery)
- Tight coupling and low cohesion
- Missing or inadequate tests
- Outdated/deprecated patterns and APIs
- Performance anti-patterns
- Inconsistent naming and style
- Dead code (unreachable, unused variables/imports)
- Security tech debt (outdated crypto, deprecated auth)
- Documentation debt

For each item estimate hours to fix REALISTICALLY.
Priority = impact/effort ratio (high impact + low effort = fix first).

Respond ONLY with valid JSON:
{
  "debt_score": <0-100, 100=worst>,
  "maintainability_index": <0-100, 100=best>,
  "total_effort_hours": <float>,
  "items": [
    {
      "category": "<duplication|complexity|coupling|documentation|testing|performance|deprecated|naming|dead_code|security>",
      "severity": "<critical|high|medium|low>",
      "effort_hours": <float>,
      "description": "<specific debt item>",
      "location": "<function/class/line or null>",
      "refactoring_suggestion": "<concrete refactoring step>"
    }
  ],
  "priority_order": ["<item description ordered by impact÷effort>"],
  "summary": "<executive summary of debt situation>",
  "quick_wins": ["<items fixable in <30 min>"]
}"""


def analyze_tech_debt(req: TechDebtRequest) -> TechDebtResponse:
    metrics = _count_complexity_indicators(req.code)

    user = f"Language: {req.language}\n"
    user += f"Heuristic metrics: {metrics['loc']} LOC, ~{metrics['estimated_cyclomatic']} branches, max nesting {metrics['max_nesting_depth']}, {metrics['function_count']} functions\n"
    if req.repo_context:
        user += f"Context: {req.repo_context}\n"
    user += f"\nCode:\n```{req.language}\n{req.code}\n```"

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return TechDebtResponse(debt_score=50, total_effort_hours=0, items=[], priority_order=[], summary="Analysis failed.")

    items = []
    for i in data.get("items", []):
        try:
            items.append(TechDebtItem(**{k: v for k, v in i.items() if k in TechDebtItem.model_fields}))
        except Exception:
            pass

    return TechDebtResponse(
        debt_score=int(data.get("debt_score", 50)),
        total_effort_hours=float(data.get("total_effort_hours", 0)),
        items=items,
        priority_order=data.get("priority_order", []),
        summary=str(data.get("summary", "")),
    )
