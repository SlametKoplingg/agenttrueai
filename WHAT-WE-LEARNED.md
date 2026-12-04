# What We Learned — trueagent (CekFakta)

> Cortensor Hackathon #5, OpenMinion `==0.1.22`. Cicilan 4, 3 Des 2026.
> Every claim below is traced to an observed log, test, or run in
> `BUILD-LOG-2026-11-28.md`, `CICILAN-1-SDK-PROOF.md`, `eval/results_v1.json`,
> or `bug-hunt/README.md`. Nothing here is invented.

## Findings from building with OpenMinion 0.1.22

### 1. Provider errors do surface — but only after a long silent retry
A Judge call hit HTTP 429 (`ProviderError: RATE_LIMITED`) from the Gemini
OpenAI-compatible endpoint and took ~145 s before the exception reached our
code. The SDK *does* raise (verified by repro: a dead provider endpoint
raises `ProviderError` in 7.8 s, it is never swallowed into an empty
string — see `bug-hunt/README.md`). The pain is the silence: ~145 s of
internal retry/backoff with no progress signal, so from the caller's side
a rate-limit looks identical to a slow model until it finally fails.
**Actionable for Cortensor:** surface retry metadata on provider errors
(attempt count, total wait, `Retry-After` if present) and/or emit a
progress event when an internal retry starts, so builders can tell
"quota exhausted" apart from "model is slow" without guessing from the
clock.

### 2. An empty model reply is indistinguishable from a swallowed exception
Our Judge helper caught the raised `ProviderError`, logged it to stderr,
and returned `""` — which the caller then treated as a parse failure.
For one afternoon this looked like "the SDK swallowed the exception and
returned an empty string". It had not; our own catch-all did. The SDK's
side of this is that a *successful* turn with an empty body and a
*failed* turn look the same to `AgentRunResult.text` (`""` either way).
**Actionable for Cortensor:** when a turn ends with an empty body,
include a machine-readable reason in `metadata`/`stats` (e.g.
`empty_reason: provider_error | empty_completion | timeout`), so
callers never have to infer failure from emptiness. (We fixed our side:
`judge._run` now logs the exception type, and the Judge retries after a
20 s pause before falling back.)

### 3. Free-tier provider flapping dominates reliability, not SDK logic
Across one afternoon the same Judge prompt went: success in 53 s, empty
after 144.6 s, success in 165 s (TERBUKTI, confidence 1.0), then 4×
consecutive 429s on re-runs. Nothing in our code changed between those
attempts. The deterministic layers (gather, quote picking, evidence guard)
were stable; the model call was the flaky part. **Actionable for
builders:** design the Judge (and any single-model step) with a retry +
safe-fallback verdict, and never let a model outage produce a confident
verdict — our fallback is always TIDAK TERBUKTI with confidence 0.0.
**Actionable for Cortensor:** document a recommended retry/backoff
pattern for provider 429/503 in the SDK docs, ideally as a built-in
retry policy on `Agent.run`, since every builder will re-invent it.

### 4. Read-only tools still need explicit scope, or they ask for confirmation
(From the hackathon's reference entries, confirmed in our setup.) A
`@tool` without an explicit `min_scope="READ_ONLY"` is treated as
potentially mutating and routed to the approval gate. Declaring the scope
up front keeps the Investigator's fetch/search calls confirmation-free.
**Actionable for Cortensor:** make `READ_ONLY` the default for tools
that declare no side effects, or warn loudly at registration time when a
read-only-looking tool has no scope — the current silent
confirmation-prompt is easy to misread as a bug.

### 5. Web search is the flakiest dependency, not the model
DuckDuckGo Lite intermittently answered HTTP 202 with a bot-check page
(`anomaly.js`) and no results — 1 in 3 requests at first, worse after
bursts (throttling). DDG result links are redirects
(`//duckduckgo.com/l/?uddg=<target>`), so a naive `startswith("http")`
filter drops *every* result. **What worked:** unwrap `uddg`, retry
Lite → HTML → Lite → HTML with backoff 3/6/10 s, fall back to the
Wikipedia API. After the fix, 6/6 consecutive searches succeeded.
**Actionable for builders:** never trust one search backend; treat
search as an unreliable network call with retries and a second source.

### 6. Quote quality is a deterministic problem, not a model problem
Early fetches returned navigation chrome and table junk as "quotes"
("Kelvin 186 K 227 K 268 K…"). The fix was entirely in code: extract only
`<main>`/`<article>` content, skip nav/header/footer/aside, and pick
sentences with ≥ 2 shared keywords, ≤ 400 chars, ≥ 50% letters. The
model never had to judge quote quality. **Lesson:** push every checkable
property (verbatim quotes, fetched-only URLs, schema validity) into
deterministic code; spend model calls only on judgement.

### 7. Reasoning models can burn the whole token budget before answering
When drafting code with DeepSeek via packet.ai, three attempts with
`max_tokens` 6000/8000/16000 returned "(no answer content; model was
still reasoning)". What worked: `max_tokens` 20000, one file per call,
and the explicit instruction "reason in under 800 tokens".
**Actionable for Cortensor:** if the SDK ever forwards generation
parameters, document `max_tokens` semantics for reasoning models, or
prefer a non-reasoning default for code/tool-call turns.

### 8. Small environment traps cost more time than SDK bugs
Two examples: (a) a raw `$(cat ~/.gemini-agent-key)` carries a trailing
newline and fails auth with HTTP 400 — the key must be trimmed;
(b) the VM's `no_proxy` contains IPv6 entries that crash httpx 0.28.1,
so localhost proxy calls must force `NO_PROXY=localhost,127.0.0.1`
*before* importing the SDK. Neither is an SDK bug, but both look like
one for an hour. **Actionable for Cortensor:** the getting-started docs
should show key-trimming and proxy-env handling explicitly.

### 9. A public bot with no rate limit is a free compute faucet for spammers
The Telegram bot answered every text message as a claim, processed sequentially at ~2 min per check, with no per-user limit and no queue cap — spotted by the user during live testing (3 Dec 2026), not by any test. One spammer could stack dozens of 2-minute checks, jam the bot for everyone behind them, and burn the free-tier model quota (DeepSeek via packet.ai, free until 15 Dec 2026; Groq free tier after that). We fixed our side the same day: 1 claim per 5 min and max 10 claims per rolling 24 h per chat, plus a queue cap of 1 running + 2 waiting per poll batch, state in `bot/ratelimit.json` (survives restarts), polite Indonesian refusals, and 9 unit tests in `tests/test_bot_ratelimit.py`. **Actionable for Cortensor:** a public agent endpoint needs a built-in rate-limit/quota hook (per-caller budget + queue depth), because every builder shipping a Telegram/Discord bot will re-invent it — and the failure mode (silent queue pile-up + quota burn) looks like "the model is slow" until it is too late.

### 10. A bot that checks Indonesian claims still needs English user-facing text
The bot was built for Indonesian claims and its evidence quotes are Indonesian, so every reply string defaulted to Indonesian too — `/start`, the verdict card, rate-limit refusals, error messages. The user confirmed the bot's name (`agenttrueai`, lowercase) and asked for the language to follow (3 Dec 2026), matching the English BotFather description. We switched all user-facing text to English while keeping the internal verdict enum (`TERBUKTI`/`SALAH`/`DIRAGUKAN`/`TIDAK TERBUKTI`) untouched — it is load-bearing in the eval, the guard, logs and run dirs — and mapped it to TRUE/FALSE/MISLEADING/UNVERIFIABLE only at render time. The judge now reasons in English (prompt change only; schema and parser unchanged) while evidence quotes stay verbatim in their original language. Regression check after the switch (cekfakta.py --yes, same path as the bot): Prabowo 34 years → FALSE 0.97 (run 3644c1, 2 evidence / 6 facts); first president Pirman → FALSE 0.99 (run c83a0c, 3 / 6); Gibran 9th VP → FALSE 0.97 (run 96ccd3, 2 / 8). All three reasonings in English, evidence quotes verbatim in their original language. Test suite 23/23 OK (incl. 2 new card-render tests). Bot restarted with the new code (PID 19720, offset 384328127, proxy OK); user to tap /start to confirm live. **Actionable for Cortensor:** nothing here — this one is on the builder, but a reminder that the language of the *claims* and the language of the *product* are two separate decisions.

### 11. A judge that counts agreeing sources will rubber-stamp popular health claims
Eval v2 (3 Dec 2026) was 8/10 with 0 false-TERBUKTI — but both misses were ambiguous health claims the judge called TERBUKTI: cold showers "boost immunity" (a03) and black coffee "safe for diabetics" (a04), each at 0.82 confidence. The facts were all popular health sites (Halodoc, Alodokter, Kompas Health) stating the benefit as fact; the judge treated "several sources agree" as proof. The fix, from Claude's advice (chat 89465856, asked in parallel at the user's order), was a tiered evidence standard in the judge instructions (`trueagent/judge.py`, `HEALTH CLAIM EVIDENCE STANDARD`): STRONG (guidelines, systematic reviews/meta-analyses, large RCTs), MODERATE (single peer-reviewed human study, regulator labels, Mayo Clinic/MedlinePlus), WEAK (everything else, incl. health blogs/news/wellness sites and 'studies show' without a citation). TERBUKTI needs a STRONG source or two independent MODERATE ones; weak-only evidence is TIDAK TERBUKTI (0.55–0.70); one MODERATE source or mixed evidence is DIRAGUKAN (0.50–0.70); no health TERBUKTI/SALAH above 0.75 without a STRONG source; the judge must state each key source's tier in its reasoning, and check the claim AS WORDED (causation vs correlation, 'cures' vs 'may help'). One deliberate adaptation: a reputable fact-check explicitly calling the claim false/a hoax and citing experts also counts as contradicting evidence for SALAH — otherwise debunked health hoaxes (f06/f07) would have gone over-cautious. Re-run with the tier rules (eval v2 subset, same runner): 5/5 correct, false-TERBUKTI=0 — a03 DIRAGUKAN 0.55 (run 59af4d), a04 TIDAK TERBUKTI 0.60 (run 3c7865, allowed by the spec), t06 TERBUKTI 0.85, f06/f07 SALAH 0.75 (confidence now capped per the calibration, verdicts unchanged). Spot checks (cekfakta.py --yes): vaccines cause autism → FALSE 0.75, Prabowo 34 years → FALSE 0.95, Gibran 9th VP → FALSE 0.95. Test suite 23/23 OK. Two parts of Claude's advice were NOT applied: (1) a `claim_type` + `sources_by_tier` output field — it needs a Verdict schema change (schemas.py, parser, publisher, eval), out of scope for an instruction-only fix; (2) a retrieval boost for health claims (extra site:who.int / cdc.gov / nih.gov / pubmed queries) — a gather-side change, not a judge change. The smoking spot check shows why (2) matters: 'smoking causes lung cancer' came out TIDAK TERBUKTI 0.60 (run 55a244) because retrieval surfaced only WEAK sources (hellosehat, Kompas Health) and the judge correctly refused to upgrade them — the judge even noted the claim is well-established in reality but lacks STRONG/MODERATE support in the given facts. **Actionable for Cortensor:** nothing here — this one is on the builder; the general lesson is that a verdict is only as good as the weakest tier the retriever can surface, so a tiered judge needs tiered retrieval to match.

## Product feedback summary (for Cortensor, prioritised)

1. Provider errors: attach retry metadata + emit a progress event on
   internal retry (finding 1).
2. Empty-body turns: machine-readable `empty_reason` in result metadata
   (finding 2).
3. Ship a documented, ideally built-in, retry/backoff policy for
   429/503 on `Agent.run` (finding 3).
4. `READ_ONLY` scope: default it for side-effect-free tools or warn at
   registration (finding 4).
5. Docs: key trimming, proxy env, and reasoning-model `max_tokens`
   guidance in getting started (findings 7–8).
