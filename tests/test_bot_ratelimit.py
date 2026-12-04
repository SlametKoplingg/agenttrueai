"""Unit tests for bot spam protection — no external network, no real Telegram.

Run: ./venv/bin/python -m unittest discover -s tests -v

Covers: per-chat cooldown (1 claim / 5 min), daily cap (10 / 24h rolling),
queue cap (1 running + 2 waiting per poll batch), /start unaffected,
and ratelimit.json persistence across reloads. run_check and send_message
are mocked; no claim ever reaches the real model or Telegram.
"""

import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bot"))

import bot  # noqa: E402


def _update(update_id, chat_id, text):
    return {"update_id": update_id, "message": {"chat": {"id": chat_id}, "text": text}}


FAKE_RESULT = {
    "run_id": "test-run",
    "verdict": "SALAH",
    "confidence": 0.9,
    "evidence_count": 0,
    "facts_count": 1,
    "approved": True,
    "claim": "",
    "reasoning": "Tes.",
}


class TestBotRateLimit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        bot.LOG_PATH = os.path.join(self.tmp.name, "bot.log")
        bot.OFFSET_PATH = os.path.join(self.tmp.name, "offset.txt")
        bot.RATE_LIMIT_PATH = os.path.join(self.tmp.name, "ratelimit.json")
        bot._batch_checks_started = 0
        self.sent = []  # (chat_id, text)
        self.check_calls = []
        self._send_patch = mock.patch.object(
            bot, "send_message",
            side_effect=lambda chat_id, text: self.sent.append((chat_id, text)) or True,
        )
        self._send_patch.start()
        self.addCleanup(self._send_patch.stop)

        def fake_run_check(claim, *args, **kwargs):
            self.check_calls.append(claim)
            result = dict(FAKE_RESULT)
            result["claim"] = claim
            return result

        self._check_patch = mock.patch.object(bot, "run_check", side_effect=fake_run_check)
        self._check_patch.start()
        self.addCleanup(self._check_patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def _seed_state(self, chat_id, claims, last=None):
        state = {str(chat_id): {"last": last if last is not None else claims[-1], "claims": claims}}
        with open(bot.RATE_LIMIT_PATH, "w", encoding="utf-8") as handle:
            json.dump(state, handle)

    def _texts_for(self, chat_id):
        return [text for cid, text in self.sent if cid == chat_id]

    def test_second_claim_within_cooldown_refused(self):
        self.assertTrue(bot.handle_update(_update(1, 111, "klaim pertama")))
        self.assertEqual(len(self.check_calls), 1)
        # Klaim kedua langsung setelahnya: ditolak sopan, tidak dicek.
        self.assertFalse(bot.handle_update(_update(2, 111, "klaim kedua")))
        self.assertEqual(len(self.check_calls), 1)
        texts = self._texts_for(111)
        self.assertTrue(any("wait" in t and "minute" in t for t in texts))
        # Penolakan tidak memakan kuota: state tetap 1 klaim.
        state = bot.load_ratelimit()
        self.assertEqual(len(state["111"]["claims"]), 1)

    def test_claim_after_cooldown_accepted(self):
        now = time.time()
        self._seed_state(111, [now - 360])
        self.assertTrue(bot.handle_update(_update(1, 111, "klaim setelah jeda")))
        self.assertEqual(len(self.check_calls), 1)
        state = bot.load_ratelimit()
        self.assertEqual(len(state["111"]["claims"]), 2)

    def test_daily_cap_triggers(self):
        now = time.time()
        # 10 klaim dalam 24 jam terakhir, yang terakhir 10 menit lalu
        # (jeda 5 menit sudah lewat, jadi yang aktif hanya batas harian).
        self._seed_state(111, [now - 3600] * 10, last=now - 600)
        self.assertFalse(bot.handle_update(_update(1, 111, "klaim ke-11")))
        self.assertEqual(len(self.check_calls), 0)
        texts = self._texts_for(111)
        self.assertTrue(any("10 claims" in t for t in texts))

    def test_queue_cap_triggers_when_busy(self):
        updates = [_update(i + 1, 201 + i, f"klaim {i}") for i in range(5)]
        with mock.patch.object(
            bot.tg, "_call", return_value={"ok": True, "result": updates}
        ):
            bot.poll_once(None)
        # Hanya 3 cek dimulai (1 jalan + 2 menunggu); 2 sisanya ditolak sibuk.
        self.assertEqual(len(self.check_calls), 3)
        busy = [t for _, t in self.sent if "busy" in t]
        self.assertEqual(len(busy), 2)
        # Offset tetap maju untuk semua update (tidak ada yang hilang diam-diam).
        with open(bot.OFFSET_PATH, encoding="utf-8") as handle:
            self.assertEqual(handle.read().strip(), "6")

    def test_queue_cap_counts_only_started_checks(self):
        # 3 klaim dari chat A (1 jalan, 2 ditolak jeda) + 2 dari chat B:
        # yang dihitung hanya cek yang benar-benar dimulai (2), jadi
        # tidak ada yang ditolak "sibuk".
        updates = [
            _update(1, 301, "klaim A1"),
            _update(2, 301, "klaim A2"),
            _update(3, 301, "klaim A3"),
            _update(4, 302, "klaim B1"),
            _update(5, 302, "klaim B2"),
        ]
        with mock.patch.object(
            bot.tg, "_call", return_value={"ok": True, "result": updates}
        ):
            bot.poll_once(None)
        self.assertEqual(len(self.check_calls), 2)
        self.assertFalse(any("busy" in t for _, t in self.sent))

    def test_start_still_works_and_uses_no_quota(self):
        self.assertFalse(bot.handle_update(_update(1, 111, "/start")))
        self.assertEqual(len(self.check_calls), 0)
        self.assertTrue(any("agenttrueai" in t for t in self._texts_for(111)))
        self.assertEqual(bot.load_ratelimit(), {})

    def test_non_text_and_unknown_command_unaffected(self):
        self.assertFalse(
            bot.handle_update({"update_id": 1, "message": {"chat": {"id": 111}}})
        )
        self.assertFalse(bot.handle_update(_update(2, 111, "/foo")))
        self.assertEqual(len(self.check_calls), 0)
        self.assertEqual(bot.load_ratelimit(), {})

    def test_ratelimit_persists_across_reload(self):
        self.assertTrue(bot.handle_update(_update(1, 111, "klaim pertama")))
        # "Restart": baca ulang dari file, state harus utuh.
        reloaded = bot.load_ratelimit()
        self.assertEqual(len(reloaded["111"]["claims"]), 1)
        self.assertEqual(reloaded["111"]["last"], reloaded["111"]["claims"][0])
        # Dan batas tetap berlaku setelah reload.
        self.assertFalse(bot.handle_update(_update(2, 111, "klaim kedua")))

    def test_corrupt_ratelimit_file_is_ignored(self):
        with open(bot.RATE_LIMIT_PATH, "w", encoding="utf-8") as handle:
            handle.write("bukan json{{{")
        self.assertEqual(bot.load_ratelimit(), {})
        self.assertTrue(bot.handle_update(_update(1, 111, "klaim pertama")))
        self.assertEqual(len(self.check_calls), 1)


    def test_build_card_is_english(self):
        card = bot.build_card({
            "run_id": "no-such-run",
            "verdict": "SALAH",
            "confidence": 0.97,
            "claim": "Bumi itu datar",
            "reasoning": "The evidence shows the Earth is round.",
        })
        self.assertIn("Verdict: FALSE (confidence 97%)", card)
        self.assertIn("Claim: Bumi itu datar", card)
        self.assertIn("Evidence: no verifiable quotes", card)
        self.assertIn("Reasoning: The evidence shows", card)
        for word in ("Vonis", "Klaim", "Bukti", "Penalaran", "keyakinan"):
            self.assertNotIn(word, card)

    def test_build_card_maps_all_verdicts(self):
        for internal, display in (
            ("TERBUKTI", "TRUE"), ("SALAH", "FALSE"),
            ("DIRAGUKAN", "MISLEADING"), ("TIDAK TERBUKTI", "UNVERIFIABLE"),
        ):
            card = bot.build_card({
                "run_id": "no-such-run",
                "verdict": internal,
                "confidence": 0.5,
                "claim": "x",
                "reasoning": "r",
            })
            self.assertIn(f"Verdict: {display} (confidence 50%)", card)

if __name__ == "__main__":
    unittest.main()
