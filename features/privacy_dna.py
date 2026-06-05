"""Privacy DNA™ — Personal Digital Exposure Analyzer.

Analyzes what personal information a person has shared online (or about to share)
and generates a complete digital exposure profile — showing exactly what attackers,
data brokers, stalkers, or nosy employers can find about them.

UNIQUE: Generates a "Privacy DNA" score across 8 life domains, with a personalized
data broker opt-out checklist and identity theft risk timeline.
"""
import hashlib
from features.ai_base import ask_json
from models import PrivacyDNARequest, PrivacyDNAResponse


SYSTEM = """You are a privacy expert and OSINT (Open Source Intelligence) analyst who
specializes in digital footprint assessment and personal data exposure. Your job is to
analyze personal information that someone has shared or is about to share, and produce
a comprehensive Privacy DNA report — showing what is exposed, who can find it, how it
can be misused, and exactly how to reduce the exposure.

You assess exposure across 8 privacy domains:
1. IDENTITY — Full name, IC/passport number, DOB, nationality
2. CONTACT — Phone, email, home address, workplace address
3. FINANCIAL — Bank, income, spending habits, debt, employment
4. SOCIAL — Relationships, family members, friends, social circle
5. LOCATION — Home, work, regular locations, travel patterns
6. BEHAVIORAL — Daily routines, habits, preferences, interests
7. DIGITAL — Devices, accounts, passwords, browsing behavior
8. PROFESSIONAL — Job title, employer, salary, career history

For each exposed item, assess:
- Who can find it (hackers, employers, stalkers, data brokers, scammers)
- How it can be misused (identity theft, targeted phishing, physical harm)
- How hard it is to remove (easy/medium/hard/impossible)

Respond ONLY with valid JSON:
{
  "privacy_score": <0-100, higher = more private>,
  "exposure_grade": "<A|B|C|D|F>",
  "identity_theft_risk": "<critical|high|medium|low>",
  "stalking_risk": "<critical|high|medium|low>",
  "targeted_phishing_risk": "<critical|high|medium|low>",
  "exposed_domains": {
    "identity": <0-100>,
    "contact": <0-100>,
    "financial": <0-100>,
    "social": <0-100>,
    "location": <0-100>,
    "behavioral": <0-100>,
    "digital": <0-100>,
    "professional": <0-100>
  },
  "exposed_data_points": [
    {
      "category": "<identity|contact|financial|social|location|behavioral|digital|professional>",
      "data": "<the specific exposed piece of information>",
      "source": "<where this was found/shared>",
      "who_can_find": ["<employer>", "<stalker>", "<hacker>", "<data_broker>", "<scammer>"],
      "misuse_scenarios": ["<how this can be weaponized>"],
      "severity": "<critical|high|medium|low>",
      "removability": "<easy|medium|hard|impossible>"
    }
  ],
  "attack_scenarios": [
    {
      "attack_type": "<identity_theft|spear_phishing|physical_stalking|financial_fraud|account_takeover>",
      "how_your_data_enables_it": "<step by step how exposed data leads to this attack>",
      "likelihood": "<high|medium|low>",
      "potential_damage": "<financial and personal impact>"
    }
  ],
  "data_broker_exposure": {
    "estimated_brokers_holding_data": <number>,
    "top_brokers": ["<broker name>"],
    "opt_out_priority": ["<broker to opt out of first>"]
  },
  "digital_shadow": "<narrative description of what an investigator or stalker could build from this data>",
  "cleanup_roadmap": [
    {
      "priority": <1-10>,
      "action": "<specific thing to do>",
      "platform": "<where to do it>",
      "effort": "<5 min|30 min|1 hour|ongoing>",
      "impact": "<what risk this removes>"
    }
  ],
  "immediate_risks": ["<risk that exists RIGHT NOW that needs action today>"],
  "privacy_dna_code": "<generated code like PD-XXXX-XXXX representing this exposure profile>",
  "executive_summary": "<2-3 sentence plain English summary of the situation>"
}"""


def _generate_privacy_code(content: str) -> str:
    h = hashlib.sha256(content.encode()).hexdigest()[:8].upper()
    return f"PD-{h[:4]}-{h[4:8]}"


def analyze_privacy_dna(req: PrivacyDNARequest) -> PrivacyDNAResponse:
    privacy_code = _generate_privacy_code(req.content)

    user = f"""Analyze this personal information/digital footprint for privacy exposure:

Analysis Context: {req.context or 'General privacy audit'}
Information Source: {req.source_type}

--- PERSONAL DATA TO ANALYZE ---
{req.content}
--- END ---

Generate a complete Privacy DNA report. Be specific about what an attacker, stalker,
data broker, or nosy employer could learn, and give a prioritized cleanup roadmap.
Privacy DNA code should start with: {privacy_code}

Assume the person asking is a non-technical user who wants to understand their
risk in plain English and take action immediately."""

    data = ask_json(SYSTEM, user, max_tokens=5000)

    if not data:
        return PrivacyDNAResponse(
            privacy_score=50,
            exposure_grade="C",
            identity_theft_risk="medium",
            stalking_risk="medium",
            targeted_phishing_risk="medium",
            exposed_domains={},
            exposed_data_points=[],
            attack_scenarios=[],
            data_broker_exposure={},
            digital_shadow="Analysis failed.",
            cleanup_roadmap=[],
            immediate_risks=[],
            privacy_dna_code=privacy_code,
            executive_summary="Analysis failed — please try again.",
        )

    return PrivacyDNAResponse(
        privacy_score=int(data.get("privacy_score", 50)),
        exposure_grade=data.get("exposure_grade", "C"),
        identity_theft_risk=data.get("identity_theft_risk", "medium"),
        stalking_risk=data.get("stalking_risk", "medium"),
        targeted_phishing_risk=data.get("targeted_phishing_risk", "medium"),
        exposed_domains=data.get("exposed_domains", {}),
        exposed_data_points=data.get("exposed_data_points", []),
        attack_scenarios=data.get("attack_scenarios", []),
        data_broker_exposure=data.get("data_broker_exposure", {}),
        digital_shadow=data.get("digital_shadow", ""),
        cleanup_roadmap=data.get("cleanup_roadmap", []),
        immediate_risks=data.get("immediate_risks", []),
        privacy_dna_code=data.get("privacy_dna_code", privacy_code),
        executive_summary=data.get("executive_summary", ""),
    )
