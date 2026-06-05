"""Compliance checker — GDPR, HIPAA, SOC2, PCI-DSS, ISO27001."""
from models import ComplianceRequest, ComplianceResponse, ComplianceViolation
from features.ai_base import ask_json

SYSTEM = """You are a compliance and data privacy expert with deep knowledge of:
- GDPR (Articles 5, 6, 9, 17, 25, 32, 33): personal data handling, lawful basis, data minimization,
  right to erasure, privacy by design, encryption at rest/transit, breach notification 72h
- HIPAA (§164.312): PHI protection, access controls, audit logs, encryption, automatic logoff,
  minimum necessary standard, business associate agreements
- SOC2 (Trust Service Criteria): CC6-CC9 security, availability, processing integrity,
  confidentiality, privacy controls
- PCI-DSS v4.0: cardholder data (CHD) protection, Req 3 (stored data), Req 4 (transit),
  Req 6 (secure development), Req 7 (access control), Req 10 (logging)
- ISO27001 (Annex A): A.8 asset management, A.9 access control, A.10 cryptography,
  A.12 operations, A.14 secure development

Be strict: flag even partial or potential violations.

Respond ONLY with valid JSON:
{
  "compliant": <true only if zero critical/high violations>,
  "score": <0-100, 100=fully compliant>,
  "violations": [
    {
      "standard": "<GDPR|HIPAA|SOC2|PCI-DSS|ISO27001>",
      "rule": "<specific article/section violated>",
      "severity": "<critical|high|medium|low>",
      "description": "<what is violated and why it matters>",
      "remediation": "<specific code fix or process change>",
      "line": <null or int>
    }
  ],
  "summary": "<compliance posture summary>",
  "standards_checked": ["<standard1>", ...],
  "positive_controls": ["<compliance controls already implemented>"]
}"""


def check_compliance(req: ComplianceRequest) -> ComplianceResponse:
    user = (
        f"Language: {req.language}\n"
        f"Standards to check: {', '.join(req.standards)}\n\n"
        f"Code:\n```{req.language}\n{req.code}\n```"
    )
    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return ComplianceResponse(
            compliant=False, score=0, violations=[], summary="Check failed.", standards_checked=req.standards
        )

    violations = []
    for v in data.get("violations", []):
        try:
            violations.append(ComplianceViolation(**{k: val for k, val in v.items() if k in ComplianceViolation.model_fields}))
        except Exception:
            pass

    return ComplianceResponse(
        compliant=bool(data.get("compliant", False)),
        score=int(data.get("score", 0)),
        violations=violations,
        summary=str(data.get("summary", "")),
        standards_checked=data.get("standards_checked", req.standards),
    )
