# Subnet Diligence Agent

**2026 Bittensor Global Hackathon — Track 3: Build with Subnets**

Due diligence on any Bittensor subnet, from **live on-chain data**, with a
transparent 0–100 score where every point is explained. Qualitative review
is routed through competing inference subnets — **Chutes (SN64)** primary,
**Targon (SN4)** fallback — with automatic failover. No API key is required:
the quantitative rubric and a local analyzer run fully offline, so anyone
can judge it in ten seconds.

![Live SN64 analysis](demo/slide-4.png)

## Why

140+ subnets compete for stake and emission, and quality varies wildly.
The signals that matter — emission share, holders, liquidity,
deregistration risk, operator transparency — are scattered across
explorers, so stakers copy hype instead of checking fundamentals.
Centralized review sites don't scale and are a single point of failure.
This agent makes subnet review itself decentralized: live chain data in,
explainable score out, AI review served by the subnets being reviewed.

## What it does

- **Analyze one subnet** by netuid: live metrics + component breakdown +
  strengths/risks with the actual numbers.
- **Compare** subnets head-to-head, ranked.
- **Leaderboard**: score every live subnet in one call and rank the network.
- **Free-text review**: paste any subnet description for a qualitative
  verdict (routed through SN64 → SN4 when keys are configured, local
  signal analyzer otherwise).

Example (live, 19 Dec 2026): SN64 Chutes scores **87/100 PROMISING**
(7.04% emission share, 321,714 TAO market cap, 11,820 holders);
SN4 Targon 84, SN1 Apex 70. Top of the live leaderboard: SN120 Affine (94).

## Run

Python 3.10+, **stdlib only** — no dependencies, no build step.

```bash
python3 app.py                       # web UI -> http://localhost:8765
python3 agent.py --netuid 64         # one live subnet, JSON out
python3 agent.py --compare 64,4,1    # ranked comparison
python3 agent.py --top 10            # leaderboard across all subnets
echo "subnet description" | python3 agent.py   # free-text review
python3 -m unittest discover -s tests -v       # 15 tests, no network
```

## How it works

```
Taoswap public API (free, keyless)          Chutes SN64 ──failover──> Targon SN4
  emission · mcap · holders · volume              │  qualitative review (optional)
  pool depth · trend · dereg risk · identity      ▼
        │                                   validated JSON verdict
        ▼                                          │
  8-component rubric (100 pts)  ──────────►  merged report: score,
  every point explained                       strengths, risks, metrics
```

### The rubric

| Component | Points | Why |
|---|---|---|
| Emission share | 20 | the network's own vote on where value is produced |
| Market cap | 15 | capital committed by stakers |
| Holders | 15 | breadth of ownership, harder to fake than price |
| Liquidity | 15 | pool depth + 24h turnover — can you exit? |
| 30d price trend | 10 | capped, so hype cannot dominate the score |
| Deregistration safety | 10 | will this slot still exist next quarter? |
| Active miners | 5 | real supply-side participation |
| Identity transparency | 10 | can a reviewer check who runs it? (GitHub, site, docs) |

Scales are logarithmic where the metric spans orders of magnitude.
Verdicts: **PROMISING** ≥ 70, **WATCH** 45–69, **HIGH RISK** < 45.
LLM output is never trusted raw: scores are clamped, verdicts whitelisted,
lists capped — and the rubric score stands on its own without any LLM.

### Data source

Live metrics come from the free, keyless
[Taoswap public API](https://docs.taoswap.org/developers/api-quickstart/)
(`https://api.taoswap.org/v2/subnets/`), cached 5 minutes, one list call
for the leaderboard as the API requests. No account, no key, no payment.

### Subnet inference (optional)

```bash
export CHUTES_API_KEY=...   # SN64, https://llm.chutes.ai/v1
export TARGON_API_KEY=...   # SN4 fallback, https://api.targon.com/v1
```

With a key, the qualitative review is served by that inference subnet and
fails over to the next on any error. Without one, everything still works.

## Demo & pitch

- `demo/subnet-diligence-demo.mp4` — 48-second walkthrough rendered from
  live data (`demo/make_demo.py` regenerates it with fresh numbers).
- `demo/pitch-deck.pdf` — the same slides as a deck.
- `SUBMISSION.md` — HackQuest submission text.

## Disclosure & limits

Built during the hackathon with AI assistance, reviewed and tested by the
team; new project, no pre-existing code. Scores are a research aid based
on public metrics — **not financial advice**. The rubric rewards size and
transparency, which correlates with, but does not guarantee, subnet
quality; small new subnets score low by construction and deserve a manual
look. MIT license.
