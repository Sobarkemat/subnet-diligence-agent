# Subnet Diligence Agent

**2026 Bittensor Global Hackathon — Track 3: Build with Subnets**

An AI agent that does due diligence on Bittensor subnets: paste a subnet
description, get a scored verdict (PROMISING / WATCH / HIGH RISK) with
strengths and risks. Inference is routed across subnets — **Chutes (SN64)**
primary, **Targon (SN4)** fallback, both OpenAI-compatible — with a
deterministic local analyzer fallback so it always runs offline.

## Why Bittensor
Subnet quality is hard to judge and centralized review does not scale.
Routing analysis through competing inference subnets makes the review
itself decentralized, cheap, and resilient: if one subnet is down or
expensive, the agent fails over to the next.

## Run
```bash
python3 app.py            # web UI at http://localhost:8765
echo "subnet description" | python3 agent.py   # CLI, JSON out
python3 -m pytest tests/ -q   # or: python3 -c "import tests.test_agent as t; [getattr(t,n)() for n in dir(t) if n.startswith('test_')]"
```

## Subnet inference (optional)
```bash
export CHUTES_API_KEY=...   # SN64, https://llm.chutes.ai/v1
export TARGON_API_KEY=...   # SN4 fallback
```
No key = local analyzer. No other dependencies (Python 3.10+ stdlib).

## Disclosure
Built during the hackathon with AI assistance, reviewed and tested by the
team. New project, no pre-existing code.
