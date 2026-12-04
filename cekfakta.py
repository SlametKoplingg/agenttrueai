#!/usr/bin/env python3
"""trueagent CLI — cek klaim/tautan, kembalikan vonis + bundel bukti.

Usage:
    PACKET_TRUEAGENT_API_KEY=packet-proxy \
      ./venv/bin/python cekfakta.py "klaim yang mau dicek"
    ./venv/bin/python cekfakta.py --url https://example.com/artikel "klaim..."
    ./venv/bin/python cekfakta.py --yes "klaim..."        # auto-approve penulisan
    ./venv/bin/python cekfakta.py --no-agents "klaim..."  # gather + judge saja

Key TIDAK pernah ditulis ke file; dibaca dari env saja. Env var key
mengikuti provider model aktif (lihat trueagent/judge.py KEY_ENV):
model default packet.ai DeepSeek -> PACKET_TRUEAGENT_API_KEY
(nilainya "packet-proxy" — proxy lokal 127.0.0.1:8767 yang memasang
key asli trueagent per request); model Groq -> GROQ_API_KEY;
model Gemini -> GEMINI_API_KEY. Ganti model lewat env TRUEAGENT_MODEL.
NO_PROXY dipaksa ke localhost di bawah (VM proxy memecahkan httpx
untuk panggilan localhost); jangan hapus.
"""

import argparse
import json
import os
import sys

# Paksa NO_PROXY ke localhost SEBELUM import trueagent/OpenMinion:
# no_proxy bawaan VM berisi entri IPv6 yang membuat httpx 0.28.1 crash,
# dan panggilan ke proxy lokal (127.0.0.1:8767) tidak boleh lewat proxy VM.
os.environ["NO_PROXY"] = "localhost,127.0.0.1"
os.environ["no_proxy"] = "localhost,127.0.0.1"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trueagent.judge import KEY_ENV, MODEL
from trueagent.orchestrate import CONFIG_DEFAULT, run_check


VERDICT_DISPLAY = {
    "TERBUKTI": "TRUE",
    "SALAH": "FALSE",
    "DIRAGUKAN": "MISLEADING",
    "TIDAK TERBUKTI": "UNVERIFIABLE",
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="cekfakta", description="trueagent — verifikasi klaim (Cortensor #5)"
    )
    parser.add_argument("claim", help="klaim yang mau diverifikasi")
    parser.add_argument("--url", default=None, help="URL sumber utama (opsional)")
    parser.add_argument("--yes", action="store_true", help="auto-approve penulisan")
    parser.add_argument(
        "--no-agents",
        action="store_true",
        help="lewati agen Pencari (gather deterministik saja)",
    )
    parser.add_argument("--runs-dir", default=None, help="direktori runs")
    parser.add_argument("--timeout", type=int, default=240)
    args = parser.parse_args(argv)

    if not os.environ.get(KEY_ENV):
        print(
            f"ERROR: {KEY_ENV} belum di-set (model aktif: {MODEL}). Jalankan dengan:\n"
            f"  {KEY_ENV}=<key> ...",
            file=sys.stderr,
        )
        return 2

    result = run_check(
        claim=args.claim,
        url=args.url,
        auto_approve=args.yes,
        config_path=CONFIG_DEFAULT,
        use_agents=not args.no_agents,
        timeout_seconds=args.timeout,
        runs_dir=args.runs_dir,
    )
    print(f"\n# Verdict: {VERDICT_DISPLAY.get(result['verdict'], result['verdict'])} (confidence {result['confidence']})")
    print(f"Claim: {result['claim']}")
    print(f"Evidence: {result['evidence_count']} quotes from {result['facts_count']} facts")
    print(f"Run: {result['run_id']} | publish: {result['publish_path']} | approved: {result['approved']}")
    if result["saved"]:
        print(f"Bundle: {result['saved'].get('verdict_path', '')}")
    print(f"Reasoning: {result['reasoning']}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
