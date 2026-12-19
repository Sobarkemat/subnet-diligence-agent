#!/usr/bin/env python3
"""Render the demo video + pitch deck from LIVE subnet data.

Usage: python3 demo/make_demo.py
Outputs: demo/subnet-diligence-demo.mp4, demo/pitch-deck.pdf
Needs: Pillow + ffmpeg. Slides are drawn programmatically so the numbers
on screen are the real numbers the agent computed at render time.
"""
import os
import subprocess
import sys
import textwrap

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent import analyze_subnet, compare, leaderboard  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = 1280, 720
BG, CARD, LINE = (11, 15, 23), (19, 26, 41), (36, 49, 77)
TXT, DIM, ACC = (232, 238, 252), (147, 164, 196), (91, 140, 255)
GOOD, WARN, BAD = (46, 204, 113), (245, 176, 65), (231, 76, 60)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
HERE = os.path.dirname(os.path.abspath(__file__))


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def slide(title, kicker="SUBNET DILIGENCE AGENT · TRACK 3: BUILD WITH SUBNETS"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=ACC)
    d.text((64, 44), kicker, font=font(19, True), fill=ACC)
    d.text((64, 84), title, font=font(46, True), fill=TXT)
    return img, d


def bullets(d, items, x=64, y=190, size=27, gap=16, width=72, color=TXT):
    for it in items:
        lines = textwrap.wrap(it, width)
        d.ellipse([x, y + 10, x + 12, y + 22], fill=ACC)
        for ln in lines:
            d.text((x + 34, y), ln, font=font(size), fill=color)
            y += size + 8
        y += gap
    return y


def bar(d, x, y, w, frac, color):
    d.rounded_rectangle([x, y, x + w, y + 16], 8, fill=(13, 20, 34))
    if frac > 0:
        d.rounded_rectangle([x, y, x + max(16, int(w * frac)), y + 16], 8, fill=color)


def verdict_color(v):
    return GOOD if v == "PROMISING" else WARN if v == "WATCH" else BAD


def build_slides():
    sn64 = analyze_subnet(64, use_llm=False)
    cmp_rows = compare([64, 4, 1])
    top = leaderboard(5)
    slides = []

    img, d = slide("Which subnets deserve your TAO?")
    d.text((64, 190), "Subnet Diligence Agent", font=font(64, True), fill=TXT)
    bullets(d, [
        "Live due diligence on any of the 140+ Bittensor subnets",
        "Transparent 0-100 score — every point explained, no black box",
        "Qualitative review routed through inference subnets: Chutes SN64, Targon SN4",
        "Zero setup: no API key needed, Python stdlib only",
    ], y=300)
    slides.append(img)

    img, d = slide("The problem")
    bullets(d, [
        "140+ subnets, each asking for stake — quality varies wildly",
        "Emission share, holders, liquidity and deregistration risk are scattered across explorers",
        "Centralized review sites are slow, opaque, and a single point of failure",
        "New stakers copy hype instead of checking fundamentals",
    ], y=210, size=29)
    slides.append(img)

    img, d = slide("How it works")
    boxes = [("1 · LIVE DATA", "Free Taoswap public API:\nemission, market cap, holders,\nvolume, pool depth, identity"),
             ("2 · RUBRIC", "8 components, 100 points.\nLog-scaled, capped trends,\nevery point has a reason"),
             ("3 · SUBNET AI", "Qualitative review routed\nSN64 Chutes -> SN4 Targon,\nautomatic failover")]
    for i, (t, body) in enumerate(boxes):
        x = 64 + i * 400
        d.rounded_rectangle([x, 220, x + 368, 500], 18, fill=CARD, outline=LINE, width=2)
        d.text((x + 28, 252), t, font=font(26, True), fill=ACC)
        for j, ln in enumerate(body.split("\n")):
            d.text((x + 28, 320 + j * 40), ln, font=font(24), fill=TXT)
        if i < 2:
            d.text((x + 372, 340), ">", font=font(40, True), fill=DIM)
    d.text((64, 560), "No key? The rubric + local analyzer still run fully offline.",
           font=font(26), fill=DIM)
    slides.append(img)

    img, d = slide(f"Live: SN64 {sn64['name']} scores {sn64['score']}/100")
    d.text((1010, 160), sn64["verdict"], font=font(34, True),
           fill=verdict_color(sn64["verdict"]))
    y = 190
    for c in sn64["components"]:
        note = c["note"] if len(c["note"]) <= 58 else c["note"][:57] + "…"
        d.text((64, y), f"{c['name']}  —  {note}", font=font(23), fill=TXT)
        bar(d, 64, y + 36, 820, c["points"] / c["max"], ACC)
        d.text((900, y + 28), f"{c['points']}/{c['max']}", font=font(22), fill=DIM)
        y += 62
    slides.append(img)

    img, d = slide("Compare subnets, rank the network")
    y = 200
    d.text((64, y), "Head-to-head (live):", font=font(28, True), fill=ACC)
    y += 56
    for r in cmp_rows:
        d.text((64, y), f"SN{r['netuid']} {r['name']}", font=font(27), fill=TXT)
        bar(d, 460, y + 6, 420, r["score"] / 100, verdict_color(r["verdict"]))
        d.text((910, y), f"{r['score']}  {r['verdict']}", font=font(26, True),
               fill=verdict_color(r["verdict"]))
        y += 52
    y += 24
    d.text((64, y), "Top of the live leaderboard (all subnets scored):",
           font=font(28, True), fill=ACC)
    y += 56
    for r in top:
        d.text((64, y), f"SN{r['netuid']} {r['name']} — {r['score']} ({r['verdict']}), "
                        f"emission {r['emission_percent']:.2f}%",
               font=font(25), fill=TXT)
        y += 44
    slides.append(img)

    img, d = slide("The rubric (100 points, all explained)")
    rows = [("Emission share", 20, "the network's own vote on value"),
            ("Market cap", 15, "capital committed by stakers"),
            ("Holders", 15, "breadth of ownership"),
            ("Liquidity", 15, "pool depth + 24h turnover"),
            ("30d price trend", 10, "capped, so hype cannot dominate"),
            ("Deregistration safety", 10, "will the slot still exist?"),
            ("Active miners", 5, "real supply-side participation"),
            ("Identity transparency", 10, "can you check who runs it?")]
    y = 185
    for name, pts, note in rows:
        d.text((64, y), name, font=font(26, True), fill=TXT)
        d.text((520, y), f"{pts} pts", font=font(26), fill=ACC)
        d.text((650, y), note, font=font(24), fill=DIM)
        y += 56
    slides.append(img)

    img, d = slide("Run it in 10 seconds")
    bullets(d, [
        "python3 app.py            ->  web UI at localhost:8765",
        "python3 agent.py --netuid 64",
        "python3 agent.py --compare 64,4,1",
        "python3 agent.py --top 10",
        "15 unit tests, stdlib only, MIT license",
        "github.com/Sobarkemat/subnet-diligence-agent",
    ], y=205, size=29)
    d.text((64, 640), "Built with AI assistance, disclosed. Research aid, not financial advice.",
           font=font(22), fill=DIM)
    slides.append(img)
    return slides


def main():
    slides = build_slides()
    frames = []
    for i, img in enumerate(slides):
        p = os.path.join(HERE, f"slide-{i + 1}.png")
        img.save(p)
        frames.append(p)
    slides[0].save(os.path.join(HERE, "pitch-deck.pdf"), save_all=True,
                   append_images=slides[1:], resolution=150.0)
    # 6s per slide, 30fps, gentle fade via xfade chain is overkill: concat.
    lst = os.path.join(HERE, "frames.txt")
    with open(lst, "w") as f:
        for p in frames:
            f.write(f"file '{p}'\nduration 6\n")
        f.write(f"file '{frames[-1]}'\n")
    out = os.path.join(HERE, "subnet-diligence-demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
                    "-preset", "medium", "-crf", "20", "-movflags", "+faststart",
                    out], check=True, capture_output=True)
    print(out, os.path.getsize(out), "bytes,", len(frames), "slides")


if __name__ == "__main__":
    main()
