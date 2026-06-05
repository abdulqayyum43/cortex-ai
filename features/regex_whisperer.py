"""Regex Whisperer™ — Natural language ↔ regex, bidirectional with explanation and test cases."""
from models import RegexWhispererRequest, RegexWhispererResponse
from features.ai_base import ask_json

SYSTEM = """You are the world's foremost regex expert. You know every regex flavour: Python (re/regex),
JavaScript, Go, Rust, Java, PHP, Ruby, PCRE, POSIX.

You operate in two modes:
1. NATURAL_TO_REGEX: Convert a plain English description into a production-grade regex
2. REGEX_TO_NATURAL: Explain an existing regex in plain English, token by token

For NATURAL_TO_REGEX:
- Write the most precise, efficient regex that solves the problem
- Avoid catastrophic backtracking (no nested quantifiers)
- Use named capture groups where appropriate
- Prefer non-capturing groups (?:) unless capture is needed
- Add anchors ^ $ where appropriate

For REGEX_TO_NATURAL:
- Break down the regex token by token
- Explain each component clearly in plain English
- Identify capture groups and what they match
- Note potential edge cases and limitations

Respond ONLY with valid JSON:
{
  "mode": "<natural_to_regex|regex_to_natural>",
  "regex": "<the regex pattern — escape backslashes for JSON>",
  "flags": "<recommended flags: i, g, m, s, x — with explanation>",
  "plain_english": "<complete natural language explanation of what the regex does>",
  "token_breakdown": [
    {"token": "<regex token>", "meaning": "<plain English meaning>"}
  ],
  "test_cases": [
    {"input": "<test string>", "should_match": true, "captured_groups": {"group_name": "value"}, "note": "<why>"}
  ],
  "non_matching_examples": ["<string that should NOT match — with reason>"],
  "flavour_notes": {"python": "<any Python-specific notes>", "javascript": "<JS notes>", "go": "<Go notes>"},
  "common_pitfalls": ["<potential mistake or edge case to watch>"],
  "optimised_version": "<if the input regex can be improved, show optimised version — else same>",
  "readability_version": "<verbose/x-mode version with comments for documentation>"
}"""


def whisper_regex(req: RegexWhispererRequest) -> RegexWhispererResponse:
    if req.mode == "natural_to_regex":
        user = f"MODE: NATURAL_TO_REGEX\nFlavour: {req.flavour}\nDescription: {req.input}\n"
        if req.examples:
            user += f"Must match these examples: {req.examples}\n"
        if req.non_examples:
            user += f"Must NOT match: {req.non_examples}\n"
    else:
        user = f"MODE: REGEX_TO_NATURAL\nFlavour: {req.flavour}\nRegex to explain: {req.input}\n"
        if req.context:
            user += f"Context: {req.context}\n"

    data = ask_json(SYSTEM, user, max_tokens=3000)
    if not data:
        return RegexWhispererResponse(
            mode=req.mode,
            regex=req.input if req.mode == "regex_to_natural" else ".*",
            flags="",
            plain_english="Unable to process.",
            token_breakdown=[],
            test_cases=[],
            non_matching_examples=[],
            flavour_notes={},
            common_pitfalls=[],
            optimised_version="",
            readability_version="",
        )

    return RegexWhispererResponse(
        mode=str(data.get("mode", req.mode)),
        regex=str(data.get("regex", "")),
        flags=str(data.get("flags", "")),
        plain_english=str(data.get("plain_english", "")),
        token_breakdown=data.get("token_breakdown", []),
        test_cases=data.get("test_cases", []),
        non_matching_examples=data.get("non_matching_examples", []),
        flavour_notes=data.get("flavour_notes", {}),
        common_pitfalls=data.get("common_pitfalls", []),
        optimised_version=str(data.get("optimised_version", "")),
        readability_version=str(data.get("readability_version", "")),
    )
