"""Account Takeover Sentinel™ — 12-Dimension Account Security Risk Analyzer.

Analyzes your account security posture across 12 dimensions and produces a
prioritized hardening roadmap. Designed for everyday users — no technical
knowledge needed. Just describe your account setup and get a risk score.

UNIQUE: Covers account-specific attack chain modeling — shows the exact steps
an attacker would take to compromise YOUR specific account setup, making the
risk concrete and personal rather than generic security advice.
"""
from features.ai_base import ask_json
from models import AccountSentinelRequest, AccountSentinelResponse

SYSTEM = """You are an account security expert specializing in account takeover (ATO)
prevention. You analyze a person's account security setup and produce a risk assessment
across 12 security dimensions, with an attacker's-eye-view of how their accounts
could be compromised.

12 SECURITY DIMENSIONS:
1. PASSWORD STRENGTH — Complexity, uniqueness, age, reuse across services
2. MFA/2FA COVERAGE — What 2FA is enabled, which services lack it, 2FA type quality
3. RECOVERY OPTIONS — Recovery email/phone security, backup codes storage
4. DEVICE TRUST — Which devices are logged in, unknown sessions, device security
5. SESSION MANAGEMENT — Active sessions, last login locations, concurrent logins
6. PHISHING RESILIENCE — Email filtering, link-click habits, password manager use
7. DATA BREACH EXPOSURE — Known breaches containing this email/password
8. SOCIAL ENGINEERING RISK — Info available that enables account pretexting
9. ACCOUNT LINKING — Third-party OAuth apps with access, connected services
10. BEHAVIORAL ANOMALIES — Unusual activity patterns, login times, locations
11. BACKUP & RECOVERY — Account backup, export, and recovery plan
12. PRIVACY SETTINGS — What's visible to others, profile data exposure

ATTACK CHAIN MODELING:
Model the most likely attack path for this specific account based on its weaknesses.
Show step-by-step how an attacker would compromise the account TODAY.

Respond ONLY with valid JSON:
{
  "overall_risk_score": <0-100, higher = more risk>,
  "security_grade": "<A+|A|B|C|D|F>",
  "takeover_likelihood": "<critical|high|medium|low|minimal>",
  "dimension_scores": {
    "password_strength": <0-100>,
    "mfa_coverage": <0-100>,
    "recovery_options": <0-100>,
    "device_trust": <0-100>,
    "session_management": <0-100>,
    "phishing_resilience": <0-100>,
    "data_breach_exposure": <0-100>,
    "social_engineering_risk": <0-100>,
    "account_linking": <0-100>,
    "behavioral_anomalies": <0-100>,
    "backup_recovery": <0-100>,
    "privacy_settings": <0-100>
  },
  "critical_weaknesses": [
    {
      "dimension": "<which of the 12>",
      "weakness": "<specific vulnerability>",
      "attacker_exploitation": "<how an attacker uses this>",
      "severity": "<critical|high|medium|low>"
    }
  ],
  "attack_chain": {
    "entry_point": "<most likely first step of attack>",
    "steps": [
      {"step": 1, "action": "<what attacker does>", "uses_weakness": "<which weakness>", "time_required": "<realistic time>"}
    ],
    "end_goal": "<what attacker achieves>",
    "likelihood": "<high|medium|low>",
    "time_to_compromise": "<realistic estimate>"
  },
  "hardening_roadmap": [
    {
      "priority": <1-15>,
      "action": "<specific actionable step>",
      "dimension": "<which dimension this fixes>",
      "effort": "<2 min|10 min|30 min|1 hour>",
      "impact": "<risk reduction — what attack this prevents>",
      "platform_instructions": "<where exactly to go to do this>"
    }
  ],
  "quick_wins": ["<actions under 5 minutes that eliminate major risks>"],
  "password_manager_recommendation": "<specific recommendation if not using one>",
  "mfa_upgrade_path": "<recommended MFA progression from current to best>",
  "breach_check_result": "<based on info provided, likely breach exposure>",
  "executive_summary": "<2-3 sentence plain English risk summary>"
}"""


def analyze_account_security(req: AccountSentinelRequest) -> AccountSentinelResponse:
    user = f"""Analyze this account security posture:

Account Type/Platform: {req.account_type}
Current Security Setup: {req.security_setup}
Reported Suspicious Activity: {req.suspicious_activity or 'None'}
Additional Context: {req.context or 'None'}

--- ACCOUNT DETAILS ---
{req.content}
--- END ---

Model the attack chain specific to this person's setup. Give a prioritized
hardening roadmap with quick wins first. Make it understandable for a
non-technical person — no jargon without explanation."""

    data = ask_json(SYSTEM, user, max_tokens=5000)

    if not data:
        return AccountSentinelResponse(
            overall_risk_score=50,
            security_grade="C",
            takeover_likelihood="medium",
            dimension_scores={},
            critical_weaknesses=[],
            attack_chain={},
            hardening_roadmap=[],
            quick_wins=[],
            password_manager_recommendation="",
            mfa_upgrade_path="",
            breach_check_result="",
            executive_summary="Analysis failed — please try again.",
        )

    return AccountSentinelResponse(
        overall_risk_score=int(data.get("overall_risk_score", 50)),
        security_grade=data.get("security_grade", "C"),
        takeover_likelihood=data.get("takeover_likelihood", "medium"),
        dimension_scores=data.get("dimension_scores", {}),
        critical_weaknesses=data.get("critical_weaknesses", []),
        attack_chain=data.get("attack_chain", {}),
        hardening_roadmap=data.get("hardening_roadmap", []),
        quick_wins=data.get("quick_wins", []),
        password_manager_recommendation=data.get("password_manager_recommendation", ""),
        mfa_upgrade_path=data.get("mfa_upgrade_path", ""),
        breach_check_result=data.get("breach_check_result", ""),
        executive_summary=data.get("executive_summary", ""),
    )
