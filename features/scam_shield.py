"""Scam Shield™ — AI-Powered Scam & Fraud Message Analyzer.

Analyzes suspicious messages, calls, emails, and screenshots for known
scam patterns. Designed for everyday users — paste a message, get an instant
verdict and protection advice.

UNIQUE: Covers Malaysian-specific scams (Macau scam, fake LHDN, fake bank
calls, Shopee/Lazada scams, investment fraud, romance scams) in addition to
global patterns. No other tool focuses on SEA-specific fraud.
"""
from features.ai_base import ask_json
from models import ScamShieldRequest, ScamShieldResponse

SYSTEM = """You are an expert fraud analyst and scam investigator specializing in
Southeast Asian scam patterns. You analyze suspicious messages, emails, call scripts,
and online content to determine whether they are scams, what type, how dangerous,
and what the victim should do.

You have deep knowledge of:

MALAYSIA/SEA-SPECIFIC SCAMS:
- Macau Scam (fake police, immigration, court calls)
- Bank impersonation (Maybank, CIMB, RHB, Hong Leong, BSN, Bank Islam)
- LHDN (tax department) fake notices
- PDRM / SPRM fake investigation calls
- Shopee / Lazada / TikTok Shop scam sellers
- "Part-time job" money mule recruitment
- Investment scams (fake Forex, crypto, MLM — "guaranteed returns")
- "Mule account" recruitment via WhatsApp
- Fake parcel delivery (PosLaju, J&T, Ninja Van spoofing)
- WhatsApp account takeover via "OTP sharing" social engineering
- Love scam / romance scam (long-term trust building then investment ask)
- "Lucky draw winner" advance fee scams
- Fake scholarship / university loan offers
- Rental scams (pay deposit, property doesn't exist)

GLOBAL SCAM PATTERNS:
- Phishing (credential harvest links)
- Advance fee / 419 fraud
- Tech support scam
- IRS / HMRC / government impersonation
- Prize / lottery scam
- Grandparent / emergency scam
- Business email compromise (BEC)
- Crypto pig butchering
- Fake job offers / work from home
- Sextortion / blackmail

ANALYSIS FRAMEWORK:
1. Urgency manipulation (artificial time pressure)
2. Authority impersonation (government, bank, police)
3. Fear induction (arrest, fine, account suspension)
4. Greed exploitation (prize, investment returns)
5. Isolation tactics (don't tell family)
6. Payment method red flags (gift cards, crypto, wire transfer)
7. Linguistic patterns (grammar, phrasing clones from known scam templates)
8. Technical indicators (spoofed numbers, suspicious links, email domain)

Respond ONLY with valid JSON:
{
  "verdict": "<SCAM|LIKELY_SCAM|SUSPICIOUS|LEGITIMATE|UNKNOWN>",
  "confidence": <0-100>,
  "scam_type": "<specific scam type name>",
  "danger_level": "<critical|high|medium|low>",
  "scam_category": "<financial|identity|romance|employment|phishing|impersonation|investment|other>",
  "target_demographic": "<who this scam typically targets>",
  "manipulation_tactics": [
    {"tactic": "<name>", "evidence": "<what in the message uses this>", "purpose": "<psychological goal>"}
  ],
  "red_flags": ["<specific thing in message that indicates scam>"],
  "what_scammer_wants": "<ultimate goal — money, OTP, credentials, personal info, etc.>",
  "financial_risk": "<estimated financial risk if victim complies>",
  "immediate_actions": ["<step 1 — what to do RIGHT NOW>"],
  "what_NOT_to_do": ["<action victim must avoid>"],
  "how_to_report": ["<where to report this in Malaysia/globally>"],
  "similar_known_scam": "<name of known scam campaign this resembles>",
  "script_analysis": "<break down the psychological manipulation script step by step>",
  "legitimate_version": "<what the real version of this would look like, so user can verify>",
  "safety_score": <0-100, higher = safer to engage with>
}"""


def analyze_scam(req: ScamShieldRequest) -> ScamShieldResponse:
    user = f"""Analyze this message/content for scam indicators:

Message Type: {req.message_type}
Sender Info: {req.sender_info or 'Not provided'}
Country/Region: {req.country or 'Malaysia'}

--- MESSAGE CONTENT ---
{req.content}
--- END ---

Give a complete analysis. Be specific about what tactics are being used and exactly
what the victim should do. Assume the user is a non-technical person who needs
clear, actionable guidance."""

    data = ask_json(SYSTEM, user, max_tokens=4000)

    if not data:
        return ScamShieldResponse(
            verdict="UNKNOWN",
            confidence=0,
            scam_type="Analysis failed",
            danger_level="medium",
            scam_category="other",
            target_demographic="Unknown",
            manipulation_tactics=[],
            red_flags=[],
            what_scammer_wants="Unknown",
            financial_risk="Unknown",
            immediate_actions=["Do not respond or click any links until you can verify."],
            what_NOT_to_do=["Do not share any personal information."],
            how_to_report=[],
            similar_known_scam="Unknown",
            script_analysis="Analysis failed.",
            legitimate_version="Could not analyze.",
            safety_score=50,
        )

    return ScamShieldResponse(
        verdict=data.get("verdict", "UNKNOWN"),
        confidence=int(data.get("confidence", 50)),
        scam_type=data.get("scam_type", "Unknown"),
        danger_level=data.get("danger_level", "medium"),
        scam_category=data.get("scam_category", "other"),
        target_demographic=data.get("target_demographic", ""),
        manipulation_tactics=data.get("manipulation_tactics", []),
        red_flags=data.get("red_flags", []),
        what_scammer_wants=data.get("what_scammer_wants", ""),
        financial_risk=data.get("financial_risk", ""),
        immediate_actions=data.get("immediate_actions", []),
        what_NOT_to_do=data.get("what_NOT_to_do", []),
        how_to_report=data.get("how_to_report", []),
        similar_known_scam=data.get("similar_known_scam", ""),
        script_analysis=data.get("script_analysis", ""),
        legitimate_version=data.get("legitimate_version", ""),
        safety_score=int(data.get("safety_score", 50)),
    )
