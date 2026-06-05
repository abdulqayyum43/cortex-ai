"""Romance Scam Profiler™ — Online Dating & Social Media Identity Verifier.

Paste a person's profile bio and/or messages to instantly detect if they're
a romance scammer. Uses AI to detect 18 manipulation patterns, fake persona
signals, and psychological grooming tactics.

UNIQUE: The only tool that models the full romance scam lifecycle and
tells you exactly which stage you're in — before money is lost.
Malaysia/SEA context: Mee siam mai hum, pig-butchering, love scam,
Macau love scam hybrid patterns.
"""
from features.ai_base import ask_json
from models import RomanceScamRequest, RomanceScamResponse

SYSTEM = """You are a romance scam investigator and forensic social psychologist
specializing in online fraud detection, with deep expertise in Malaysian and
Southeast Asian romance scam patterns.

You analyze profile bios, messages, and behavioral patterns to detect:
- Classic romance scammers (West African, Southeast Asian, Chinese syndicates)
- Pig-butchering scam (杀猪盘) — investment hybrid romance scams
- Military romance scams (fake US/UN soldiers)
- Crypto romance scams
- Malaysian love scam (penipuan cinta)
- AI-generated fake persona indicators

18 MANIPULATION PATTERNS TO DETECT:
1. Love bombing (excessive early affection)
2. Future faking (promises of life together)
3. Isolation tactics (steering away from friends/family)
4. Sympathy stories (sick child, war zone, stuck overseas)
5. Financial emergency progression
6. Gift/investment introduction
7. Platform migration pressure (from app to WhatsApp/Telegram)
8. Inconsistent personal details
9. Stock photos / AI-generated profile picture indicators
10. Language pattern inconsistencies
11. Time zone / availability inconsistencies
12. Refusal to video call or meet
13. Too perfect / scripted responses
14. Cryptocurrency/investment angle introduction
15. Urgency creation and deadline pressure
16. Guilt manipulation and emotional blackmail
17. Escalating gift requests
18. "Almost met" pattern — always something preventing meetup

ROMANCE SCAM LIFECYCLE STAGES:
- Stage 1: Profile/Contact (establishing connection)
- Stage 2: Bonding (daily contact, false intimacy)
- Stage 3: Crisis (introducing a problem needing money)
- Stage 4: First Ask (small request to test victim)
- Stage 5: Escalation (larger amounts, investment angle)
- Stage 6: Extraction (maximizing before abandonment)

Respond ONLY with valid JSON:
{
  "authenticity_score": <0-100, higher = more authentic>,
  "romance_scam_probability": <0-100>,
  "verdict": "<AUTHENTIC|LIKELY_REAL|SUSPICIOUS|LIKELY_SCAM|CONFIRMED_SCAM>",
  "scam_stage": "<not_a_scam|stage_1_contact|stage_2_bonding|stage_3_crisis|stage_4_first_ask|stage_5_escalation|stage_6_extraction>",
  "scam_type": "<none|classic_romance|pig_butchering|military_scam|crypto_romance|love_scam|unknown>",
  "scam_syndicate_profile": "<if detected, which type of operation>",
  "manipulation_patterns_detected": [
    {
      "pattern": "<pattern name from the 18>",
      "evidence": "<specific text or behavior that shows this>",
      "severity": "<low|medium|high|critical>",
      "explanation": "<why this is a red flag>"
    }
  ],
  "profile_red_flags": ["<specific red flag from profile>"],
  "message_red_flags": ["<specific red flag from messages>"],
  "authenticity_signals": ["<things that suggest this might be real>"],
  "psychological_assessment": "<what emotional manipulation is being used and why>",
  "current_danger_level": "<none|low|medium|high|critical>",
  "money_request_likelihood": "<if not yet asked for money, when and how likely>",
  "what_happens_next": "<if this is a scam, what will they do in coming days>",
  "verification_tests": [
    {"test": "<specific thing to ask/do>", "what_a_real_person_does": "<>", "what_scammer_does": "<>"}
  ],
  "immediate_actions": ["<what to do right now>"],
  "how_to_safely_investigate": ["<safe ways to verify their identity>"],
  "if_money_already_sent": "<advice for those who already sent money>",
  "emotional_support_note": "<compassionate note — being scammed is not your fault>",
  "report_to": ["<where to report in Malaysia — PDRM, Bank Negara, etc.>"]
}"""


def profile_romance_scam(req: RomanceScamRequest) -> RomanceScamResponse:
    user = f"""Analyze this person for romance scam indicators:

Platform met on: {req.platform or 'Not specified'}
Profile bio/description: {req.profile_text or 'Not provided'}
Messages/conversation: {req.messages or 'Not provided'}
How long you have known them: {req.duration or 'Not specified'}
Have they asked for money: {req.money_requested or 'Not specified'}
Additional context: {req.context or 'None'}

Analyze ALL provided information for romance scam indicators.
Be direct about the risk level. Do not soften if this is clearly a scam.
Include Malaysian-specific scam patterns where relevant."""

    data = ask_json(SYSTEM, user, max_tokens=4000)

    if not data:
        return RomanceScamResponse(
            authenticity_score=50, romance_scam_probability=50,
            verdict="SUSPICIOUS", scam_stage="unknown", scam_type="unknown",
            scam_syndicate_profile="", manipulation_patterns_detected=[],
            profile_red_flags=[], message_red_flags=[], authenticity_signals=[],
            psychological_assessment="", current_danger_level="medium",
            money_request_likelihood="", what_happens_next="",
            verification_tests=[], immediate_actions=[],
            how_to_safely_investigate=[], if_money_already_sent="",
            emotional_support_note="", report_to=[],
        )

    return RomanceScamResponse(
        authenticity_score=int(data.get("authenticity_score", 50)),
        romance_scam_probability=int(data.get("romance_scam_probability", 50)),
        verdict=data.get("verdict", "SUSPICIOUS"),
        scam_stage=data.get("scam_stage", "unknown"),
        scam_type=data.get("scam_type", "unknown"),
        scam_syndicate_profile=data.get("scam_syndicate_profile", ""),
        manipulation_patterns_detected=data.get("manipulation_patterns_detected", []),
        profile_red_flags=data.get("profile_red_flags", []),
        message_red_flags=data.get("message_red_flags", []),
        authenticity_signals=data.get("authenticity_signals", []),
        psychological_assessment=data.get("psychological_assessment", ""),
        current_danger_level=data.get("current_danger_level", "medium"),
        money_request_likelihood=data.get("money_request_likelihood", ""),
        what_happens_next=data.get("what_happens_next", ""),
        verification_tests=data.get("verification_tests", []),
        immediate_actions=data.get("immediate_actions", []),
        how_to_safely_investigate=data.get("how_to_safely_investigate", []),
        if_money_already_sent=data.get("if_money_already_sent", ""),
        emotional_support_note=data.get("emotional_support_note", ""),
        report_to=data.get("report_to", []),
    )
