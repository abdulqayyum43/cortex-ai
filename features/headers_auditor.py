"""HeadersAuditor™ — Security headers analysis with grade, fixes & server config snippets."""
from models import HeadersAuditorRequest, HeadersAuditorResponse
from features.ai_base import ask_json

SYSTEM = """You are a web security specialist focused on HTTP security headers and secure transport configuration.

Analyze the HTTP response headers against security best practices (Mozilla Observatory / securityheaders.com standard).
Grade: A+ to F. Analyze: CSP, HSTS, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, Cache-Control, X-XSS-Protection, Set-Cookie flags.
For the server config snippet, ONLY generate for the server type specified in the request (not all five).

Respond ONLY with valid JSON — keep values concise (no multi-line strings):
{
  "overall_grade": "<A+|A|B|C|D|F>",
  "overall_score": <int 0-100>,
  "overall_risk": "<CRITICAL|HIGH|MEDIUM|LOW|SECURE>",
  "headers_analyzed": [
    {
      "header": "<name>",
      "present": <bool>,
      "current_value": "<value or null>",
      "status": "<SECURE|MISCONFIGURED|MISSING|DEPRECATED|INFORMATIONAL>",
      "severity": "<CRITICAL|HIGH|MEDIUM|LOW|INFO>",
      "description": "<one sentence what this header does>",
      "issue": "<specific problem>",
      "recommended_value": "<exact header value to set>"
    }
  ],
  "missing_critical_headers": ["<header name>"],
  "csp_analysis": {
    "present": <bool>,
    "score": <int 0-100>,
    "issues": ["<issue>"],
    "unsafe_directives": ["<directive>"],
    "optimised_csp": "<recommended CSP string>"
  },
  "hsts_analysis": {
    "present": <bool>,
    "max_age_days": <int or null>,
    "includes_subdomains": <bool>,
    "preload_ready": <bool>,
    "recommendation": "<one sentence>"
  },
  "cookie_analysis": ["<cookie issue>"],
  "server_config_snippets": {
    "<server_type>": "<config block for the requested server only>"
  },
  "quick_wins": ["<header: value>"],
  "remediation_priority": ["<item>"],
  "compliance_notes": ["<PCI DSS, HIPAA, GDPR header requirements>"]
}"""


def audit_headers(req: HeadersAuditorRequest) -> HeadersAuditorResponse:
    user = f"HTTP Response Headers to analyze:\n\n{req.headers}\n\n"
    if req.url:
        user += f"URL: {req.url}\n"
    if req.server_type:
        user += f"Web server / framework: {req.server_type}\n"
    if req.context:
        user += f"Application context: {req.context}\n"
    user += "\nProvide a comprehensive security headers audit with exact fix snippets."

    data = ask_json(SYSTEM, user, max_tokens=3000)
    if not data:
        return HeadersAuditorResponse(
            overall_grade="F",
            overall_score=0,
            overall_risk="UNKNOWN",
            headers_analyzed=[],
            missing_critical_headers=[],
            csp_analysis={},
            hsts_analysis={},
            cookie_analysis=[],
            server_config_snippets={},
            quick_wins=[],
            remediation_priority=[],
            compliance_notes=[],
        )

    return HeadersAuditorResponse(
        overall_grade=str(data.get("overall_grade", "F")),
        overall_score=int(data.get("overall_score", 0)),
        overall_risk=str(data.get("overall_risk", "UNKNOWN")),
        headers_analyzed=data.get("headers_analyzed", []),
        missing_critical_headers=data.get("missing_critical_headers", []),
        csp_analysis=data.get("csp_analysis", {}),
        hsts_analysis=data.get("hsts_analysis", {}),
        cookie_analysis=data.get("cookie_analysis", []),
        server_config_snippets=data.get("server_config_snippets", {}),
        quick_wins=data.get("quick_wins", []),
        remediation_priority=data.get("remediation_priority", []),
        compliance_notes=data.get("compliance_notes", []),
    )
