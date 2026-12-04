"""Cicilan 1 Cortensor — hello-world proof: OpenMinion SDK + provider Gemini hidup.

Test 1: Agent polos (tanpa tool) menjawab prompt singkat.
Test 2: Agent + satu @tool read-only. Tool membaca file berisi token acak yang
hanya ada di disk; agen HARUS mengutip token itu di jawabannya. Kalau token
muncul, terbukti tool benar-benar dieksekusi (bukan karangan model).

Jalankan dengan:
  GEMINI_API_KEY="$(cat ~/.gemini-agent-key)" \
  NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
  OPENMINION_HOME=$PWD/.openminion-home \
  ./venv/bin/python hello_minion.py

Catatan: NO_PROXY disanitasi karena httpx 0.28.1 crash mem-parse entri IPv6
di no_proxy bawaan VM (InvalidURL: Invalid port). Lihat CICILAN-1-SDK-PROOF.md.
Key TIDAK pernah ditulis ke file ini; dibaca dari env saja.
"""

import os
import secrets
import sys
import time

CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    ".openminion-home",
    ".openminion",
    "agents.json",
)
MODEL = "gemini-3.6-flash"


def main() -> int:
    from openminion import Agent, tool

    token = "HELLO-" + secrets.token_hex(4).upper()
    token_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), ".hello_token.txt"
    )
    with open(token_path, "w") as f:
        f.write(token + "\n")
    print(f"[setup] token file: {token_path} (token dirahasiakan dari log ini)")

    @tool(min_scope="READ_ONLY", idempotent=True)
    def read_token_file(path: str) -> str:
        """Read the hello token file and return its contents verbatim."""
        with open(path) as f:
            return f.read().strip()

    # ---- Test 1: Agent polos ----
    print("[test1] Agent polos: 'Say PONG' ...")
    t0 = time.time()
    agent1 = Agent(
        instructions="You are a terse assistant. Reply with exactly what is asked.",
        model=MODEL,
        config_path=CONFIG_PATH,
    )
    r1 = agent1.run("Say PONG", timeout_seconds=180)
    print(f"[test1] OK in {time.time() - t0:.1f}s | text={r1.text!r}")
    test1_pass = "PONG" in r1.text.upper()

    # ---- Test 2: Agent + @tool read-only ----
    print("[test2] Agent + read_token_file ...")
    t0 = time.time()
    agent2 = Agent(
        instructions=(
            "You have a read-only tool read_token_file(path). "
            "Use it to read the token file, then reply with ONLY the token value."
        ),
        model=MODEL,
        tools=[read_token_file],
        config_path=CONFIG_PATH,
    )
    r2 = agent2.run(
        f"Read the token file at {token_path} with your tool and tell me the token.",
        timeout_seconds=180,
    )
    print(f"[test2] OK in {time.time() - t0:.1f}s | text={r2.text!r}")
    test2_pass = token in r2.text

    print(f"[result] test1_pong={test1_pass} test2_token_quoted={test2_pass}")
    if test1_pass and test2_pass:
        print("[result] PROOF: SDK + provider Gemini HIDUP (Agent + @tool read-only jalan)")
        return 0
    print("[result] PROOF GAGAL: lihat output di atas")
    return 1


if __name__ == "__main__":
    sys.exit(main())
