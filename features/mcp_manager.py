"""Built-in MCPs — Exa (web search), Context7 (official docs), Grep.app (GitHub search)."""
import asyncio
import hashlib
import time
from typing import Optional, List, Dict, Any
import httpx
from config import settings


# ── Simple in-memory cache ────────────────────────────────────────────────────

class _TTLCache:
    def __init__(self, ttl_seconds: int = 300):
        self._store: Dict[str, tuple] = {}
        self.ttl = ttl_seconds

    def _key(self, *args) -> str:
        return hashlib.md5(str(args).encode()).hexdigest()

    def get(self, *args) -> Optional[Any]:
        key = self._key(*args)
        if key in self._store:
            value, expires_at = self._store[key]
            if time.time() < expires_at:
                return value
            del self._store[key]
        return None

    def set(self, value: Any, *args):
        key = self._key(*args)
        self._store[key] = (value, time.time() + self.ttl)

    def clear(self):
        self._store.clear()


_exa_cache = _TTLCache(ttl_seconds=300)
_ctx7_cache = _TTLCache(ttl_seconds=600)
_grep_cache = _TTLCache(ttl_seconds=120)


# ── Shared HTTP client factory ────────────────────────────────────────────────

def _make_client(timeout: float = 15.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout, connect=5.0),
        follow_redirects=True,
        headers={"User-Agent": "CortexAI/2.0"},
    )


async def _retry_get(client: httpx.AsyncClient, url: str, *, headers=None, params=None, retries=2) -> httpx.Response:
    for attempt in range(retries + 1):
        try:
            return await client.get(url, headers=headers or {}, params=params or {})
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            if attempt == retries:
                raise
            await asyncio.sleep(1.0 * (attempt + 1))


async def _retry_post(client: httpx.AsyncClient, url: str, *, headers=None, json=None, retries=2) -> httpx.Response:
    for attempt in range(retries + 1):
        try:
            return await client.post(url, headers=headers or {}, json=json or {})
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            if attempt == retries:
                raise
            await asyncio.sleep(1.0 * (attempt + 1))


# ── Exa AI ────────────────────────────────────────────────────────────────────

class ExaSearch:
    """Exa AI — neural web search with semantic understanding."""

    BASE_URL = "https://api.exa.ai"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.exa_api_key

    def _headers(self) -> dict:
        return {"x-api-key": self.api_key, "Content-Type": "application/json"}

    async def search(
        self,
        query: str,
        num_results: int = 5,
        use_autoprompt: bool = True,
        include_domains: Optional[List[str]] = None,
        exclude_domains: Optional[List[str]] = None,
        start_published_date: Optional[str] = None,
    ) -> dict:
        if not self.api_key:
            return {"error": "EXA_API_KEY not configured in .env", "results": [], "query": query}

        cached = _exa_cache.get("search", query, num_results)
        if cached:
            return {**cached, "_cached": True}

        body: Dict[str, Any] = {"query": query, "numResults": num_results, "useAutoprompt": use_autoprompt}
        if include_domains:
            body["includeDomains"] = include_domains
        if exclude_domains:
            body["excludeDomains"] = exclude_domains
        if start_published_date:
            body["startPublishedDate"] = start_published_date

        try:
            async with _make_client() as client:
                resp = await _retry_post(client, f"{self.BASE_URL}/search", headers=self._headers(), json=body)
                if resp.status_code == 200:
                    data = resp.json()
                    result = {
                        "query": query,
                        "total": len(data.get("results", [])),
                        "results": [
                            {
                                "title": r.get("title", ""),
                                "url": r.get("url", ""),
                                "snippet": r.get("text", "")[:600],
                                "published_date": r.get("publishedDate", ""),
                                "author": r.get("author", ""),
                                "score": round(r.get("score", 0), 4),
                            }
                            for r in data.get("results", [])
                        ],
                    }
                    _exa_cache.set(result, "search", query, num_results)
                    return result
                return {"error": f"Exa API {resp.status_code}: {resp.text[:200]}", "results": [], "query": query}
        except Exception as e:
            return {"error": f"Exa request failed: {str(e)}", "results": [], "query": query}

    async def get_contents(self, urls: List[str], max_chars: int = 3000) -> dict:
        """Fetch full text content for a list of URLs."""
        if not self.api_key:
            return {"error": "EXA_API_KEY not configured", "contents": []}
        try:
            async with _make_client(timeout=20.0) as client:
                resp = await _retry_post(
                    client, f"{self.BASE_URL}/contents",
                    headers=self._headers(),
                    json={"ids": urls, "text": {"maxCharacters": max_chars}},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return {
                        "contents": [
                            {
                                "url": c.get("url", ""),
                                "title": c.get("title", ""),
                                "text": c.get("text", "")[:max_chars],
                            }
                            for c in data.get("results", [])
                        ]
                    }
                return {"error": f"Exa contents {resp.status_code}: {resp.text[:200]}", "contents": []}
        except Exception as e:
            return {"error": f"Exa contents failed: {str(e)}", "contents": []}

    async def search_and_read(self, query: str, num_results: int = 3) -> dict:
        """Search then fetch full content for top results."""
        search_result = await self.search(query, num_results=num_results)
        if search_result.get("error"):
            return search_result
        urls = [r["url"] for r in search_result.get("results", []) if r.get("url")]
        if not urls:
            return search_result
        contents = await self.get_contents(urls[:3])
        search_result["full_contents"] = contents.get("contents", [])
        return search_result


# ── Context7 ─────────────────────────────────────────────────────────────────

class Context7:
    """Context7 — up-to-date official documentation for any library."""

    BASE_URL = "https://api.context7.com/v1"

    async def resolve_library(self, library_name: str) -> dict:
        """Find the Context7 library ID for a given library name."""
        cached = _ctx7_cache.get("resolve", library_name)
        if cached:
            return {**cached, "_cached": True}

        try:
            async with _make_client() as client:
                resp = await _retry_get(
                    client, f"{self.BASE_URL}/search",
                    params={"query": library_name, "limit": 5},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    _ctx7_cache.set(data, "resolve", library_name)
                    return data
                return {"error": f"Context7 resolve {resp.status_code}: {resp.text[:200]}", "results": []}
        except Exception as e:
            return {"error": f"Context7 resolve failed: {str(e)}", "results": []}

    async def get_docs(self, library_id: str, topic: Optional[str] = None, tokens: int = 5000) -> dict:
        """Fetch documentation content for a library from Context7."""
        cached = _ctx7_cache.get("docs", library_id, topic, tokens)
        if cached:
            return {**cached, "_cached": True}

        params: Dict[str, Any] = {"tokens": tokens}
        if topic:
            params["topic"] = topic

        try:
            async with _make_client(timeout=20.0) as client:
                resp = await _retry_get(
                    client, f"{self.BASE_URL}/libraries/{library_id}",
                    params=params,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    _ctx7_cache.set(data, "docs", library_id, topic, tokens)
                    return data
                return {"error": f"Context7 docs {resp.status_code}: {resp.text[:200]}", "content": ""}
        except Exception as e:
            return {"error": f"Context7 docs failed: {str(e)}", "content": ""}

    async def search_and_fetch(self, library: str, topic: Optional[str] = None) -> dict:
        """Convenience: resolve library → fetch docs on a topic."""
        resolved = await self.resolve_library(library)
        results = resolved.get("results", [])
        if not results:
            return {"error": f"Library '{library}' not found in Context7", "content": "",
                    "library": library, "topic": topic}
        best = results[0]
        library_id = best.get("id", "")
        docs = await self.get_docs(library_id, topic=topic or library)
        docs["library_name"] = best.get("name", library)
        docs["library_id"] = library_id
        docs["matched_library"] = best
        return docs

    async def batch_fetch(self, queries: List[dict]) -> List[dict]:
        """Fetch docs for multiple library/topic pairs in parallel."""
        return list(await asyncio.gather(*[
            self.search_and_fetch(q["library"], q.get("topic"))
            for q in queries
        ]))


# ── Grep.app ──────────────────────────────────────────────────────────────────

class GrepApp:
    """Grep.app — search real-world code across millions of GitHub repositories."""

    BASE_URL = "https://grep.app/api/search"

    async def search(
        self,
        query: str,
        language: Optional[str] = None,
        page: int = 1,
        regexp: bool = False,
    ) -> dict:
        cached = _grep_cache.get(query, language, page)
        if cached:
            return {**cached, "_cached": True}

        params: Dict[str, Any] = {"q": query, "page": page}
        if language:
            params["filter[lang][]"] = language
        if regexp:
            params["regexp"] = "true"

        try:
            async with _make_client() as client:
                resp = await _retry_get(client, self.BASE_URL, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    hits = data.get("hits", {}).get("hits", [])
                    total = data.get("hits", {}).get("total", {}).get("value", 0)
                    result = {
                        "query": query,
                        "total": total,
                        "page": page,
                        "results": [
                            {
                                "repo": h.get("repo", {}).get("raw", ""),
                                "path": h.get("path", {}).get("raw", ""),
                                "branch": h.get("branch", {}).get("raw", "main"),
                                "language": h.get("language", {}).get("raw", ""),
                                "content": h.get("content", {}).get("snippet", ""),
                                "github_url": (
                                    f"https://github.com/{h.get('repo', {}).get('raw', '')}"
                                    f"/blob/{h.get('branch', {}).get('raw', 'main')}"
                                    f"/{h.get('path', {}).get('raw', '')}"
                                ),
                            }
                            for h in hits[:10]
                        ],
                    }
                    _grep_cache.set(result, query, language, page)
                    return result
                return {"error": f"Grep.app {resp.status_code}: {resp.text[:200]}", "results": [], "query": query}
        except Exception as e:
            return {"error": f"Grep.app failed: {str(e)}", "results": [], "query": query}

    async def search_multi(self, queries: List[str], language: Optional[str] = None) -> List[dict]:
        """Search for multiple patterns in parallel."""
        return list(await asyncio.gather(*[
            self.search(q, language=language) for q in queries
        ]))
