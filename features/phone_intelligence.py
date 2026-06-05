"""Phone Intelligence™ — Phone Number Risk & Identity Analyzer.

Enter any phone number and instantly know: carrier, country, line type
(mobile/landline/VOIP), spam score, scam call history patterns, and a
safe-to-answer verdict. Protects against vishing, OTP interception,
SMS scams, and fake bank calls.

UNIQUE: Combines telecom intelligence with AI scam pattern analysis.
Essential for anyone receiving unknown calls or SMS in Malaysia/SEA.
"""
from features.ai_base import ask_json
from models import PhoneIntelligenceRequest, PhoneIntelligenceResponse

SYSTEM = """You are a telecom intelligence and fraud analyst specializing in
phone number risk assessment for Malaysia and Southeast Asia. Analyze
phone numbers for fraud risk, carrier information, and scam likelihood.

You have knowledge of:
- Malaysian phone number formats and carrier prefixes (Maxis, Celcom, Digi, U Mobile, TM)
- International country codes and telecom patterns
- VOIP/virtual number indicators (common in scams)
- Known scam call patterns: Macau scam, PDRM impersonation, bank fraud hotlines,
  LHDN fake notices, Telco reward scams, loan shark numbers
- SMS scam patterns: OTP phishing, prize notifications, fake delivery alerts
- Caller ID spoofing techniques
- Robocall and auto-dialer patterns

ANALYSIS DIMENSIONS:
1. Number format validation and parsing
2. Country/region identification
3. Carrier/operator identification (if Malaysian)
4. Line type: mobile / landline / VOIP / toll-free / premium rate
5. Risk indicators: VOIP (high risk), premium rate (high risk), unknown origin
6. Scam type likelihood based on context provided
7. Recommended action

Respond ONLY with valid JSON:
{
  "phone_number": "<formatted number>",
  "is_valid_format": true/false,
  "country": "<country name>",
  "country_code": "<+XX>",
  "region": "<state/city if identifiable>",
  "carrier": "<carrier name or Unknown>",
  "line_type": "<mobile|landline|voip|toll_free|premium_rate|unknown>",
  "line_type_risk": "<low|medium|high>",
  "overall_risk_score": <0-100>,
  "risk_level": "<safe|low|medium|high|critical>",
  "verdict": "<SAFE|SUSPICIOUS|LIKELY_SCAM|SCAM|UNKNOWN>",
  "scam_type_likelihood": [
    {"scam_type": "<name>", "probability": <0-100>, "description": "<brief>"}
  ],
  "risk_indicators": ["<specific red flag>"],
  "safe_indicators": ["<reason it might be legitimate>"],
  "what_they_might_want": "<if scam, what is their goal>",
  "caller_profile": "<description of who typically uses this type of number>",
  "immediate_actions": ["<what to do right now>"],
  "if_you_answered": "<advice if already picked up or replied>",
  "how_to_report": "<where to report in Malaysia>",
  "carrier_details": {
    "name": "<carrier>",
    "country": "<country>",
    "prefix_range": "<e.g. 011-1xxx for U Mobile>",
    "is_mvno": true/false
  },
  "malaysia_context": "<specific Malaysian scam context if applicable>",
  "confidence": <0-100>
}"""


def analyze_phone(req: PhoneIntelligenceRequest) -> PhoneIntelligenceResponse:
    context_part = f"\nAdditional context: {req.context}" if req.context else ""
    msg_part = f"\nMessage received from this number: {req.message_received}" if req.message_received else ""

    user = f"""Analyze this phone number for risk and identity:

Phone Number: {req.phone_number}
Purpose of check: {req.purpose or 'Unknown call/SMS received'}
{context_part}{msg_part}

Provide complete telecom intelligence and scam risk assessment.
Focus on Malaysian/SEA context. Be specific about what this number
pattern suggests and what the caller likely wants."""

    data = ask_json(SYSTEM, user, max_tokens=3000)

    if not data:
        return PhoneIntelligenceResponse(
            phone_number=req.phone_number, is_valid_format=False,
            country="Unknown", country_code="", region="",
            carrier="Unknown", line_type="unknown", line_type_risk="medium",
            overall_risk_score=50, risk_level="medium", verdict="UNKNOWN",
            scam_type_likelihood=[], risk_indicators=[], safe_indicators=[],
            what_they_might_want="", caller_profile="", immediate_actions=[],
            if_you_answered="", how_to_report="", carrier_details={},
            malaysia_context="", confidence=0,
        )

    return PhoneIntelligenceResponse(
        phone_number=data.get("phone_number", req.phone_number),
        is_valid_format=data.get("is_valid_format", True),
        country=data.get("country", "Unknown"),
        country_code=data.get("country_code", ""),
        region=data.get("region", ""),
        carrier=data.get("carrier", "Unknown"),
        line_type=data.get("line_type", "unknown"),
        line_type_risk=data.get("line_type_risk", "medium"),
        overall_risk_score=int(data.get("overall_risk_score", 50)),
        risk_level=data.get("risk_level", "medium"),
        verdict=data.get("verdict", "UNKNOWN"),
        scam_type_likelihood=data.get("scam_type_likelihood", []),
        risk_indicators=data.get("risk_indicators", []),
        safe_indicators=data.get("safe_indicators", []),
        what_they_might_want=data.get("what_they_might_want", ""),
        caller_profile=data.get("caller_profile", ""),
        immediate_actions=data.get("immediate_actions", []),
        if_you_answered=data.get("if_you_answered", ""),
        how_to_report=data.get("how_to_report", ""),
        carrier_details=data.get("carrier_details", {}),
        malaysia_context=data.get("malaysia_context", ""),
        confidence=int(data.get("confidence", 70)),
    )
