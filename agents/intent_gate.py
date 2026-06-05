"""IntentGate — analyze true user intent, classify complexity, route to the right agent."""
import json
import re
from typing import Optional
import anthropic
from config import settings

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

INTENT_SYSTEM = """You are IntentGate — the request intelligence layer for Cortex AI.

Your job: determine the TRUE intent of a request before any agent acts on it.
Most requests are under-specified. Surface what the user actually wants to achieve,
not just what they literally said.

TASK TYPES:
- code_implementation: write new code, add features
- debugging: fix broken behavior, runtime errors
- refactoring: restructure without changing behavior
- research: investigate options, recommend approach
- documentation: write or update docs
- architecture: design systems, plan structure
- devops: deploy, CI/CD, infra, containers
- testing: write tests, increase coverage
- security: audit, fix vulnerabilities
- explanation: explain existing code or concepts
- question: factual question, no code changes needed

COMPLEXITY:
- simple: single file change, clear spec, <30min work
- medium: multi-file, some design decisions needed
- complex: cross-cutting, significant design work, multiple agents useful
- ultrawork: large-scale, multi-session, all agents needed, loops expected

ROUTING:
- core_agent: simple tasks, single agent
- hephaestus: pure implementation work
- oracle: research/architecture only
- librarian: documentation only
- explore: codebase understanding only
- sisyphus: complex multi-faceted tasks (auto-assigns specialists)
- ultrawork: maximum effort, all agents, loops until done
- ralph_loop: tasks with many sequential todos to track

Return ONLY valid JSON:
{
  "surface_request": "literal interpretation",
  "true_intent": "actual underlying goal",
  "task_type": "one of the types above",
  "complexity": "simple|medium|complex|ultrawork",
  "confidence": 0.0-1.0,
  "scope": {
    "files_likely_affected": ["rough estimate"],
    "estimated_tokens": 1000,
    "breaking_change_risk": "none|low|medium|high"
  },
  "clarification_needed": true/false,
  "clarifying_questions": ["only if clarification_needed"],
  "recommended_routing": "the routing option",
  "recommended_agents": ["agent names"],
  "context_hints": ["what context agents need"],
  "warnings": ["potential issues or risks to flag"]
}"""

# Fast pattern matching for obvious simple requests
_SIMPLE_PATTERNS = [
    (r'\b(explain|what is|how does|what does)\b', "explanation", "core_agent"),
    (r'\b(rename|find all|search for)\b', "refactoring", "hephaestus"),
    (r'\b(add (a |an )?(test|spec))\b', "testing", "hephaestus"),
    (r'\b(fix (the |a |this )?bug|debug|not working)\b', "debugging", "hephaestus"),
    (r'\b(write docs|update readme|document)\b', "documentation", "librarian"),
    (r'\b(should I|what\'s better|compare|tradeoff|recommend)\b', "research", "oracle"),
]

_ULTRAWORK_SIGNALS = [
    r'\b(entire|whole|full|complete|everything|all of|end[- ]to[- ]end|production.ready)\b',
    r'\b(don\'t stop|keep going|loop|iterate|until (done|complete|finished))\b',
    r'\b(refactor (the )?(entire|whole|all)|migrate (the )?(whole|entire))\b',
    r'\bulw\b',
]


def _fast_classify(request: str) -> Optional[dict]:
    """Quick pattern-based classification for obvious cases."""
    req_lower = request.lower()

    for pattern in _ULTRAWORK_SIGNALS:
        if re.search(pattern, req_lower):
            return None  # Let LLM handle ultrawork — needs careful analysis

    for pattern, task_type, routing in _SIMPLE_PATTERNS:
        if re.search(pattern, req_lower) and len(request.split()) < 25:
            return {
                "surface_request": request,
                "true_intent": request,
                "task_type": task_type,
                "complexity": "simple",
                "confidence": 0.75,
                "scope": {"files_likely_affected": [], "estimated_tokens": 2000, "breaking_change_risk": "none"},
                "clarification_needed": False,
                "clarifying_questions": [],
                "recommended_routing": routing,
                "recommended_agents": [routing],
                "context_hints": [],
                "warnings": [],
                "_fast_classified": True,
            }
    return None


class IntentGate:
    """Analyzes intent, classifies complexity, and routes to the right agent mode."""

    async def analyze(self, request: str, context: Optional[str] = None) -> dict:
        # Try fast path first
        fast = _fast_classify(request)
        if fast:
            fast["raw_request"] = request
            return fast

        prompt = f"Request: {request}"
        if context:
            prompt += f"\n\nContext provided:\n{context}"

        response = client.messages.create(
            model=settings.fast_model,
            max_tokens=1024,
            system=INTENT_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                result = json.loads(match.group())
                result["raw_request"] = request
                result.setdefault("warnings", [])
                return result
            except Exception:
                pass

        # Fallback
        return {
            "raw_request": request,
            "surface_request": request,
            "true_intent": request,
            "task_type": "code_implementation",
            "complexity": "medium",
            "confidence": 0.4,
            "scope": {"files_likely_affected": [], "estimated_tokens": 3000, "breaking_change_risk": "low"},
            "clarification_needed": False,
            "clarifying_questions": [],
            "recommended_routing": "core_agent",
            "recommended_agents": ["hephaestus"],
            "context_hints": [],
            "warnings": ["Intent analysis failed — using defaults"],
        }

    async def gate_and_route(self, request: str, context: Optional[str] = None) -> dict:
        """Full intent analysis + routing decision."""
        intent = await self.analyze(request, context)

        # Override routing based on complexity signals
        complexity = intent.get("complexity", "medium")
        routing = intent.get("recommended_routing", "core_agent")

        # Escalate routing if complexity demands it
        if complexity == "ultrawork" and routing not in ("ultrawork", "ralph_loop"):
            routing = "ultrawork"
            intent["routing_escalated"] = True
        elif complexity == "complex" and routing in ("core_agent", "hephaestus"):
            routing = "sisyphus"
            intent["routing_escalated"] = True

        intent["routing"] = routing

        # Add human-readable routing explanation
        routing_labels = {
            "core_agent":  "Single agent — CoreAgent handles this",
            "hephaestus":  "Hephaestus — pure implementation work",
            "oracle":      "Oracle — research/analysis only",
            "librarian":   "Librarian — documentation only",
            "explore":     "Explore — codebase mapping only",
            "sisyphus":    "Sisyphus team — multi-specialist parallel execution",
            "ultrawork":   "UltraWork — all agents, loops until done",
            "ralph_loop":  "Ralph Loop — sequential todo tracking",
        }
        intent["routing_label"] = routing_labels.get(routing, routing)
        return intent
