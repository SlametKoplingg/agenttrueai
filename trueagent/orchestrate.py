"""trueagent/orchestrate.py — deterministic gather -> Pencari -> Juri -> Penerbit.

Flow per run:
1. Deterministic gather: search (or a given URL) + fetch. Facts are built
   from fetched text only — never from model memory.
2. Pencari agent (optional): OpenMinion Agent with the read-only tools, asked
   to return more facts as JSON. A fact is accepted ONLY if its URL was
   fetched by us AND its quote appears verbatim in the fetched text.
3. Juri agent (no tools): facts -> strict JSON Verdict.
4. Guard: validate_evidence_urls drops any evidence not in the fetched set
   and downgrades unsupported TERBUKTI/SALAH to TIDAK TERBUKTI.
5. Penerbit: Publisher agent with the dangerous save_verdict tool behind the
   approval callback. If the agent fails to write the bundle, a deterministic
   fallback writes it — but ONLY after the same approval callback approves
   the same args. Nothing is ever written without approval.
"""

from __future__ import annotations

import json
import os
import re
import secrets
from datetime import datetime, timezone

from openminion import Agent

from trueagent.judge import MODEL, judge_claim
from trueagent.publisher import (
    _runs_dir,
    approval_callback_factory,
    save_verdict,
    save_verdict_impl,
)
from trueagent.schemas import Fact, Verdict, validate_evidence_urls
from trueagent.tools import fetch_url_impl, search_web_impl

CONFIG_DEFAULT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    ".openminion-home",
    ".openminion",
    "agents.json",
)

_PENCARI_INSTRUCTIONS = """\
Kamu pencari fakta. Gunakan tool search_web dan fetch_url untuk mengumpulkan
fakta tentang klaim yang diberikan. Balas HANYA JSON: daftar objek
{"quote": str, "url": str} — quote HARUS disalin persis dari halaman yang
kamu fetch, url HARUS url halaman itu. Jangan mengarang. Jika tidak ada
fakta yang ditemukan, balas [].
"""


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if len(p.strip()) > 20]


def _pick_quotes(text: str, claim: str, n: int = 2, max_chars: int = 600) -> list[str]:
    """Deterministic quote picker: sentences sharing the most claim keywords.

    Junk guard: a sentence needs >= 2 shared keywords, must be <= 400 chars
    (kills nav run-ons), and must not be mostly digits/symbols (table junk).
    Fallback is the first sentence with >= 1 shared keyword, else the first
    short sentence — never raw page chrome.
    """
    keywords = {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ0-9]{3,}", claim)}
    sentences = _sentences(text)
    scored = []
    for sent in sentences:
        if len(sent) > 400:
            continue
        words = {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ0-9]{3,}", sent)}
        overlap = len(keywords & words)
        if overlap < 2:
            continue
        letters = sum(1 for ch in sent if ch.isalpha())
        if letters < len(sent) * 0.5:
            continue
        scored.append((overlap, sent))
    scored.sort(key=lambda item: -item[0])
    quotes: list[str] = []
    total = 0
    for _, sent in scored[:n]:
        if total + len(sent) > max_chars and quotes:
            break
        quotes.append(sent)
        total += len(sent)
    if not quotes:
        for sent in sentences:
            if len(sent) > 400:
                continue
            words = {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ0-9]{3,}", sent)}
            if keywords & words:
                quotes = [sent[:max_chars]]
                break
    if not quotes and sentences:
        short = [s for s in sentences if len(s) <= 400]
        if short:
            quotes = [short[0][:max_chars]]
    return quotes


def _gather_deterministic(
    claim: str, url: str | None, max_fetch: int = 3
) -> tuple[list[Fact], dict[str, str]]:
    """Fetch sources deterministically. Returns (facts, url->full text)."""
    facts: list[Fact] = []
    texts: dict[str, str] = {}
    targets: list[str] = []
    if url:
        targets = [url]
    else:
        try:
            results = search_web_impl(claim, max_results=max_fetch)
        except Exception:
            results = []
        targets = [r["url"] for r in results]
    for target in targets:
        try:
            page = fetch_url_impl(target)
        except Exception:
            continue
        if page.get("status") != 200 or not page.get("text"):
            continue
        text = page["text"]
        texts[page["url"]] = text
        for quote in _pick_quotes(text, claim):
            facts.append(
                Fact(
                    quote=quote,
                    url=page["url"],
                    fetched_at=page.get("fetched_at", ""),
                )
            )
    return facts, texts


def _pencari_agent(config_path: str) -> Agent:
    from trueagent.tools import fetch_url, search_web

    return Agent(
        instructions=_PENCARI_INSTRUCTIONS,
        model=MODEL,
        tools=[fetch_url, search_web],
        config_path=config_path,
    )


def _pencari_run(agent, claim, facts, texts, timeout_seconds) -> list[Fact]:
    try:
        result = agent.run(
            f"Kumpulkan fakta tentang klaim ini: {claim}",
            timeout_seconds=timeout_seconds,
        )
        raw = getattr(result, "text", "") or ""
    except Exception:
        return []
    start, end = raw.find("["), raw.rfind("]")
    if start == -1 or end <= start:
        return []
    try:
        items = json.loads(raw[start : end + 1])
    except Exception:
        return []
    extra: list[Fact] = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        url, quote = item.get("url", ""), item.get("quote", "")
        if url not in texts or not quote:
            continue
        if _norm(quote) not in _norm(texts[url]):
            continue
        extra.append(Fact(quote=quote, url=url, fetched_at=""))
    # Dedupe against existing facts.
    seen = {(f.url, f.quote) for f in facts}
    return [f for f in extra if (f.url, f.quote) not in seen]


def _publish(
    run_id: str,
    verdict: Verdict,
    facts: list[Fact],
    auto_approve: bool,
    config_path: str,
    runs_dir: str | None,
    timeout_seconds: int = 240,
    publish_mode: str = "agent",
) -> tuple[bool, str, dict]:
    """Publisher agent attempt, then deterministic fallback (same approval)."""
    verdict_json = verdict.model_dump_json()
    facts_json = json.dumps(
        [f.model_dump() for f in facts], ensure_ascii=False, indent=2
    )
    args = {
        "run_id": run_id,
        "verdict_json": verdict_json,
        "facts_json": facts_json,
        "base_dir": runs_dir or "",
    }
    callback = approval_callback_factory(auto_approve)
    saved: dict | None = None
    if publish_mode == "agent":
        try:
            agent = Agent(
                instructions=(
                    "Kamu penerbit. Panggil tool save_verdict TEPAT SATU KALI "
                    "dengan argumen yang diberikan persis apa adanya "
                    "(run_id, verdict_json, facts_json, base_dir). Jangan ubah "
                    "isi JSON-nya."
                ),
                model=MODEL,
                tools=[save_verdict],
                config_path=config_path,
            )
            agent.run(
                f"Simpan vonis ini dengan save_verdict. run_id={run_id}\n"
                f"verdict_json={verdict_json}\n"
                f"facts_json={facts_json}\n"
                f"base_dir={runs_dir or ''}",
                timeout_seconds=timeout_seconds,
                approval_callback=callback,
            )
            import os as _os

            verdict_path = _os.path.join(
                runs_dir or os.environ.get("TRUEAGENT_RUNS_DIR") or "./runs",
                run_id,
                "verdict.md",
            )
            if _os.path.exists(verdict_path):
                saved = {"run_id": run_id, "verdict_path": verdict_path}
                return True, "agent", saved
        except Exception:
            pass
    # Fallback / direct mode: same approval, deterministic write.
    if callback("save_verdict", dict(args), "fallback"):
        saved = save_verdict_impl(
            run_id, verdict_json, facts_json, runs_dir or ""
        )
        return True, "fallback" if publish_mode == "agent" else "direct", saved
    return False, "rejected", {}


def run_check(
    claim: str,
    url: str | None = None,
    auto_approve: bool = False,
    config_path: str = CONFIG_DEFAULT,
    use_agents: bool = True,
    timeout_seconds: int = 240,
    runs_dir: str | None = None,
    publish_mode: str = "agent",
) -> dict:
    run_id = (
        datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        + "-"
        + secrets.token_hex(3)
    )
    facts, texts = _gather_deterministic(claim, url)
    fetched_urls = {f.url for f in facts}
    if use_agents and texts:
        try:
            agent = _pencari_agent(config_path)
            facts = facts + _pencari_run(
                agent, claim, facts, texts, timeout_seconds
            )
            fetched_urls = {f.url for f in facts}
        except Exception:
            pass
    run_dir = os.path.join(_runs_dir(runs_dir), run_id)
    verdict = judge_claim(claim, facts, timeout_seconds, save_raw_to=run_dir)
    verdict = validate_evidence_urls(verdict, fetched_urls)
    approved, path, saved = _publish(
        run_id,
        verdict,
        facts,
        auto_approve,
        config_path,
        runs_dir,
        timeout_seconds,
        publish_mode,
    )
    return {
        "run_id": run_id,
        "claim": claim,
        "verdict": verdict.verdict,
        "confidence": verdict.confidence,
        "evidence_count": len(verdict.evidence),
        "facts_count": len(facts),
        "approved": approved,
        "publish_path": path,
        "saved": saved,
        "reasoning": verdict.reasoning,
    }
