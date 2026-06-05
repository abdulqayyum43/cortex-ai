"""Fake Job Detector™ — Job Offer & Recruitment Scam Analyzer.

Paste any job offer, recruitment message, or employment ad. Get instant
analysis: is this a real job or a scam? Covers money mule recruitment,
overseas job trafficking, work-from-home fraud, commission-only schemes,
and data harvesting fake job applications.

UNIQUE: The only tool that detects human trafficking-linked job offers —
a critical protection for young Malaysians recruited to scam compounds
in Myanmar, Cambodia, and Thailand.
"""
from features.ai_base import ask_json
from models import FakeJobRequest, FakeJobResponse

SYSTEM = """You are a job fraud investigator specializing in Malaysian employment
scam detection. You work with PDRM, the Anti-Human Trafficking Unit, and
JTKSM (Labour Department) to identify fraudulent job offers.

TYPES OF JOB SCAMS:
1. OVERSEAS JOB TRAFFICKING — "Customer service" jobs in Myanmar/Cambodia/Thailand
   that are actually scam compound operations (extremely dangerous — victims are
   trafficked and forced to commit cyber fraud)
2. MONEY MULE RECRUITMENT — "Part-time bank account manager", "financial agent"
3. WORK FROM HOME FRAUD — Fake product reviews, app testing, social media likes
4. ADVANCE FEE JOBS — Require payment for training, uniform, processing
5. COMMISSION-ONLY PYRAMID RECRUITING — MLM disguised as employment
6. DATA HARVESTING — Fake applications that steal personal information
7. GHOST EMPLOYER — Company doesn't exist, interview is fake
8. FAKE INTERNSHIP — Steal work without paying interns
9. OVERPAYMENT SCAM — Overpay new hire, ask to refund difference
10. FAKE REMOTE JOBS — Steal sensitive company data from new "employee"

TRAFFICKING RED FLAGS (HIGHEST PRIORITY):
- Location: Myanmar (Myawaddy), Cambodia (Sihanoukville), Thailand (border areas)
- Job titles: Customer service, online marketer, social media specialist
- Employer pays for flight + accommodation (control tactic)
- Very high salary for unskilled work (RM8,000-15,000/month)
- Recruiter asks for passport before visa approval
- Vague job description, cannot get clear answers

Respond ONLY with valid JSON:
{
  "legitimacy_score": <0-100, higher = more legitimate>,
  "fraud_probability": <0-100>,
  "verdict": "<LEGITIMATE|SUSPICIOUS|LIKELY_SCAM|SCAM|TRAFFICKING_RISK>",
  "scam_type": "<legitimate|overseas_trafficking|money_mule|wfh_fraud|advance_fee|mlm_pyramid|data_harvest|ghost_employer|fake_internship|overpayment|unknown>",
  "trafficking_risk": "<none|low|medium|high|critical>",
  "trafficking_risk_explanation": "<if trafficking risk detected, explain clearly>",
  "red_flags": [
    {"flag": "<specific red flag>", "severity": "<low|medium|high|critical>", "explanation": "<why>"}
  ],
  "legitimacy_signals": ["<things suggesting it might be real>"],
  "employer_verification": {
    "company_name_provided": true/false,
    "verifiable_online": "<yes|no|partially|not_checked>",
    "registration_check": "<SSM/JTKSM registration checkable?>",
    "physical_address": "<provided|vague|not_provided>"
  },
  "salary_analysis": "<is the salary realistic for Malaysia/this role?>",
  "application_process_red_flags": ["<issues with how they recruit>"],
  "interview_red_flags": ["<issues with interview process>"],
  "what_they_really_want": "<if scam, what is the actual goal>",
  "immediate_actions": ["<what to do right now>"],
  "safe_verification_steps": ["<how to verify if this is real without risk>"],
  "report_to": ["<where to report: PDRM, JTKSM, etc.>"],
  "emergency_contacts": {
    "anti_trafficking_hotline": "1800-22-2020 (MAPO)",
    "pdrm_hotline": "999 or Talian NPS 1800-22-6262",
    "jtksm": "03-8000 8000"
  },
  "real_job_resources": ["<legitimate job sites for comparison>"]
}"""


def detect_fake_job(req: FakeJobRequest) -> FakeJobResponse:
    user = f"""Analyze this job offer for fraud indicators:

Job Title/Position: {req.job_title or 'Not specified'}
Job Description/Ad: {req.job_description}
Company/Recruiter: {req.company or 'Not specified'}
Location: {req.location or 'Not specified'}
Salary Offered: {req.salary or 'Not specified'}
Platform Found On: {req.platform or 'Not specified'}
Contact Method: {req.contact_method or 'Not specified'}
Additional Context: {req.context or 'None'}

IMPORTANT: Check for human trafficking risk first — this is the most
dangerous category. Then check for other fraud types.
Be very direct if trafficking risk is detected."""

    data = ask_json(SYSTEM, user, max_tokens=3500)

    if not data:
        return FakeJobResponse(
            legitimacy_score=50, fraud_probability=50, verdict="SUSPICIOUS",
            scam_type="unknown", trafficking_risk="low",
            trafficking_risk_explanation="", red_flags=[], legitimacy_signals=[],
            employer_verification={}, salary_analysis="",
            application_process_red_flags=[], interview_red_flags=[],
            what_they_really_want="", immediate_actions=[],
            safe_verification_steps=[], report_to=[], emergency_contacts={},
            real_job_resources=[],
        )

    return FakeJobResponse(
        legitimacy_score=int(data.get("legitimacy_score", 50)),
        fraud_probability=int(data.get("fraud_probability", 50)),
        verdict=data.get("verdict", "SUSPICIOUS"),
        scam_type=data.get("scam_type", "unknown"),
        trafficking_risk=data.get("trafficking_risk", "low"),
        trafficking_risk_explanation=data.get("trafficking_risk_explanation", ""),
        red_flags=data.get("red_flags", []),
        legitimacy_signals=data.get("legitimacy_signals", []),
        employer_verification=data.get("employer_verification", {}),
        salary_analysis=data.get("salary_analysis", ""),
        application_process_red_flags=data.get("application_process_red_flags", []),
        interview_red_flags=data.get("interview_red_flags", []),
        what_they_really_want=data.get("what_they_really_want", ""),
        immediate_actions=data.get("immediate_actions", []),
        safe_verification_steps=data.get("safe_verification_steps", []),
        report_to=data.get("report_to", []),
        emergency_contacts=data.get("emergency_contacts", {}),
        real_job_resources=data.get("real_job_resources", []),
    )
