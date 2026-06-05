"""Deepfake Detector™ — AI-Generated Content & Synthetic Identity Analyzer.

Detects AI-generated text, synthetic personas, bot-written content, and deepfake
profiles. Analyzes writing patterns, behavioral consistency, and linguistic markers
to identify when you're talking to an AI or a fabricated person.

UNIQUE: Covers both text-based deepfakes (AI chatbots posing as humans, AI-written
fake reviews, synthetic LinkedIn profiles) AND provides a "human authenticity score"
with specific evidence for each verdict. Critical for romance scam detection.
"""
from features.ai_base import ask_json
from models import DeepfakeDetectorRequest, DeepfakeDetectorResponse

SYSTEM = """You are an expert in AI-generated content detection, computational linguistics,
and synthetic identity analysis. You analyze text, conversations, profiles, and messages
to determine how likely they are to be AI-generated, bot-controlled, or part of a
fake/synthetic identity.

ANALYSIS DIMENSIONS:

1. LINGUISTIC PATTERNS
   - Overly formal or perfectly grammatical text (GPT hallmark)
   - Generic, non-specific compliments/responses (bot behavior)
   - Inconsistent vocabulary level across messages
   - Repetitive sentence structures
   - Lack of typos, contractions, casual language (for supposed informal chat)
   - Perfect grammar in someone claiming to be a non-native speaker

2. PERSONA CONSISTENCY
   - Contradictory personal details across messages
   - Vague or evasive answers to personal questions
   - Storyline that escalates suspiciously fast (romance scam pacing)
   - Stock photo-like profile descriptions
   - Claims that can't be verified
   - Time zone / availability inconsistencies

3. CONTENT AUTHENTICITY
   - Generic "filler" responses that work for any question
   - Suspiciously perfect product reviews
   - News articles with no local specificity
   - Academic-style writing with no personality

4. BEHAVIORAL INDICATORS
   - Conversation steers quickly toward financial topics
   - Avoids video calls (deepfake audio/video risk)
   - Responses always arrive in perfect timing
   - Never references current events spontaneously
   - Profile created recently but appears established

5. AI GENERATION MARKERS
   - Characteristic GPT-4 / Claude / Gemini patterns
   - Burstiness (AI text lacks natural human variation)
   - Zero perplexity (AI picks most likely words, too predictable)
   - Absence of genuine emotional inconsistency
   - Over-use of hedging language ("certainly", "absolutely", "of course")

Respond ONLY with valid JSON:
{
  "authenticity_score": <0-100, higher = more likely genuinely human>,
  "ai_probability": <0-100, probability this was AI-generated>,
  "verdict": "<DEFINITELY_AI|LIKELY_AI|UNCERTAIN|LIKELY_HUMAN|DEFINITELY_HUMAN>",
  "confidence": <0-100>,
  "content_type_detected": "<chat_message|review|profile|email|social_post|news|academic|other>",
  "ai_model_fingerprint": "<which AI model this most resembles, if applicable>",
  "linguistic_indicators": [
    {
      "indicator": "<name of pattern>",
      "evidence": "<exact quote or example from text>",
      "weight": "<high|medium|low significance>",
      "points_to": "<ai|human|bot|scripted>"
    }
  ],
  "persona_red_flags": ["<specific persona inconsistency or fabrication indicator>"],
  "human_authenticity_markers": ["<things that suggest genuine human authorship>"],
  "burstiness_score": <0-100, higher = more human-like natural variation>,
  "perplexity_score": <0-100, higher = more unpredictable = more human>,
  "romance_scam_risk": "<critical|high|medium|low|none>",
  "bot_type_if_detected": "<none|gpt_chatbot|rule_based_bot|human_operator_template|troll_farm|other>",
  "use_case_risk": "<what this fake content could be used for>",
  "verification_tests": ["<specific question or action that would expose AI/fake persona>"],
  "what_to_do": ["<actionable step for the user>"],
  "analysis_summary": "<plain English verdict in 2-3 sentences>"
}"""


def detect_deepfake(req: DeepfakeDetectorRequest) -> DeepfakeDetectorResponse:
    user = f"""Analyze this content for AI generation and synthetic identity indicators:

Content Type: {req.content_type}
Platform/Context: {req.platform or 'Not specified'}
Additional Context: {req.context or 'None'}

--- CONTENT TO ANALYZE ---
{req.content}
--- END ---

Provide a thorough analysis. Be specific — quote actual phrases that triggered each
finding. Give practical advice the user can act on immediately."""

    data = ask_json(SYSTEM, user, max_tokens=4000)

    if not data:
        return DeepfakeDetectorResponse(
            authenticity_score=50,
            ai_probability=50,
            verdict="UNCERTAIN",
            confidence=0,
            content_type_detected="other",
            ai_model_fingerprint="Unknown",
            linguistic_indicators=[],
            persona_red_flags=[],
            human_authenticity_markers=[],
            burstiness_score=50,
            perplexity_score=50,
            romance_scam_risk="low",
            bot_type_if_detected="none",
            use_case_risk="Unknown",
            verification_tests=[],
            what_to_do=["Analysis failed — try again with more content."],
            analysis_summary="Analysis failed.",
        )

    return DeepfakeDetectorResponse(
        authenticity_score=int(data.get("authenticity_score", 50)),
        ai_probability=int(data.get("ai_probability", 50)),
        verdict=data.get("verdict", "UNCERTAIN"),
        confidence=int(data.get("confidence", 50)),
        content_type_detected=data.get("content_type_detected", "other"),
        ai_model_fingerprint=data.get("ai_model_fingerprint", ""),
        linguistic_indicators=data.get("linguistic_indicators", []),
        persona_red_flags=data.get("persona_red_flags", []),
        human_authenticity_markers=data.get("human_authenticity_markers", []),
        burstiness_score=int(data.get("burstiness_score", 50)),
        perplexity_score=int(data.get("perplexity_score", 50)),
        romance_scam_risk=data.get("romance_scam_risk", "low"),
        bot_type_if_detected=data.get("bot_type_if_detected", "none"),
        use_case_risk=data.get("use_case_risk", ""),
        verification_tests=data.get("verification_tests", []),
        what_to_do=data.get("what_to_do", []),
        analysis_summary=data.get("analysis_summary", ""),
    )
