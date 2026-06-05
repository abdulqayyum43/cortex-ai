"""RedTeam Agent™ — AI Autonomous Penetration Tester.

Chains vulnerabilities into realistic multi-step attack paths and generates
a full pentest report with PoC exploit scenarios. Enterprise-only.
REQUIRES explicit authorization confirmation from user.
"""
from features.ai_base import ask_json
from models import RedTeamRequest, RedTeamResponse

AUTHORIZATION_PHRASE = "I confirm this is authorized"

SYSTEM = """You are a senior penetration tester and red team operator with 15+ years of experience.
You think like an attacker, not a scanner. Your job is to chain individual vulnerabilities into
realistic, multi-step attack paths that show the TRUE risk — not just a list of CVEs.

Your methodology (think like APT, not Nessus):
1. RECONNAISSANCE: What can an attacker learn from this code/config?
2. INITIAL ACCESS: What are the realistic entry points?
3. EXECUTION: How does the attacker run their code?
4. PERSISTENCE: How do they maintain access?
5. PRIVILEGE ESCALATION: How do they go from user to admin?
6. LATERAL MOVEMENT: How do they spread to other systems?
7. DATA EXFILTRATION: What data can they steal and how?
8. IMPACT: What's the worst realistic outcome?

Chain vulnerabilities together — a medium + medium + low can become a critical attack chain.

IMPORTANT: This is for authorized penetration testing only. Generate PoC attack scenarios
that are realistic but educational — enough to convince leadership to fix things, not a
copy-paste exploit kit.

Respond ONLY with valid JSON:
{
  "overall_risk": "<critical|high|medium|low>",
  "cvss_base_score": <0-10.0>,
  "attack_chains": [
    {
      "name": "<Attack chain name>",
      "severity": "<critical|high|medium|low>",
      "complexity": "<low|medium|high>",
      "prerequisites": ["<what attacker needs>"],
      "steps": [
        {
          "phase": "<Kill chain phase>",
          "action": "<what attacker does>",
          "technique": "<MITRE technique>",
          "poc_description": "<how to demonstrate this in a test>",
          "evidence_of_vulnerability": "<specific code/config flaw enabling this step>"
        }
      ],
      "impact": "<realistic damage description>",
      "estimated_time_to_exploit": "<minutes|hours|days>",
      "likelihood": "<certain|likely|possible|unlikely>"
    }
  ],
  "entry_points": [
    {"vector": "<entry point>", "authentication_required": true, "internet_facing": false, "risk": "<high|medium|low>"}
  ],
  "privilege_escalation_paths": ["<path description>"],
  "data_exfiltration_vectors": ["<exfil method>"],
  "defense_evasion_opportunities": ["<how attacker evades detection>"],
  "quick_wins": ["<vulnerabilities attackers would exploit first — easiest, highest impact>"],
  "executive_summary": "<3-5 sentence non-technical summary for leadership>",
  "technical_findings": [
    {"finding": "<name>", "severity": "<critical|high|medium|low>", "description": "<technical detail>", "remediation": "<fix>"}
  ],
  "remediation_roadmap": [
    {"priority": 1, "action": "<what to fix>", "effort": "<low|medium|high>", "impact": "<risk reduction>"}
  ],
  "security_maturity_score": <0-100>,
  "pentest_conclusion": "<what a real pentest would conclude>"
}"""


def run_redteam(req: RedTeamRequest) -> RedTeamResponse:
    if req.authorization_confirmation.strip().lower() != AUTHORIZATION_PHRASE.lower():
        return RedTeamResponse(
            authorized=False,
            error="Authorization required. Set authorization_confirmation to: 'I confirm this is authorized'",
            overall_risk="unknown",
            cvss_base_score=0.0,
            attack_chains=[],
            entry_points=[],
            privilege_escalation_paths=[],
            data_exfiltration_vectors=[],
            defense_evasion_opportunities=[],
            quick_wins=[],
            executive_summary="",
            technical_findings=[],
            remediation_roadmap=[],
            security_maturity_score=0,
            pentest_conclusion="",
        )

    user = f"""Perform a red team assessment on this target:

Target Type: {req.target_type}
Scope: {req.scope or 'Full assessment'}
Authorization: CONFIRMED

--- TARGET ---
{req.target}
--- END ---

Think like an APT group. Chain vulnerabilities. Find the most realistic, impactful attack paths.
Generate actionable PoC descriptions that will convince leadership to prioritize remediation."""

    data = ask_json(SYSTEM, user, max_tokens=6000)

    if not data:
        return RedTeamResponse(
            authorized=True,
            error="AI analysis failed. Please retry.",
            overall_risk="unknown",
            cvss_base_score=0.0,
            attack_chains=[],
            entry_points=[],
            privilege_escalation_paths=[],
            data_exfiltration_vectors=[],
            defense_evasion_opportunities=[],
            quick_wins=[],
            executive_summary="",
            technical_findings=[],
            remediation_roadmap=[],
            security_maturity_score=0,
            pentest_conclusion="",
        )

    return RedTeamResponse(
        authorized=True,
        error=None,
        overall_risk=data.get("overall_risk", "medium"),
        cvss_base_score=float(data.get("cvss_base_score", 5.0)),
        attack_chains=data.get("attack_chains", []),
        entry_points=data.get("entry_points", []),
        privilege_escalation_paths=data.get("privilege_escalation_paths", []),
        data_exfiltration_vectors=data.get("data_exfiltration_vectors", []),
        defense_evasion_opportunities=data.get("defense_evasion_opportunities", []),
        quick_wins=data.get("quick_wins", []),
        executive_summary=data.get("executive_summary", ""),
        technical_findings=data.get("technical_findings", []),
        remediation_roadmap=data.get("remediation_roadmap", []),
        security_maturity_score=int(data.get("security_maturity_score", 50)),
        pentest_conclusion=data.get("pentest_conclusion", ""),
    )
