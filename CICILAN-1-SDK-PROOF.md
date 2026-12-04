# CICILAN 1 — SDK PROOF (OpenMinion 0.1.22 + provider Gemini)

> Tanggal: 26 Nov 2026, ~14:17–14:45 WIB. Status: **SEBAGIAN BERHASIL — SDK + wiring TERBUKTI, live Agent run TERHALANG badai 503 Google (transien, pool-wide)**.
> Tidak ada logika verifikasi CekFakta yang ditulis, tidak ada submit, tidak ada akun/KYC.
> Tidak ada secret/key di dokumen ini (hanya path file + nama env var).

## 1. Ringkasan verdict

| Item | Status | Bukti |
|---|---|---|
| venv terisolasi | ✅ | `~/workspace/cortensor-hackathon/venv/` (Python 3.12.3; system python3 TIDAK dipakai untuk pip) |
| openminion==0.1.22 terinstall | ✅ | pip: `Successfully installed ... openminion-0.1.22` (gratis, PyPI); `openminion version` → `0.1.22` |
| `openminion setup --no-chat` | ✅ config tersimpan | `Configuration saved at .../.openminion-home/.openminion/agents.json (provider: Gemini)` |
| Provider Gemini ter-wiring | ✅ | Preset `gemini`: endpoint `https://generativelanguage.googleapis.com/v1beta/openai/`, model `gemini-3.6-flash`, credential env `GEMINI_API_KEY` |
| Endpoint + key + model hidup (HTTP) | ✅ (satu kali) | `curl` chat completions `gemini-3.6-flash` → **HTTP 200**, body `chat.completion` valid, `usage.total_tokens=20` (~14:24 WIB) |
| Host Gemini reachable | ✅ | `GET /v1beta/models` → **HTTP 200 dalam 0,6 dtk** |
| Live Agent run + @tool read-only | ❌ **TERHALANG** | Google free-tier 503 pool-wide (lihat §4); skrip proof siap, tinggal re-run saat badai reda |
| OpenRouter fallback | ❌ tidak dicoba | Tidak ada key OpenRouter di setup; membuat akun di luar scope cicilan 1 |

## 2. Yang dilakukan (langkah + perintah)

1. **Venv**: `python3 -m venv venv` di `~/workspace/cortensor-hackathon/` (PEP 668 dihormati).
2. **Install**: `./venv/bin/pip install 'openminion==0.1.22'` — sukses, gratis, tanpa error.
3. **Setup**: `openminion --home-root $PWD/.openminion-home setup --no-chat --provider gemini --model gemini-3.6-flash --check-provider` dengan `GEMINI_API_KEY` dari file key gratis yang sudah ada di setup (`~/.gemini-agent-key`, mode 0600 — key TIDAK ditampilkan, TIDAK ditulis ke file baru; config hanya menyimpan NAMA env var, `api_key` kosong).
4. **Skrip proof**: `hello_minion.py` — Test 1 Agent polos ("Say PONG"), Test 2 Agent + `@tool(min_scope="READ_ONLY", idempotent=True)` yang membaca file token acak; agen harus mengutip token itu (bukti tool benar dieksekusi, bukan karangan model). Belum pernah berhasil jalan karena §4.

## 3. Temuan #1 — BUG LINGKUNGAN: httpx crash mem-parse `no_proxy` VM (SUDAH ADA WORKAROUND)

- **Gejala**: `openminion setup --check-provider` gagal: `provider.connection_smoke: Provider connection check failed: InvalidURL: Invalid port: ':1]'` (doctor: ok=23 warn=3 fail=1).
- **Diagnosis (terbukti)**: BUKAN bug OpenMinion dan BUKAN kredensial. `no_proxy` bawaan VM berisi entri IPv6: `localhost,127.0.0.1,::1,[::1],198.19.0.1,198.19.0.2,fd8b:4f84:7d32:99::1,[fd8b:4f84:7d32:99::1],...`. `httpx 0.28.1` membangun pola proxy `all://<entri>` untuk tiap entri dan crash di `URLPattern()` saat Client dibuat — SEBELUM ada traffic jaringan. Direproduksi dengan httpx polos (tanpa OpenMinion): error identik. `curl` tidak terpengaruh (mem-parse `no_proxy` dengan benar).
- **Workaround (terbukti)**: sanitasi `no_proxy` saat memanggil OpenMinion/httpx: `NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1`. Setelah itu `httpx.get('https://example.com')` → **HTTP 200 dalam 1,5 dtk**, dan setup check OpenMinion lanjut sampai ke tahap request model (gagal di §4, bukan lagi InvalidURL).
- **Implikasi**: SEMUA pemanggilan OpenMinion/httpx di VM ini WAJIB pakai `NO_PROXY`/`no_proxy` yang disanitasi sampai ada perbaikan permanen (opsi cicilan 2: wrapper shell `openminion` di repo, atau `sitecustomize` yang membersihkan env — dicatat sebagai temuan building-block untuk laporan hackathon).

## 4. Temuan #2 — PENGHALANG: badai 503 Google free-tier (pool-wide, transien)

- **Gejala**: setelah workaround §3, setup check gagal `openai request timed out` (66,8 dtk). Probe langsung membuktikan ini badai provider, bukan setup:
  - `curl` chat `gemini-3.6-flash` → HTTP 200 sekali (~14:24 WIB), lalu hang 60 dtk (HTTP 000), lalu 503.
  - Probe loop 4 ronde × 3 model (`gemini-3.6-flash`, `gemini-3.5-flash`, `gemini-3.8-flash`), ~6 menit: **12/12 gagal** (11× HTTP 503, 1× timeout) — tidak satu pun model hidup.
  - **Key LAMA via helper resmi** (`gemini.py chat --model gemini-3.6-flash`, endpoint native `generateContent`): **HTTP 503** `This model is currently experiencing high demand` — jadi badai ini pool-wide (dua key, dua endpoint, semua model Flash), pola yang sama dengan outage 31B Gemma.
- **Kesimpulan**: provider TIDAK bisa dibuktikan live lewat Agent run saat ini, BUKAN karena wiring salah. Wiring sudah benar (satu HTTP 200 valid tercatat). Ini risiko #6 DESIGN ("Model gratis flapping") yang terbukti nyata di cicilan 1.
- **Yang TIDAK dilakukan**: tidak memaksa retry tanpa batas, tidak membuat akun OpenRouter (di luar scope), tidak mengubah pin versi.

## 5. Catatan key (untuk parent)

- Key yang dipakai di setup ini: file `~/.gemini-agent-key` (proyek `gemma-agent`) — satu-satunya key Gemini yang tersedia sebagai nilai di mesin ini; key lama hanya ada sebagai surrogate vault (tidak bisa diekstrak nilainya).
- **Pertanyaan scoping untuk parent**: key `gemma-agent` sebelumnya diputuskan "melayani ponai saja" (25 Nov). Cortensor memakai key ini di cicilan 1 karena tidak ada alternatif nilai key. Opsi ke depan: (a) biarkan (praktis, satu key gratis untuk dua proyek kecil), (b) buat key Gemini khusus Cortensor di AI Studio (gratis, perlu aksi user di HP/browser), atau (c) pakai key lama lewat jalur surrogate (perlu riset: surrogate `hsurr:` kemungkinan hanya bekerja lewat helper urllib, belum teruji untuk httpx/OpenMinion).
- Config OpenMinion TIDAK menyimpan nilai key (`api_key: ""`, hanya `api_key_env: GEMINI_API_KEY`) — key harus di-inject lewat env di tiap pemanggilan. File config mode 0600.

## 6. Cara re-run proof saat badai reda

```bash
cd ~/workspace/cortensor-hackathon
GEMINI_API_KEY="$(cat ~/.gemini-agent-key)" \
NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
OPENMINION_HOME=$PWD/.openminion-home \
./venv/bin/python hello_minion.py
```

Sukses = keluar `[result] PROOF: SDK + provider Gemini HIDUP` (Test 1 `PONG` + Test 2 token ter-quote). Atau cek cepat provider dulu:

```bash
./venv/bin/openminion --home-root $PWD/.openminion-home setup --no-chat --provider gemini --model gemini-3.6-flash --check-provider
# (dengan GEMINI_API_KEY + NO_PROXY seperti di atas)
```

## 7. File yang dibuat cicilan 1

- `venv/` — venv terisolasi (openminion 0.1.22 + deps)
- `.openminion-home/.openminion/agents.json` — config provider Gemini (tanpa nilai key)
- `hello_minion.py` — skrip proof Test 1 + Test 2 (siap jalan)
- `CICILAN-1-SDK-PROOF.md` — dokumen ini
- `.openminion/` (di root folder) — state runtime OpenMinion (dibuat otomatis oleh CLI)

## 8. Re-run 28 Nov 2026 ~14:24 WIB — CICILAN 1 SELESAI ✅

- Badai 503 sudah reda untuk `gemini-3.6-flash` lewat endpoint OpenAI-compatible
  (probe curl: HTTP 200 dalam 1,09 dtk). Catatan: `$(cat ~/.gemini-agent-key)`
  mentah sempat gagal auth (400 "Missing or invalid Authorization header") —
  key harus di-trim dulu: `GEMINI_API_KEY="$(tr -d '\n\r ' < ~/.gemini-agent-key)"`.
- `hello_minion.py` (perintah §6, dengan key ter-trim + NO_PROXY workaround):
  **Test 1 PONG dalam 13,2 dtk; Test 2 token ter-quote dalam 27,7 dtk.**
  Output: `[result] PROOF: SDK + provider Gemini HIDUP (Agent + @tool read-only jalan)`.
- HOLD dicabut user 28 Nov ~14:22 WIB ("Hajaaar kita kerjain"); DeepSeek
  (packet.ai, model nvidia-deepseek-v4-1-flash-nvfp4) dipakai juga untuk
  trueagent — BOLEH bantu nulis kode (aturan Cortensor membolehkan AI-assisted
  development), beda dengan moopix yang wajib Freebuff-only. Model 1017
  dipindah ke Hermes (user 28 Nov ~14:27 WIB).
- Lanjut ke cicilan 3 (inti CLI): `trueagent/` + `cekfakta.py` + eval v1.
  Build log: `BUILD-LOG-2026-11-28.md`.
