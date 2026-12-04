#!/usr/bin/env python3
"""Minimal repro: does Agent.run() swallow a provider exception and
return an empty string, or does it raise?

Hypothesis under test (from BUILD-LOG-2026-11-28.md §3, smoke #3):
`agent.run` for the Judge returned an empty string after ~145 s when an
exception happened inside the SDK, and the exception was "swallowed by
_run" (trueagent/judge.py `_run` helper).

Setup: the packet-trueagent model connection is pointed at a dead local
port (127.0.0.1:9), so the provider transport fails immediately with a
connection error instead of a 429. If the SDK swallows provider errors,
agent.run() returns a result with empty text; if it propagates them,
agent.run() raises (the behaviour our judge helper then converts to "").

Run: PACKET_TRUEAGENT_API_KEY=packet-proxy \
     ./venv/bin/python bug-hunt/repro_empty_string.py
"""

import os
import sys
import time

os.environ["NO_PROXY"] = "localhost,127.0.0.1"
os.environ["no_proxy"] = "localhost,127.0.0.1"
os.environ.setdefault("PACKET_TRUEAGENT_API_KEY", "packet-proxy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openminion import Agent  # noqa: E402

CONFIG = "/tmp/bughunt-agents.json"
MODEL = "nvidia-deepseek-v4-1-flash-nvfp4"


def main() -> int:
    agent = Agent(
        instructions="Reply with exactly the word PONG and nothing else.",
        model=MODEL,
        tools=[],
        config_path=CONFIG,
    )
    t0 = time.time()
    try:
        result = agent.run("Say PONG.", timeout_seconds=120)
    except Exception as exc:  # noqa: BLE001 - the outcome IS the result
        print(f"RAISED after {time.time() - t0:.1f}s: "
              f"{type(exc).__module__}.{type(exc).__name__}: {exc}")
        return 0
    print(f"RETURNED after {time.time() - t0:.1f}s: "
          f"text={getattr(result, 'text', None)!r} "
          f"run_state={getattr(result, 'run_state', None)!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
