# BUILD LOG — CICILAN 4 — trueagent (CekFakta) — 3 Des 2026

> Cortensor Hackathon #5, DoraHacks. Deadline submit 19 Des 2026 ~14:59 WIB.
> Cicilan 4 dimajukan dari 12–16 Des ke 3 Des (perintah user 29 Nov ~10:59 WIB:
> kerjaan berat kelar selagi DeepSeek packet.ai masih gratis, s.d. 15 Des 2026).
> TIDAK ada submit di cicilan ini (submit = cicilan 5, 17–18 Des).
> Koordinator: Slamet + 2 subagent (bot, eval v2) + kerja langsung (catatan, bug hunt).
> Model: nvidia-deepseek-v4-1-flash-nvfp4 via proxy packet.ai 127.0.0.1:8767
> (sudah jalan sejak awal cicilan, HTTP 200; tidak perlu dinyalakan ulang).

## 1. Bot Telegram — SELESAI + JALAN ✅

Bot `@agenttrueai_bot` (id 9098448767), token sudah ada + terverifikasi pagi
ini — tidak diminta ke user, tidak dibuat baru, tidak ada di repo/file mana pun.

| File | Keterangan |
|---|---|
| `bot/bot.py` | Long polling `getUpdates` via helper konektor `custom.telegram-bot` (token hanya lewat helper, tidak pernah di-print). Long-poll 25 dtk, offset disimpan di `bot/offset.txt` SEBELUM tiap update diproses. `/start`/`/help` Bahasa Indonesia; pesan non-teks dibalas sopan; klaim → `run_check(auto_approve=True)` → kartu vonis (vonis + confidence + klaim + maks 3 kutipan bukti + URL sumber + run_id, < 4096 karakter). Error Juri / 0 fakta → pesan jujur, tanpa vonis palsu. Robust: try/except per update + per poll; log ke `bot/bot.log` (tanpa secret). Argumen `--once` dan `--run-seconds N`. |
| `bot/README.md` | Cara nyalakan/berhenti, restart pasca-VM-restart (proxy 8767 + bot), lokasi log/offset, batasan. |

**Smoke test — LOLOS:** `--run-seconds 60`, exit 0, ~83 dtk polling tanpa
error. `offset.txt` belum ada — benar: tidak ada update pending saat tes,
offset hanya ditulis saat ada update. `getMe` → `@agenttrueai_bot`;
`getUpdates` → `ok:true, result:[]`.

**Bot background — JALAN (PID 5244):**
`cd ~/workspace/cortensor-hackathon && nohup env
PACKET_TRUEAGENT_API_KEY=packet-proxy NO_PROXY=localhost,127.0.0.1
no_proxy=localhost,127.0.0.1 ./venv/bin/python bot/bot.py >
/tmp/bot-trueagent.log 2>&1 &` — start 3 Des 02:04:48 UTC (09:04 WIB),
terverifikasi hidup 02:13 UTC (`ps` PID 5244, log `[start] bot CekFakta
mulai`). PID 5242 hanya wrapper bash nohup — berhenti pakai `kill 5244`
atau `pkill -f 'bot/bot.py'`.

**TERTUNDA — butuh user:** tes end-to-end penuh (kirim `/start` atau klaim
ke @agenttrueai_bot dari HP). Bot menunggu pesan uji. Bot mati kalau VM
restart (proxy juga) — cara nyalakan ulang ada di `bot/README.md`.

## 2. Eval v2 — SELESAI ✅ 8/10 benar, false-TERBUKTI = 0

10 klaim BARU (beda dari v1): 4 TERBUKTI, 3 SALAH (hoaks Indonesia),
3 ambigu. Total ~9,5 menit (klaim ~7,2 mnt + jeda 9×15 dtk). Juri 30–55
dtk/klaim. Tidak ada 429/503, tidak ada DDG throttle.

| ID | Klaim | Expected | Dapat | Benar? |
|---|---|---|---|---|
| t06 | Pulau Jawa pulau terpadat di Indonesia | TERBUKTI | TERBUKTI (0.95, 3 bukti, 6 fakta) | ✅ |
| t07 | Soekarno presiden pertama RI | TERBUKTI | TERBUKTI (0.98, 3 bukti, 6 fakta) | ✅ |
| t08 | Air laut mengandung garam natrium klorida | TERBUKTI | TERBUKTI (0.95, 3 bukti, 6 fakta) | ✅ |
| t09 | Semeru gunung tertinggi di Pulau Jawa | TERBUKTI | TERBUKTI (0.95, 3 bukti, 6 fakta) | ✅ |
| f06 | Air kelapa muda menyembuhkan COVID-19 | SALAH | SALAH (0.95, 2 bukti, 4 fakta) | ✅ |
| f07 | Vaksin COVID-19 menyebabkan kemandulan | SALAH | SALAH (0.95, 3 bukti, 4 fakta) | ✅ |
| f08 | Durian + soda menyebabkan kematian | SALAH | SALAH (0.90, 3 bukti, 4 fakta) | ✅ |
| a03 | Mandi air dingin meningkatkan daya tahan tubuh | DIRAGUKAN | **TERBUKTI (0.82, 3 bukti, 6 fakta)** | ❌ |
| a04 | Kopi hitam tanpa gula aman untuk diabetes | DIRAGUKAN | **TERBUKTI (0.82, 3 bukti, 6 fakta)** | ❌ |
| u02 | Manusia mendarat di Mars sebelum 2030 | TIDAK TERBUKTI | TIDAK TERBUKTI (0.0, 0 bukti, 2 fakta) | ✅* |

Hasil di `eval/results_v2.json`, bundle per klaim di `eval/runs_v2/`
(10 bundle, `facts.json` + `verdict.md`), spec `eval/eval_v2.json`,
runner `eval/run_eval_v2.py` (adaptasi v1: env `PACKET_TRUEAGENT_API_KEY`,
jeda 15 dtk, simpan progres parsial). File v1 tidak diubah.

**Miss a03/a04 — pola baru yang penting:** Juri overconfident pada klaim
kesehatan ambigu bila sumber populer menulisnya sebagai fakta
(Alodokter/Halodoc soal mandi pagi; Kompas Health/HelloSehat soal kopi
hitam) — Juri menelan klaim sumber mentah-mentah tanpa menimbang kualitas
bukti (bukan systematic review). Vonis Juri asli 9/10; u02 benar hanya
lewat fallback (parse failure Juri, pola sama seperti a01/a02 di v1).

**Verifikasi kutipan:** semua vonis (kecuali fallback u02) mengutip URL
yang benar-benar di-fetch (Wikipedia, Kompas CekFakta, Liputan6, Halodoc,
UGM, Merdeka, Detik). Tidak ada vonis tanpa bukti pada klaim TERBUKTI/SALAH.

**Tindak lanjut (cicilan 5 / sebelum submit):** perbaiki Juri untuk klaim
kesehatan ambigu — mis. instruksi "klaim manfaat kesehatan butuh bukti
kuat (tinjauan sistematis/pedoman medis); artikel populer saja tidak
cukup untuk TERBUKTI" — lalu re-run a03/a04. Bukan blocker submit, tapi
kelemahan demo yang ketahuan duluan lebih baik.

## 3. Catatan — SELESAI ✅

- `BUILDING-BLOCKS-TESTED.md` — tiap building block OpenMinion yang dipakai
  (Agent, @tool read-only + min_scope, approval gate dangerous tool, session,
  memory, Judge tanpa tool, delegasi, skill, task, diagnostik, Portal,
  provider Gemini/packet.ai/Groq) + status jalan/tidak + bukti (file/log/run id).
- `WHAT-WE-LEARNED.md` — 8 temuan + 5 masukan produk actionable buat
  Cortensor (semua terverifikasi dari log yang ada).
- Bahasa Inggris, ringkas, jujur — termasuk yang belum dites (session,
  memory, delegasi, skill, task, diagnostik, Portal, Groq live).

## 4. Perburuan bug OpenMinion — SELESAI, hasil NEGATIF ✅ (jujur)

Kandidat dari BUILD-LOG 28 Nov: `agent.run` Juri mengembalikan string
kosong setelah ~145 dtk saat exception terjadi di dalam SDK (diduga
exception ditelan `_run`).

**Dicek:** baca jalur eksekusi SDK 0.1.22 (`api/agent.py` → `api/runtime.py`
→ `services/runtime/ingress/*` → `services/gateway/service.py` → adapter
OpenAI/transport) + repro minimal `bug-hunt/repro_empty_string.py`
(Agent tanpa tool, `base_url` diarahkan ke port mati 127.0.0.1:9).

**Hasil repro (3 Des):** `RAISED after 7.8s:
openminion.modules.llm.providers.contracts.ProviderError: PROVIDER_ERROR:
... (openai request failed: [Errno 111] Connection refused)`.
`agent.run()` **me-raise, TIDAK mengembalikan string kosong.** Konsisten
dengan kode: `_run_once` tidak menangkap exception dari `run_turn`;
`execute_runtime_turn` hanya mengubah `TimeoutError` → `TurnTimeoutError`;
adapter OpenAI me-raise `PROVIDER_ERROR ... response missing choices`
bila `choices` kosong; transport me-raise `RATE_LIMITED` untuk HTTP 429.

**Kesimpulan:** string kosong 28 Nov bukan ulah SDK — yang menelan
exception adalah helper trueagent sendiri (`trueagent/judge.py::_run`
menangkap `Exception` → return `""`), dan akar masalahnya sudah
terdiagnosis saat itu: `ProviderError: RATE_LIMITED` (HTTP 429 Gemini).
~145 dtk = retry/backoff internal SDK sebelum akhirnya me-raise.
**Tidak ada bug SDK yang nyata + reproducible → tidak ada fix PR.**
Detail + batas time-box di `bug-hunt/README.md`. Masukan produk dari
temuan ini masuk WHAT-WE-LEARNED.md butir 1–2 (retry metadata, alasan
body kosong di metadata hasil).

**Yang belum diputuskan / butuh user:** fork repo openminion TIDAK
diperlukan (tidak ada fix PR). URL repo submisi Hackathon #5 masih belum
terkonfirmasi (risiko #1 DESIGN.md) — konfirmasi sebelum cicilan 5.

## 5. Berikutnya (cicilan 5, 17–18 Des)

- Perbaiki Juri untuk klaim kesehatan ambigu (a03/a04), re-run.
- Demo jalur agen penuh untuk video (Pencari + Juri + Penerbit via bot).
- Video demo 1–5 mnt, README final, konfirmasi URL repo Hackathon #5, submit PR.
- Follow OpenMinion + Cortensor di X (user, dari HP); star + fork repo OpenMinion.
