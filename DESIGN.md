# Cortensor Hackathon #5 — DESIGN

> Status: **RISET + DESAIN SAJA** (26 Nov 2026). Belum submit, belum buat akun, belum KYC, belum install berbayar.
> Cicilan pengganti bug bounty (Mantis Flex + JPYdf + review Hermes ditutup 26 Nov).
> Folder: `~/workspace/cortensor-hackathon/` (baru dibuat 26 Nov; belum ada kerja Cortensor sebelumnya).

---

## 1. Ringkasan kompetisi (terverifikasi dari sumber resmi)

| Item | Fakta |
|---|---|
| Nama | **Cortensor Hackathon #5** — "A builder round for Cortensor Mainnet Full Alpha" |
| Platform | DoraHacks — https://dorahacks.io/hackathon/2418/detail |
| Periode build | **16 Okt – 18 Des 2026** |
| **Deadline submit** | **18 Des 2026 (Pacific Time) = Sabtu, 19 Des 2026 ~14:59 WIB** (event DoraHacks berakhir 19 Des 2026 07:59 UTC) |
| Hadiah total | **$1.150** (nilai USD, dibayar dalam **$COR** setara) |
| Cara submit | **Pull Request** ke repo khusus Hackathon #5 (lihat §6 — URL belum terkonfirmasi) + video demo 1–5 menit |
| Tim | Solo boleh (kita solo: SlametKoplingg) |
| Syarat inti | Bangun agen kecil yang **jalan beneran** pakai **OpenMinion 0.1 Python SDK**, tunjukkan demo model-backed, dan laporkan building block apa yang diuji + apa yang rusak/kurang |

**Tema resmi:** bangun agen kecil yang bekerja dengan OpenMinion 0.1 Python SDK; tunjukkan saat berjalan; ceritakan apa yang berhasil, apa yang rusak, dan apa yang harus diperbaiki. Hackathon ini membantu Cortensor menguji building block inti OpenMinion lewat proyek nyata: eksekusi agen, model, tools, permission, session, memory, skill, task, delegasi, dan diagnostik.

**Yang dinilai (rubrik resmi):**
| Kriteria | Bobot |
|---|---|
| Working functionality & useful outcome (fungsi jalan + hasil berguna) | 25% |
| Meaningful OpenMinion SDK usage (pemakaian SDK yang bermakna) | 20% |
| Reproducibility & demo quality (mudah direproduksi + kualitas demo) | 20% |
| Building-block findings & improvement feedback (temuan + masukan perbaikan) | 25% |
| Relevance to Cortensor builder workflows (relevan buat builder Cortensor) | 10% |

**Catatan penting dari penyelenggara:**
- "A simple agent that works reliably can do well. A polished frontend, multi-agent system, or production deployment is not required." — agen sederhana yang andal bisa menang; tidak perlu frontend mewah.
- Cortensor Portal = jalur hosted-model yang **dianjurkan tapi OPSIONAL**; akses terbatas. Peserta tanpa akses **tidak dihukum**. Gemma4 testing butuh koordinasi + kapasitas.
- AI-assisted development **diperbolehkan**, tapi peserta harus bisa menjelaskan dan mendemokan apa yang dibangun.
- **Bonus:** laporan bug + fix PR yang substantif (laporan bug tanpa fix PR TIDAK lolos bonus). Portal/Gemma4 testing, reusable tools, tes, dan perbaikan dokumentasi juga dapat bonus.
- Ide yang disarankan penyelenggara: research brief agent, documentation assistant, issue triage agent, release assistant, QA helper, monitoring agent, atau starter project OpenMinion yang jelas.

**Entri lain yang sudah terlihat (pesaing, untuk diferensiasi):**
- **Daily Financial Agent** (Siven-cyber) — bot Telegram pencatat keuangan, EN/ID, USD/IDR.
- **Go-Live Gate** (DesignMaster-Solutions) — validator kesiapan launch website multi-agen, MIT, demo 2 menit. Polanya (Investigator read-only → Judge tanpa tool → Publisher approval-gated + `facts.json`) adalah pola yang terbukti di hackathon ini — kita pakai pola yang sama, domain berbeda (verifikasi klaim, bukan website).

---

## 2. Hadiah & KYC — baca dulu sebelum berharap

**Pembagian hadiah (nilai USD, dibayar $COR setara):**

| Juara | Total | Cair langsung (liquid $COR) | Dikunci staking 1 bulan |
|---|---|---|---|
| 1st | $500 | $250 | $250 |
| 2nd | $300 | $150 | $150 |
| 3rd | $200 | $100 | $100 |
| 4th | $100 | $50 | $50 |
| 5th | $50 | $25 | $25 |

- **50% hadiah cair di muka, 50% dikunci 1 bulan** di staking pool Cortensor atas alamat pemenang. Jadi juara 1 pun hanya $250 yang langsung cair.
- **"Awards are discretionary"** — memenuhi syarat submit TIDAK menjamin hadiah/posisi. Cortensor boleh mengosongkan tier, mengubah posisi, menyatakan seri, membagi hadiah, atau memberi honorable mention.
- Satu proyek = satu penerima payout (tim harus menunjuk satu alamat).
- **KYC: "Cortensor may require identity or eligibility checks for prize distribution."** Artinya cek identitas/KYC **kemungkinan diminta HANYA kalau menang** (saat pembagian hadiah). Bukan syarat ikut. Sikap kita: **jangan KYC sekarang; KYC hanya kalau menang dan hadiahnya penting** — user punya KTP dan bersedia KYC kalau urusannya penting. Risiko ini dicatat, bukan diabaikan: kalau menang, siapkan KTP + proses DoraHacks/Cortensor.
- Ekspektasi dijaga: hadiah kecil ($500 max, separuh terkunci) dibanding Gemma ($75K). Ini cicilan pengganti bug bounty — prioritas tetap Gemma (#1), lalu Aevum (11 Des), baru Cortensor.

---

## 3. Desain agen: "CekFakta"

**Nama agen (user, 28 Nov ~14:21 WIB): `trueagent`.**

### 3.1 Ide dalam satu kalimat

**CekFakta** — agen verifikasi klaim & tautan lewat Telegram: user forward klaim/link, agen memeriksa ke sumber aslinya, dan mengembalikan kartu vonis (TERBUKTI / DIRAGUKAN / TIDAK TERBUKTI / SALAH) lengkap dengan kutipan + tautan sumber + bundel bukti yang bisa dicek ulang.

### 3.2 Kenapa ide ini (alasan menang)

1. **Satu workflow berguna yang repeatable** (25%): forward klaim → vonis + bukti. Bukan demo sekali pakai; tiap klaim baru = satu run yang sama.
2. **Cocok dengan kekuatan tim** — tim ini verifikator: cek 2x, jangan percaya klaim tanpa bukti, bukti harus bisa dicek ulang (pelajaran dari 11 ronde bug bounty + harness Gemma). Agen ini pada dasarnya adalah "harness verifikasi" yang dijadikan produk.
3. **Beda dari pesaing yang terlihat** — bukan keuangan (Daily Financial Agent) dan bukan validator website (Go-Live Gate). Domain verifikasi klaim belum ada.
4. **Phone-friendly** — user phone-only: demo dan pemakaian lewat Telegram dari HP; agen jalan di VM.
5. **Mengisi rubrik 25% findings secara sengaja** — desain ini memang menguji banyak building block OpenMinion (tools, permission, session, memory, delegasi, diagnostik) dan mendokumentasikan apa yang rusak — bukan sekadar "berhasil".
6. **Jalur bonus bug-fix** — selama build, kalau ketemu bug OpenMinion yang nyata + reproducible, laporkan + buat fix PR (keahlian utama tim; bonus eksplisit dari penyelenggara).

### 3.3 Arsitektur (pola 3 peran, terbukti di hackathon ini)

```
User (Telegram / CLI)
   │ forward klaim / link
   ▼
┌─────────────────────────────────────────────────────────┐
│ CekFakta — OpenMinion 0.1.22, Python SDK                │
│                                                          │
│  1. PENCARI (Investigator) — tools READ-ONLY saja        │
│     • fetch_url, search_web (fetch + ekstrak teks)       │
│     • min_scope="READ_ONLY", idempotent=True             │
│     • Keluaran: FAKTA saja (kutipan + URL + tanggal)     │
│     • Kalau model skip tool, kekosongan diisi kode       │
│       (deterministik), bukan ditebak model               │
│                          │                               │
│  2. JURI (Judge) — TANPA tool                            │
│     • Terima fakta mentah → vonis terstruktur (pydantic) │
│     • Per klaim: TERBUKTI / DIRAGUKAN /                  │
│       TIDAK TERBUKTI / SALAH + bukti + confidence        │
│     • Tidak bisa fetch → tidak bisa mengarang            │
│                          │                               │
│  3. PENERBIT (Publisher) — tulis hasil, APPROVAL-GATED   │
│     • Tool save_verdict ditandai dangerous=True          │
│     • OpenMinion arahkan ke approval (y/N di CLI,        │
│       tombol konfirmasi di Telegram)                     │
│     • Menulis kartu vonis + bundel bukti:                │
│       facts.json + verdict.md per run                    │
│                                                          │
│  Lapisan deterministik (kode, bukan model): fetch,       │
│  ekstrak teks, parse tanggal, validasi skema pydantic,   │
│  bundel bukti. Model hanya menalar di atas fakta.        │
│  Memory: session OpenMinion per chat Telegram            │
│  (session_id = chat id) — riwayat vonis bisa ditanya     │
│  ulang ("cek lagi klaim kemarin").                       │
└─────────────────────────────────────────────────────────┘
```

### 3.4 Stack & biaya (semua gratis)

| Komponen | Pilihan | Keterangan |
|---|---|---|
| SDK | **OpenMinion `==0.1.22`** (pin) | Pin sesuai instruksi hackathon; jangan naik versi kecuali ada blocker yang diperbaiki versi baru |
| Bahasa | Python 3.11+, venv terisolasi | Sama seperti pola Go-Live Gate (`python3.11 -m venv .venv`) |
| Inference utama | **Gemini** (provider OpenMinion) | Pakai API key gratis yang sudah ada (old key / gemma-agent key) — tanpa biaya baru |
| Inference cadangan | OpenRouter model gratis (mis. `nvidia/nemotron-3-ultra-550b-a55b:free`) | Terbukti dipakai entri lain di hackathon ini; fallback kalau Gemini flapping (pelajaran 503 di Gemma: jangan andalkan satu model) |
| Cortensor Portal | **Opsional / stretch** | `setup --provider cortensor-portal`; hanya kalau akses diberikan; skor TIDAK butuh Portal |
| Permukaan | Telegram bot (long polling, gratis) + CLI (`cekfakta "klaim..."` / `--url ...`) | CLI dulu (MVP, mudah direproduksi juri); Telegram fase berikutnya |
| Lisensi | MIT | Seperti entri lain; repo publik |
| Hosting demo | VM (agen) + video rekaman | Tidak perlu deploy produksi |

### 3.5 Evaluasi sendiri (target sebelum submit)

- Set uji lokal 10–15 klaim (campuran: klaim benar, hoaks Indonesia yang dikenal, klaim ambigu) dengan vonis yang diketahui.
- Target: **0 false "TERBUKTI"** pada klaim yang salah (presisi vonis positif), dan **semua vonis mengutip sumber yang benar-benar di-fetch** (bukan karangan).
- Uji ketahanan: run berulang 3x pada klaim yang sama → vonis stabil; uji saat model 503 (fallback provider jalan).

---

## 4. Rencana cicilan (bertahap, MVP dulu)

Jadwal bentrok: Gemma freeze 1 Des + final submit 2 Des; Aevum deadline 11 Des 15:00 WIB; Cortensor deadline 19 Des ~14:59 WIB. Karena itu bangun **MVP CLI dulu** (cicilan 1–3) supaya kalau Telegram tidak sempat, tetap ada yang bisa di-submit. Telegram adalah fase penguat, bukan penentu lolos.

| Cicilan | Kapan | Isi | Hasil |
|---|---|---|---|
| **1 — Fondasi** | 26–30 Nov (sela nunggu 31B Gemma pulih) | Install `openminion==0.1.22`, hello-world, wiring provider (Gemini + OpenRouter gratis), skeleton repo + README, tool `fetch_url`/`search_web` + unit test (fixture lokal) | SDK jalan, provider jalan |
| **2 — JEDA** | 1–2 Des | Gemma freeze + final submit — Cortensor libur | — |
| **3 — Inti verifikasi (CLI)** | 3–11 Des (sela Aevum) | Juri (vonis pydantic) + Penerbit (approval gate) + bundel bukti `facts.json`/`verdict.md` + set eval v1, CLI jalan end-to-end | **MVP submit-able** (CLI) |
| **4 — Permukaan + temuan** | 12–16 Des | Bot Telegram (long polling), run demo end-to-end, eval v2, catatan "Building Blocks Tested" + "What We Learned", perburuan bug OpenMinion + fix PR (kalau ketemu yang nyata) | Produk lengkap + bonus track |
| **5 — Submit** | 17–18 Des | Video demo 1–5 menit (rekaman layar + voiceover — user tidak presentasi live), README final, submit PR ke repo Hackathon #5, buffer | **Terkirim** |
| **Cutoff keras** | **19 Des ~14:59 WIB** | — | — |

**Langkah build pertama yang bisa dicicil berikutnya (cicilan 1):** install `openminion==0.1.22` di venv terisolasi, jalankan hello-world + `openminion setup --no-chat`, sambungkan provider Gemini (key gratis yang ada) dan uji satu run `Agent` + satu `@tool` read-only — buktikan SDK + provider hidup sebelum menulis satu baris logika verifikasi.

---

## 5. Risiko & hal yang belum dikonfirmasi

| # | Risiko / gap | Dampak | Mitigasi |
|---|---|---|---|
| 1 | **URL repo submisi Hackathon #5 belum ditemukan** — halaman DoraHacks (crawl 15 Okt) bilang URL "akan ditambahkan sebelum kickoff"; pencarian 26 Nov belum menemukan | Tidak bisa submit PR sampai URL jelas | Konfirmasi dari halaman DoraHacks live / Discord Cortensor sebelum cicilan 5; jangan asumsikan URL |
| 2 | **KYC saat pembagian hadiah** ("may require identity or eligibility checks") | Kalau menang, hadiah tertahan sampai KYC selesai | User punya KTP; KYC hanya kalau menang + penting. Catat sebagai risiko, bukan blocker ikut |
| 3 | **50% hadiah dikunci staking 1 bulan** | Juara 1 hanya $250 cair langsung | Ekspektasi dijaga sejak awal |
| 4 | **Hadiah diskresioner** (tier boleh dikosongkan) | Menang belum tentu dibayar | Sama seperti di atas; ini cicilan, bukan prioritas #1 |
| 5 | **Waktu bentrok Gemma (2 Des) + Aevum (11 Des)** | Build utama Cortensor tinggal 12–18 Des | MVP CLI didahulukan (cicilan 1–3); Telegram boleh dipotong kalau mepet |
| 6 | **Model gratis flapping** (Gemini 31B 503 berhari-hari) | Demo/eval gagal di saat genting | Dua provider (Gemini + OpenRouter gratis) + probe/backoff; jangan andalkan satu model |
| 7 | **Portal/Gemma4 akses terbatas** | Tidak bisa andalkan inference Cortensor | Portal = stretch; skor tidak butuh Portal (resmi) |
| 8 | **Pelajaran SDK dari entri lain** — tool read-only masih minta konfirmasi kalau `min_scope` tidak dideklarasi; memory extractor ikut di tiap turn | Bug yang sama bisa buang waktu | Terapkan sejak awal: `min_scope="READ_ONLY"` eksplisit; catat perilaku extractor di "Building Blocks Tested" |
| 9 | **Bot Telegram butuh token BotFather** (user di HP) | Token harus dibuat user | User buat via @BotFather di HP saat cicilan 4; token disimpan aman, TIDAK di repo publik |
| 10 | **Syarat follow X** (OpenMinion + Cortensor di X) | Agen tidak bisa login X (box mati) | User follow dari HP-nya sendiri sebelum submit |

---

## 6. Checklist submit (nanti, cicilan 5 — JANGAN sekarang)

- [ ] Repo publik + README (setup + run instructions) — lisensi MIT
- [ ] Penjelasan singkat workflow OpenMinion SDK
- [ ] Satu working example + video demo 1–5 menit (rekaman, bukan live)
- [ ] Catatan **Building Blocks Tested** (apa dipakai, apa jalan, apa tidak)
- [ ] Catatan **What We Learned** (masukan produk yang actionable)
- [ ] Bug OpenMinion (kalau ada): repro steps, expected vs actual, bukti; fix PR terpisah (bonus)
- [ ] **PR ke repo Hackathon #5** (URL dikonfirmasi dulu — lihat risiko #1)
- [ ] Follow OpenMinion + Cortensor di X (user, dari HP)
- [ ] Star + fork repo OpenMinion (agen, GitHub SlametKoplingg)
- [ ] Pastikan tidak ada secret/key di repo publik

---

## 7. Sumber (diakses 26 Nov 2026)

- DoraHacks, Cortensor Hackathon #5 (halaman resmi): https://dorahacks.io/hackathon/2418/detail — tema, aturan, rubrik, hadiah, timeline, syarat KYC (crawl 15 Okt 2026; halaman live bisa lebih baru — cek ulang sebelum submit).
- OpenMinion (situs resmi): https://openminion.com/ — pin 0.1.22, pola SDK, provider (termasuk Cortensor Portal, fallback `gpt-oss-20b`).
- Daftar hackathon (konfirmasi tanggal + hadiah): https://www.cryptonewsz.com/events/hackathons/ — "Oct 16–Dec 19, 2026 | Cortensor Hackathon #5 | Online | $1,150".
- Entri referensi: Go-Live Gate — https://hackernoon.com/building-a-multi-agent-website-launch-validator-with-openminion ; Daily Financial Agent — https://www.youtube.com/watch?v=FBLGsRlKq_Y
- OpenMinion repo: https://github.com/openminion/openminion
