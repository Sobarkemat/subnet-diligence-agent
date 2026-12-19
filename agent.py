#!/usr/bin/env python3
"""Subnet Diligence Agent — Track 3 Build with Subnets prototype.

Multi-subnet routing: Chutes (SN64) primary, Targon (SN4) fallback,
both OpenAI-compatible. Without API keys it runs a deterministic local
analyzer so the prototype always works offline for judging/demo.
AI disclosure: built with AI assistance, reviewed by the team.
"""
import json, os, re, urllib.request

PROVIDERS = [
    {"name": "Chutes SN64", "base": os.getenv("CHUTES_BASE", "https://llm.chutes.ai/v1"),
     "key_env": "CHUTES_API_KEY", "model": os.getenv("CHUTES_MODEL", "deepseek-ai/DeepSeek-V3-0324")},
    {"name": "Targon SN4", "base": os.getenv("TARGON_BASE", "https://api.targon.com/v1"),
     "key_env": "TARGON_API_KEY", "model": os.getenv("TARGON_MODEL", "deepseek-ai/DeepSeek-V3-0324")},
]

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

def local_analyze(text: str) -> dict:
    t = text.lower()
    risks = [k for k, p in RISK_SIGNALS.items() if re.search(p, t)]
    strengths = [k for k, p in STRENGTH_SIGNALS.items() if re.search(p, t)]
    score = max(0, min(100, 55 + 9 * len(strengths) - 11 * len(risks)))
    verdict = "PROMISING" if score >= 70 else "WATCH" if score >= 45 else "HIGH RISK"
    return {"score": score, "verdict": verdict, "strengths": strengths,
            "risks": risks, "provider": "local-analyzer (no subnet key configured)"}

def subnet_analyze(text: str) -> dict | None:
    prompt = ("You are a Bittensor subnet due-diligence analyst. Return ONLY JSON "
              '{"score":0-100,"verdict":"PROMISING|WATCH|HIGH RISK",'
              '"strengths":[...],"risks":[...]} for this subnet description:\n' + text[:6000])
    for p in PROVIDERS:
        key = os.getenv(p["key_env"])
        if not key:
            continue
        body = json.dumps({"model": p["model"], "temperature": 0.1,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(p["base"] + "/chat/completions", data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                content = json.load(r)["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", content, re.S)
            out = json.loads(m.group(0))
            out["provider"] = p["name"]
            return out
        except Exception:
            continue  # route to next subnet
    return None

def analyze(text: str) -> dict:
    if not text or not text.strip():
        raise ValueError("empty subnet description")
    return subnet_analyze(text) or local_analyze(text)

if __name__ == "__main__":
    import sys
    print(json.dumps(analyze(sys.stdin.read()), indent=2))
