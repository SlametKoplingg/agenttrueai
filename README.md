# agenttrueai

**Check the claim. Trust the evidence.**

agenttrueai is a Telegram bot that checks any claim you send it and replies with a verdict card: TRUE, FALSE, MISLEADING, or UNVERIFIABLE, backed by quoted evidence and source links. Built for **Cortensor Hackathon #5** on DoraHacks, on top of Cortensor's OpenMinion agent framework.

Try it: **[@agenttrueai_bot](https://t.me/agenttrueai_bot)** on Telegram.

## How it works

Send any claim as a plain text message. The bot runs three stages:

1. **Searcher**: gathers sources from trusted sites for the claim.
2. **Judge**: scores the evidence and picks a verdict with a confidence score.
3. **Publisher**: sends the verdict card back to the chat.

Each verdict card shows the verdict, a confidence score, short evidence quotes, and links to the sources, so you can check the reasoning yourself. Evidence quotes stay in the original language of the source.

A check takes about 2 to 5 minutes. The bot works through claims one at a time, in order.

## Verdicts

| Verdict | Meaning |
| --- | --- |
| TRUE | The evidence supports the claim as worded. |
| FALSE | The evidence contradicts the claim. |
| MISLEADING | The claim has some support, but it is incomplete or framed in a way that misleads. |
| UNVERIFIABLE | The available evidence is too weak or too thin to judge the claim either way. |

## Health claims: a stricter standard

Health claims get a tiered evidence standard, because a wrong verdict on health is worse than no verdict:

- **STRONG**: clinical guidelines or position statements from WHO, CDC, NIH, and similar authorities.
- **MODERATE**: a single peer-reviewed human study that directly tests the claim.
- **WEAK**: everything else, including animal or in-vitro studies, very small samples, and press releases.

TRUE requires at least one STRONG source that directly supports the claim as worded, or at least two independent MODERATE sources that agree, with no credible STRONG or MODERATE source contradicting it. Claims supported only by WEAK sources come back UNVERIFIABLE, never TRUE.

## Fair-use limits

To keep the bot fair and the queue short:

- 1 claim per 5 minutes per chat.
- Max 10 claims per chat per 24 hours (rolling).
- Queue max 3 claims at a time (1 running + 2 waiting); extra claims are politely refused.
- `/start` and `/help` are always free.

## Evaluation

Two offline eval suites, run against the live judge:

| Suite | Result |
| --- | --- |
| eval v1 (13 claims: general, crypto, health) | **13/13 correct**, 0 false TRUE |
| eval v2 (10 claims) | **8/10 correct**, 0 false TRUE |

The number that matters most is the false TRUE count: the bot has never called a false claim TRUE in either suite. The two v2 misses were over-cautious UNVERIFIABLE verdicts, not wrong verdicts. Full results and per-run bundles live in `eval/` and `runs/`.

## Demo video

A 2:08 demo video (cream theme, English narration) shows the bot checking two claims live, the three-stage pipeline, and why quoted evidence matters: `video/demo/out/agenttrueai-demo.mp4`. The Remotion source is in `video/demo/project/`.

## Project layout

```
bot/            Telegram bot (polling, rate limits, verdict cards)
trueagent/      Agent core: judge, orchestrator, tools, publisher
eval/           Offline eval suites (v1, v2) and results
tests/          Unit tests (rate limits, determinism)
runs/           Per-check bundles: verdict.md + facts.json
video/          Demo video (Remotion source + rendered MP4)
```

## Run it yourself

Prerequisites: Python 3, a Telegram bot token, and a model endpoint. The bot talks to its model through a local proxy on port 8767, which swaps in the real API key, so no key ever lives in a file or a log.

```bash
# 1. Start the model proxy (port 8767), check it answers
nohup python3 ~/workspace/custom-connectors/custom.packet-ai/bin/packet-proxy-trueagent.py \
  --port 8767 > /tmp/packet-proxy-trueagent.log 2>&1 &
curl -s http://127.0.0.1:8767/v1/models   # expect HTTP 200

# 2. Start the bot from this directory
nohup env PACKET_TRUEAGENT_API_KEY=packet-proxy \
  NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
  ./venv/bin/python bot/bot.py > /tmp/bot-trueagent.log 2>&1 &
```

The bot token is passed through the `custom.telegram-bot` connector helper and never appears in any file, log, or repo. See `bot/README.md` for restart and troubleshooting notes.

## Limitations (honest ones)

- **Slow by design.** A check takes 2 to 5 minutes because the judge reads real sources. Claims are processed one at a time.
- **Retrieval can miss strong sources.** On some health claims the search only surfaces WEAK sources, so the bot answers UNVERIFIABLE instead of the correct verdict. A targeted retrieval boost (WHO/CDC/NIH/PubMed queries) is the known fix and is planned.
- **No persistence across restarts.** If the bot crashes mid-check, that claim is lost and the user has to send it again. The update offset is saved before processing so a restart never double-processes a claim.
- **The bot dies on VM restart.** Both the proxy and the bot have to be restarted manually, in the order above.

## Built for

Cortensor Hackathon #5 (DoraHacks). Agent framework: OpenMinion 0.1.22. Model: DeepSeek V4.1 Flash via packet.ai. Deadline: 18 Dec 2026.
