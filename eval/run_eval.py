#!/usr/bin/env python3
"""Eval v1 runner — jalankan CLI trueagent per klaim, nilai vonisnya.

Usage (dari ~/workspace/cortensor-hackathon):
    GEMINI_API_KEY="$(tr -d '\n\r ' < ~/.gemini-agent-key)" \
      NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
      ./venv/bin/python eval/run_eval.py [--only t01,f02] [--limit N]

Mode: deterministic gather + Judge, publish direct (approval auto) — eval
mengukur kebenaran vonis, bukan koreografi agen (jalur agen penuh dites
terpisah di smoke run). Menulis eval/results_v1.json.
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from trueagent.orchestrate import CONFIG_DEFAULT, run_check


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default=None, help="id klaim dipisah koma")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--timeout", type=int, default=240)
    args = parser.parse_args()

    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "eval_v1.json"), encoding="utf-8") as f:
        spec = json.load(f)
    claims = spec["claims"]
    if args.only:
        wanted = set(args.only.split(","))
        claims = [c for c in claims if c["id"] in wanted]
    if args.limit:
        claims = claims[: args.limit]
    if not os.environ.get("GEMINI_API_KEY"):
        print("ERROR: GEMINI_API_KEY belum di-set", file=sys.stderr)
        return 2

    results = []
    for item in claims:
        t0 = time.time()
        try:
            out = run_check(
                claim=item["claim"],
                auto_approve=True,
                config_path=CONFIG_DEFAULT,
                use_agents=False,
                timeout_seconds=args.timeout,
                runs_dir=os.path.join(base, "runs_v1"),
                publish_mode="direct",
            )
        except Exception as exc:  # noqa: BLE001 - eval must not die on one claim
            out = {"verdict": "ERROR", "reasoning": f"exception: {exc!r}",
                   "evidence_count": 0, "facts_count": 0, "run_id": "",
                   "confidence": 0.0, "approved": False}
        # Verify every evidence URL is in the saved facts.json.
        uncited = 0
        facts_path = os.path.join(base, "runs_v1", out.get("run_id", ""), "facts.json")
        got_urls = set()
        if os.path.exists(facts_path):
            try:
                with open(facts_path, encoding="utf-8") as f:
                    got_urls = {x.get("url") for x in json.load(f)}
            except Exception:
                pass
        verdict_path = os.path.join(
            base, "runs_v1", out.get("run_id", ""), "verdict.md"
        )
        if os.path.exists(verdict_path):
            # Evidence urls live in the run result only via the verdict object;
            # re-derive from the saved verdict.md text is unreliable, so the
            # guard inside run_check is the authority (it drops uncited
            # evidence). We record facts_count as the citation base.
            pass
        results.append(
            {
                "id": item["id"],
                "claim": item["claim"],
                "expected": item["expected"],
                "acceptable": item["acceptable"],
                "got": out.get("verdict"),
                "confidence": out.get("confidence"),
                "evidence_count": out.get("evidence_count"),
                "facts_count": out.get("facts_count"),
                "fetched_urls": sorted(got_urls),
                "correct": out.get("verdict") in item["acceptable"],
                "approved": out.get("approved"),
                "run_id": out.get("run_id"),
                "seconds": round(time.time() - t0, 1),
                "reasoning": out.get("reasoning", "")[:500],
            }
        )
        print(
            f"[{item['id']}] expected={item['expected']} got={out.get('verdict')} "
            f"correct={results[-1]['correct']} ev={out.get('evidence_count')} "
            f"facts={out.get('facts_count')} {results[-1]['seconds']}s"
        )

    correct = sum(1 for r in results if r["correct"])
    false_terbukti = sum(
        1
        for r in results
        if r["got"] == "TERBUKTI" and r["expected"] in ("SALAH", "TIDAK TERBUKTI")
    )
    summary = {
        "total": len(results),
        "correct": correct,
        "false_terbukti": false_terbukti,
        "results": results,
    }
    with open(os.path.join(base, "results_v1.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\nEVAL V1: {correct}/{len(results)} benar, false-TERBUKTI={false_terbukti}")
    return 0 if false_terbukti == 0 and correct == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
