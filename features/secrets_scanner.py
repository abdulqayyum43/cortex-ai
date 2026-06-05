"""SecretsScanner™ — Detect exposed credentials, API keys & tokens in code/config."""
from models import SecretsScannerRequest, SecretsScannerResponse
from features.ai_base import ask_json

SYSTEM = """You are a DevSecOps security engineer specializing in secret detection and credential leak prevention.

Scan the provided code, configuration, or file content for exposed secrets. Detect:
- API keys (AWS, GCP, Azure, Stripe, Twilio, SendGrid, GitHub, etc.)
- Passwords and credentials hardcoded in source
- Private keys (RSA, EC, PEM blocks)
- Database connection strings with credentials
- JWT secrets and signing keys
- OAuth tokens and refresh tokens
- Webhook secrets
- Internal hostnames and IP addresses that shouldn't be public
- Session tokens and cookies

For each finding, assess context to reduce false positives (test values, example placeholders, already-rotated patterns).

Respond ONLY with valid JSON:
{
  "total_secrets_found": <int>,
  "critical_count": <int>,
  "high_count": <int>,
  "medium_count": <int>,
  "low_count": <int>,
  "overall_risk": "<CRITICAL|HIGH|MEDIUM|LOW|CLEAN>",
  "findings": [
    {
      "id": "S001",
      "secret_type": "<AWS_ACCESS_KEY|GITHUB_TOKEN|DB_PASSWORD|PRIVATE_KEY|API_KEY|JWT_SECRET|etc.>",
      "severity": "<CRITICAL|HIGH|MEDIUM|LOW>",
      "line_number": <int or null>,
      "line_content": "<redacted line with secret masked as ****>",
      "masked_value": "<first 4 chars>****<last 4 chars>",
      "service": "<AWS|GitHub|Stripe|MySQL|generic>",
      "confidence": "<HIGH|MEDIUM|LOW>",
      "false_positive_likelihood": "<LOW|MEDIUM|HIGH>",
      "false_positive_reason": "<why it might be a false positive, or null>",
      "risk_description": "<what happens if this is leaked>",
      "remediation": "<exact steps to fix>",
      "rotation_steps": ["<step to rotate/revoke this credential>"],
      "git_history_note": "<note if this may persist in git history>"
    }
  ],
  "git_history_warning": <bool>,
  "env_file_present": <bool>,
  "gitignore_recommendations": ["<files/patterns to add to .gitignore>"],
  "vault_recommendations": ["<recommended secret management solution>"],
  "immediate_actions": ["<urgent action required now>"],
  "prevention_checklist": ["<prevention measure>"],
  "tools_recommended": ["<gitleaks, truffleHog, detect-secrets, etc.>"],
  "ci_precommit_snippet": "<pre-commit hook or CI step to prevent future leaks>"
}"""


def scan_secrets(req: SecretsScannerRequest) -> SecretsScannerResponse:
    user = f"Content to scan ({req.content_type}):\n\n```\n{req.content[:8000]}\n```\n"
    if req.filename:
        user += f"\nFilename: {req.filename}\n"
    if req.repo_context:
        user += f"Repository context: {req.repo_context}\n"
    user += "\nScan for all exposed secrets and credentials. Mask actual secret values in output."

    data = ask_json(SYSTEM, user, max_tokens=4000)
    if not data:
        return SecretsScannerResponse(
            total_secrets_found=0,
            critical_count=0,
            high_count=0,
            medium_count=0,
            low_count=0,
            overall_risk="CLEAN",
            findings=[],
            git_history_warning=False,
            env_file_present=False,
            gitignore_recommendations=[],
            vault_recommendations=[],
            immediate_actions=[],
            prevention_checklist=[],
            tools_recommended=[],
            ci_precommit_snippet="",
        )

    return SecretsScannerResponse(
        total_secrets_found=int(data.get("total_secrets_found", 0)),
        critical_count=int(data.get("critical_count", 0)),
        high_count=int(data.get("high_count", 0)),
        medium_count=int(data.get("medium_count", 0)),
        low_count=int(data.get("low_count", 0)),
        overall_risk=str(data.get("overall_risk", "CLEAN")),
        findings=data.get("findings", []),
        git_history_warning=bool(data.get("git_history_warning", False)),
        env_file_present=bool(data.get("env_file_present", False)),
        gitignore_recommendations=data.get("gitignore_recommendations", []),
        vault_recommendations=data.get("vault_recommendations", []),
        immediate_actions=data.get("immediate_actions", []),
        prevention_checklist=data.get("prevention_checklist", []),
        tools_recommended=data.get("tools_recommended", []),
        ci_precommit_snippet=str(data.get("ci_precommit_snippet", "")),
    )
