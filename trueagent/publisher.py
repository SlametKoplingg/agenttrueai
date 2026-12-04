"""trueagent/publisher.py — tulis facts.json + verdict.md, dengan gate approval."""

from __future__ import annotations

import json
import os

from openminion import tool

from trueagent.schemas import Verdict

DEFAULT_RUNS_DIR = "./runs"


def _runs_dir(base_dir: str | None = None) -> str:
    return base_dir or os.environ.get("TRUEAGENT_RUNS_DIR") or DEFAULT_RUNS_DIR


def _render_verdict(verdict: Verdict) -> str:
    lines = [
        f"# Verdict: {verdict.verdict}",
        "",
        f"**Claim:** {verdict.claim}",
        f"**Confidence:** {verdict.confidence}",
        "",
        "## Evidence",
    ]
    if verdict.evidence:
        lines += [f"- {e.quote} ({e.url})" for e in verdict.evidence]
    else:
        lines.append("- (no evidence)")
    lines += ["", "## Reasoning", verdict.reasoning, ""]
    return "\n".join(lines)


def save_verdict_impl(
    run_id: str, verdict_json: str, facts_json: str, base_dir: str = ""
) -> dict:
    verdict = Verdict.model_validate_json(verdict_json)

    try:
        facts = json.loads(facts_json) if facts_json else []
    except Exception:
        facts = []
    if not isinstance(facts, list):
        facts = [facts]

    run_dir = os.path.join(_runs_dir(base_dir or None), run_id)
    os.makedirs(run_dir, exist_ok=True)

    facts_path = os.path.join(run_dir, "facts.json")
    verdict_path = os.path.join(run_dir, "verdict.md")

    with open(facts_path, "w", encoding="utf-8") as handle:
        json.dump(facts, handle, ensure_ascii=False, indent=2)
    with open(verdict_path, "w", encoding="utf-8") as handle:
        handle.write(_render_verdict(verdict))

    return {"run_id": run_id, "facts_path": facts_path, "verdict_path": verdict_path}


save_verdict = tool(dangerous=True)(save_verdict_impl)


def _verdict_field(args: dict) -> str:
    raw = args.get("verdict_json")
    if not isinstance(raw, str) or not raw.strip():
        return "?"
    try:
        parsed = json.loads(raw)
    except Exception:
        return "?"
    if isinstance(parsed, dict):
        return str(parsed.get("verdict") or "?")
    return "?"


def approval_callback_factory(auto_approve: bool = False):
    """Buat callback approval: preview singkat, auto-approve atau tanya user."""

    def _callback(tool_name, args, approval_id) -> bool:
        args = args if isinstance(args, dict) else {}
        run_id = args.get("run_id") or "?"
        try:
            args_json = json.dumps(args, ensure_ascii=False, default=str)
        except Exception:
            args_json = str(args)
        if len(args_json) > 300:
            args_json = args_json[:300] + "..."
        print(f"[approval] tool={tool_name} verdict={_verdict_field(args)} run_id={run_id}")
        print(f"[approval] id={approval_id} args={args_json}")
        if auto_approve:
            return True
        answer = input("Approve? [y/N] ").strip().lower()
        return answer in ("y", "yes")

    return _callback
