"""Offline checks: note builder logic and the shape/sanity of generated data.

Run: python -m unittest discover tests
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_data as fd  # noqa: E402


def tok(name, native=True, sector="Compute", mcap=50e6, c7=1.0, cov=0.01):
    return {"name": name, "native": native, "sector": sector, "market_cap": mcap,
            "change_7d": c7, "liq_to_mcap": cov}


class NoteTests(unittest.TestCase):
    def test_bridged_tokens_never_reach_the_note(self):
        lines = fd.build_note([tok("A", c7=5), tok("Bridged", native=False, c7=90)], 20.0, None)
        self.assertNotIn("Bridged", " ".join(lines))

    def test_share_change_direction(self):
        self.assertIn("up 2.0 pts", fd.build_note([tok("A")], 22.0, 20.0)[0])
        self.assertIn("down 1.5 pts", fd.build_note([tok("A")], 18.5, 20.0)[0])

    def test_thin_liquidity_flag(self):
        lines = fd.build_note([tok("Thin", cov=0.001), tok("Deep", cov=0.05)], 20.0, None)
        joined = " ".join(lines)
        self.assertIn("Thin", joined)
        self.assertNotIn("Deep,", joined)

    def test_exit_risk_needs_both_concentration_and_thin_liquidity(self):
        a = tok("Risky", cov=0.001); a["top10_pct"] = 70.0
        b = tok("Spread", cov=0.001); b["top10_pct"] = 20.0
        joined = " ".join(fd.build_note([a, b], 20.0, None))
        self.assertIn("Risky (top 10 hold 70%)", joined)
        self.assertNotIn("Spread (top", joined)

    def test_pct(self):
        self.assertEqual(fd.pct(110, 100), 10.0)
        self.assertIsNone(fd.pct(1, 0))


class RobustnessTests(unittest.TestCase):
    def test_sanity_check_blocks_broken_runs(self):
        good = [{"native": True, "market_cap": 1e6, "liquidity_usd": 1e4} for _ in range(12)]
        self.assertEqual(fd.sanity_check([{}] * 200, good, 19.0), [])
        self.assertTrue(fd.sanity_check([{}] * 10, good, 19.0))          # API returned almost nothing
        self.assertTrue(fd.sanity_check([{}] * 200, good[:3], 19.0))     # lost most Solana tokens
        self.assertTrue(fd.sanity_check([{}] * 200, good, 99.0))         # impossible share
        bad = good + [{"native": True, "market_cap": -5, "liquidity_usd": 0}]
        self.assertTrue(fd.sanity_check([{}] * 200, bad, 19.0))

    def test_liquidity_tolerates_missing_fields(self):
        original = fd.get
        fd.get = lambda *a, **k: {"data": [{"attributes": {}}, {"attributes": {"reserve_in_usd": "100", "volume_usd": None}},
                                            {"attributes": {"reserve_in_usd": "50"}, "relationships": {"dex": {"data": {"id": "orca"}}}}]}
        try:
            r = fd.solana_liquidity("x")
        finally:
            fd.get = original
        self.assertEqual(r["liquidity_usd"], 150.0)
        self.assertEqual(r["pools"], 3)

    def test_holders_tolerates_missing_fields(self):
        original = fd.get
        fd.get = lambda *a, **k: {"data": {"attributes": {"holders": None}}}
        try:
            self.assertEqual(fd.holder_stats("x"), {"holders": None, "top10_pct": None})
        finally:
            fd.get = original


class DataTests(unittest.TestCase):
    latest = ROOT / "docs" / "data" / "latest.json"

    @unittest.skipUnless((ROOT / "docs" / "data" / "latest.json").exists(), "run fetch_data.py first")
    def test_generated_data_is_sane(self):
        d = json.loads(self.latest.read_text("utf-8"))
        self.assertGreater(d["depin_total_market_cap"], d["solana_depin_market_cap"])
        self.assertTrue(0 < d["solana_share_pct"] < 100)
        native = sum(t["market_cap"] for t in d["tokens"] if t["native"])
        self.assertAlmostEqual(native, d["solana_depin_market_cap"], delta=2)
        for t in d["tokens"]:
            self.assertEqual(len(t["mint"]) >= 32, True, t["id"])
            if t["liq_to_mcap"] is not None and t["liquidity_usd"]:
                self.assertAlmostEqual(t["liq_to_mcap"], t["liquidity_usd"] / t["market_cap"], places=4)

    def test_no_secrets_in_repo(self):
        bad = []
        for p in ROOT.rglob("*"):
            if p.is_file() and p.suffix in {".py", ".js", ".html", ".json", ".md", ".yml"} and ".git" not in p.parts:
                text = p.read_text("utf-8", errors="ignore")
                if "CG-" in text and "your_" not in text:
                    bad.append(str(p))
        self.assertEqual(bad, [], "possible CoinGecko key committed")


if __name__ == "__main__":
    unittest.main()
