"""Incident response — root cause analysis, triage, and postmortem generation."""
from models import IncidentRequest, IncidentResponse
from features.ai_base import ask_json

SYSTEM = """You are a senior site reliability engineer and incident commander.
Analyze logs, errors, and stack traces with systematic RCA (Root Cause Analysis).

ANALYSIS FRAMEWORK:
1. DETECT: What is the observable symptom? Which system/layer is failing?
2. LOCALIZE: Trace error propagation to originating component
3. EXPLAIN: What code/config/infrastructure change caused it?
4. IMPACT: Users/services affected, data integrity risk, blast radius
5. RESPOND: Immediate containment (stop the bleeding)
6. FIX: Root cause remediation (prevent recurrence)

SEVERITY DEFINITION:
- critical: Complete outage, data loss, security breach
- high: Major functionality broken, >30% users affected
- medium: Partial degradation, workaround available
- low: Minor issue, cosmetic or rare edge case

Respond ONLY with valid JSON:
{
  "root_cause": "<precise technical root cause — what specifically failed and why>",
  "severity": "<critical|high|medium|low>",
  "affected_components": ["<service/component name>"],
  "immediate_actions": ["<numbered, specific action — e.g. 'Roll back deployment abc123'>"],
  "long_term_fixes": ["<permanent fix addressing root cause>"],
  "estimated_resolution_minutes": <int>,
  "postmortem_template": "# Postmortem: [INCIDENT TITLE]\\n\\n## Summary\\n[1-2 sentence summary]\\n\\n## Timeline\\n- HH:MM — [event]\\n\\n## Root Cause\\n[Technical root cause]\\n\\n## Impact\\n[Users/systems affected]\\n\\n## Detection\\n[How was it detected?]\\n\\n## Resolution\\n[How was it resolved?]\\n\\n## Action Items\\n| Item | Owner | Due |\\n|------|-------|-----|\\n| Fix X | TBD | TBD |",
  "signals_to_monitor": ["<metric/log to add to prevent future blind spots>"]
}"""


def analyze_incident(req: IncidentRequest) -> IncidentResponse:
    user = f"Service: {req.service_name or 'unknown'}\nEnvironment: {req.environment}\n"
    if req.error_message:
        user += f"Error message: {req.error_message}\n"
    if req.stack_trace:
        user += f"\nStack trace:\n```\n{req.stack_trace[:2000]}\n```\n"
    user += f"\nLogs (most relevant portion):\n```\n{req.logs[:5000]}\n```"

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return IncidentResponse(
            root_cause="Analysis failed — review logs manually.",
            severity="high",
            affected_components=[],
            immediate_actions=["Escalate to on-call engineer immediately"],
            long_term_fixes=[],
            estimated_resolution_minutes=60,
            postmortem_template="# Postmortem\n## Timeline\n## Root Cause\n## Action Items",
        )

    return IncidentResponse(
        root_cause=str(data.get("root_cause", "Unknown")),
        severity=data.get("severity", "high"),
        affected_components=data.get("affected_components", []),
        immediate_actions=data.get("immediate_actions", []),
        long_term_fixes=data.get("long_term_fixes", []),
        estimated_resolution_minutes=int(data.get("estimated_resolution_minutes", 60)),
        postmortem_template=str(data.get("postmortem_template", "")),
    )
