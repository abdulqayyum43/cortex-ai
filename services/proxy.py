"""Proxy helper for integrated security/commerce suite services."""
import httpx
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from config import settings

SUITE_SERVICES = {
    "password":  settings.password_analyzer_url,
    "phishing":  settings.phishing_detector_url,
    "ssl":       settings.ssl_analyzer_url,
    "email":     settings.email_analyzer_url,
}

# Downstream API keys for each suite service
SUITE_SERVICE_KEYS = {
    "password": "test-key-1",
    "phishing": "test-key-1",
    "ssl":      "sslg-free-5b0e3a9892336cde7937286c",
    "email":    "mailg-free-49a2de07e1952417ed865c5c",
}

_client: httpx.AsyncClient | None = None


def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=60.0)
    return _client


async def proxy(service: str, path: str, request: Request) -> JSONResponse:
    """Forward a request to the given suite service and return its response."""
    base = SUITE_SERVICES.get(service)
    if not base:
        raise HTTPException(status_code=404, detail=f"Unknown suite service: {service}")

    url = f"{base}/{path.lstrip('/')}"
    body = await request.body()
    headers = {
        k: v for k, v in request.headers.items()
        if k.lower() not in ("host", "content-length", "x-api-key")
    }
    # Inject the downstream service's own API key
    headers["x-api-key"] = SUITE_SERVICE_KEYS.get(service, "test-key-1")

    try:
        resp = await get_client().request(
            method=request.method,
            url=url,
            content=body,
            headers=headers,
            params=dict(request.query_params),
        )
        return JSONResponse(content=resp.json(), status_code=resp.status_code)
    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail=f"{service.title()} service is offline. Start it on {base} to use this feature.",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))
