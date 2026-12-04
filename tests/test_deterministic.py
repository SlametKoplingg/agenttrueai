"""Unit tests for trueagent deterministic layer — no external network.

Run: ./venv/bin/python -m unittest discover -s tests -v
"""

import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from trueagent.orchestrate import _pick_quotes
from trueagent.publisher import approval_callback_factory, save_verdict_impl
from trueagent.schemas import Fact, Verdict, validate_evidence_urls
from trueagent.tools import (
    _SearchParser,
    _TitleTextParser,
    fetch_url_impl,
    search_web_impl,
)

PAGE_HTML = """<html><head><title>Contoh Halaman</title>
<script>var x = 1;</script><style>.a{color:red}</style></head>
<body><h1>Judul</h1><p>Air mendidih pada suhu 100 derajat Celsius pada tekanan 1 atmosfer. Fakta sederhana.</p></body></html>"""

DDG_HTML = """
<html><body><table>
<tr><td><a class="result-link" href="https://id.wikipedia.org/wiki/Air">Air - Wikipedia</a></td></tr>
<tr><td class="result-snippet">Air adalah senyawa kimia.</td></tr>
<tr><td><a class="result-link" href="https://example.com/air">Air contoh</a></td></tr>
<tr><td class="result-snippet">Contoh tentang air.</td></tr>
<tr><td><a href="https://duckduckgo.com/?q=air">more results</a></td></tr>
</table></body></html>
"""


DDG_HTML_ENDPOINT = """
<html><body>
<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fid.wikipedia.org%2Fwiki%2FAir&amp;rut=x">Air - Wikipedia</a>
<a class="result__snippet" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fid.wikipedia.org%2Fwiki%2FAir&amp;rut=x">Air adalah senyawa kimia.</a>
<a rel="nofollow" class="result__a" href="https://example.com/b">Contoh B</a>
<a class="result__snippet" href="https://example.com/b">Contoh tentang air.</a>
</body></html>
"""


class TestParsers(unittest.TestCase):
    def test_title_text_parser_strips_script_style(self):
        p = _TitleTextParser()
        p.feed(PAGE_HTML)
        self.assertEqual(" ".join(p.title_parts), "Contoh Halaman")
        text = " ".join(p.text_parts)
        self.assertNotIn("var x = 1", text)
        self.assertNotIn("color:red", text)
        self.assertIn("Air mendidih pada suhu 100 derajat", text)

    def test_title_text_parser_prefers_main_and_skips_nav(self):
        html = """<html><head><title>T</title></head><body>
        <nav>Menu utama Beranda Cari</nav>
        <header>Logo situs</header>
        <main><article><p>Air mendidih pada suhu 100 derajat.</p></article></main>
        <footer>Copyright 2026</footer></body></html>"""
        p = _TitleTextParser()
        p.feed(html)
        text = p.body_text()
        self.assertIn("Air mendidih pada suhu 100 derajat", text)
        self.assertNotIn("Menu utama", text)
        self.assertNotIn("Copyright", text)
        p = _SearchParser()
        p.feed(DDG_HTML)
        results = [r for r in p.results if r["is_result_link"]]
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["url"], "https://id.wikipedia.org/wiki/Air")
        self.assertEqual(results[0]["snippet"], "Air adalah senyawa kimia.")
        self.assertEqual(results[1]["snippet"], "Contoh tentang air.")

    def test_search_parser_html_endpoint(self):
        p = _SearchParser()
        p.feed(DDG_HTML_ENDPOINT)
        results = [r for r in p.results if r["is_result_link"]]
        self.assertEqual(len(results), 2)
        self.assertEqual(
            results[0]["url"],
            "//duckduckgo.com/l/?uddg=https%3A%2F%2Fid.wikipedia.org%2Fwiki%2FAir&rut=x",
        )
        self.assertEqual(results[0]["snippet"], "Air adalah senyawa kimia.")
        self.assertEqual(results[1]["snippet"], "Contoh tentang air.")

    def test_unwrap_ddg_redirect(self):
        from trueagent.tools import _unwrap_ddg_url

        self.assertEqual(
            _unwrap_ddg_url(
                "//duckduckgo.com/l/?uddg=https%3A%2F%2Fid.wikipedia.org%2Fwiki%2FAir&rut=abc"
            ),
            "https://id.wikipedia.org/wiki/Air",
        )
        self.assertEqual(
            _unwrap_ddg_url("https://example.com/a"),
            "https://example.com/a",
        )


class TestGuard(unittest.TestCase):
    def test_drops_unfetched_evidence_and_downgrades(self):
        v = Verdict(
            claim="X",
            verdict="TERBUKTI",
            confidence=0.9,
            evidence=[
                {"quote": "a", "url": "https://real.example/a"},
                {"quote": "b", "url": "https://invented.example/b"},
            ],
            reasoning="r",
        )
        fixed = validate_evidence_urls(v, {"https://real.example/a"})
        self.assertEqual(len(fixed.evidence), 1)
        self.assertEqual(fixed.verdict, "TERBUKTI")  # one real evidence remains

    def test_empty_evidence_downgrades_terbukti(self):
        v = Verdict(
            claim="X",
            verdict="SALAH",
            confidence=0.95,
            evidence=[{"quote": "b", "url": "https://invented.example/b"}],
            reasoning="r",
        )
        fixed = validate_evidence_urls(v, set())
        self.assertEqual(fixed.verdict, "TIDAK TERBUKTI")
        self.assertLessEqual(fixed.confidence, 0.5)
        self.assertEqual(fixed.evidence, [])

    def test_diragukan_keeps_verdict_with_no_evidence(self):
        v = Verdict(
            claim="X", verdict="DIRAGUKAN", confidence=0.4, evidence=[], reasoning="r"
        )
        fixed = validate_evidence_urls(v, set())
        self.assertEqual(fixed.verdict, "DIRAGUKAN")


class TestPickQuotes(unittest.TestCase):
    def test_picks_keyword_sentences(self):
        text = (
            "Langit berwarna biru hari ini. "
            "Air mendidih pada suhu 100 derajat Celsius pada tekanan 1 atmosfer. "
            "Kucing tidur di atas sofa."
        )
        quotes = _pick_quotes(text, "pada suhu berapa air mendidih?")
        self.assertTrue(any("100 derajat" in q for q in quotes))

    def test_skips_table_junk_and_nav_runons(self):
        text = (
            "Suhu - Wikipedia bahasa Indonesia ensiklopedia bebas Lompat ke isi Menu utama Menu utama pindah ke bilah sisi sembunyikan. "
            "Kelvin 186 K 227 K 268 K [ 4 ] Celsius −87 °C −46 °C −5 °C Magnitudo semu +1,8 hingga −2,91 [ 5 ] Di. "
            "Air mendidih pada suhu 100 derajat Celsius pada tekanan 1 atmosfer."
        )
        quotes = _pick_quotes(
            text, "Air mendidih pada suhu 100 derajat Celsius pada tekanan 1 atmosfer"
        )
        self.assertTrue(any("100 derajat" in q for q in quotes))
        self.assertFalse(any("Kelvin 186" in q for q in quotes))
        self.assertFalse(any("Menu utama" in q for q in quotes))


class TestPublisher(unittest.TestCase):
    def test_save_writes_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            verdict = Verdict(
                claim="X",
                verdict="TERBUKTI",
                confidence=0.8,
                evidence=[{"quote": "q", "url": "https://real.example/a"}],
                reasoning="r",
            )
            out = save_verdict_impl(
                "run1",
                verdict.model_dump_json(),
                json.dumps([{"quote": "q", "url": "https://real.example/a"}]),
                tmp,
            )
            self.assertTrue(os.path.exists(out["facts_path"]))
            self.assertTrue(os.path.exists(out["verdict_path"]))
            with open(out["verdict_path"], encoding="utf-8") as f:
                self.assertIn("# Verdict: TERBUKTI", f.read())

    def test_approval_callback_auto_and_manual(self):
        self.assertTrue(approval_callback_factory(True)("save_verdict", {}, "id1"))
        with mock.patch("builtins.input", return_value="n"):
            self.assertFalse(
                approval_callback_factory(False)("save_verdict", {}, "id2")
            )
        with mock.patch("builtins.input", return_value="y"):
            self.assertTrue(
                approval_callback_factory(False)("save_verdict", {}, "id3")
            )


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class TestFetchLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_fetch_url_impl_local(self):
        page = fetch_url_impl(f"http://127.0.0.1:{self.port}/page")
        self.assertEqual(page["status"], 200)
        self.assertEqual(page["title"], "Contoh Halaman")
        self.assertIn("Air mendidih pada suhu 100 derajat", page["text"])


if __name__ == "__main__":
    unittest.main()
