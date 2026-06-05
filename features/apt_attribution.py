"""APT Attribution Engine — Nation-State & Criminal Group Attribution.

Uses AI to attribute attack patterns to known APT groups with confidence scores,
MITRE ATT&CK group mapping, and campaign similarities. Enterprise-only feature.
"""
from features.ai_base import ask_json
from models import APTAttributionRequest, APTAttributionResponse

KNOWN_APT_GROUPS = """
Known APT Groups Reference:
- Lazarus Group (APT38) — North Korea — financial theft, crypto, supply chain
- Sandworm (APT44) — Russia/GRU — critical infrastructure, wiper malware, Ukraine
- APT28 / Fancy Bear — Russia/GRU — political espionage, NATO, elections
- APT29 / Cozy Bear — Russia/SVR — long-term stealth, SolarWinds
- APT41 — China/MSS — dual espionage+financial, healthcare, telecom
- APT10 / Stone Panda — China/MSS — MSP attacks, cloud hopping
- APT1 / Comment Crew — China/PLA — manufacturing, aerospace, defense
- Equation Group — USA/NSA — elite persistence, firmware, air-gap jumping
- DarkSide / REvil / LockBit — Criminal ransomware syndicates
- Scattered Spider — English-speaking, social engineering experts
- TA505 — Russian criminal, CLOP ransomware, financial sector
- FIN7 — Criminal, POS malware, restaurant/retail
- Kimsuky — North Korea — reconnaissance, South Korea, think tanks
- MuddyWater — Iran/MOIS — Middle East, telecom, government
- APT33 / Shamoon — Iran/IRGC — energy sector, destructive wiper
- Turla / Snake — Russia/FSB — long-term espionage, embassies, backdoors
"""

SYSTEM = f"""You are a world-class threat intelligence analyst specializing in APT attribution.
Your job is to analyze attack patterns, malware code, IOCs, TTPs, or logs and attribute them
to known threat actors with confidence scores and detailed reasoning.

{KNOWN_APT_GROUPS}

Attribution methodology:
1. TTP fingerprinting (most reliable)
2. Infrastructure overlap (IPs, domains, certs)
3. Malware code similarity and reuse
4. Targeting patterns (who they go after)
5. Timing patterns (working hours, holidays)
6. Language artifacts in malware
7. Operational security mistakes

Respond ONLY with valid JSON:
{{
  "primary_attribution": {{
    "group": "<group name or 'Unknown'",
    "nation_state": "<country or 'Criminal' or 'Unknown'>",
    "confidence": <0-100>,
    "confidence_level": "<low|medium|high|very_high>",
    "reasoning": "<why this group>"
  }},
  "alternative_attributions": [
    {{"group": "<name>", "nation_state": "<country>", "confidence": <0-100>, "reason": "<why possible>"}}
  ],
  "matching_ttps": [
    {{"ttp": "<technique>", "mitre_id": "T1234", "group_overlap": "<groups that use this>"}}
  ],
  "mitre_groups": ["<G0032 - Lazarus Group>"],
  "iocs_identified": [
    {{"type": "domain|ip|hash|pattern", "value": "<ioc>", "significance": "<what it tells us>"}}
  ],
  "campaign_similarities": [
    {{"campaign": "<known campaign name>", "year": "<year>", "similarity": <0-100>, "details": "<how they match>"}}
  ],
  "false_flag_indicators": ["<signs this may be a false flag>"],
  "targeting_profile": "<what type of targets this actor typically goes after>",
  "motivation": "<financial|espionage|disruption|destruction|hacktivism>",
  "sophistication_level": "<1-10 scale>",
  "analyst_notes": "<key observations, caveats, uncertainties>",
  "attribution_summary": "<2-sentence executive summary of attribution>"
}}"""


def attribute_apt(req: APTAttributionRequest) -> APTAttributionResponse:
    user = f"""Attribute this threat activity to known APT groups:

Content Type: {req.content_type}
Additional Context: {req.context or 'None'}

--- THREAT INTELLIGENCE ---
{req.content}
--- END ---

Provide detailed attribution analysis with confidence scores."""

    data = ask_json(SYSTEM, user, max_tokens=4000)

    if not data:
        return APTAttributionResponse(
            primary_attribution={"group": "Unknown", "nation_state": "Unknown", "confidence": 0,
                                  "confidence_level": "low", "reasoning": "Analysis failed"},
            alternative_attributions=[],
            matching_ttps=[],
            mitre_groups=[],
            iocs_identified=[],
            campaign_similarities=[],
            false_flag_indicators=[],
            targeting_profile="Unknown",
            motivation="unknown",
            sophistication_level="Unknown",
            analyst_notes="Attribution analysis failed.",
            attribution_summary="Unable to perform APT attribution.",
        )

    return APTAttributionResponse(
        primary_attribution=data.get("primary_attribution", {}),
        alternative_attributions=data.get("alternative_attributions", []),
        matching_ttps=data.get("matching_ttps", []),
        mitre_groups=data.get("mitre_groups", []),
        iocs_identified=data.get("iocs_identified", []),
        campaign_similarities=data.get("campaign_similarities", []),
        false_flag_indicators=data.get("false_flag_indicators", []),
        targeting_profile=data.get("targeting_profile", ""),
        motivation=data.get("motivation", "unknown"),
        sophistication_level=str(data.get("sophistication_level", "Unknown")),
        analyst_notes=data.get("analyst_notes", ""),
        attribution_summary=data.get("attribution_summary", ""),
    )
