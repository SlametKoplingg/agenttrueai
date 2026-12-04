# Bot Telegram CekFakta (trueagent / Cortensor Hackathon #5)

Bot Telegram `@agenttrueai_bot`: kirim klaim sebagai pesan teks, bot membalas
kartu vonis (TERBUKTI / SALAH / DIRAGUKAN / TIDAK TERBUKTI) beserta kutipan
bukti dan tautan sumber. Perintah: `/start`, `/help`.

## Menyalakan

Dari `~/workspace/cortensor-hackathon/`:

```bash
nohup env PACKET_TRUEAGENT_API_KEY=packet-proxy \
  NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
  ./venv/bin/python bot/bot.py > /tmp/bot-trueagent.log 2>&1 &
echo $!   # catat PID-nya
```

## Kalau VM restart

Bot **dan** proxy packet.ai ikut mati. Nyalakan keduanya, urutannya:

```bash
# 1. Proxy packet.ai trueagent (port 8767)
nohup python3 ~/workspace/custom-connectors/custom.packet-ai/bin/packet-proxy-trueagent.py \
  --port 8767 > /tmp/packet-proxy-trueagent-20261203.log 2>&1 &
#    cek: curl -s http://127.0.0.1:8767/v1/models  -> HTTP 200

# 2. Bot (perintah di atas)
```

## Berhenti

```bash
kill <PID>   # PID dari saat start; cek dengan: ps aux | grep '[b]ot/bot.py'
```

## File

- `bot/bot.py` — kode bot (polling getUpdates, long-poll 25 dtk)
- `bot/bot.log` — log bot (tanpa secret)
- `bot/offset.txt` — offset getUpdates terakhir (disimpan **sebelum** tiap update diproses)
- `runs/<run_id>/` — bundle vonis tiap pengecekan (verdict.md + facts.json)

## Batasan

- **Bot mati kalau VM restart** — harus dinyalakan ulang manual (lihat di atas).
- **Satu klaim bisa makan 2–5 menit** — Juri lambat membaca sumber. Pemrosesan
  **sekuensial**: klaim berikutnya baru diproses setelah yang sebelumnya selesai.
- **Crash di tengah cek = klaim hilang.** Offset disimpan sebelum update
  diproses supaya tidak dobel proses saat restart; kalau bot crash saat
  sedang ngecek, klaim itu tidak dibalas — user kirim ulang saja.
- Pesan balasan dibatasi < 4096 karakter Telegram (kutipan dipotong bila perlu).
- Token Telegram tidak ada di repo/file mana pun — hanya lewat helper konektor
  `custom.telegram-bot` (`telegram.py`), jangan pernah mencetaknya.
- JANGAN submit apa pun ke DoraHacks dari bot ini.
