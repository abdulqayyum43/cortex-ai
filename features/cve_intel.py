"""CVEIntel™ — CVE & vulnerability intelligence with CVSS, EPSS, PoC status & remediation."""
from models import CVEIntelRequest, CVEIntelResponse
from features.ai_base import ask_json

SYSTEM = """You are a senior vulnerability researcher and threat intelligence analyst with deep expertise in CVE analysis, CVSS scoring, and vulnerability management.

Given a CVE ID, package name, or vulnerability description, provide comprehensive intelligence including:
- CVSS v3.1 base score, vector string, and component breakdown
- EPSS (Exploit Prediction Scoring System) probability
- Known exploitation status (in-the-wild, PoC public, weaponized)
- Affected versions and patch status
- Real-world attack scenarios
- Remediation priority and timeline recommendations
- MITRE ATT&CK technique mappings

Respond ONLY with valid JSON:
{
  "cve_id": "<CVE-YYYY-NNNNN or assigned ID>",
  "title": "<short descriptive title>",
  "description": "<clear technical description>",
  "cvss_score": <float 0.0-10.0>,
  "cvss_severity": "<CRITICAL|HIGH|MEDIUM|LOW|INFO>",
  "cvss_vector": "<CVSS:3.1/AV:.../...>",
  "cvss_breakdown": {
    "attack_vector": "<Network|Adjacent|Local|Physical>",
    "attack_complexity": "<Low|High>",
    "privileges_required": "<None|Low|High>",
    "user_interaction": "<None|Required>",
    "scope": "<Unchanged|Changed>",
    "confidentiality": "<None|Low|High>",
    "integrity": "<None|Low|High>",
    "availability": "<None|Low|High>"
  },
  "epss_score": <float 0.0-1.0>,
  "epss_percentile": <int 0-100>,
  "exploitation_status": "<NOT_EXPLOITED|POC_PUBLIC|EXPLOITED_IN_WILD|WEAPONIZED>",
  "ransomware_associated": <bool>,
  "affected_products": [{"vendor": "<>", "product": "<>", "versions_affected": "<>", "versions_fixed": "<>"}],
  "patch_available": <bool>,
  "patch_details": "<patch version, link, or workaround>",
  "cwe_id": "<CWE-NNN>",
  "cwe_name": "<CWE name>",
  "attack_scenarios": ["<realistic attack scenario>"],
  "mitre_attack_techniques": [{"id": "<T1234>", "name": "<technique name>", "tactic": "<tactic>"}],
  "indicators_of_compromise": ["<IOC pattern>"],
  "remediation_steps": ["<numbered remediation action>"],
  "remediation_priority": "<IMMEDIATE|HIGH|MEDIUM|LOW>",
  "remediation_timeline_days": <int>,
  "workarounds": ["<temporary workaround>"],
  "detection_methods": ["<how to detect exploitation attempts>"],
  "references": ["<NVD, vendor advisory, researcher blog>"],
  "published_date": "<YYYY-MM-DD or estimated>",
  "last_modified": "<YYYY-MM-DD or estimated>",
  "analyst_notes": "<key analyst observations and context>"
}"""


def analyze_cve(req: CVEIntelRequest) -> CVEIntelResponse:
    user = f"Query: {req.query}\n"
    if req.tech_stack:
        user += f"Target tech stack: {req.tech_stack}\n"
    if req.version:
        user += f"Specific version: {req.version}\n"
    user += f"Context: {req.context or 'General vulnerability assessment'}\n"

    data = ask_json(SYSTEM, user, max_tokens=4000)
    if not data:
        return CVEIntelResponse(
            cve_id="UNKNOWN",
            title="Analysis unavailable",
            description="Unable to retrieve CVE intelligence at this time.",
            cvss_score=0.0,
            cvss_severity="UNKNOWN",
            cvss_vector="",
            cvss_breakdown={},
            epss_score=0.0,
            epss_percentile=0,
            exploitation_status="UNKNOWN",
            ransomware_associated=False,
            affected_products=[],
            patch_available=False,
            patch_details="",
            cwe_id="",
            cwe_name="",
            attack_scenarios=[],
            mitre_attack_techniques=[],
            indicators_of_compromise=[],
            remediation_steps=[],
            remediation_priority="MEDIUM",
            remediation_timeline_days=30,
            workarounds=[],
            detection_methods=[],
            references=[],
            published_date="",
            last_modified="",
            analyst_notes="",
        )

    return CVEIntelResponse(
        cve_id=str(data.get("cve_id", "UNKNOWN")),
        title=str(data.get("title", "")),
        description=str(data.get("description", "")),
        cvss_score=float(data.get("cvss_score", 0.0)),
        cvss_severity=str(data.get("cvss_severity", "UNKNOWN")),
        cvss_vector=str(data.get("cvss_vector", "")),
        cvss_breakdown=data.get("cvss_breakdown", {}),
        epss_score=float(data.get("epss_score", 0.0)),
        epss_percentile=int(data.get("epss_percentile", 0)),
        exploitation_status=str(data.get("exploitation_status", "UNKNOWN")),
        ransomware_associated=bool(data.get("ransomware_associated", False)),
        affected_products=data.get("affected_products", []),
        patch_available=bool(data.get("patch_available", False)),
        patch_details=str(data.get("patch_details", "")),
        cwe_id=str(data.get("cwe_id", "")),
        cwe_name=str(data.get("cwe_name", "")),
        attack_scenarios=data.get("attack_scenarios", []),
        mitre_attack_techniques=data.get("mitre_attack_techniques", []),
        indicators_of_compromise=data.get("indicators_of_compromise", []),
        remediation_steps=data.get("remediation_steps", []),
        remediation_priority=str(data.get("remediation_priority", "MEDIUM")),
        remediation_timeline_days=int(data.get("remediation_timeline_days", 30)),
        workarounds=data.get("workarounds", []),
        detection_methods=data.get("detection_methods", []),
        references=data.get("references", []),
        published_date=str(data.get("published_date", "")),
        last_modified=str(data.get("last_modified", "")),
        analyst_notes=str(data.get("analyst_notes", "")),
    )
