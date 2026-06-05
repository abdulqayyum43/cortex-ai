"""APIContract™ — Auto-generate OpenAPI 3.0 spec from code, routes, or description."""
from models import APIContractRequest, APIContractResponse
from features.ai_base import ask_json

SYSTEM = """You are a senior API architect and OpenAPI specification expert.
Generate a complete, production-grade OpenAPI 3.0.3 specification from the provided input.

Requirements:
- Valid OpenAPI 3.0.3 JSON structure
- Complete info block (title, version, description, contact, license)
- All paths with proper HTTP methods, operationIds, tags
- Request bodies with full JSON Schema (required fields, types, examples, validation: minLength, maxLength, pattern, enum)
- Response schemas for all status codes: 200, 201, 400, 401, 403, 404, 422, 429, 500
- Reusable components: schemas, responses, parameters, securitySchemes
- Security schemes: Bearer JWT, API Key, OAuth2 as appropriate
- Proper content-type negotiation
- Query/path/header parameters with descriptions and validation
- Pagination patterns for list endpoints
- Consistent naming: camelCase for JSON fields, kebab-case for paths

Respond ONLY with valid JSON — the full OpenAPI 3.0 spec object:
{
  "openapi": "3.0.3",
  "info": {...},
  "servers": [...],
  "security": [...],
  "tags": [...],
  "paths": {...},
  "components": {
    "schemas": {...},
    "responses": {...},
    "parameters": {...},
    "securitySchemes": {...}
  }
}"""


def generate_api_contract(req: APIContractRequest) -> APIContractResponse:
    user = f"API Title: {req.api_title}\nVersion: {req.version}\nBase URL: {req.base_url or 'https://api.example.com'}\n\n"

    if req.code:
        user += f"Source code / routes:\n```{req.language or 'python'}\n{req.code}\n```\n"
    if req.description:
        user += f"API Description:\n{req.description}\n"
    if req.auth_type:
        user += f"Authentication: {req.auth_type}\n"
    if req.existing_spec:
        user += f"\nExisting partial spec to extend:\n```json\n{req.existing_spec}\n```\n"

    user += "\nGenerate a complete, production-ready OpenAPI 3.0.3 specification."

    data = ask_json(SYSTEM, user, max_tokens=6000)
    if not data:
        data = {
            "openapi": "3.0.3",
            "info": {"title": req.api_title, "version": req.version, "description": ""},
            "paths": {},
            "components": {},
        }

    import json
    endpoint_count = len(data.get("paths", {}))
    schema_count = len(data.get("components", {}).get("schemas", {}))

    return APIContractResponse(
        spec=data,
        spec_yaml_hint=f"# Save as openapi.json and import to Postman, Swagger UI, or Redoc\n# Endpoints: {endpoint_count} | Schemas: {schema_count}",
        endpoint_count=endpoint_count,
        schema_count=schema_count,
        security_schemes=list(data.get("components", {}).get("securitySchemes", {}).keys()),
        validation_issues=[],
        postman_import_note="Import spec_yaml_hint JSON into Postman: File → Import → Raw Text",
        swagger_ui_note="Paste spec into editor.swagger.io or host with swagger-ui-express",
    )
