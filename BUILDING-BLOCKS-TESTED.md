# Building Blocks Tested — trueagent (CekFakta)

> Cortensor Hackathon #5, OpenMinion `==0.1.22`, Python 3.12.
> Status: cicilan 4, 3 Des 2026. Evidence is local: `BUILD-LOG-2026-11-28.md`,
> `CICILAN-1-SDK-PROOF.md`, `eval/results_v1.json`, `tests/`, `runs/`.
> "Not tested" means exactly that — not "failed".

## Tested and working

| Building block | How we used it | Status | Evidence |
|---|---|---|---|
| `Agent` (typed declarative API) | Three roles: Pencari (Investigator), Juri (Judge), Penerbit (Publisher); each a separate `Agent` instance with its own instructions/model/tools | ✅ Works | Smoke runs 28 Nov; eval v1 13/13 correct; full-pipeline smoke 28 Nov 16:55 WIB: TERBUKTI, confidence 0.97, run `20261128095303-5dd177` |
| `@tool`, read-only + `min_scope="READ_ONLY"`, `idempotent=True` | `fetch_url` + `search_web` in `trueagent/tools.py`; dual-use as plain callables and decorated tools | ✅ Works | Unit tests 12/12 (`tests/test_deterministic.py`); Pencari agent calls both tools in live runs |
| Permission / approval gate on a dangerous tool | `save_verdict` marked `dangerous=True`; `approval_callback_factory(auto_approve)` gates every write; CLI `--yes` = auto-approve, otherwise interactive y/N | ✅ Works | Publisher agent path succeeded 28 Nov 16:55 (publish path `agent`, `approved: True`); deterministic fallback uses the *same* callback, so nothing is ever written without approval |
| Judge agent with **no tools** | `trueagent/judge.py`: facts in, strict-JSON `Verdict` (pydantic v2) out; 1 strict retry, then deterministic TIDAK TERBUKTI fallback | ✅ Works | Eval v1: 11/13 verdicts from the real Judge; 2 fell back safely (see below) |
| Deterministic guard layer (code, not model) | `validate_evidence_urls`: a verdict may only cite URLs actually fetched; unsupported TERBUKTI/SALAH downgraded to TIDAK TERBUKTI; verbatim-quote check for Pencari facts | ✅ Works | Eval v1: **0 false TERBUKTI**; every verdict cites fetched URLs only (e.g. t01 quotes Wikipedia verbatim: "100 °C adalah titik didih air pada tekanan 1 atmosfer") |
| Provider wiring: Gemini via OpenAI-compatible endpoint | `gemini-3.6-flash` through `generativelanguage.googleapis.com/v1beta/openai/` | ⚠️ Works, flaky | PONG test 13.2 s; Judge success 165 s; but repeated HTTP 429 `RATE_LIMITED` (`ProviderError`) — see What We Learned |
| Provider wiring: packet.ai DeepSeek via local proxy | `nvidia-deepseek-v4-1-flash-nvfp4` through `http://127.0.0.1:8767/v1`, dedicated key, profile `provider_config_overrides` (base_url + api_key_env) | ✅ Works | Smoke 28 Nov 16:55: TERBUKTI 0.97, Publisher agent path succeeded for the first time |
| `Agent.run(timeout_seconds=...)` + error propagation | Judge/Pencari/Publisher calls pass explicit timeouts (240 s) | ✅ Works | Provider failure raises `ProviderError` (repro in `bug-hunt/repro_empty_string.py`: connection-refused raised in 7.8 s, not swallowed) |
| Fetch + search robustness (our code on top of the SDK) | DDG Lite → HTML retries with backoff 3/6/10 s, `uddg` redirect unwrap, Wikipedia API fallback; text extraction limited to `<main>`/`<article>`, skipping nav/header/footer | ✅ Works | After fixes, 6/6 consecutive searches succeeded; gather for the boiling-water claim returned 5 facts from 3 pages |

## Tested, partially working

| Building block | What happened | Evidence |
|---|---|---|
| Judge under provider rate-limit | On Gemini 429, the Judge's strict retry also failed (4× failures on re-run a01/a02, 28 Nov ~15:35 WIB). Fallback verdict TIDAK TERBUKTI is *safe* (counts as acceptable for ambiguous claims) but is not a real judgement — 2/13 eval verdicts were fallbacks | `eval/results_v1.json` (merged re-runs); BUILD-LOG §3 |
| Publisher agent path | Failed in every smoke test on Gemini (always fell back to deterministic write); succeeded once on packet.ai DeepSeek (28 Nov 16:55). Flakiness tracks the provider, not the approval gate | BUILD-LOG §3 + §16:50 |
| Long-polling Telegram bot | In progress in cicilan 4 (`bot/bot.py`); token verified (`@agenttrueai_bot`), end-to-end test pending a message from the user | `bot/README.md` |

## Not tested (yet)

| Building block | Note |
|---|---|
| Session (persistent `session_id` per Telegram chat) | Designed (session_id = chat id, "cek lagi klaim kemarin") but not implemented — every `run_check` currently builds fresh agents |
| Memory / memory extractor | Not exercised; we deliberately keep all facts in the deterministic gather layer instead of SDK memory |
| Delegation / handoffs, Skills, Tasks, Diagnostics (`runtime_posture`, self-model) | Not used by this agent |
| Cortensor Portal / Gemma4 hosted models | Optional per hackathon rules; not attempted (no access granted, not required for scoring) |
| Groq fallback provider (`qwen/qwen3.8-27b`) | Configured (`model_connections.groq`, default off) but never live-tested inside trueagent |

## Eval summary (v1, 28 Nov 2026)

13 claims (5 TERBUKTI, 5 SALAH, 2 DIRAGUKAN, 1 TIDAK TERBUKTI):
**13/13 correct, 0 false TERBUKTI.** One miss on the first pass (f05,
0 facts after DDG throttling + Judge parse failure) fixed by re-run after
the retry/backoff fixes. Full table in `eval/results_v1.json`.
Eval v2 (10 new claims) is running in cicilan 4 — see
`BUILD-LOG-CICILAN-4.md`.
