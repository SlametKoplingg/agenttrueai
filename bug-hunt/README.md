# Bug Hunt — OpenMinion 0.1.22 (cicilan 4, 3 Des 2026)

> Time-box ~45 menit kerja aktif. Hasil: **NEGATIF — kandidat bug TIDAK
> terbukti sebagai bug SDK.** Tidak ada PR yang dibuat. Laporan ini jujur:
> yang dicek, apa buktinya, dan kenapa kandidatnya gugur.

## Kandidat yang diselidiki

Dari BUILD-LOG-2026-11-28.md §3 (smoke #3, 28 Nov ~14:51 WIB): satu
panggilan `agent.run` Juri mengembalikan string kosong setelah ~144,6 dtk,
diduga "exception di dalam SDK ditelan `_run`". Percobaan ulang prompt
yang sama berhasil (TERBUKTI, confidence 1.0).

## Metode

1. **Baca jalur eksekusi SDK** di venv (`openminion==0.1.22`):
   `api/agent.py` (`Agent._run_once` / `run`) →
   `api/runtime.py` (`APIRuntime.run_turn`) →
   `services/runtime/ingress/__init__.py` (`run_turn_payload`) →
   `services/runtime/ingress/execution.py` (`execute_runtime_turn`,
   `execute_gateway_turn_impl`) →
   `services/gateway/service.py` (`GatewayService.run_once` /
   `handle_message`) → provider transport
   (`modules/llm/providers/openai/adapter.py`, `transport/http.py`).
2. **Repro minimal** (`bug-hunt/repro_empty_string.py`): `Agent` tanpa tool,
   model `nvidia-deepseek-v4-1-flash-nvfp4`, config di-copy dari
   `.openminion-home/.openminion/agents.json` dengan `base_url` koneksi
   packet-trueagent diganti ke port mati `http://127.0.0.1:9/v1`
   (transport gagal seketika, bukan 429). Pertanyaan: apakah `agent.run()`
   me-raise, atau mengembalikan hasil dengan teks kosong?

## Hasil repro (3 Des 2026, dijalankan sekali)

```
RAISED after 7.8s: openminion.modules.llm.providers.contracts.ProviderError:
PROVIDER_ERROR: The configured model provider failed before it could return
a decision (openai request failed: [Errno 111] Connection refused).
Please retry or switch models.
```

`agent.run()` **me-raise `ProviderError`, TIDAK mengembalikan string
kosong.** Perintah: `PACKET_TRUEAGENT_API_KEY=packet-proxy
./venv/bin/python bug-hunt/repro_empty_string.py` (exit 0 — skrip
menganggap raise sebagai hasil yang dicatat).

## Bukti dari pembacaan kode (konsisten dengan repro)

- `Agent._run_once` (`api/agent.py`) tidak menangkap exception dari
  `runtime.run_turn` — exception merambat ke pemanggil.
- `execute_runtime_turn` (`services/runtime/ingress/execution.py`) hanya
  mengubah `asyncio.TimeoutError` menjadi `TurnTimeoutError`; exception
  provider lain merambat apa adanya.
- Adapter OpenAI (`modules/llm/providers/openai/adapter.py`, ~baris 690):
  respons tanpa `choices` me-raise `PROVIDER_ERROR ... response missing
  choices` — completion kosong pun di-raise, bukan dibalas teks kosong.
- Transport HTTP (`modules/llm/providers/transport/http.py`, ~baris 685):
  HTTP 429 di-raise sebagai `LLMCtlError("RATE_LIMITED", ...)`.

## Kesimpulan: kandidat gugur

String kosong pada 28 Nov **bukan** ulah SDK. Yang menelan exception
adalah helper trueagent sendiri — `trueagent/judge.py::_run` menangkap
`Exception` dari `agent.run`, mencetaknya ke stderr, dan mengembalikan
`""`, yang lalu membuat `judge_claim` jatuh ke fallback TIDAK TERBUKTI.
Akar masalahnya sudah terdiagnosis di BUILD-LOG yang sama:
`ProviderError: RATE_LIMITED` — HTTP 429 dari endpoint Gemini
OpenAI-compatible (model `gemini-3.6-flash` kena rate-limit/kuota).
Angka ~145 dtk konsisten dengan retry/backoff internal SDK sebelum
akhirnya me-raise, bukan dengan exception yang ditelan.

Jadi: **tidak ada bug SDK yang nyata + reproducible dari kandidat ini,
tidak ada fix PR.** Yang ada adalah masukan produk (dicatat di
WHAT-WE-LEARNED.md): error provider yang di-raise setelah retry panjang
sebaiknya membawa info retry (berapa kali, total waktu tunggu) supaya
pemanggil bisa membedakan "model lambat" dari "kuota habis" tanpa
menebak dari durasi.

## Yang TIDAK dicek (batas time-box)

- Seluruh permukaan SDK (delegation/handoff, session/memory lanjutan,
  skill, task, diagnostik) tidak diuji bug-hunt-nya; hanya jalur
  `Agent.run` → provider error yang diselidiki.
- Repro memakai kegagalan transport (connection refused), bukan 429
  asli — tapi jalur raise-nya sama (`ProviderError` dari adapter/
  transport), dan kasus 429 sudah terdokumentasi di BUILD-LOG lewat
  stderr Juri (`ProviderError: RATE_LIMITED`).
- Repo upstream https://github.com/openminion/openminion hanya dibaca
  lewat paket terinstal 0.1.22; tidak di-clone, tidak dibuka issue/PR.

## File

- `bug-hunt/repro_empty_string.py` — repro minimal (bisa diulang).
- `bug-hunt/README.md` — file ini.
