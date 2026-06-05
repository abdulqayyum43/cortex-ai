"""ErrorStudio™ — Transform cryptic error messages into user-friendly, actionable responses."""
from models import ErrorStudioRequest, ErrorStudioResponse
from features.ai_base import ask_json

SYSTEM = """You are a UX engineer and API design expert specializing in error experience (EX).
Bad error messages cost companies millions in support tickets and user churn.

Transform technical error messages into:
1. User-friendly messages that tell users WHAT happened, WHY, and HOW to fix it
2. Developer-facing error codes following industry standards (RFC 7807 Problem Details)
3. Structured error objects for APIs (REST and GraphQL)
4. Localization-ready message templates
5. Support documentation snippets

Principles:
- Never expose internal stack traces, SQL queries, or file paths to end users
- Be specific: "Invalid email format" not "Validation failed"
- Include the action: "Please enter a valid email address (e.g. user@example.com)"
- Differentiate user errors (4xx) from system errors (5xx)
- Assign unique, memorable error codes (e.g. AUTH_001, PAYMENT_DECLINED_003)
- Log the technical detail server-side, show friendly message client-side

Respond ONLY with valid JSON:
{
  "error_code": "<CATEGORY_NNN format e.g. AUTH_001, PAYMENT_002, DB_003>",
  "http_status": <appropriate HTTP status code>,
  "user_message": "<friendly, actionable message for end users — max 120 chars>",
  "user_title": "<short error title for UI display — max 40 chars>",
  "user_action": "<specific action user should take>",
  "developer_message": "<technical detail for developers/logs — never shown to users>",
  "rfc7807_body": {
    "type": "<URI identifying error type>",
    "title": "<short human-readable summary>",
    "status": <http_status>,
    "detail": "<human-readable explanation>",
    "instance": "<URI of specific occurrence>"
  },
  "graphql_error": {
    "message": "<GraphQL-formatted error message>",
    "extensions": {"code": "<error code>", "http_status": <status>}
  },
  "i18n_keys": {
    "en": "<English template with {placeholders}>",
    "ms": "<Bahasa Malaysia translation>",
    "zh": "<Chinese Simplified translation>"
  },
  "logging_template": "<structured log entry template with severity, fields>",
  "support_snippet": "<help center / FAQ snippet explaining this error>",
  "similar_errors": ["<related error code that might be confused with this>"],
  "prevention": "<how to prevent this error in code — validation, guards>",
  "severity": "<info|warning|error|critical>",
  "retryable": <true if client should retry, false if not>,
  "retry_after_seconds": <null or int>
}"""


def improve_error(req: ErrorStudioRequest) -> ErrorStudioResponse:
    user = f"Original error message:\n{req.error_message}\n\n"
    user += f"Context: {req.context or 'General application error'}\n"
    user += f"Target audience: {req.audience}\n"
    user += f"Application type: {req.app_type}\n"
    if req.stack_trace:
        user += f"\nStack trace (for analysis only, must NOT appear in user-facing message):\n{req.stack_trace[:1000]}\n"
    if req.error_category:
        user += f"\nError category hint: {req.error_category}\n"

    data = ask_json(SYSTEM, user, max_tokens=3000)
    if not data:
        return ErrorStudioResponse(
            error_code="INTERNAL_001",
            http_status=500,
            user_message="Something went wrong. Please try again or contact support.",
            user_title="Unexpected Error",
            user_action="Try again in a few moments. If the problem persists, contact support.",
            developer_message=req.error_message,
            rfc7807_body={},
            graphql_error={},
            i18n_keys={},
            logging_template="",
            support_snippet="",
            similar_errors=[],
            prevention="",
            severity="error",
            retryable=True,
            retry_after_seconds=None,
        )

    return ErrorStudioResponse(
        error_code=str(data.get("error_code", "INTERNAL_001")),
        http_status=int(data.get("http_status", 500)),
        user_message=str(data.get("user_message", "")),
        user_title=str(data.get("user_title", "")),
        user_action=str(data.get("user_action", "")),
        developer_message=str(data.get("developer_message", "")),
        rfc7807_body=data.get("rfc7807_body", {}),
        graphql_error=data.get("graphql_error", {}),
        i18n_keys=data.get("i18n_keys", {}),
        logging_template=str(data.get("logging_template", "")),
        support_snippet=str(data.get("support_snippet", "")),
        similar_errors=data.get("similar_errors", []),
        prevention=str(data.get("prevention", "")),
        severity=str(data.get("severity", "error")),
        retryable=bool(data.get("retryable", False)),
        retry_after_seconds=data.get("retry_after_seconds"),
    )
