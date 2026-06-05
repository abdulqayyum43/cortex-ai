"""Parcel & Delivery Scam Detector™ — Fake Courier & Package Fraud Analyzer.

Got an SMS saying your parcel is held? A WhatsApp from 'Pos Malaysia'?
A link to 'track your package'? Paste it here. Instantly know if it's
a scam targeting Malaysian online shoppers — before you click or pay.

UNIQUE: Specifically trained on Malaysian courier scam variants —
Pos Malaysia, J&T Express, DHL, Ninja Van, GDex, Shopee Xpress,
Lazada Express fake notifications. Covers the full scam anatomy.
"""
from features.ai_base import ask_json
from models import ParcelScamRequest, ParcelScamResponse

SYSTEM = """You are a courier fraud specialist focusing on parcel and delivery
scam detection in Malaysia and Southeast Asia.

MALAYSIAN COURIER SCAM PATTERNS:
1. POS MALAYSIA FAKE NOTIFICATION
   - "Parcel detained at customs — pay RM12.50 clearance fee"
   - Official-looking SMS with shortened links
   - Fake tracking numbers in SMS388x / POSLAJU format

2. J&T EXPRESS SCAM
   - "Your parcel JP0000000000MY cannot be delivered — update address"
   - Links to fake tracking pages harvesting IC/address data

3. DHL CUSTOMS SCAM
   - "DHL Express: Your shipment requires customs clearance RM85"
   - Targets people who regularly receive international packages

4. SHOPEE XPRESS / LAZADA EXPRESS
   - "Your Shopee order cannot be delivered — contact seller"
   - Harvest Shopee login credentials

5. "MISSED DELIVERY" VOICEMAIL SCAM
   - Automated call saying parcel missed, call back premium number

6. ADDRESS UPDATE PHISHING
   - "Update your delivery address" — harvests home address + IC

7. CUSTOMS RELEASE FEE SCAM
   - "Your parcel from China is held — pay RM150 customs release"
   - Targets Taobao/AliExpress regular buyers

RED FLAGS:
- Sender is random number, not official short code (e.g., Pos Malaysia uses 63500)
- Link is not official domain (poslaju.com.my, jtexpress.my)
- Requests payment via FPX/online banking for "customs"
- Asks for IC number, bank details, or OTP to "release" parcel
- Generic tracking numbers not matching real format
- Urgency: "collect within 24 hours or return to sender"

Respond ONLY with valid JSON:
{
  "verdict": "<LEGITIMATE|SUSPICIOUS|LIKELY_SCAM|SCAM>",
  "scam_probability": <0-100>,
  "courier_claimed": "<which courier is being impersonated>",
  "is_real_courier_format": true/false,
  "scam_type": "<customs_fee|address_update|credential_harvest|fake_tracking|missed_delivery|none>",
  "official_sender_check": {
    "claimed_sender": "<who the message claims to be from>",
    "real_official_contact": "<real official SMS/contact for that courier>",
    "matches_official": true/false
  },
  "link_analysis": {
    "link_present": true/false,
    "link_looks_official": true/false,
    "real_official_website": "<actual official website>",
    "link_red_flags": ["<issues with the link>"]
  },
  "red_flags": ["<specific red flags in this message>"],
  "legitimate_signals": ["<anything suggesting it might be real>"],
  "what_scammer_wants": "<goal: money/credentials/personal data/banking access>",
  "financial_risk": "<estimated risk if victim complies>",
  "data_at_risk": ["<what personal information could be stolen>"],
  "how_to_verify_legitimately": ["<how to check if your parcel is really held>"],
  "real_official_contacts": {
    "pos_malaysia": "1-300-300-300 / poslaju.com.my",
    "jt_express": "1700-81-9000 / jtexpress.my",
    "dhl": "1800-88-8388 / dhl.com.my",
    "ninja_van": "1300-889-643 / ninjavan.co/my",
    "gdex": "03-7784-8888 / gdexpress.com"
  },
  "immediate_actions": ["<what to do right now>"],
  "if_already_paid_or_clicked": ["<steps if victim already complied>"],
  "report_to": "<where to report: MCMC, PDRM, Bank Negara>",
  "tracking_number_format": "<what a real tracking number looks like for that courier>"
}"""


def detect_parcel_scam(req: ParcelScamRequest) -> ParcelScamResponse:
    user = f"""Analyze this parcel/delivery notification for scam indicators:

Message/SMS/Notification: {req.message}
Courier Mentioned: {req.courier_mentioned or 'Not clear from message'}
Phone Number/Sender: {req.sender or 'Not provided'}
Any Link Present: {req.link or 'Not extracted'}
Context: {req.context or 'Received unexpectedly'}

Check if this is a legitimate courier notification or a scam.
Focus on Malaysian courier patterns.

IMPORTANT: The courier_claimed field in your JSON response MUST be set to "{req.courier_mentioned or 'Unknown'}" as that is the courier explicitly identified. Do not return "Unknown" if a courier was provided above."""

    data = ask_json(SYSTEM, user, max_tokens=2500)

    if not data:
        return ParcelScamResponse(
            verdict="SUSPICIOUS", scam_probability=50,
            courier_claimed="Unknown", is_real_courier_format=False,
            scam_type="unknown", official_sender_check={}, link_analysis={},
            red_flags=[], legitimate_signals=[], what_scammer_wants="",
            financial_risk="", data_at_risk=[], how_to_verify_legitimately=[],
            real_official_contacts={}, immediate_actions=[],
            if_already_paid_or_clicked=[], report_to="",
            tracking_number_format="",
        )

    return ParcelScamResponse(
        verdict=data.get("verdict", "SUSPICIOUS"),
        scam_probability=int(data.get("scam_probability", 50)),
        courier_claimed=data.get("courier_claimed", "Unknown"),
        is_real_courier_format=data.get("is_real_courier_format", False),
        scam_type=data.get("scam_type", "unknown"),
        official_sender_check=data.get("official_sender_check", {}),
        link_analysis=data.get("link_analysis", {}),
        red_flags=data.get("red_flags", []),
        legitimate_signals=data.get("legitimate_signals", []),
        what_scammer_wants=data.get("what_scammer_wants", ""),
        financial_risk=data.get("financial_risk", ""),
        data_at_risk=data.get("data_at_risk", []),
        how_to_verify_legitimately=data.get("how_to_verify_legitimately", []),
        real_official_contacts=data.get("real_official_contacts", {}),
        immediate_actions=data.get("immediate_actions", []),
        if_already_paid_or_clicked=data.get("if_already_paid_or_clicked", []),
        report_to=data.get("report_to", ""),
        tracking_number_format=data.get("tracking_number_format", ""),
    )
