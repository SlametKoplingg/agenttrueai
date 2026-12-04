#!/usr/bin/env python3
"""Bot Telegram trueagent / CekFakta (Cortensor Hackathon #5).

Polling getUpdates lewat helper konektor custom.telegram-bot (token TIDAK
pernah ada di file ini — helper yang menukar surrogate jadi token).
Setiap pesan teks = klaim untuk dicek lewat trueagent.orchestrate.run_check
(auto_approve=True: user sendiri yang meminta pengecekan, bundle hanya
tersimpan lokal di runs/).

Jalankan dengan venv proyek + env:
  PACKET_TRUEAGENT_API_KEY=packet-proxy \
  NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
  ~/workspace/cortensor-hackathon/venv/bin/python bot/bot.py

Perlindungan spam (3 Des 2026, perintah user "Hajaar"): batas per chat
(1 klaim / 5 menit, maks 10 klaim / 24 jam rolling) + batas antrean
(maks 1 cek jalan + 2 menunggu per putaran poll). State batas disimpan di
bot/ratelimit.json (bertahan restart). /start, /help, perintah tak dikenal,
dan pesan non-teks TIDAK dibatasi — hanya klaim yang dicek yang dibatasi.
Klaim yang ditolak tidak memakan kuota dan tidak memulai pengecekan.

Argumen:
  --once            satu putaran poll lalu keluar (smoke test)
  --run-seconds N   berhenti setelah N detik

Log: bot/bot.log (tanpa secret). Offset: bot/offset.txt.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import traceback

# Paksa NO_PROXY ke localhost SEBELUM import trueagent/OpenMinion:
# no_proxy bawaan VM berisi entri IPv6 yang membuat httpx crash, dan
# panggilan ke proxy lokal (127.0.0.1:8767) tidak boleh lewat proxy VM.
os.environ["NO_PROXY"] = "localhost,127.0.0.1"
os.environ["no_proxy"] = "localhost,127.0.0.1"

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BOT_DIR, "bot.log")
OFFSET_PATH = os.path.join(BOT_DIR, "offset.txt")
RUNS_DIR = os.path.join(PROJECT_ROOT, "runs")

sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, "/home/hatch/workspace/custom-connectors/custom.telegram-bot/bin")

import telegram as tg  # noqa: E402  (helper konektor; token lewat surrogate)

from trueagent.orchestrate import run_check  # noqa: E402

# Nilai harfiah untuk proxy lokal packet.ai trueagent (bukan secret).
os.environ.setdefault("PACKET_TRUEAGENT_API_KEY", "packet-proxy")

MAX_MESSAGE = 4000  # batas Telegram 4096; sisakan margin
POLL_TIMEOUT = 25   # detik; helper memakai urllib timeout=30
POLL_ERROR_SLEEP = 5
CLAIM_TIMEOUT = 240

# Perlindungan spam (3 Des 2026).
RATE_LIMIT_PATH = os.path.join(BOT_DIR, "ratelimit.json")
COOLDOWN_SECONDS = 300       # 1 klaim per 5 menit per chat
DAILY_MAX_CLAIMS = 10        # maks 10 klaim per chat per 24 jam (rolling)
DAY_SECONDS = 24 * 3600
MAX_CHECKS_PER_BATCH = 3     # per putaran poll: 1 cek jalan + 2 menunggu
_batch_checks_started = 0    # cek yang sudah dimulai di putaran poll ini

HELP_TEXT = (
    "Hello! I'm agenttrueai, a claim-verification bot from trueagent.\n\n"
    "How to use:\n"
    "• Send any claim as a text message, for example:\n"
    "  \"Water boils at 100 degrees Celsius\"\n"
    "• I will find the sources, then reply with a verdict card:\n"
    "  TRUE / FALSE / MISLEADING / UNVERIFIABLE,\n"
    "  with evidence quotes and source links.\n\n"
    "A check can take 2-5 minutes because the Judge reads the sources first. "
    "Please wait for my reply, and don't send the same claim repeatedly.\n\n"
    "Commands: /start, /help"
)

NON_TEXT_TEXT = (
    "Sorry, I can only read text messages. "
    "Send your claim as text, for example: \"Water boils at 100 degrees Celsius\"."
)

VERDICT_EMOJI = {
    "TERBUKTI": "\u2705",
    "SALAH": "\u274c",
    "DIRAGUKAN": "\u26a0\ufe0f",
    "TIDAK TERBUKTI": "\u2753",
}


VERDICT_DISPLAY = {
    "TERBUKTI": "TRUE",
    "SALAH": "FALSE",
    "DIRAGUKAN": "MISLEADING",
    "TIDAK TERBUKTI": "UNVERIFIABLE",
}


def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n"
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as handle:
            handle.write(line)
    except Exception:
        pass
    print(line, end="", flush=True)


def log_proxy_health() -> None:
    """Satu kali cek proxy model 8767 saat start; log saja, tidak fatal.

    3 Des 09:17 WIB proxy mati diam-diam (Connection refused) dan Juri
    gagal dua klaim user — tanpa jejak di bot.log selain vonis gagal.
    """
    try:
        import urllib.request

        req = urllib.request.Request("http://127.0.0.1:8767/v1/models", method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            log(f"[start] proxy model 8767 OK (HTTP {resp.status})")
    except Exception as exc:  # noqa: BLE001 - health check log saja
        log(
            "[start] WARNING: proxy model 8767 tidak terjangkau "
            f"({exc}) — Juri akan gagal, nyalakan packet-proxy-trueagent.py"
        )


def load_offset() -> int | None:
    try:
        with open(OFFSET_PATH, encoding="utf-8") as handle:
            value = handle.read().strip()
        return int(value) if value else None
    except (OSError, ValueError):
        return None


def save_offset(offset: int) -> None:
    with open(OFFSET_PATH, "w", encoding="utf-8") as handle:
        handle.write(str(offset))


def load_ratelimit() -> dict:
    """Baca state batas klaim; file hilang/rusak -> state kosong."""
    try:
        with open(RATE_LIMIT_PATH, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_ratelimit(state: dict) -> None:
    try:
        with open(RATE_LIMIT_PATH, "w", encoding="utf-8") as handle:
            json.dump(state, handle)
    except OSError as exc:
        log(f"[ratelimit] gagal simpan state: {exc}")


def check_ratelimit(chat_id: int, now: float | None = None) -> str | None:
    """None = chat boleh mulai klaim; selain itu refusal text (English).

    State: {"<chat_id>": {"last": <ts klaim terakhir yang diterima>,
                          "claims": [<ts klaim yang diterima 24 jam terakhir>]}}.
    Hanya klaim yang diterima yang tercatat; penolakan tidak memakan kuota.
    """
    now = time.time() if now is None else now
    entry = load_ratelimit().get(str(chat_id)) or {}
    claims = [ts for ts in entry.get("claims", []) if now - ts < DAY_SECONDS]
    last = entry.get("last")
    if last is not None and now - last < COOLDOWN_SECONDS:
        wait_min = max(1, math.ceil((COOLDOWN_SECONDS - (now - last)) / 60))
        return (
            "Please wait a moment — you just sent a claim. "
            f"Please try again in ~{wait_min} minute(s)."
        )
    if len(claims) >= DAILY_MAX_CLAIMS:
        return (
            "You have reached the limit of 10 claims today. "
            "Please try again tomorrow."
        )
    return None


def record_claim(chat_id: int, now: float | None = None) -> None:
    """Catat klaim yang diterima (panggil hanya saat cek benar-benar dimulai)."""
    now = time.time() if now is None else now
    state = load_ratelimit()
    key = str(chat_id)
    entry = state.get(key) or {}
    claims = [ts for ts in entry.get("claims", []) if now - ts < DAY_SECONDS]
    claims.append(now)
    state[key] = {"last": now, "claims": claims}
    # Buang chat yang sudah tidak punya klaim 24 jam terakhir.
    state = {
        k: v
        for k, v in state.items()
        if v.get("claims") and now - v["claims"][-1] < DAY_SECONDS
    }
    save_ratelimit(state)


def send_message(chat_id: int, text: str) -> bool:
    text = text[:MAX_MESSAGE]
    try:
        result = tg._call("sendMessage", {"chat_id": chat_id, "text": text})
    except Exception as exc:  # noqa: BLE001 - log, jangan matikan loop
        log(f"[send] gagal ke chat {chat_id}: {type(exc).__name__}: {exc}")
        return False
    if not result.get("ok"):
        log(f"[send] Telegram menolak kirim ke chat {chat_id}: {result}")
        return False
    return True


def read_evidence(run_id: str, limit: int = 3) -> list[tuple[str, str]]:
    """Ambil (quote, url) dari runs/<run_id>/verdict.md bagian ## Evidence."""
    path = os.path.join(RUNS_DIR, run_id, "verdict.md")
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return []
    match = re.search(r"## Evidence\n(.*?)(?:\n## |\Z)", text, re.S)
    if not match:
        return []
    evidence: list[tuple[str, str]] = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line.startswith("- "):
            continue
        item = re.match(r"^- (.*) \((https?://[^)\s]+)\)$", line)
        if item:
            evidence.append((item.group(1).strip(), item.group(2).strip()))
        if len(evidence) >= limit:
            break
    return evidence


def build_card(result: dict) -> str:
    verdict = result["verdict"]
    display = VERDICT_DISPLAY.get(verdict, verdict)
    emoji = VERDICT_EMOJI.get(verdict, "")
    confidence = result["confidence"]
    pct = f"{confidence * 100:.0f}%" if isinstance(confidence, (int, float)) else "?"
    lines = [
        f"{emoji} Verdict: {display} (confidence {pct})",
        "",
        f"Claim: {result['claim']}",
        "",
    ]
    evidence = read_evidence(result["run_id"])
    if evidence:
        lines.append("Evidence:")
        for i, (quote, url) in enumerate(evidence, 1):
            quote = quote if len(quote) <= 350 else quote[:347] + "..."
            lines.append(f"{i}. \"{quote}\"")
            lines.append(f"   {url}")
        lines.append("")
    else:
        lines.append("Evidence: no verifiable quotes from the sources.")
        lines.append("")
    reasoning = (result.get("reasoning") or "").strip()
    if reasoning:
        reasoning = reasoning if len(reasoning) <= 500 else reasoning[:497] + "..."
        lines.append(f"Reasoning: {reasoning}")
        lines.append("")
    lines.append(f"Run: {result['run_id']}")
    card = "\n".join(lines)
    return card[:MAX_MESSAGE]


def handle_claim(chat_id: int, claim: str) -> None:
    log(f"[claim] chat {chat_id}: {claim[:120]}")
    send_message(chat_id, "\u23f3 Checking your claim, please wait a moment...")
    try:
        result = run_check(
            claim,
            auto_approve=True,
            use_agents=True,
            timeout_seconds=CLAIM_TIMEOUT,
            runs_dir=RUNS_DIR,
        )
    except Exception as exc:  # noqa: BLE001 - pesan jujur, jangan vonis palsu
        log(f"[claim] run_check gagal: {type(exc).__name__}: {exc}")
        log(traceback.format_exc(limit=3))
        send_message(
            chat_id,
            "Sorry, the check failed (an error occurred while fetching sources / "
            "contacting the Judge). The claim was not judged. Please try sending it again in a bit.",
        )
        return
    log(
        f"[claim] selesai: run {result['run_id']} vonis={result['verdict']} "
        f"conf={result['confidence']} bukti={result['evidence_count']} "
        f"fakta={result['facts_count']} approved={result['approved']}"
    )
    reasoning = (result.get("reasoning") or "")
    if reasoning.startswith("parse failure"):
        # Juri fallback: model tidak mengembalikan JSON valid -> jangan
        # sajikan sebagai vonis. Sampaikan apa adanya.
        send_message(
            chat_id,
            "Sorry, the Judge could not assess this claim (the model's answer could not "
            "be read as a verdict). The claim was not judged — that does not mean "
            "it is true or false. Please try sending it again in a bit.\n\n"
            f"Run: {result['run_id']}",
        )
        return
    if result["facts_count"] == 0:
        send_message(
            chat_id,
            "Sorry, I could not find any sources I could fetch for this claim, "
            "so there is no evidence to judge.\n\n"
            f"Verdict: UNVERIFIABLE (confidence 0%)\n"
            f"Claim: {result['claim']}\n\n"
            f"Run: {result['run_id']}",
        )
        return
    send_message(chat_id, build_card(result))


def handle_update(update: dict) -> bool:
    """Tangani satu update. True = cek klaim dimulai, False = tidak.

    /start, /help, perintah tak dikenal, dan pesan non-teks tidak dibatasi
    dan tidak pernah memulai cek — hanya pesan klaim yang dibatasi.
    """
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    if not chat_id:
        return False
    text = message.get("text")
    if text is None:
        log(f"[update] non-teks dari chat {chat_id} (abaikan isi)")
        send_message(chat_id, NON_TEXT_TEXT)
        return False
    text = text.strip()
    if not text:
        return False
    if text.startswith("/start") or text.startswith("/help"):
        log(f"[cmd] {text.split()[0]} dari chat {chat_id}")
        send_message(chat_id, HELP_TEXT)
        return False
    if text.startswith("/"):
        send_message(
            chat_id,
            "Unknown command. Type /help for how to use this bot, "
            "or send a claim as a text message.",
        )
        return False
    # Pesan klaim: batas per chat dulu, lalu batas antrean. Penolakan
    # tidak memakan kuota dan tidak memulai pengecekan.
    refusal = check_ratelimit(chat_id)
    if refusal is not None:
        log(f"[ratelimit] tolak klaim chat {chat_id}")
        send_message(chat_id, refusal)
        return False
    global _batch_checks_started
    if _batch_checks_started >= MAX_CHECKS_PER_BATCH:
        log(f"[queue] antrean penuh, tolak klaim chat {chat_id}")
        send_message(
            chat_id,
            "The bot is busy — several claims are being checked right now. "
            "Please try sending it again in a bit.",
        )
        return False
    _batch_checks_started += 1
    record_claim(chat_id)
    handle_claim(chat_id, text)
    return True


def poll_once(offset: int | None) -> int | None:
    # Antrean dihitung per putaran poll: bot memproses klaim berurutan,
    # jadi "1 jalan + 2 menunggu" = maks 3 cek yang dimulai per putaran.
    # Klaim yang ditolak batas tidak dihitung (tidak ada kerja yang dimulai).
    global _batch_checks_started
    _batch_checks_started = 0
    payload: dict = {"timeout": POLL_TIMEOUT}
    if offset is not None:
        payload["offset"] = offset
    result = tg._call("getUpdates", payload)
    if not result.get("ok"):
        log(f"[poll] getUpdates tidak ok: {result}")
        return offset
    updates = result.get("result") or []
    for update in updates:
        update_id = update.get("update_id")
        if update_id is None:
            continue
        # Simpan offset SEBELUM diproses: kalau crash di tengah cek,
        # klaim itu hilang (tidak dobel proses); user bisa kirim ulang.
        new_offset = update_id + 1
        save_offset(new_offset)
        offset = new_offset
        try:
            handle_update(update)
        except Exception as exc:  # noqa: BLE001 - satu update jangan matikan bot
            log(f"[update] error update {update_id}: {type(exc).__name__}: {exc}")
            log(traceback.format_exc(limit=3))
    return offset


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="bot", description="Bot Telegram CekFakta")
    parser.add_argument("--once", action="store_true",
                        help="satu putaran poll lalu keluar")
    parser.add_argument("--run-seconds", type=int, default=None,
                        help="berhenti setelah N detik")
    args = parser.parse_args(argv)

    log("[start] bot CekFakta mulai")
    offset = load_offset()
    log(f"[start] offset awal: {offset}")
    log_proxy_health()
    deadline = time.monotonic() + args.run_seconds if args.run_seconds else None
    try:
        while True:
            try:
                offset = poll_once(offset)
            except Exception as exc:  # noqa: BLE001 - poll gagal, jeda lalu lanjut
                log(f"[poll] error: {type(exc).__name__}: {exc}")
                time.sleep(POLL_ERROR_SLEEP)
            if args.once:
                break
            if deadline is not None and time.monotonic() >= deadline:
                break
    finally:
        log("[stop] bot berhenti")
    return 0


if __name__ == "__main__":
    sys.exit(main())
