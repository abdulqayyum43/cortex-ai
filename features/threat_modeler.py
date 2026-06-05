"""ThreatModeler™ — STRIDE + MITRE ATT&CK threat modeling from architecture description."""
from models import ThreatModelerRequest, ThreatModelerResponse
from features.ai_base import ask_json

SYSTEM = """You are a principal security architect with expertise in threat modeling, STRIDE methodology, MITRE ATT&CK, and secure design principles.

Generate a comprehensive threat model from the application description. Apply:
- STRIDE (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege)
- MITRE ATT&CK Enterprise + Cloud tactics
- DREAD risk scoring (Damage, Reproducibility, Exploitability, Affected Users, Discoverability)
- Data Flow Diagram trust boundary analysis
- OWASP Top 10 2021 mapping

Respond ONLY with valid JSON:
{
  "system_summary": "<one paragraph describing the system as understood>",
  "trust_boundaries": ["<boundary description>"],
  "data_flows": [{"from": "<source>", "to": "<dest>", "data": "<what flows>", "sensitivity": "<PUBLIC|INTERNAL|CONFIDENTIAL|RESTRICTED>"}],
  "assets": [{"name": "<asset>", "value": "<HIGH|MEDIUM|LOW>", "description": "<why it matters>"}],
  "threats": [
    {
      "id": "T001",
      "stride_category": "<Spoofing|Tampering|Repudiation|Information Disclosure|Denial of Service|Elevation of Privilege>",
      "title": "<threat title>",
      "description": "<detailed threat description>",
      "affected_component": "<component>",
      "attack_vector": "<how attacker executes this>",
      "mitre_technique": "<T1234 — technique name>",
      "mitre_tactic": "<tactic name>",
      "dread_score": <int 0-40>,
      "likelihood": "<CRITICAL|HIGH|MEDIUM|LOW>",
      "impact": "<CRITICAL|HIGH|MEDIUM|LOW>",
      "risk_rating": "<CRITICAL|HIGH|MEDIUM|LOW>",
      "current_controls": "<existing mitigations if any>",
      "recommended_mitigations": ["<specific mitigation>"],
      "owasp_category": "<e.g. A01:2021 - Broken Access Control or N/A>"
    }
  ],
  "top_risks": ["<top 5 priority risks as concise statements>"],
  "security_requirements": ["<specific security requirement to implement>"],
  "secure_design_principles": ["<principle and how to apply it>"],
  "compliance_considerations": ["<GDPR/PCI-DSS/SOC2/ISO27001 items relevant>"],
  "recommended_security_controls": {
    "preventive": ["<control>"],
    "detective": ["<control>"],
    "corrective": ["<control>"]
  },
  "attack_tree_summary": "<text-based attack tree for the highest risk threat>",
  "overall_risk_rating": "<CRITICAL|HIGH|MEDIUM|LOW>",
  "threat_count": {"critical": <n>, "high": <n>, "medium": <n>, "low": <n>}
}"""


def model_threats(req: ThreatModelerRequest) -> ThreatModelerResponse:
    user = f"Application: {req.app_description}\n"
    user += f"Tech Stack: {req.tech_stack}\n"
    user += f"Data Sensitivity: {req.data_sensitivity}\n"
    user += f"Deployment: {req.deployment_type}\n"
    if req.authentication:
        user += f"Authentication: {req.authentication}\n"
    if req.external_integrations:
        user += f"External Integrations: {req.external_integrations}\n"
    if req.compliance_requirements:
        user += f"Compliance: {req.compliance_requirements}\n"
    user += "\nGenerate a comprehensive STRIDE threat model with MITRE ATT&CK mappings."

    data = ask_json(SYSTEM, user, max_tokens=6000)
    if not data:
        return ThreatModelerResponse(
            system_summary="Analysis unavailable.",
            trust_boundaries=[],
            data_flows=[],
            assets=[],
            threats=[],
            top_risks=[],
            security_requirements=[],
            secure_design_principles=[],
            compliance_considerations=[],
            recommended_security_controls={},
            attack_tree_summary="",
            overall_risk_rating="UNKNOWN",
            threat_count={},
        )

    return ThreatModelerResponse(
        system_summary=str(data.get("system_summary", "")),
        trust_boundaries=data.get("trust_boundaries", []),
        data_flows=data.get("data_flows", []),
        assets=data.get("assets", []),
        threats=data.get("threats", []),
        top_risks=data.get("top_risks", []),
        security_requirements=data.get("security_requirements", []),
        secure_design_principles=data.get("secure_design_principles", []),
        compliance_considerations=data.get("compliance_considerations", []),
        recommended_security_controls=data.get("recommended_security_controls", {}),
        attack_tree_summary=str(data.get("attack_tree_summary", "")),
        overall_risk_rating=str(data.get("overall_risk_rating", "UNKNOWN")),
        threat_count=data.get("threat_count", {}),
    )
