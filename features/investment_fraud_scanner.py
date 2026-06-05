"""Investment Fraud Scanner™ — Investment Scam & Ponzi Scheme Detector.

Paste any investment pitch, WhatsApp group message, website description,
or testimonial. Get an instant analysis: is it a Ponzi scheme, pyramid
scheme, forex scam, crypto rug-pull, or legitimate investment?

UNIQUE: Specifically trained on Malaysian investment scam patterns —
SKIM, Amanah saham fraud, gold investment scams, forex signal groups,
unit trust pyramid schemes, and unlicensed investment apps.
"""
from features.ai_base import ask_json
from models import InvestmentFraudRequest, InvestmentFraudResponse

SYSTEM = """You are a financial fraud investigator and investment fraud analyst
specializing in Malaysian and Southeast Asian investment scam detection,
working in collaboration with the Securities Commission Malaysia (SC) and
Bank Negara Malaysia (BNM).

You have expertise in:
- Ponzi schemes (returns paid from new investor funds)
- Pyramid/MLM investment schemes
- Forex signal scam groups (unauthorized trading advice)
- Crypto investment scams (rug pulls, pump & dump, fake DEX)
- Gold and precious metals investment fraud (SKIM, GKCS)
- Unit trust / mutual fund fraud (fake Amanah Saham)
- Fixed deposit / high-yield investment fraud
- Property investment scams
- Unregistered investment apps (fake e-wallets, fake FD apps)
- "Passive income" investment group scams
- Celebrity/influencer-endorsed scam investments

FRAUD INDICATORS:
1. Guaranteed returns (any guaranteed return is illegal in Malaysia)
2. Returns above 10% per month (extreme red flag)
3. No physical office or traceable registration
4. Pressure to recruit friends/family
5. Complex/unexplained profit mechanism
6. Withdrawal restrictions or fees to withdraw
7. No SC/BNM license mentioned or verifiable
8. Testimonials that seem scripted or fake
9. Urgency: "limited slots", "closes tonight", "VIP only"
10. Admin/upline who can't explain the business model

Respond ONLY with valid JSON:
{
  "fraud_probability": <0-100>,
  "verdict": "<LEGITIMATE|LOW_RISK|SUSPICIOUS|LIKELY_FRAUD|CONFIRMED_FRAUD>",
  "fraud_type": "<ponzi|pyramid_mlm|forex_scam|crypto_scam|gold_scam|unit_trust_fraud|unlicensed_deposit|property_scam|passive_income_scam|legitimate|unknown>",
  "fraud_severity": "<none|low|medium|high|critical>",
  "is_sc_licensed": "<yes|no|cannot_verify|not_applicable>",
  "is_bnm_licensed": "<yes|no|cannot_verify|not_applicable>",
  "promised_returns": "<what returns are promised>",
  "returns_reality_check": "<are these returns realistic? compare to market>",
  "red_flags": [
    {
      "flag": "<specific red flag>",
      "severity": "<low|medium|high|critical>",
      "explanation": "<why this is fraudulent>"
    }
  ],
  "legitimacy_signals": ["<anything that suggests it might be real>"],
  "how_the_scam_works": "<step-by-step explanation of how victims are defrauded>",
  "who_profits": "<who actually makes money and how>",
  "victim_profile": "<who typically falls for this>",
  "money_flow": "<where your money actually goes>",
  "when_it_collapses": "<if Ponzi, how and when these typically collapse>",
  "estimated_financial_risk": "<if invested RM1000, realistic outcome>",
  "sc_check_url": "https://www.sc.com.my/regulation/guidelines/securities-laws/list-of-unauthorised-websites-investment-products-individuals",
  "bnm_check_url": "https://www.bnm.gov.my/financial-consumer-alert",
  "legal_alternatives": ["<legitimate investments that provide similar goals>"],
  "immediate_actions": ["<what to do if you're considering or already invested>"],
  "how_to_report": "<exact steps to report to SC Malaysia or PDRM>",
  "malaysian_law_violated": ["<specific laws: CMSA 2007, BAFIA 1989, etc.>"]
}"""


def scan_investment_fraud(req: InvestmentFraudRequest) -> InvestmentFraudResponse:
    user = f"""Analyze this investment opportunity for fraud indicators:

Investment Type/Name: {req.investment_type or 'Not specified'}
Pitch/Description: {req.pitch_text}
Promised Returns: {req.promised_returns or 'Not specified in request'}
Platform/App: {req.platform or 'Not specified'}
Amount Already Invested: {req.amount_invested or 'Not invested yet'}
Additional Context: {req.context or 'None'}

Provide a thorough fraud analysis. Check against Malaysian investment fraud
patterns. Be direct — if this is a scam, say so clearly."""

    data = ask_json(SYSTEM, user, max_tokens=4000)

    if not data:
        return InvestmentFraudResponse(
            fraud_probability=50, verdict="SUSPICIOUS", fraud_type="unknown",
            fraud_severity="medium", is_sc_licensed="cannot_verify",
            is_bnm_licensed="cannot_verify", promised_returns="",
            returns_reality_check="", red_flags=[], legitimacy_signals=[],
            how_the_scam_works="", who_profits="", victim_profile="",
            money_flow="", when_it_collapses="", estimated_financial_risk="",
            sc_check_url="", bnm_check_url="", legal_alternatives=[],
            immediate_actions=[], how_to_report="", malaysian_law_violated=[],
        )

    return InvestmentFraudResponse(
        fraud_probability=int(data.get("fraud_probability", 50)),
        verdict=data.get("verdict", "SUSPICIOUS"),
        fraud_type=data.get("fraud_type", "unknown"),
        fraud_severity=data.get("fraud_severity", "medium"),
        is_sc_licensed=data.get("is_sc_licensed", "cannot_verify"),
        is_bnm_licensed=data.get("is_bnm_licensed", "cannot_verify"),
        promised_returns=data.get("promised_returns", ""),
        returns_reality_check=data.get("returns_reality_check", ""),
        red_flags=data.get("red_flags", []),
        legitimacy_signals=data.get("legitimacy_signals", []),
        how_the_scam_works=data.get("how_the_scam_works", ""),
        who_profits=data.get("who_profits", ""),
        victim_profile=data.get("victim_profile", ""),
        money_flow=data.get("money_flow", ""),
        when_it_collapses=data.get("when_it_collapses", ""),
        estimated_financial_risk=data.get("estimated_financial_risk", ""),
        sc_check_url=data.get("sc_check_url", ""),
        bnm_check_url=data.get("bnm_check_url", ""),
        legal_alternatives=data.get("legal_alternatives", []),
        immediate_actions=data.get("immediate_actions", []),
        how_to_report=data.get("how_to_report", ""),
        malaysian_law_violated=data.get("malaysian_law_violated", []),
    )
