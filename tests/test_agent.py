import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent import analyze, local_analyze

def test_strong_subnet_scores_high():
    r = local_analyze("Open source inference subnet, paying customers, revenue, "
                      "anti-gaming attestation, latency benchmark and uptime SLA. github.com/x/y")
    assert r["score"] >= 70 and r["verdict"] == "PROMISING"

def test_risky_subnet_scores_low():
    r = local_analyze("Centralized single operator, admin key, no validator, "
                      "emissions only, copy weights, sybil fake miners, no revenue")
    assert r["score"] < 45 and r["verdict"] == "HIGH RISK" and len(r["risks"]) >= 4

def test_empty_rejected():
    try:
        analyze("   "); assert False
    except ValueError:
        pass

def test_analyze_offline_fallback():
    r = analyze("A subnet with external demand and measurable accuracy.")
    assert 0 <= r["score"] <= 100 and r["provider"]
