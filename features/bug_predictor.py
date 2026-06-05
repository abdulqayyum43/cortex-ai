"""Bug prediction — static analysis to flag risky code before it ships."""
from models import BugPredictRequest, BugPredictResponse, BugRisk
from features.ai_base import ask_json

SYSTEM = """You are a principal engineer specializing in defect prediction and static analysis.
Analyze code for latent bugs using pattern-based and semantic analysis:

HIGH-PRIORITY PATTERNS:
- Null/None pointer dereferences (unchecked returns, missing guards)
- Off-by-one errors in loops, slices, indices
- Race conditions: shared mutable state without locks, TOCTOU
- Resource leaks: unclosed files, connections, handles (missing with/try-finally)
- Type coercion bugs: implicit conversions, integer overflow/underflow
- Infinite loops/recursion: missing base case, loop variable not mutated
- Unhandled exceptions in critical paths
- Logic errors: wrong operator (= vs ==), inverted conditions
- Async/await issues: missing await, fire-and-forget without error handling
- SQL/command injection from string concatenation
- Integer arithmetic: division by zero, unsigned overflow
- Comparison issues: using == with floats, comparing objects by reference

Assign probability 0.0-1.0 based on how likely the bug manifests in real use.
Also consider the git diff if provided — new changes introduce the most risk.

Respond ONLY with valid JSON:
{
  "overall_risk": "<critical|high|medium|low>",
  "risk_score": <0-100>,
  "predicted_bugs": [
    {
      "risk_level": "<critical|high|medium|low>",
      "probability": <0.0-1.0>,
      "bug_type": "<specific type e.g. NullPointerException, OffByOne>",
      "location": "<function name or line reference>",
      "description": "<exactly what could go wrong and under what conditions>",
      "prevention": "<specific code fix or pattern to use>"
    }
  ],
  "summary": "<overall risk assessment with most dangerous items highlighted>",
  "safe_patterns": ["<patterns in code that reduce risk>"]
}"""


def predict_bugs(req: BugPredictRequest) -> BugPredictResponse:
    user = f"Language: {req.language}\n"
    if req.git_diff:
        user += f"Git diff (new changes — highest risk area):\n```diff\n{req.git_diff}\n```\n\n"
    user += f"Full code to analyze:\n```{req.language}\n{req.code}\n```"

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return BugPredictResponse(overall_risk="medium", risk_score=50, predicted_bugs=[], summary="Prediction failed.")

    bugs = []
    for b in data.get("predicted_bugs", []):
        try:
            bugs.append(BugRisk(**{k: v for k, v in b.items() if k in BugRisk.model_fields}))
        except Exception:
            pass

    return BugPredictResponse(
        overall_risk=data.get("overall_risk", "medium"),
        risk_score=int(data.get("risk_score", 50)),
        predicted_bugs=bugs,
        summary=str(data.get("summary", "")),
    )
