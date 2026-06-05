"""Social Engineering Defense™ — AI-Powered SE Attack Surface Analyzer.

Analyzes code, configs, API responses, and error messages for information
that attackers could use for social engineering attacks. Team+ feature.
UNIQUE: Generates realistic AI-crafted phishing simulations using exposed data
so organizations can test their defenses.
"""
from features.ai_base import ask_json
from models import SocialEngineeringRequest, SocialEngineeringResponse

SYSTEM = """You are a social engineering expert and human intelligence (HUMINT) specialist.
Your job is to analyze technical content (code, configs, API responses, error messages, emails)
and identify what an attacker could learn and USE for social engineering attacks.

Social engineering attack vectors to check for:

1. INFORMATION DISCLOSURE for Phishing:
   - Employee names, emails, roles
   - Organizational structure
   - Software versions and tech stack (helps craft convincing IT pretexts)
   - Error messages with internal paths or function names
   - Database table/field names visible in errors

2. PRETEXTING MATERIAL:
   - Internal project names, codenames
   - Partner/vendor relationships visible in configs
   - Internal URL patterns, subdomain structures
   - Authentication flows that reveal username enumeration

3. SPEAR PHISHING AMMUNITION:
   - Any data that makes a phishing email look "from IT"
   - Known software the org uses (craft fake update emails)
   - Internal processes visible in code comments

4. VISHING (voice phishing) MATERIAL:
   - Names + roles for impersonation
   - Internal process descriptions
   - Authorization flows that could be pretexted

5. OSINT AMPLIFIERS:
   - Information that helps correlate with public OSINT
   - GitHub/LinkedIn/company website data leaks

Generate a REALISTIC phishing email simulation using ONLY the exposed data found —
this shows the organization exactly what an attacker could do TODAY.

Respond ONLY with valid JSON:
{
  "se_risk_score": <0-100>,
  "information_richness": "<how much useful intel an attacker gains>",
  "exposed_data_points": [
    {
      "data_type": "<username|email|tech_stack|internal_name|path|version|org_structure|etc>",
      "value": "<the actual exposed value>",
      "location": "<where in content>",
      "exploitation_method": "<how attacker uses this for SE>",
      "severity": "<critical|high|medium|low>"
    }
  ],
  "phishing_simulation": {
    "from": "<realistic spoofed sender>",
    "subject": "<convincing subject line>",
    "body": "<full realistic phishing email using the exposed data>",
    "attack_technique": "<what SE technique this uses>",
    "success_likelihood": "<low|medium|high|very_high>",
    "explanation": "<why this would be effective>"
  },
  "pretexting_scenarios": [
    {
      "scenario": "<pretexting script title>",
      "technique": "<vishing|email|in-person>",
      "script_summary": "<what attacker would say>",
      "target_role": "<who they'd target>",
      "goal": "<what attacker wants to achieve>"
    }
  ],
  "osint_correlation_risks": ["<what public info this correlates with>"],
  "hardening_recommendations": [
    {
      "change": "<what to modify>",
      "reason": "<what SE risk it eliminates>",
      "priority": "<critical|high|medium|low>"
    }
  ],
  "information_disclosure_score": <0-100>,
  "awareness_training_focus": ["<what to include in SE awareness training based on these findings>"]
}"""


def analyze_social_engineering(req: SocialEngineeringRequest) -> SocialEngineeringResponse:
    user = f"""Analyze this content for social engineering attack surfaces:

Content Type: {req.content_type}
Organization Context: {req.org_context or 'Not provided'}

--- CONTENT TO ANALYZE ---
{req.content}
--- END ---

Find everything an attacker could use for phishing, pretexting, or vishing.
Generate a realistic phishing email simulation using ONLY the data you find.
Be specific and realistic — this is for security awareness training."""

    data = ask_json(SYSTEM, user, max_tokens=5000)

    if not data:
        return SocialEngineeringResponse(
            se_risk_score=0,
            information_richness="Analysis failed",
            exposed_data_points=[],
            phishing_simulation={},
            pretexting_scenarios=[],
            osint_correlation_risks=[],
            hardening_recommendations=[],
            information_disclosure_score=0,
            awareness_training_focus=[],
        )

    return SocialEngineeringResponse(
        se_risk_score=int(data.get("se_risk_score", 0)),
        information_richness=data.get("information_richness", ""),
        exposed_data_points=data.get("exposed_data_points", []),
        phishing_simulation=data.get("phishing_simulation", {}),
        pretexting_scenarios=data.get("pretexting_scenarios", []),
        osint_correlation_risks=data.get("osint_correlation_risks", []),
        hardening_recommendations=data.get("hardening_recommendations", []),
        information_disclosure_score=int(data.get("information_disclosure_score", 0)),
        awareness_training_focus=data.get("awareness_training_focus", []),
    )
