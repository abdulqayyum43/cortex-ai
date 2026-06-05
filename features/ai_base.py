"""Shared AI helper — Gemini multi-key + multi-model rotation, Anthropic fallback."""
import json
import re
import time
import asyncio
from datetime import date

from config import settings

# Model priority list — each has its own quota per key
GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
    "gemma-3-27b-it",
    "gemma-3-12b-it",
    "gemma-3-4b-it",
]

# Per-key client cache
_gemini_clients: dict = {}
_anthropic_client = None
_anthropic_async_client = None

# Track daily-quota-exhausted keys to skip them fast
# key: (api_key, model) → date when exhausted
_daily_quota_exhausted: dict = {}


def _get_gemini_keys() -> list[str]:
    """Return all configured Gemini API keys (non-empty)."""
    candidates = [
        settings.gemini_api_key,
        settings.gemini_api_key_2,
        settings.gemini_api_key_3,
        settings.gemini_api_key_4,
        settings.gemini_api_key_5,
        settings.gemini_api_key_6,
    ]
    return [k for k in candidates if k]


def _get_gemini_client(api_key: str):
    """Get or create a Gemini client for a specific key."""
    if api_key not in _gemini_clients:
        from google import genai
        _gemini_clients[api_key] = genai.Client(api_key=api_key)
    return _gemini_clients[api_key]


def get_client():
    global _anthropic_client
    if _anthropic_client is None:
        import anthropic
        _anthropic_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _anthropic_client


def get_async_client():
    global _anthropic_async_client
    if _anthropic_async_client is None:
        import anthropic
        _anthropic_async_client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _anthropic_async_client


def _try_gemini(api_key: str, model: str, prompt: str, max_tokens: int, temperature: float) -> str:
    """Single attempt — raises on any error."""
    from google.genai import types as gtypes
    client = _get_gemini_client(api_key)
    cfg = gtypes.GenerateContentConfig(
        max_output_tokens=max_tokens,
        temperature=temperature,
    )
    response = client.models.generate_content(model=model, contents=prompt, config=cfg)
    return response.text


def ask(
    system: str,
    user: str,
    model: str = None,
    max_tokens: int = 4096,
    retries: int = 2,
    temperature: float = None,
) -> str:
    """
    Call AI with full fallback chain:
      Key1 × all models → Key2 × all models → Anthropic
    """
    temp = temperature if temperature is not None else 0.3
    prompt = f"{system}\n\n{user}"

    gemini_keys = _get_gemini_keys()

    if gemini_keys:
        # Build model list — honour explicit model if it's not Claude
        if model and not model.startswith("claude"):
            models = [model] + [m for m in GEMINI_MODELS if m != model]
        else:
            models = GEMINI_MODELS

        # Try every key × every model
        today = date.today()
        for api_key in gemini_keys:
            for gemini_model in models:
                # Skip keys/models exhausted today
                cache_key = (api_key, gemini_model)
                if _daily_quota_exhausted.get(cache_key) == today:
                    continue

                for attempt in range(retries):
                    try:
                        return _try_gemini(api_key, gemini_model, prompt, max_tokens, temp)
                    except Exception as e:
                        err = str(e)
                        is_daily_quota = "429" in err and (
                            "PerDay" in err or "limit: 0" in err or "daily" in err.lower()
                        )
                        is_quota = "429" in err or "RESOURCE_EXHAUSTED" in err
                        is_server = "500" in err or "503" in err

                        if is_daily_quota:
                            # Mark as exhausted for the day and skip immediately
                            _daily_quota_exhausted[cache_key] = today
                            break  # next model
                        elif is_quota:
                            if attempt < retries - 1:
                                time.sleep(3)
                            else:
                                break  # next model for this key
                        elif is_server:
                            time.sleep(2 ** attempt)
                        else:
                            break  # non-retryable — skip to next model

        # All keys + models exhausted — fall to Anthropic if available
        if not settings.anthropic_api_key:
            raise RuntimeError(
                "All Gemini keys/models quota-exhausted and no Anthropic key configured."
            )

    # ── Anthropic fallback ────────────────────────────────────────────────────
    import anthropic
    client = get_client()
    kwargs = dict(
        model=model or settings.default_model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    if temperature is not None:
        kwargs["temperature"] = temperature

    last_error = None
    for attempt in range(retries):
        try:
            response = client.messages.create(**kwargs)
            return response.content[0].text
        except anthropic.RateLimitError as e:
            last_error = e
            time.sleep(2 ** attempt)
        except anthropic.APIStatusError as e:
            if e.status_code >= 500:
                last_error = e
                time.sleep(2 ** attempt)
            else:
                raise
        except anthropic.APIConnectionError as e:
            last_error = e
            time.sleep(2 ** attempt)

    raise last_error


def ask_json(
    system: str,
    user: str,
    model: str = None,
    max_tokens: int = 4096,
    retries: int = 3,
) -> dict:
    """Call AI and guarantee a parsed JSON dict back."""
    for attempt in range(retries):
        raw = ask(system, user, model=model, max_tokens=max_tokens)
        match = re.search(r'\{[\s\S]*\}', raw)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        if attempt < retries - 1:
            user = user + "\n\nIMPORTANT: Return ONLY valid JSON. No markdown, no explanation."
    return {}


def ask_fast(system: str, user: str, max_tokens: int = 2048) -> str:
    """Fast/cheap model call."""
    fast_model = "gemini-2.0-flash-lite" if _get_gemini_keys() else settings.fast_model
    return ask(system, user, model=fast_model, max_tokens=max_tokens)


async def ask_async(
    system: str,
    user: str,
    model: str = None,
    max_tokens: int = 4096,
    retries: int = 3,
) -> str:
    """Async AI call — runs blocking Gemini call in thread executor."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None,
        lambda: ask(system, user, model=model, max_tokens=max_tokens, retries=retries),
    )


async def ask_json_async(
    system: str,
    user: str,
    model: str = None,
    max_tokens: int = 4096,
) -> dict:
    """Async AI call returning parsed JSON dict."""
    raw = await ask_async(system, user, model=model, max_tokens=max_tokens)
    match = re.search(r'\{[\s\S]*\}', raw)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return {}
