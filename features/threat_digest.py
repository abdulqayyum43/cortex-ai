"""Threat Intel Digest™ — Personalized Cybersecurity Threat Briefing.

Generates a personalized threat intelligence briefing based on your industry,
location, tech stack, and role. Like a daily security newspaper written
specifically for you — covering active CVEs, ongoing campaigns, and
immediate action items relevant to YOUR environment.

UNIQUE: No other tool at this price generates personalized threat intel.
Enterprise SIEM/SOAR platforms charge $50k+/year for similar context.
This makes enterprise-grade threat awareness accessible to everyone.
"""
from features.ai_base import ask_json
from models import ThreatDigestRequest, ThreatDigestResponse

SYSTEM = """You are a senior threat intelligence analyst at a top-tier cybersecurity firm.
Your job is to produce a concise, actionable, personalized threat intelligence briefing
for a specific person based on their industry, tech stack, location, and role.

You have knowledge of:
- Current threat landscape as of your training cutoff
- Active APT campaigns targeting specific industries
- Recently disclosed CVEs and their real-world exploitation status
- Ransomware gang activity and their preferred targets
- Industry-specific compliance threats
- Regional threat actor activity (Southeast Asia, global)
- Supply chain attack trends
- Social engineering campaigns targeting specific roles

BRIEFING STRUCTURE:
1. EXECUTIVE SUMMARY — 3 bullets: biggest current threat to them specifically
2. ACTIVE THREATS — Specific threat actors/campaigns currently targeting their sector
3. CVE WATCH LIST — Most relevant recent CVEs for their tech stack (exploited in wild)
4. ATTACK TREND REPORT — What attack types are rising in their industry this quarter
5. INDUSTRY-SPECIFIC SCAMS — Fraud targeting their job role or business type
6. IMMEDIATE ACTION ITEMS — What to do TODAY based on this briefing
7. WATCH LIST — Things to monitor in next 30 days

Personalize aggressively. A Malaysian SME owner has COMPLETELY different threats
than a US enterprise CISO. A React developer has different CVE concerns than a
Python/Django backend developer.

Respond ONLY with valid JSON:
{
  "threat_level": "<critical|elevated|guarded|low>",
  "threat_level_explanation": "<why this specific level for this specific person>",
  "briefing_date": "<today's date context>",
  "profile_summary": "<one line description of who this briefing is for>",
  "executive_bullets": ["<3 most important threats RIGHT NOW for this person>"],
  "active_threats": [
    {
      "actor": "<threat actor name or campaign name>",
      "type": "<APT|ransomware|cybercrime|hacktivism|insider>",
      "targeting_your_sector": true/false,
      "activity_level": "<very_active|active|moderate|low>",
      "primary_method": "<how they attack>",
      "what_they_want": "<data, money, disruption>",
      "relevance_to_you": "<why this matters specifically to this person>",
      "mitre_tactics": ["<primary tactics used>"]
    }
  ],
  "cve_watchlist": [
    {
      "cve_id": "<CVE-YYYY-XXXXX>",
      "affected_product": "<product/library>",
      "severity": "<Critical|High|Medium>",
      "cvss_score": <score>,
      "exploited_in_wild": true/false,
      "patch_available": true/false,
      "your_risk": "<why this affects this person's stack>",
      "immediate_action": "<what to do — patch, workaround, monitor>"
    }
  ],
  "attack_trends": [
    {
      "trend": "<attack trend name>",
      "direction": "<rising|stable|falling>",
      "your_sector_impact": "<specific impact on this industry>",
      "example": "<real or representative example>",
      "defensive_posture": "<how to defend against this trend>"
    }
  ],
  "role_specific_scams": [
    {
      "scam_type": "<name>",
      "how_it_works": "<step by step>",
      "target_role": "<who it targets>",
      "red_flags": ["<warning sign>"],
      "real_world_example": "<case description>"
    }
  ],
  "immediate_action_items": [
    {
      "priority": <1-10>,
      "action": "<specific thing to do today>",
      "reason": "<why now>",
      "time_required": "<estimate>",
      "links_to_threat": "<which threat above this addresses>"
    }
  ],
  "watchlist_next_30_days": ["<thing to monitor>"],
  "regional_alerts": ["<threats specific to their region/country>"],
  "positive_intelligence": ["<security wins, patches, takedowns that reduced risk>"]
}"""


def generate_threat_digest(req: ThreatDigestRequest) -> ThreatDigestResponse:
    user = f"""Generate a personalized threat intelligence briefing for this profile:

Industry/Sector: {req.industry}
Location/Region: {req.location or 'Malaysia / Southeast Asia'}
Tech Stack: {req.tech_stack or 'Not specified'}
Role/Job Title: {req.role or 'Not specified'}
Company Size: {req.company_size or 'SME / small team'}
Specific Concerns: {req.specific_concerns or 'General security awareness'}

Generate a briefing that is 100% relevant to THIS specific person.
Don't give generic advice — make every point directly applicable to their
industry, stack, and location. Include specific threat actor names, CVE IDs,
and real campaign names where applicable."""

    data = ask_json(SYSTEM, user, max_tokens=5000)

    if not data:
        return ThreatDigestResponse(
            threat_level="guarded",
            threat_level_explanation="Analysis failed.",
            briefing_date="",
            profile_summary="",
            executive_bullets=[],
            active_threats=[],
            cve_watchlist=[],
            attack_trends=[],
            role_specific_scams=[],
            immediate_action_items=[],
            watchlist_next_30_days=[],
            regional_alerts=[],
            positive_intelligence=[],
        )

    return ThreatDigestResponse(
        threat_level=data.get("threat_level", "guarded"),
        threat_level_explanation=data.get("threat_level_explanation", ""),
        briefing_date=data.get("briefing_date", ""),
        profile_summary=data.get("profile_summary", ""),
        executive_bullets=data.get("executive_bullets", []),
        active_threats=data.get("active_threats", []),
        cve_watchlist=data.get("cve_watchlist", []),
        attack_trends=data.get("attack_trends", []),
        role_specific_scams=data.get("role_specific_scams", []),
        immediate_action_items=data.get("immediate_action_items", []),
        watchlist_next_30_days=data.get("watchlist_next_30_days", []),
        regional_alerts=data.get("regional_alerts", []),
        positive_intelligence=data.get("positive_intelligence", []),
    )
