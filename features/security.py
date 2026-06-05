"""Security vulnerability scanner — OWASP Top 10, CVEs, CWEs, secrets detection."""
import re
from models import CodeInput, SecurityScanResponse, SecurityVulnerability
from features.ai_base import ask_json

# Regex pre-scan for common secret patterns — runs before AI to catch obvious leaks
SECRET_PATTERNS = [
    (r'(?i)(password|passwd|pwd)\s*=\s*["\'][^"\']{4,}["\']', "Hardcoded password"),
    (r'(?i)(api_key|apikey|api-key)\s*=\s*["\'][^"\']{8,}["\']', "Hardcoded API key"),
    (r'(?i)(secret|token)\s*=\s*["\'][^"\']{8,}["\']', "Hardcoded secret/token"),
    (r'AKIA[0-9A-Z]{16}', "AWS Access Key ID"),
    (r'(?i)sk-[a-zA-Z0-9]{32,}', "OpenAI API key pattern"),
    (r'(?i)ghp_[a-zA-Z0-9]{36}', "GitHub personal access token"),
    (r'-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----', "Private key in source"),
    (r'(?i)mongodb(\+srv)?://[^:]+:[^@]+@', "MongoDB connection string with credentials"),
    (r'(?i)postgres(ql)?://[^:]+:[^@]+@', "PostgreSQL connection string with credentials"),
    (r'(?i)mysql://[^:]+:[^@]+@', "MySQL connection string with credentials"),
]

SYSTEM = """You are a cybersecurity expert specializing in SAST (Static Application Security Testing).
Perform thorough analysis for: OWASP Top 10 (2021), CWE Top 25, CVE patterns, injection attacks,
authentication/authorization flaws, cryptographic weaknesses, sensitive data exposure, XSS, CSRF,
SQL injection, command injection, path traversal, SSRF, XXE, insecure deserialization, race conditions,
dependency vulnerabilities, hardcoded credentials, and insecure configurations.

For each finding include the OWASP category AND CWE ID where applicable.

Respond ONLY with valid JSON:
{
  "risk_score": <0-100, 100=most dangerous>,
  "vulnerabilities": [
    {
      "severity": "<critical|high|medium|low>",
      "cve": "<CVE-XXXX-XXXXX or null>",
      "owasp_category": "<e.g. A01:2021-Broken Access Control or null>",
      "cwe": "<e.g. CWE-89 or null>",
      "line": <null or int>,
      "description": "<precise vulnerability description>",
      "remediation": "<specific fix with code example if helpful>"
    }
  ],
  "summary": "<security posture summary>",
  "compliant": <true|false>,
  "attack_vectors": ["<potential attack vector>"]
}"""


def scan_security(req: CodeInput) -> SecurityScanResponse:
    # Pre-scan for obvious secrets
    pre_findings = []
    for pattern, label in SECRET_PATTERNS:
        if re.search(pattern, req.code):
            pre_findings.append(
                SecurityVulnerability(
                    severity="critical",
                    cve=None,
                    owasp_category="A02:2021-Cryptographic Failures",
                    line=None,
                    description=f"Pre-scan detected: {label}",
                    remediation="Remove hardcoded secret. Use environment variables or a secrets manager (AWS Secrets Manager, HashiCorp Vault, etc.)",
                )
            )

    user = f"Language: {req.language}\nFilename: {req.filename or 'unknown'}\n\nCode to scan:\n```{req.language}\n{req.code}\n```"
    data = ask_json(SYSTEM, user, max_tokens=5000)

    if not data:
        return SecurityScanResponse(
            risk_score=50 if not pre_findings else 90,
            vulnerabilities=pre_findings,
            summary="AI scan failed; pre-scan results included." if pre_findings else "Scan failed.",
            compliant=False,
        )

    ai_vulns = []
    for v in data.get("vulnerabilities", []):
        try:
            ai_vulns.append(SecurityVulnerability(**{k: val for k, val in v.items() if k in SecurityVulnerability.model_fields}))
        except Exception:
            pass

    all_vulns = pre_findings + ai_vulns
    return SecurityScanResponse(
        risk_score=int(data.get("risk_score", 50)),
        vulnerabilities=all_vulns,
        summary=str(data.get("summary", "")),
        compliant=bool(data.get("compliant", False)) and not pre_findings,
    )
