#!/usr/bin/env python3
"""Subnet Diligence Agent — 2026 Bittensor Global Hackathon, Track 3.

What it does
------------
Due diligence on any Bittensor subnet, from live on-chain data:

1. Fetches real subnet metrics from the free, keyless Taoswap public API
   (https://api.taoswap.org/v2/subnets/) — emission share, market cap,
   holders, 24h volume, pool depth, price trend, deregistration risk,
   active miners and the subnet's on-chain identity.
2. Scores the subnet 0-100 with a transparent, component-by-component
   rubric (every point is explained, nothing is a black box).
3. Optionally routes a qualitative review through competing inference
   subnets — Chutes (SN64) primary, Targon (SN4) fallback, both
   OpenAI-compatible — and fails over automatically.
4. Without any API key it still runs fully offline on the quantitative
   rubric + a deterministic text-signal analyzer, so judges can run it
   with zero setup.

AI disclosure: built during the hackathon with AI assistance, reviewed
and tested by the team. Scores are research aids, not financial advice.
"""
import argparse
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request

TAOSWAP_BASE = os.getenv("TAOSWAP_BASE", "https://api.taoswap.org")
USER_AGENT = "subnet-diligence-agent/2.0 (Bittensor hackathon)"

PROVIDERS = [
    {"name": "Chutes SN64", "base": os.getenv("CHUTES_BASE", "https://llm.chutes.ai/v1"),
     "key_env": "CHUTES_API_KEY", "model": os.getenv("CHUTES_MODEL", "deepseek-ai/DeepSeek-V3-0324")},
    {"name": "Targon SN4", "base": os.getenv("TARGON_BASE", "https://api.targon.com/v1"),
     "key_env": "TARGON_API_KEY", "model": os.getenv("TARGON_MODEL", "deepseek-ai/DeepSeek-V3-0324")},
]

# --------------------------------------------------------------------------
# Live subnet data (free public API, no key, no account)
# --------------------------------------------------------------------------
_cache = {}


def _get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def fetch_subnet(netuid, ttl=300):
    """One subnet by netuid from the Taoswap public API (cached 5 min)."""
    netuid = validate_netuid(netuid)
    hit = _cache.get(("subnet", netuid))
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    data = _get_json(f"{TAOSWAP_BASE}/v2/subnets/{netuid}/")
    if not isinstance(data, dict) or data.get("id") != netuid:
        raise ValueError(f"unexpected API response for subnet {netuid}")
    _cache[("subnet", netuid)] = (time.time(), data)
    return data


def fetch_subnets(ttl=300):
    """Every subnet in one call (the API asks clients to read lists whole)."""
    hit = _cache.get(("subnets",))
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    data = _get_json(f"{TAOSWAP_BASE}/v2/subnets/")
    rows = data.get("results") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise ValueError("unexpected API response for subnet list")
    _cache[("subnets",)] = (time.time(), rows)
    return rows


def validate_netuid(netuid):
    try:
        n = int(netuid)
    except (TypeError, ValueError):
        raise ValueError(f"netuid must be an integer, got {netuid!r}")
    if not 0 <= n <= 10000:
        raise ValueError(f"netuid out of range: {n}")
    return n


# --------------------------------------------------------------------------
# Quantitative rubric — transparent, every component explained
# --------------------------------------------------------------------------
def _num(d, key, default=0.0):
    v = d.get(key)
    return float(v) if isinstance(v, (int, float)) and math.isfinite(v) else default


def _log_score(value, lo, hi, points):
    """Log-scale ramp: `lo` -> 0 points, `hi` -> full points."""
    if value <= lo:
        return 0.0
    if value >= hi:
        return float(points)
    return points * (math.log(value / lo) / math.log(hi / lo))


def score_subnet(d):
    """Score one subnet dict (Taoswap shape) -> breakdown with reasons."""
    identity = d.get("identity") or {}
    dereg = d.get("dereg") or {}
    emission = _num(d, "emission_percent")
    mcap = _num(d, "market_cap")              # TAO
    holders = _num(d, "holders_count")
    volume = _num(d, "volume_24h")            # TAO
    pool_tao = _num(d, "root_in_pool")        # TAO depth in the pool
    trend30 = _num(d, "price_evolution_d_30")  # % over 30 days
    miners = _num(d, "active_miners")
    risk_level = str(dereg.get("risk_level") or "unknown").lower()

    components, strengths, risks = [], [], []

    def add(name, pts, max_pts, note):
        components.append({"name": name, "points": round(pts, 1),
                           "max": max_pts, "note": note})

    # Emission share: the network's own vote on where value is produced.
    pts = _log_score(emission, 0.01, 3.0, 20)
    add("Emission share", pts, 20, f"{emission:.3f}% of network emission")
    if emission >= 1:
        strengths.append(f"Top-tier emission share ({emission:.2f}% of the network)")
    elif emission < 0.05:
        risks.append(f"Negligible emission share ({emission:.3f}%) — the network barely rewards it")

    # Market cap: capital committed by stakers.
    pts = _log_score(mcap, 100, 100_000, 15)
    add("Market cap", pts, 15, f"{mcap:,.0f} TAO")
    if mcap >= 50_000:
        strengths.append(f"Large capital base ({mcap:,.0f} TAO market cap)")
    elif mcap < 1_000:
        risks.append(f"Thin capital base ({mcap:,.0f} TAO market cap)")

    # Holders: breadth of ownership, harder to fake than price.
    pts = _log_score(holders, 10, 5_000, 15)
    add("Holders", pts, 15, f"{holders:,.0f} alpha holders")
    if holders >= 2_000:
        strengths.append(f"Broad holder base ({holders:,.0f} holders)")
    elif holders < 100:
        risks.append(f"Concentrated ownership ({holders:,.0f} holders)")

    # Liquidity: pool depth + turnover. Deep pools = exit is possible.
    turnover = volume / mcap if mcap > 0 else 0.0
    pts = _log_score(pool_tao, 10, 50_000, 10) + min(5.0, turnover * 50)
    add("Liquidity", pts, 15,
        f"{pool_tao:,.0f} TAO in pool, 24h turnover {turnover:.1%} of market cap")
    if pool_tao >= 10_000:
        strengths.append(f"Deep liquidity pool ({pool_tao:,.0f} TAO)")
    elif pool_tao < 100:
        risks.append(f"Shallow pool ({pool_tao:,.0f} TAO) — exits would move the price")

    # Trend: 30-day price direction, capped so hype cannot dominate.
    pts = max(0.0, min(10.0, 5 + trend30 / 10))
    add("30d price trend", pts, 10, f"{trend30:+.1f}% over 30 days")
    if trend30 <= -40:
        risks.append(f"Steep 30-day decline ({trend30:+.0f}%)")
    elif trend30 >= 40:
        strengths.append(f"Strong 30-day momentum ({trend30:+.0f}%)")

    # Deregistration risk: will this subnet still exist next quarter?
    pts = {"low": 10, "medium": 5, "high": 0}.get(risk_level, 5)
    if dereg.get("is_immune"):
        pts = 10
    add("Deregistration safety", pts, 10,
        "immune from deregistration" if dereg.get("is_immune")
        else f"deregistration risk: {risk_level} (prune rank {dereg.get('prune_rank', '?')})")
    if risk_level == "high" and not dereg.get("is_immune"):
        risks.append("High deregistration risk — the slot itself may be pruned")

    # Active miners: real supply-side participation.
    pts = _log_score(miners, 1, 200, 5)
    add("Active miners", pts, 5, f"{miners:,.0f} active miners")
    if miners and miners < 5:
        risks.append(f"Very few active miners ({miners:,.0f})")

    # Identity transparency: can a reviewer even check who runs this?
    fields = [identity.get(k) for k in ("name", "url", "github", "description", "discord", "x_id")]
    present = sum(1 for f in fields if f)
    pts = present / len(fields) * 10
    add("Identity transparency", pts, 10,
        f"{present}/{len(fields)} identity fields published"
        + (f" (GitHub: {identity['github']})" if identity.get("github") else " (no GitHub)"))
    if identity.get("github"):
        strengths.append("Open-source code linked on-chain")
    if present <= 1:
        risks.append("Almost no public identity — operator is effectively anonymous")

    score = round(sum(c["points"] for c in components))
    score = max(0, min(100, score))
    verdict = "PROMISING" if score >= 70 else "WATCH" if score >= 45 else "HIGH RISK"
    return {"score": score, "verdict": verdict, "components": components,
            "strengths": strengths, "risks": risks}


# --------------------------------------------------------------------------
# Qualitative text signals (offline, deterministic)
# --------------------------------------------------------------------------
RISK_SIGNALS = {
    "no revenue model": r"no revenue|free forever|no monetization",
    "centralized control": r"centralized|single operator|admin key|upgradeable by team",
    "copycat / weight copying": r"copy(ing)? weights|clone of|fork of subnet",
    "sybil risk": r"sybil|multiple identities|fake miners",
    "no validation": r"no validator|unverified|trust miners",
    "token dependency": r"emissions only|depends on emissions|no external demand",
}
STRENGTH_SIGNALS = {
    "real demand": r"paying customers|revenue|external demand|api customers",
    "anti-gaming": r"anti-gaming|collusion resistant|proof of|attestation|tee",
    "open source": r"open.source|github\.com",
    "measurable commodity": r"latency|accuracy|benchmark|uptime|sla",
}


def local_analyze(text):
    t = (text or "").lower()
    risks = [k for k, p in RISK_SIGNALS.items() if re.search(p, t)]
    strengths = [k for k, p in STRENGTH_SIGNALS.items() if re.search(p, t)]
    score = max(0, min(100, 55 + 9 * len(strengths) - 11 * len(risks)))
    verdict = "PROMISING" if score >= 70 else "WATCH" if score >= 45 else "HIGH RISK"
    return {"score": score, "verdict": verdict, "strengths": strengths,
            "risks": risks, "provider": "local-analyzer (no subnet key configured)"}


# --------------------------------------------------------------------------
# Qualitative review routed through inference subnets (SN64 -> SN4)
# --------------------------------------------------------------------------
def _validate_llm(out):
    """Never trust raw LLM JSON: clamp score, whitelist verdict, cap lists."""
    if not isinstance(out, dict):
        return None
    try:
        score = int(round(float(out["score"])))
    except (KeyError, TypeError, ValueError):
        return None
    verdict = str(out.get("verdict", "")).upper()
    if verdict not in ("PROMISING", "WATCH", "HIGH RISK"):
        verdict = "PROMISING" if score >= 70 else "WATCH" if score >= 45 else "HIGH RISK"
    clean = lambda v: [str(x)[:200] for x in v[:8]] if isinstance(v, list) else []
    return {"score": max(0, min(100, score)), "verdict": verdict,
            "strengths": clean(out.get("strengths")), "risks": clean(out.get("risks"))}


def subnet_analyze(text):
    prompt = ("You are a Bittensor subnet due-diligence analyst. Return ONLY JSON "
              '{"score":0-100,"verdict":"PROMISING|WATCH|HIGH RISK",'
              '"strengths":[...],"risks":[...]} for this subnet:\n' + text[:6000])
    for p in PROVIDERS:
        key = os.getenv(p["key_env"])
        if not key:
            continue
        body = json.dumps({"model": p["model"], "temperature": 0.1,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(
            p["base"] + "/chat/completions", data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {key}", "User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                content = json.load(r)["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", content, re.S)
            out = _validate_llm(json.loads(m.group(0))) if m else None
            if out:
                out["provider"] = p["name"]
                return out
        except Exception:
            continue  # fail over to the next subnet
    return None


# --------------------------------------------------------------------------
# Top-level analysis
# --------------------------------------------------------------------------
def analyze(text):
    """Free-text subnet description -> scored verdict."""
    if not text or not text.strip():
        raise ValueError("empty subnet description")
    return subnet_analyze(text) or local_analyze(text)


def analyze_subnet(netuid, use_llm=True):
    """Live subnet by netuid -> quantitative score + qualitative signals."""
    d = fetch_subnet(netuid)
    identity = d.get("identity") or {}
    result = score_subnet(d)
    description = " ".join(str(identity.get(k) or "") for k in
                           ("name", "description", "url", "github"))
    signals = local_analyze(description) if description.strip() else None
    if signals:
        result["strengths"] += [f"Signal: {s}" for s in signals["strengths"]
                                if s not in ("open source",)]
        result["risks"] += [f"Signal: {r}" for r in signals["risks"]]
    result.update({
        "netuid": d["id"],
        "name": d.get("name") or identity.get("name") or f"SN{d['id']}",
        "description": identity.get("description") or "",
        "github": identity.get("github") or "",
        "url": identity.get("url") or "",
        "metrics": {
            "emission_percent": _num(d, "emission_percent"),
            "market_cap_tao": _num(d, "market_cap"),
            "holders": _num(d, "holders_count"),
            "volume_24h_tao": _num(d, "volume_24h"),
            "pool_tao": _num(d, "root_in_pool"),
            "price_tao": _num(d, "price"),
            "price_trend_30d_pct": _num(d, "price_evolution_d_30"),
            "active_miners": _num(d, "active_miners"),
            "dereg_risk": (d.get("dereg") or {}).get("risk_level"),
        },
        "provider": "quantitative rubric on live Taoswap data",
        "data_source": f"{TAOSWAP_BASE}/v2/subnets/{d['id']}/",
    })
    if use_llm:
        llm = subnet_analyze(json.dumps(
            {"name": result["name"], "description": result["description"],
             "metrics": result["metrics"], "rubric_score": result["score"]}))
        if llm:
            result["llm_review"] = llm
            result["provider"] += f" + qualitative review via {llm['provider']}"
    return result


def compare(netuids):
    """Rank several subnets side by side, best score first."""
    rows = [analyze_subnet(n, use_llm=False) for n in netuids]
    return sorted(rows, key=lambda r: r["score"], reverse=True)


def leaderboard(top=10):
    """Score every live subnet with the rubric and return the top N."""
    rows = []
    for d in fetch_subnets():
        if d.get("id") == 0:
            continue  # root is not a subnet business
        s = score_subnet(d)
        rows.append({"netuid": d["id"], "name": d.get("name") or f"SN{d['id']}",
                     "score": s["score"], "verdict": s["verdict"],
                     "emission_percent": _num(d, "emission_percent"),
                     "market_cap_tao": _num(d, "market_cap")})
    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows[:top]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Subnet Diligence Agent")
    ap.add_argument("--netuid", type=int, help="analyze one live subnet, e.g. 64")
    ap.add_argument("--compare", help="comma-separated netuids, e.g. 64,4,1")
    ap.add_argument("--top", type=int, metavar="N", help="leaderboard of all subnets")
    ap.add_argument("--text", help="analyze a free-text subnet description")
    args = ap.parse_args(argv)
    try:
        if args.netuid is not None:
            out = analyze_subnet(args.netuid)
        elif args.compare:
            out = compare([int(x) for x in args.compare.split(",") if x.strip()])
        elif args.top:
            out = leaderboard(args.top)
        elif args.text:
            out = analyze(args.text)
        else:
            out = analyze(sys.stdin.read())
    except (ValueError, urllib.error.URLError) as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return 1
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
