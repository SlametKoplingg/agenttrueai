"""HTTP fetching and web search tools for the trueagent claim-verification agent.

Dual-use: the ``*_impl`` functions are plain callables (used directly by the
deterministic orchestrator), and the ``fetch_url`` / ``search_web`` names are
the same functions wrapped as OpenMinion tools (min_scope="READ_ONLY",
idempotent=True) for the Pencari (Investigator) agent.

Env quirk: every httpx call must run with sanitized NO_PROXY/no_proxy
(httpx 0.28.1 crashes parsing IPv6 entries in the VM's no_proxy).
See CICILAN-1-SDK-PROOF.md §3.
"""

import json
import os
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

import httpx
from openminion import tool

_PROXY_ENV = {"NO_PROXY": "localhost,127.0.0.1", "no_proxy": "localhost,127.0.0.1"}
_USER_AGENT = "Mozilla/5.0 (compatible; trueagent/0.1; +https://github.com/SlametKoplingg)"


def _collapse(parts: list[str]) -> str:
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def _decode(data: bytes, encoding: str | None) -> str:
    try:
        return data.decode(encoding or "utf-8", errors="replace")
    except LookupError:
        return data.decode("utf-8", errors="replace")


def _http_get(url: str, timeout: int = 10) -> httpx.Response:
    """GET with sanitized proxy env; caller must close the response."""
    old = {k: os.environ.get(k) for k in _PROXY_ENV}
    os.environ.update(_PROXY_ENV)
    try:
        client = httpx.Client(
            timeout=timeout, follow_redirects=True, headers={"User-Agent": _USER_AGENT}
        )
    finally:
        for key, value in old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    try:
        resp = client.send(client.build_request("GET", url), stream=True)
        resp._trueagent_client = client  # type: ignore[attr-defined]
        return resp
    except Exception:
        client.close()
        raise


def _read_response(resp: httpx.Response, limit: int) -> bytes:
    try:
        data = b""
        for chunk in resp.iter_bytes():
            remain = limit - len(data)
            if remain <= 0:
                break
            data += chunk[:remain]
            if len(data) >= limit:
                break
        return data
    finally:
        resp.close()
        client = getattr(resp, "_trueagent_client", None)
        if client is not None:
            client.close()


class _TitleTextParser(HTMLParser):
    """Collect <title> and visible text, skipping script/style/nav/chrome.

    If the page has a <main> or <article> element, only text inside it is
    kept (kills nav/header/footer boilerplate on Wikipedia/news sites);
    otherwise the full visible text is used.
    """

    _SKIP_TAGS = ("script", "style", "nav", "header", "footer", "aside", "form", "noscript", "svg")

    def __init__(self) -> None:
        super().__init__()
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.main_parts: list[str] = []
        self._in_title = False
        self._skip_depth = 0
        self._main_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag == "title":
            self._in_title = True
        elif tag in self._SKIP_TAGS:
            self._skip_depth += 1
        elif tag in ("main", "article"):
            self._main_depth += 1

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
        elif tag in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag in ("main", "article") and self._main_depth > 0:
            self._main_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self.title_parts.append(data)
        if self._main_depth:
            self.main_parts.append(data)
        else:
            self.text_parts.append(data)

    def body_text(self) -> str:
        parts = self.main_parts if self.main_parts else self.text_parts
        return _collapse(parts)


class _SearchParser(HTMLParser):
    """Parse DuckDuckGo Lite + HTML results: result anchors + following snippets.

    Lite endpoint: ``result-link`` anchors, snippet in the following
    ``result-snippet`` td. HTML endpoint: ``result__a`` anchors, snippet in
    the following ``result__snippet`` anchor. Each snippet is paired with the
    most recent result that has no snippet yet, in document order.
    """

    def __init__(self) -> None:
        super().__init__()
        self.results: list[dict] = []
        self._anchor: dict | None = None
        self._snippet_depth = 0
        self._snippet_parts: list[str] = []

    def _attach_snippet(self) -> None:
        snippet = _collapse(self._snippet_parts)
        self._snippet_parts = []
        for item in reversed(self.results):
            if not item["snippet"]:
                item["snippet"] = snippet
                break

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "a":
            if "result__snippet" in classes:
                if self._snippet_depth == 0:
                    self._snippet_parts = []
                self._snippet_depth += 1
                return
            href = attrs.get("href")
            if href:
                self._anchor = {
                    "url": href,
                    "title_parts": [],
                    "is_result_link": "result-link" in classes
                    or "result__a" in classes,
                }
        elif tag == "td" and "result-snippet" in classes:
            if self._snippet_depth == 0:
                self._snippet_parts = []
            self._snippet_depth += 1

    def handle_data(self, data: str) -> None:
        if self._anchor is not None:
            self._anchor["title_parts"].append(data)
        if self._snippet_depth:
            self._snippet_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "a" and self._anchor is not None:
            title = _collapse(self._anchor["title_parts"])
            if title:
                self.results.append(
                    {
                        "url": self._anchor["url"],
                        "title": title,
                        "is_result_link": self._anchor["is_result_link"],
                        "snippet": "",
                    }
                )
            self._anchor = None
        elif tag in ("a", "td") and self._snippet_depth:
            self._snippet_depth -= 1
            if self._snippet_depth == 0:
                self._attach_snippet()


def fetch_url_impl(url: str) -> dict:
    resp = _http_get(url)
    status = resp.status_code
    final_url = str(resp.url)
    encoding = resp.encoding
    data = _read_response(resp, 1_000_000)
    parser = _TitleTextParser()
    parser.feed(_decode(data, encoding))
    return {
        "url": final_url,
        "status": status,
        "title": _collapse(parser.title_parts),
        "text": parser.body_text()[:8000],
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def _unwrap_ddg_url(u: str) -> str:
    """Unwrap DuckDuckGo Lite redirect links (//duckduckgo.com/l/?uddg=<target>)."""
    if u.startswith("//"):
        u = "https:" + u
    parsed = urlparse(u)
    if parsed.netloc.lower() in ("duckduckgo.com", "www.duckduckgo.com"):
        if parsed.path == "/l/":
            target = parse_qs(parsed.query).get("uddg", [None])[0]
            if target:
                return unquote(target)
    return u


def _search_one(url: str, max_results: int) -> list[dict]:
    """One search request against a DDG endpoint; [] on empty/blocked page."""
    resp = _http_get(url)
    encoding = resp.encoding
    data = _read_response(resp, 1_000_000)
    parser = _SearchParser()
    parser.feed(_decode(data, encoding))

    primary = [a for a in parser.results if a["is_result_link"]]
    anchors = primary or parser.results
    results: list[dict] = []
    seen: set[str] = set()
    for anchor in anchors:
        u = _unwrap_ddg_url(anchor["url"])
        if not u.startswith("http"):
            continue
        host = urlparse(u).netloc.lower()
        if host == "duckduckgo.com" or host.endswith(".duckduckgo.com"):
            continue
        if u in seen:
            continue
        results.append(
            {"title": anchor["title"], "url": u, "snippet": anchor.get("snippet", "")}
        )
        seen.add(u)
        if len(results) >= max_results:
            break
    return results


def _search_wikipedia(query: str, lang: str, max_results: int) -> list[dict]:
    """Wikipedia API search — JSON, no HTML parsing; last-resort fallback."""
    url = (
        f"https://{lang}.wikipedia.org/w/api.php?action=query&format=json"
        f"&list=search&srsearch={quote_plus(query)}&srlimit={max_results}"
    )
    resp = _http_get(url)
    data = _read_response(resp, 200_000)
    payload = json.loads(_decode(data, resp.encoding))
    results: list[dict] = []
    for item in payload.get("query", {}).get("search", []):
        title = item.get("title", "")
        if not title:
            continue
        results.append(
            {
                "title": title,
                "url": (
                    f"https://{lang}.wikipedia.org/wiki/"
                    + quote_plus(title.replace(" ", "_"))
                ),
                "snippet": re.sub(r"<[^>]+>", "", item.get("snippet", "")),
            }
        )
    return results


def search_web_impl(query: str, max_results: int = 5) -> list[dict]:
    """Search via DDG Lite/HTML (retried with backoff — the lite endpoint
    intermittently answers HTTP 202 with a bot-check page and no results),
    falling back to the Wikipedia API (id, then en). Returns [] only after
    all attempts fail."""
    if max_results <= 0:
        return []
    encoded = quote_plus(query)
    attempts = [
        "https://lite.duckduckgo.com/lite/?q=" + encoded,
        "https://html.duckduckgo.com/html/?q=" + encoded,
        "https://lite.duckduckgo.com/lite/?q=" + encoded,
        "https://html.duckduckgo.com/html/?q=" + encoded,
    ]
    sleeps = [3, 6, 10]
    for i, url in enumerate(attempts):
        try:
            results = _search_one(url, max_results)
        except Exception:
            results = []
        if results:
            return results
        if i < len(sleeps):
            time.sleep(sleeps[i])
    for lang in ("id", "en"):
        try:
            results = _search_wikipedia(query, lang, max_results)
        except Exception:
            results = []
        if results:
            return results
    return []


fetch_url = tool(min_scope="READ_ONLY", idempotent=True)(fetch_url_impl)
search_web = tool(min_scope="READ_ONLY", idempotent=True)(search_web_impl)
