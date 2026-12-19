"""Tests — run with: python3 -m unittest discover -s tests -v
(also pytest-compatible). No network: API access is mocked."""
import json
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import agent
from agent import (_validate_llm, analyze, analyze_subnet, compare,
                   leaderboard, local_analyze, score_subnet, validate_netuid)


def fixture_subnet(**over):
    d = {
        "id": 64, "name": "Chutes", "emission_percent": 7.04,
        "market_cap": 321_714.0, "holders_count": 11_820,
        "volume_24h": 5_067.0, "root_in_pool": 179_911.0,
        "price": 0.0529, "price_evolution_d_30": -13.8,
        "active_miners": 15,
        "dereg": {"is_immune": False, "risk_level": "low", "prune_rank": 114},
        "identity": {"name": "Chutes", "url": "https://chutes.ai",
                     "github": "https://github.com/chutesai/chutes",
                     "description": "Serverless compute for AI",
                     "discord": "https://discord.gg/chutes", "x_id": "chutes_ai"},
    }
    d.update(over)
    return d


class TestTextAnalyzer(unittest.TestCase):
    def test_strong_subnet_scores_high(self):
        r = local_analyze("Open source inference subnet, paying customers, revenue, "
                          "anti-gaming attestation, latency benchmark and uptime SLA. github.com/x/y")
        self.assertGreaterEqual(r["score"], 70)
        self.assertEqual(r["verdict"], "PROMISING")

    def test_risky_subnet_scores_low(self):
        r = local_analyze("Centralized single operator, admin key, no validator, "
                          "emissions only, copy weights, sybil fake miners, no revenue")
        self.assertLess(r["score"], 45)
        self.assertEqual(r["verdict"], "HIGH RISK")
        self.assertGreaterEqual(len(r["risks"]), 4)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            analyze("   ")

    def test_analyze_offline_fallback(self):
        with patch.dict(os.environ, {}, clear=True):
            r = analyze("A subnet with external demand and measurable accuracy.")
        self.assertTrue(0 <= r["score"] <= 100)
        self.assertTrue(r["provider"])


class TestRubric(unittest.TestCase):
    def test_strong_live_subnet_promising(self):
        r = score_subnet(fixture_subnet())
        self.assertGreaterEqual(r["score"], 70)
        self.assertEqual(r["verdict"], "PROMISING")
        self.assertEqual(sum(c["max"] for c in r["components"]), 100)
        self.assertTrue(any("emission" in s.lower() for s in r["strengths"]))

    def test_weak_subnet_high_risk(self):
        r = score_subnet(fixture_subnet(
            emission_percent=0.001, market_cap=50.0, holders_count=12,
            volume_24h=0.1, root_in_pool=5.0, price_evolution_d_30=-80.0,
            active_miners=2, identity={},
            dereg={"is_immune": False, "risk_level": "high", "prune_rank": 2}))
        self.assertLess(r["score"], 45)
        self.assertEqual(r["verdict"], "HIGH RISK")
        self.assertGreaterEqual(len(r["risks"]), 4)

    def test_score_monotonic_in_emission(self):
        lo = score_subnet(fixture_subnet(emission_percent=0.05))["score"]
        hi = score_subnet(fixture_subnet(emission_percent=3.0))["score"]
        self.assertGreater(hi, lo)

    def test_dereg_risk_penalized_and_immunity_credited(self):
        base = score_subnet(fixture_subnet())["score"]
        risky = score_subnet(fixture_subnet(
            dereg={"is_immune": False, "risk_level": "high", "prune_rank": 1}))["score"]
        immune = score_subnet(fixture_subnet(
            dereg={"is_immune": True, "risk_level": "high", "prune_rank": 1}))["score"]
        self.assertLess(risky, base)
        self.assertEqual(immune, base)

    def test_missing_fields_do_not_crash(self):
        r = score_subnet({"id": 999})
        self.assertTrue(0 <= r["score"] <= 100)
        self.assertEqual(len(r["components"]), 8)


class TestLiveAnalysisMocked(unittest.TestCase):
    def setUp(self):
        agent._cache.clear()

    def test_analyze_subnet_shape(self):
        with patch.object(agent, "_get_json", return_value=fixture_subnet()):
            r = analyze_subnet(64, use_llm=False)
        self.assertEqual(r["netuid"], 64)
        self.assertEqual(r["name"], "Chutes")
        self.assertIn("emission_percent", r["metrics"])
        self.assertIn("taoswap", r["data_source"])

    def test_compare_ranks_best_first(self):
        weak = fixture_subnet(id=999, name="Weak", emission_percent=0.001,
                              market_cap=10.0, holders_count=3, identity={})
        data = {64: fixture_subnet(), 999: weak}
        with patch.object(agent, "_get_json",
                          side_effect=lambda url: data[int(url.rstrip("/").rsplit("/", 1)[1])]):
            rows = compare([999, 64])
        self.assertEqual([r["netuid"] for r in rows], [64, 999])

    def test_leaderboard_skips_root_and_sorts(self):
        rows = [fixture_subnet(id=0, name="root"), fixture_subnet(),
                fixture_subnet(id=4, name="Targon", emission_percent=1.2)]
        with patch.object(agent, "_get_json", return_value={"results": rows}):
            top = leaderboard(2)
        self.assertEqual(len(top), 2)
        self.assertNotIn(0, [r["netuid"] for r in top])
        self.assertGreaterEqual(top[0]["score"], top[1]["score"])

    def test_validate_netuid(self):
        self.assertEqual(validate_netuid("64"), 64)
        for bad in ("abc", -1, 99999, None):
            with self.assertRaises(ValueError):
                validate_netuid(bad)


class TestLlmValidation(unittest.TestCase):
    def test_clamps_and_whitelists(self):
        r = _validate_llm({"score": 250, "verdict": "MOON", "strengths": ["x"] * 20,
                           "risks": "not-a-list"})
        self.assertEqual(r["score"], 100)
        self.assertEqual(r["verdict"], "PROMISING")
        self.assertEqual(len(r["strengths"]), 8)
        self.assertEqual(r["risks"], [])

    def test_garbage_rejected(self):
        self.assertIsNone(_validate_llm({"score": "high"}))
        self.assertIsNone(_validate_llm("nope"))


if __name__ == "__main__":
    unittest.main()
