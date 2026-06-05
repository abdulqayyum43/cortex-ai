"""JWTInspector™ — Decode, validate & find vulnerabilities in JWT tokens."""
import base64
import json as _json
from models import JWTInspectorRequest, JWTInspectorResponse
from features.ai_base import ask_json

SYSTEM = """You are a web application security expert specializing in JWT (JSON Web Token) vulnerabilities and authentication security.

Analyze the provided JWT token for:
- Algorithm vulnerabilities (alg:none, RS256→HS256 confusion, weak algorithms)
- Claim validation issues (expired, not yet valid, missing required claims)
- Sensitive data in payload (PII, secrets exposed in unencrypted token)
- Signature strength and key length estimation
- JWKS endpoint security considerations
- Token lifetime and refresh strategy issues
- Known JWT attack vectors: CVE-2015-9235, CVE-2018-0114, etc.

Respond ONLY with valid JSON:
{
  "header": <decoded header object>,
  "payload": <decoded payload object>,
  "algorithm": "<alg value>",
  "token_type": "<JWT|JWE|other>",
  "is_expired": <bool or null if no exp>,
  "expiry_timestamp": "<ISO datetime or null>",
  "issued_at": "<ISO datetime or null>",
  "not_before": "<ISO datetime or null>",
  "issuer": "<iss claim or null>",
  "audience": "<aud claim or null>",
  "subject": "<sub claim or null>",
  "token_lifetime_seconds": <int or null>,
  "vulnerabilities": [
    {
      "id": "JWT001",
      "cve": "<CVE-ID or null>",
      "title": "<vulnerability name>",
      "severity": "<CRITICAL|HIGH|MEDIUM|LOW|INFO>",
      "description": "<what the vulnerability is>",
      "exploitability": "<how an attacker exploits this>",
      "fix": "<how to fix>"
    }
  ],
  "sensitive_claims_found": ["<claim name that contains sensitive data>"],
  "overall_risk": "<CRITICAL|HIGH|MEDIUM|LOW|SAFE>",
  "algorithm_safety": "<SECURE|WEAK|DANGEROUS|NONE>",
  "algorithm_notes": "<notes on the algorithm used>",
  "key_confusion_risk": <bool>,
  "recommendations": ["<actionable recommendation>"],
  "secure_implementation_example": "<code snippet showing correct JWT implementation>",
  "test_payloads": ["<modified JWT payload to test the vulnerability>"]
}"""


def _decode_part(part: str) -> dict:
    """Decode a base64url-encoded JWT part, return dict or empty."""
    try:
        padding = 4 - len(part) % 4
        padded = part + "=" * (padding % 4)
        decoded = base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")
        return _json.loads(decoded)
    except Exception:
        return {}


def inspect_jwt(req: JWTInspectorRequest) -> JWTInspectorResponse:
    token = req.token.strip()

    # Pre-decode locally so AI has the actual payload to analyze
    parts = token.split(".")
    header_decoded = _decode_part(parts[0]) if len(parts) >= 1 else {}
    payload_decoded = _decode_part(parts[1]) if len(parts) >= 2 else {}

    user = f"JWT Token:\n{token}\n\n"
    user += f"Pre-decoded header: {_json.dumps(header_decoded)}\n"
    user += f"Pre-decoded payload: {_json.dumps(payload_decoded)}\n"
    if req.expected_algorithm:
        user += f"Expected algorithm: {req.expected_algorithm}\n"
    if req.context:
        user += f"Application context: {req.context}\n"
    user += "\nPerform a full security audit of this JWT. Identify all vulnerabilities and misconfigurations."

    data = ask_json(SYSTEM, user, max_tokens=4000)
    if not data:
        return JWTInspectorResponse(
            header=header_decoded,
            payload=payload_decoded,
            algorithm=str(header_decoded.get("alg", "UNKNOWN")),
            token_type="JWT",
            is_expired=None,
            expiry_timestamp=None,
            issued_at=None,
            not_before=None,
            issuer=None,
            audience=None,
            subject=None,
            token_lifetime_seconds=None,
            vulnerabilities=[],
            sensitive_claims_found=[],
            overall_risk="UNKNOWN",
            algorithm_safety="UNKNOWN",
            algorithm_notes="Analysis unavailable.",
            key_confusion_risk=False,
            recommendations=[],
            secure_implementation_example="",
            test_payloads=[],
        )

    return JWTInspectorResponse(
        header=data.get("header", header_decoded),
        payload=data.get("payload", payload_decoded),
        algorithm=str(data.get("algorithm", header_decoded.get("alg", "UNKNOWN"))),
        token_type=str(data.get("token_type", "JWT")),
        is_expired=data.get("is_expired"),
        expiry_timestamp=data.get("expiry_timestamp"),
        issued_at=data.get("issued_at"),
        not_before=data.get("not_before"),
        issuer=data.get("issuer"),
        audience=data.get("audience"),
        subject=data.get("subject"),
        token_lifetime_seconds=data.get("token_lifetime_seconds"),
        vulnerabilities=data.get("vulnerabilities", []),
        sensitive_claims_found=data.get("sensitive_claims_found", []),
        overall_risk=str(data.get("overall_risk", "UNKNOWN")),
        algorithm_safety=str(data.get("algorithm_safety", "UNKNOWN")),
        algorithm_notes=str(data.get("algorithm_notes", "")),
        key_confusion_risk=bool(data.get("key_confusion_risk", False)),
        recommendations=data.get("recommendations", []),
        secure_implementation_example=str(data.get("secure_implementation_example", "")),
        test_payloads=data.get("test_payloads", []),
    )
