# HackQuest submission — Subnet Diligence Agent

**Track:** 3 — Build with Subnets
**Repo:** https://github.com/Sobarkemat/subnet-diligence-agent
**Demo video:** `demo/subnet-diligence-demo.mp4` in the repo (48s, English voice narration)
**Pitch deck:** `demo/pitch-deck.pdf` in the repo

## Project name
Subnet Diligence Agent

## Tagline
Live, explainable due diligence on any Bittensor subnet — scored 0–100
from on-chain data, reviewed by inference subnets themselves.

## Overview (paste-ready)
With 140+ subnets competing for stake, judging subnet quality is hard:
emission share, holders, liquidity, deregistration risk and operator
transparency are scattered across explorers, so stakers copy hype instead
of checking fundamentals.

Subnet Diligence Agent fixes that. Enter a netuid and it pulls live
metrics from the free, keyless Taoswap public API, then scores the subnet
0–100 with a transparent 8-component rubric — emission share, market cap,
holders, liquidity, 30-day trend, deregistration safety, active miners,
and identity transparency. Every point is explained with the actual
number behind it; nothing is a black box. It can compare subnets
head-to-head and rank the whole network in one leaderboard call.

For the qualitative layer, the agent routes its review through competing
inference subnets — Chutes (SN64) primary, Targon (SN4) fallback, both
OpenAI-compatible — with automatic failover, so the review itself is
decentralized. LLM output is validated and clamped before use. With no
API key at all, the rubric plus a deterministic local analyzer still run
fully offline: Python 3.10+ stdlib only, zero dependencies, 15 unit tests.

Live example: SN64 Chutes scores 87/100 PROMISING (7.04% emission share,
321,714 TAO market cap, 11,820 holders), SN4 Targon 84, SN1 Apex 70;
the live leaderboard is topped by SN120 Affine at 94.

## How we use Bittensor subnets
- SN64 Chutes and SN4 Targon serve the qualitative AI review (routed,
  failover) — the agent is a real consumer of subnet inference.
- The product itself is subnet due diligence: it helps stakers allocate
  to subnets based on live network data instead of hype.

## Tech
Python 3.10+ stdlib only (http.server UI + CLI), Taoswap public API for
live subnet data, OpenAI-compatible subnet inference endpoints, Pillow +
ffmpeg for the demo render. MIT license.

## Disclosure
Built during the hackathon with AI assistance, reviewed and tested by the
team. New project, no pre-existing code. Scores are a research aid, not
financial advice.

## Run it
```
python3 app.py                 # web UI at localhost:8765
python3 agent.py --netuid 64   # live analysis, JSON out
python3 agent.py --top 10      # leaderboard
python3 -m unittest discover -s tests -v
```
