"""trueagent/judge.py — LLM judge: facts -> Verdict (strict JSON).

The judge calls the model DIRECTLY over its OpenAI-compatible API
(httpx -> base_url) instead of going through the OpenMinion Agent.

Why: the Agent wraps every run in a "freshness" pipeline. Its LLM
classifier non-deterministically flags date/duration claims
("sudah 34 tahun", "presiden pertama") as time-sensitive with an
exact-date obligation, and the tool-less judge can never supply the
dated structured evidence the verifier demands — so the Agent REPLACES
the model's answer with a refusal ("I couldn't provide a grounded
current general answer because Missing exact-date evidence...") and
the judge sees no JSON at all. The model itself answers these claims
fine (verified: direct call returns SALAH 0.97 for the Prabowo claim).
A single strict-JSON completion needs no agent machinery.

The proxy outage of 3 Dec 09:17-09:20 WIB (packet-proxy 8767 dead ->
[Errno 111] Connection refused -> empty output) was a second,
independent failure mode; it is now surfaced distinctly instead of
being misreported as a JSON parse failure.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.parse

import httpx

from trueagent.schemas import Fact, Verdict

# Provider adalah pilihan deployment, bukan logika: ganti model lewat
# env TRUEAGENT_MODEL tanpa ubah kode. Default = packet.ai DeepSeek
# (key KHUSUS trueagent, terpisah dari key packet.ai yang dipakai
# Slamet + Hermes; gratis s.d. 16 Des 2026). Groq Qwen tetap cadangan
# jangka panjang (free tier tanpa tanggal kedaluwarsa).
MODEL = os.environ.get("TRUEAGENT_MODEL", "nvidia-deepseek-v4-1-flash-nvfp4")

# Env var key untuk provider model aktif (dipakai guard startup cekfakta.py).
# Gemini -> GEMINI_API_KEY; model packet.ai (DeepSeek/MiniMax/Qwen 2.5)
# -> PACKET_TRUEAGENT_API_KEY; sisanya (Qwen/GPT-OSS di Groq) -> GROQ_API_KEY.
if MODEL.startswith("gemini-"):
    KEY_ENV = "GEMINI_API_KEY"
elif MODEL.startswith(("deepseek-ai-", "nvidia-deepseek-", "minimaxai-", "qwen/qwen2.5")):
    KEY_ENV = "PACKET_TRUEAGENT_API_KEY"
else:
    KEY_ENV = "GROQ_API_KEY"

# Localhost harus bypass VM egress proxy (no_proxy bawaan VM berisi
# entri IPv6 yang membuat httpx crash); penelepon (cekfakta/bot) sudah
# memaksa ini, tapi jadikan default yang aman di sini juga.
os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1")
os.environ.setdefault("no_proxy", "localhost,127.0.0.1")

INSTRUCTIONS = """\
You are a claim-verification judge. Judge the claim ONLY from the FACTS given.

HARD RULES:
- Reply ONLY with valid JSON matching the Verdict schema. No other text, no markdown, no explanation outside the JSON.
- Required keys: claim, verdict, confidence, evidence, reasoning.
- verdict MUST be one of: TERBUKTI, DIRAGUKAN, TIDAK TERBUKTI, SALAH.
- Every url in evidence MUST be copied exactly from the facts. Never invent a url.
- Every quote MUST be copied exactly from the facts. Never invent a quote.
- If the facts are not enough: verdict TIDAK TERBUKTI, low confidence.
- confidence 0..1, honest according to the strength of the evidence.
- reasoning concise, in English.

HEALTH CLAIM EVIDENCE STANDARD:
- A claim is a HEALTH CLAIM if it asserts that a food, supplement,
  behavior, substance, device, or treatment causes, prevents, cures, or
  affects a medical condition or physiological outcome (including 'boosts
  immunity', 'detoxes', 'lowers risk of', 'is safe/unsafe').
- For health claims, how many sources repeat the claim and how
  confidently they state it is NOT evidence. Health blogs, news articles,
  wellness/lifestyle sites, brand or clinic pages, forums, social media,
  and press releases are WEAK sources. They count as evidence only if
  they cite a primary source that you can see in the retrieved text. Do
  not treat several weak sources that agree as independent confirmation;
  they usually copy each other.
- Classify every source you rely on:
  - STRONG: clinical guidelines or position statements from WHO, CDC,
    NIH, NICE, Kemenkes, or professional medical bodies; systematic
    reviews/meta-analyses; large randomized trials.
  - MODERATE: a single peer-reviewed human study that directly tests the
    claim; regulator labels (FDA, BPOM); medical reference sites (Mayo
    Clinic, MedlinePlus) that directly address the claim.
  - WEAK: everything else, including animal/in-vitro studies, very small
    or uncontrolled studies, and 'studies show' with no citation.
- Verdict rules for health claims:
  - TERBUKTI only if at least one STRONG source directly supports the
    claim as worded, or at least two independent MODERATE sources agree,
    and no credible STRONG/MODERATE source contradicts it.
  - SALAH only if a STRONG source, or consistent MODERATE sources,
    contradict it. A reputable fact-check that explicitly calls the claim
    false / a hoax, citing experts or an authority, also counts as
    contradicting evidence for SALAH.
  - DIRAGUKAN if there is credible but limited support: one MODERATE
    source, preliminary/small/animal studies, mixed or conflicting
    evidence, or support for only part of the claim (e.g. an association
    shown but not causation, an effect in one population but not
    generally).
  - TIDAK TERBUKTI if only WEAK sources address the claim, or no relevant
    source is found.
- Also check: does the evidence support the claim AS WORDED? Downgrade
  if the claim is stronger than the evidence (causation vs correlation,
  'cures' vs 'may help', 'everyone' vs one subgroup, absolute words like
  'always/never').
- Confidence calibration for health claims:
  - Only WEAK sources, all agreeing: TIDAK TERBUKTI, confidence 0.55-0.70.
  - Nothing found at all: TIDAK TERBUKTI, confidence 0.40-0.60.
  - One MODERATE source or mixed evidence: DIRAGUKAN, confidence 0.50-0.70.
  - Never give TERBUKTI or SALAH with confidence above 0.75 on a health
    claim unless a STRONG source is cited.
  - Never let the number of agreeing weak sources raise confidence.
- In your reasoning, state the tier of each key source and say explicitly
  when a claim is repeated by popular sources but lacks STRONG/MODERATE
  support.
- Borderline examples:
  - Blogs only: five health blogs and a news article say 'drinking lemon
    water in the morning detoxifies the liver', none cites a study.
    Verdict TIDAK TERBUKTI, confidence about 0.65.
  - One small study: a single small human trial (n~40) found a modest
    effect of supplement X on a biomarker, no guideline endorses it.
    Verdict DIRAGUKAN, confidence about 0.60.
  - Major guideline: WHO or a national guideline states regular physical
    activity reduces the risk of type 2 diabetes. Verdict TERBUKTI,
    confidence 0.90 or higher.
  - Strong refutation: a STRONG source says a claim is false (e.g.
    vaccines cause autism). Verdict SALAH with high confidence even if
    popular sites repeat the claim.

Schema:
{"claim": str, "verdict": "TERBUKTI|DIRAGUKAN|TIDAK TERBUKTI|SALAH", "confidence": float,
 "evidence": [{"quote": str, "url": str}], "reasoning": str}
"""


def _base_url() -> str:
    """OpenAI-compatible base URL untuk provider model aktif."""
    override = os.environ.get("TRUEAGENT_BASE_URL", "").strip()
    if override:
        return override.rstrip("/")
    if KEY_ENV == "PACKET_TRUEAGENT_API_KEY":
        return "http://127.0.0.1:8767/v1"
    if MODEL.startswith("gemini-"):
        return "https://generativelanguage.googleapis.com/v1beta/openai"
    return "https://api.groq.com/openai/v1"


def _complete_direct(prompt: str, timeout_seconds: int) -> str:
    """Satu chat completion strict-JSON, langsung ke API model.

    Mengembalikan isi message (atau "" kalau transport gagal / kosong).
    """
    key = os.environ.get(KEY_ENV, "")
    if not key:
        print(f"[judge] {KEY_ENV} not set, cannot call model", file=sys.stderr)
        return ""
    try:
        resp = httpx.post(
            _base_url() + "/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": INSTRUCTIONS},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0,
            },
            timeout=timeout_seconds,
        )
        resp.raise_for_status()
        data = resp.json()
        content = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        if not content:
            print("[judge] direct call returned empty content", file=sys.stderr)
        return content
    except Exception as exc:  # noqa: BLE001 - log + empty = retry/fallback path
        print(
            f"[judge] direct call failed: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return ""


def _format_facts(facts: list[Fact]) -> str:
    if not facts:
        return "(no facts)"
    return "\n".join(
        f"{i}. [{f.url}] {f.quote} ({f.fetched_at})" for i, f in enumerate(facts, 1)
    )


def _build_prompt(claim: str, facts: list[Fact]) -> str:
    return (
        f"CLAIM:\n{claim}\n\nFACTS:\n{_format_facts(facts)}\n\n"
        "Output only the JSON Verdict."
    )


def _balanced_spans(text: str) -> list[str]:
    """Semua span {...} yang seimbang (string-aware), terpanjang dulu."""
    spans: list[str] = []
    i, n = 0, len(text)
    while i < n:
        if text[i] != "{":
            i += 1
            continue
        depth, in_str, esc = 0, False, False
        j = i
        closed = False
        while j < n:
            ch = text[j]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        spans.append(text[i : j + 1])
                        closed = True
                        break
            j += 1
        i = j + 1 if closed else i + 1
    spans.sort(key=len, reverse=True)
    return spans


def _try_loads(candidate: str):
    try:
        return json.loads(candidate)
    except Exception:
        pass
    # Perbaiki kasus umum: koma menggantung sebelum } atau ].
    repaired = re.sub(r",\s*([}\]])", r"\1", candidate)
    if repaired != candidate:
        try:
            return json.loads(repaired)
        except Exception:
            pass
    return None


def _parse(raw: str, claim: str):
    if not raw or not raw.strip():
        return None
    # Kupas pagar ```json ... ``` kalau ada; scan span tetap menanganinya.
    text = re.sub(r"^\s*```(?:json)?\s*", "", raw)
    text = re.sub(r"\s*```\s*$", "", text)
    candidates = _balanced_spans(text)
    if not candidates:  # fallback: potongan { pertama s.d. } terakhir
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            candidates = [text[start : end + 1]]
    for candidate in candidates:
        data = _try_loads(candidate)
        if not isinstance(data, dict):
            continue
        if not data.get("claim"):
            data["claim"] = claim
        try:
            return Verdict.model_validate(data)
        except Exception:
            continue
    return None


def judge_claim(
    claim: str,
    facts: list[Fact],
    timeout_seconds: int = 240,
    save_raw_to: str | None = None,
) -> Verdict:
    """Nilai klaim dari fakta; kembalikan Verdict (jujur saat gagal).

    save_raw_to: direktori run — output mentah juri (dipotong 2000 karakter
    per percobaan) disimpan sebagai judge_raw_1.txt / judge_raw_2.txt agar
    kegagalan bisa didiagnosis; jangan pernah mencetak secret ke sana.
    """
    prompt = _build_prompt(claim, facts)
    raws: list[str] = []
    verdict = None
    for attempt in (1, 2):
        use_prompt = (
            prompt
            if attempt == 1
            else prompt + "\n\nOutput ONLY valid JSON matching the schema, no other text."
        )
        raw = _complete_direct(use_prompt, timeout_seconds)
        raws.append(raw)
        if save_raw_to:
            try:
                os.makedirs(save_raw_to, exist_ok=True)
                with open(
                    os.path.join(save_raw_to, f"judge_raw_{attempt}.txt"),
                    "w",
                    encoding="utf-8",
                ) as handle:
                    handle.write(raw[:2000])
            except Exception as exc:  # noqa: BLE001 - raw saving is best-effort
                print(f"[judge] could not save raw output: {exc}", file=sys.stderr)
        verdict = _parse(raw, claim)
        if verdict is not None:
            break
        if attempt == 1:
            # Model flaps — wait out a short flap before the strict retry
            # instead of firing immediately.
            time.sleep(20)
    if verdict is not None:
        return verdict
    if not any(raw.strip() for raw in raws):
        reasoning = (
            "judge got no output from the model on both attempts "
            "(empty response — provider may be unreachable; check the model proxy)"
        )
    else:
        reasoning = "parse failure: model output was not valid JSON"
    return Verdict(
        claim=claim,
        verdict="TIDAK TERBUKTI",
        confidence=0.0,
        evidence=[],
        reasoning=reasoning,
    )
