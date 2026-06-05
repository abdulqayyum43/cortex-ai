"""Comment Checker — detect, score, and remove AI-slop comments from code."""
import re
import json
from typing import List
from .ai_base import ask

# ── Slop pattern definitions ─────────────────────────────────────────────────
# Each tuple: (regex, reason, severity)

SLOP_PATTERNS: List[tuple] = [
    # Structural restatements — say what the code already says
    (r'#\s*This (function|method|class|code) (does|is|handles|implements|provides|accepts|returns)', "Structural restatement", "high"),
    (r'#\s*This is (a|an|the) \w+', "State-the-obvious comment", "medium"),
    (r'#\s*Helper (function|method) (to|for|that)', "Over-explained helper name", "medium"),

    # Obvious operation descriptions
    (r'#\s*Initialize(s|d)?(\s+the)? \w+', "Trivial init description", "medium"),
    (r'#\s*Returns?\s+\w[\w\s]{0,25}$', "Trivial return description", "medium"),
    (r'#\s*Sets?\s+the\s+\w+', "Trivial setter description", "medium"),
    (r'#\s*Gets?\s+the\s+\w+', "Trivial getter description", "medium"),
    (r'#\s*Calls?\s+(the\s+)?\w+\s+(function|method)', "Call description", "low"),

    # Narrative / step-by-step
    (r'#\s*(Here we|We (then|now|also|first|next)|Now we)', "Narrative comment (step-by-step)", "high"),
    (r'#\s*The following .{0,40}$', "Vague preamble", "medium"),
    (r'#\s*Next,?\s+we', "Sequential narrative", "medium"),
    (r'#\s*Finally,?\s+we', "Sequential narrative", "low"),

    # Filler phrases
    (r'#\s*(Simply|Just|Basically|Essentially|Note that)\s', "Filler-word comment", "medium"),
    (r'#\s*This is (simple|straightforward|self-explanatory|obvious)', "Condescending comment", "high"),

    # Empty or stub comments
    (r'#\s*TODO\s*[:：]?\s*$', "Empty TODO", "high"),
    (r'#\s*Note\s*[:：]?\s*$', "Empty note", "high"),
    (r'#\s*FIXME\s*[:：]?\s*$', "Empty FIXME", "high"),
    (r'#\s*---+\s*$', "Decorative separator only", "low"),

    # AI tell-tale patterns
    (r'#\s*This (ensures?|allows?|enables?) (us to|the (user|system|code) to)', "AI process narration", "high"),
    (r'#\s*(In (this|the) (function|method|class|case)|At this point)', "Scope narration", "medium"),
    (r'#\s*We (use|create|define|call|import|check|validate)', "Narrative we-verb", "medium"),
    (r'#\s*The (above|below|following) (code|function|snippet|example)', "Meta-reference", "medium"),
    (r'#\s*As (mentioned|noted|described|discussed) (above|below|earlier)', "Self-referential", "medium"),
]

CHECKER_SYSTEM = """You are a brutally honest senior engineer reviewing comment quality.

Evaluate comments on one principle: does this comment convey information that CANNOT be
inferred by reading the code itself? If no — it's slop.

GOOD comments explain:
- WHY a non-obvious decision was made
- A business rule or domain constraint
- A workaround for a known bug/limitation (with issue link if possible)
- Performance or security reasoning
- Gotchas that burned someone before

SLOP comments:
- Restate what the code already says
- Describe the "what" when the "what" is obvious from the name
- Narrate steps ("first we... then we... finally we...")
- Use filler phrases ("simply", "just", "note that", "essentially")
- Are generic enough to apply to any function

Return ONLY valid JSON (no explanation outside):
{
  "slop_comments": [
    {"line": 5, "text": "# This function processes...", "reason": "why it's slop", "severity": "high|medium|low"}
  ],
  "good_comments": [
    {"line": 12, "text": "# Work around CPython GIL...", "reason": "why it's valuable"}
  ],
  "cleaned_code": "full code with all slop removed, good comments preserved",
  "slop_count": 3,
  "good_count": 1,
  "quality_score": 0-100,
  "verdict": "one sentence summary"
}"""


def _regex_scan(code: str) -> List[dict]:
    """Fast pre-scan using regex patterns. Returns findings with line numbers."""
    hits = []
    lines = code.split("\n")
    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped.startswith("#"):
            continue
        for pattern, reason, severity in SLOP_PATTERNS:
            if re.search(pattern, stripped, re.IGNORECASE):
                hits.append({
                    "line": i,
                    "text": stripped,
                    "reason": reason,
                    "severity": severity,
                    "source": "regex",
                })
                break
    return hits


def _score_from_regex(slop_hits: List[dict], total_comment_lines: int) -> int:
    """Compute a quality score based on regex hits."""
    if total_comment_lines == 0:
        return 100
    severity_weights = {"high": 15, "medium": 8, "low": 3}
    penalty = sum(severity_weights.get(h["severity"], 5) for h in slop_hits)
    return max(0, min(100, 100 - penalty))


def check_comments(code: str, language: str = "python") -> dict:
    """
    Full comment quality analysis.
    Returns slop findings, cleaned code, and quality score.
    """
    # Count comment lines for scoring
    comment_chars = {"python": "#", "ruby": "#", "bash": "#",
                     "javascript": "//", "typescript": "//",
                     "java": "//", "go": "//", "rust": "//", "cpp": "//"}
    comment_char = comment_chars.get(language.lower(), "#")
    comment_lines = [l for l in code.split("\n") if l.strip().startswith(comment_char)]
    total_comments = len(comment_lines)

    # Always run regex scan first (fast, no API cost)
    regex_hits = _regex_scan(code)

    # Only call LLM if there are comments worth analyzing
    if total_comments == 0:
        return {
            "slop_comments": [],
            "good_comments": [],
            "cleaned_code": code,
            "slop_count": 0,
            "good_count": 0,
            "quality_score": 100,
            "verdict": "No comments found.",
            "regex_findings": [],
        }

    try:
        text = ask(CHECKER_SYSTEM, (
            f"Language: {language}\nTotal comment lines: {total_comments}\n\n"
            f"```{language}\n{code}\n```"
        ), max_tokens=4096)
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            result = json.loads(match.group())
            result["regex_findings"] = regex_hits
            # Merge regex findings into slop_comments if LLM missed them
            llm_lines = {s["line"] for s in result.get("slop_comments", [])}
            for hit in regex_hits:
                if hit["line"] not in llm_lines:
                    result["slop_comments"].append(hit)
            result["slop_count"] = len(result["slop_comments"])
            return result
    except Exception:
        pass

    # Fallback to regex only
    score = _score_from_regex(regex_hits, total_comments)
    return {
        "slop_comments": regex_hits,
        "good_comments": [],
        "cleaned_code": code,
        "slop_count": len(regex_hits),
        "good_count": 0,
        "quality_score": score,
        "verdict": f"Regex-only scan: {len(regex_hits)} slop comments detected.",
        "regex_findings": regex_hits,
    }
