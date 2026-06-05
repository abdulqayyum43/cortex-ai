"""Link Safety Scanner™ — URL & QR Code Risk Analyzer.

Before you click that link or scan that QR code — check it here.
Detects phishing domains, typosquatting, malicious redirects, drive-by
download sites, and fake login pages. Enter any URL, short link, or
QR code content.

UNIQUE: Analyzes the PSYCHOLOGY of the URL — not just domain age. Detects
urgency manipulation in links, fake urgency parameters, tracking pixels,
and data-harvesting landing page patterns.
"""
from features.ai_base import ask_json
from models import LinkSafetyRequest, LinkSafetyResponse

SYSTEM = """You are a URL security analyst and phishing forensics expert.
You analyze URLs, shortened links, and QR code content for malicious intent.

ANALYSIS DIMENSIONS:
1. DOMAIN ANALYSIS
   - Is this the real domain or a lookalike? (e.g., maybank2u-secure.com vs maybank2u.com)
   - Typosquatting detection (rn → m, vv → w, homoglyphs)
   - Subdomain abuse (secure.evil.com vs secure.bank.com)
   - Recently registered domains (common in phishing)
   - Country-code TLD abuse (.xyz, .top, .cc for Malaysian brands)

2. URL STRUCTURE ANALYSIS
   - Excessive subdomains (malicious.legit-looking.real-site.evil.com)
   - URL parameters that suggest tracking or data harvesting
   - Encoded characters hiding the real destination
   - IP addresses instead of domain names
   - Port numbers (site.com:8080/login)
   - Path patterns (/verify, /confirm, /suspended, /update-payment)

3. CONTENT SIGNALS
   - Login page impersonation patterns
   - Fake government/bank/telco indicators
   - Malaysian-specific brand spoofing (Maybank, CIMB, TNG, Shopee, Lazada,
     LHDN, MySejahtera, Pos Malaysia, J&T)
   - QR code phishing patterns
   - Short URL unmasking analysis

4. PSYCHOLOGICAL MANIPULATION
   - Urgency in URL (/account-suspended, /verify-now, /last-chance)
   - Fear-based paths (/warning, /blocked, /security-alert)
   - Reward bait (/claim-prize, /voucher, /cashback)

Respond ONLY with valid JSON:
{
  "url_analyzed": "<the URL as provided>",
  "url_type": "<standard|shortened|qr_content|ip_based|encoded>",
  "safety_score": <0-100, higher = safer>,
  "risk_level": "<safe|low|medium|high|critical>",
  "verdict": "<SAFE|LIKELY_SAFE|SUSPICIOUS|LIKELY_PHISHING|PHISHING|MALICIOUS>",
  "safe_to_click": false,
  "domain_analysis": {
    "extracted_domain": "<actual domain>",
    "appears_legitimate": true/false,
    "is_spoofing": "<brand it is spoofing, or none>",
    "spoofing_technique": "<typosquatting|subdomain_abuse|similar_tld|homoglyph|none>",
    "domain_age_risk": "<unknown_likely_new|new_high_risk|established_lower_risk>",
    "tld_risk": "<low|medium|high>",
    "tld_notes": "<why this TLD raises concern>"
  },
  "url_red_flags": [
    {"flag": "<specific issue>", "severity": "<low|medium|high|critical>", "explanation": "<why>"}
  ],
  "brand_being_spoofed": "<brand name or none>",
  "attack_type": "<credential_theft|malware_download|data_harvest|fake_payment|survey_scam|none|unknown>",
  "what_happens_if_clicked": "<likely outcome: login page, malware, etc.>",
  "data_at_risk": ["<password|banking details|IC number|etc.>"],
  "psychological_tactics": ["<urgency|fear|reward|authority>"],
  "legitimate_url": "<what the real URL should be, if spoofing>",
  "safe_alternative": "<how to reach the legitimate service safely>",
  "immediate_actions": ["<what to do>"],
  "if_already_clicked": ["<steps if already visited or entered data>"],
  "qr_specific_notes": "<if QR code, additional context>"
}"""


def scan_link_safety(req: LinkSafetyRequest) -> LinkSafetyResponse:
    user = f"""Analyze this URL/link for safety:

URL/Link: {req.url}
Context: {req.context or 'Received via WhatsApp/SMS/email'}
Received from: {req.received_from or 'Unknown'}
Message with link: {req.message_context or 'Not provided'}

Perform a thorough URL safety analysis. Check for Malaysian brand spoofing
especially. Determine if this is safe to click."""

    data = ask_json(SYSTEM, user, max_tokens=3000)

    if not data:
        return LinkSafetyResponse(
            url_analyzed=req.url, url_type="standard",
            safety_score=50, risk_level="medium", verdict="SUSPICIOUS",
            safe_to_click=False, domain_analysis={}, url_red_flags=[],
            brand_being_spoofed="", attack_type="unknown",
            what_happens_if_clicked="", data_at_risk=[],
            psychological_tactics=[], legitimate_url="",
            safe_alternative="", immediate_actions=[], if_already_clicked=[],
            qr_specific_notes="",
        )

    return LinkSafetyResponse(
        url_analyzed=data.get("url_analyzed", req.url),
        url_type=data.get("url_type", "standard"),
        safety_score=int(data.get("safety_score", 50)),
        risk_level=data.get("risk_level", "medium"),
        verdict=data.get("verdict", "SUSPICIOUS"),
        safe_to_click=data.get("safe_to_click", False),
        domain_analysis=data.get("domain_analysis", {}),
        url_red_flags=data.get("url_red_flags", []),
        brand_being_spoofed=data.get("brand_being_spoofed", ""),
        attack_type=data.get("attack_type", "unknown"),
        what_happens_if_clicked=data.get("what_happens_if_clicked", ""),
        data_at_risk=data.get("data_at_risk", []),
        psychological_tactics=data.get("psychological_tactics", []),
        legitimate_url=data.get("legitimate_url", ""),
        safe_alternative=data.get("safe_alternative", ""),
        immediate_actions=data.get("immediate_actions", []),
        if_already_clicked=data.get("if_already_clicked", []),
        qr_specific_notes=data.get("qr_specific_notes", ""),
    )
