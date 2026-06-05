"""Dark Web Exposure Monitor™ — Personal Data Breach Intelligence.

Enter your email or phone number to get an AI-powered analysis of what
personal data has likely been exposed in known breaches, what dark web
marketplaces trade this data type, and a step-by-step remediation plan.

UNIQUE: Goes beyond simple breach notification — shows what attackers
CAN DO with your specific exposed data, what crimes you're at risk for,
and a personalized 7-day data lockdown plan.
"""
from features.ai_base import ask_json
from models import DarkWebMonitorRequest, DarkWebMonitorResponse
import hashlib

SYSTEM = """You are a dark web intelligence analyst and personal data breach
specialist. You analyze personal identifiers (email, phone, username) and
provide comprehensive exposure assessments based on known major data breaches,
paste sites, and dark web marketplace activity patterns.

You have knowledge of:
- Major global data breaches: LinkedIn (700M), Facebook (533M), Telegram (500M),
  Malaysian JPN leak (2022), MyMedic data breach, Astro customer data,
  TM subscriber data, Maxis/Celcom/Digi subscriber leaks
- Dark web marketplace categories: fullz, combos, bank logs, email access
- Types of data sold: PII, credentials, financial data, health records
- Attack chains enabled by different data combinations
- Estimated dark web market prices for different data types

EXPOSURE ASSESSMENT:
For email addresses, analyze:
- Service breach likelihood based on domain/service patterns
- Credential stuffing risk (email+password combos)
- Spear phishing risk from exposed PII
- Account takeover chain potential

For phone numbers, analyze:
- SIM swap attack risk
- OTP bypass potential
- SMS phishing (smishing) targeting
- Social engineering risk from carrier data exposure
- Malaysian-specific: MyKad-linked data breach risks

Respond ONLY with valid JSON:
{
  "identifier": "<masked version of input for display>",
  "identifier_type": "<email|phone|username>",
  "overall_exposure_score": <0-100, higher = more exposed>,
  "exposure_grade": "<A|B|C|D|F>",
  "breach_likelihood": "<very_low|low|medium|high|very_high>",
  "estimated_breaches": <estimated number of breaches this data appeared in>,
  "data_types_likely_exposed": [
    {
      "data_type": "<e.g. email address, password hash, name, phone number>",
      "exposure_likelihood": "<low|medium|high|certain>",
      "known_from": "<e.g. LinkedIn 2021, Facebook 2019, or likely from general breach patterns>",
      "sensitivity": "<low|medium|high|critical>"
    }
  ],
  "known_major_breaches_relevant": [
    {
      "breach_name": "<breach name>",
      "year": "<year>",
      "records_affected": "<number>",
      "data_exposed": ["<types of data>"],
      "relevance": "<why this is relevant to the input>"
    }
  ],
  "dark_web_risk": {
    "estimated_market_value": "<price range in USD on dark web>",
    "likely_sold_as": "<fullz|email_combo|phone_fullz|credential_pack>",
    "buyer_profile": "<who buys this type of data and why>",
    "current_demand": "<low|medium|high|very_high>"
  },
  "attack_chains_enabled": [
    {
      "attack": "<attack name>",
      "how_it_works": "<step by step>",
      "probability": "<low|medium|high>",
      "financial_impact": "<potential loss>"
    }
  ],
  "crimes_you_are_at_risk_for": ["<specific crime or fraud type>"],
  "malaysia_specific_risks": ["<risks specific to Malaysian context>"],
  "remediation_plan": {
    "day_1": ["<urgent actions: change passwords, enable 2FA>"],
    "day_2_3": ["<second priority actions>"],
    "day_4_7": ["<complete data lockdown steps>"],
    "ongoing": ["<permanent monitoring and protection steps>"]
  },
  "accounts_to_prioritize": ["<which accounts to secure first and why>"],
  "check_these_services": ["<haveibeenpwned.com, dehashed.com, etc.>"],
  "positive_steps_taken": "<if user has done anything right>",
  "summary": "<2-3 sentence plain English exposure summary>"
}"""


def monitor_dark_web(req: DarkWebMonitorRequest) -> DarkWebMonitorResponse:
    # Create a masked version for display
    identifier = req.identifier
    masked = identifier[:3] + "***" + (identifier[-4:] if len(identifier) > 7 else "")

    user = f"""Analyze this personal identifier for dark web exposure and breach risk:

Identifier Type: {req.identifier_type}
Identifier: {req.identifier}
Additional accounts to check: {req.additional_context or 'None provided'}
Services they commonly use: {req.services_used or 'Not specified'}

Provide a comprehensive dark web exposure analysis. Reference real known
breaches where relevant. Be specific about Malaysian data breach incidents.
This person wants to understand their real risk and exactly what to do."""

    data = ask_json(SYSTEM, user, max_tokens=4000)

    if not data:
        return DarkWebMonitorResponse(
            identifier=masked, identifier_type=req.identifier_type,
            overall_exposure_score=50, exposure_grade="C",
            breach_likelihood="medium", estimated_breaches=0,
            data_types_likely_exposed=[], known_major_breaches_relevant=[],
            dark_web_risk={}, attack_chains_enabled=[],
            crimes_you_are_at_risk_for=[], malaysia_specific_risks=[],
            remediation_plan={}, accounts_to_prioritize=[],
            check_these_services=[], positive_steps_taken="",
            summary="Analysis failed — please try again.",
        )

    return DarkWebMonitorResponse(
        identifier=data.get("identifier", masked),
        identifier_type=data.get("identifier_type", req.identifier_type),
        overall_exposure_score=int(data.get("overall_exposure_score", 50)),
        exposure_grade=data.get("exposure_grade", "C"),
        breach_likelihood=data.get("breach_likelihood", "medium"),
        estimated_breaches=int(data.get("estimated_breaches", 0)),
        data_types_likely_exposed=data.get("data_types_likely_exposed", []),
        known_major_breaches_relevant=data.get("known_major_breaches_relevant", []),
        dark_web_risk=data.get("dark_web_risk", {}),
        attack_chains_enabled=data.get("attack_chains_enabled", []),
        crimes_you_are_at_risk_for=data.get("crimes_you_are_at_risk_for", []),
        malaysia_specific_risks=data.get("malaysia_specific_risks", []),
        remediation_plan=data.get("remediation_plan", {}),
        accounts_to_prioritize=data.get("accounts_to_prioritize", []),
        check_these_services=data.get("check_these_services", []),
        positive_steps_taken=data.get("positive_steps_taken", ""),
        summary=data.get("summary", ""),
    )
