"""Generates the animated SVGs used in README.md.

Edit the text below and run:  python assets/generate.py
SVG animations (SMIL) play inside GitHub READMEs; scripts do not.
"""
import json
import os
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).parent
README = OUT.parent / "README.md"
USER = "Shiv-D-Coder"
FEED = f"https://medium.com/feed/@{USER}"


# ---------------------------------------------------------------- live data
def fetch(url):
    headers = {"User-Agent": "profile-readme-generator"}
    if "api.github.com" in url and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return r.read().decode("utf-8")


def medium_posts(limit=5):
    """[(title, link)] newest first; [] if Medium is unreachable."""
    try:
        xml = fetch(FEED)
    except Exception as e:
        print("medium feed unavailable:", e)
        return []
    posts = []
    for item in re.findall(r"<item>(.*?)</item>", xml, re.S)[:limit]:
        title = re.search(r"<title><!\[CDATA\[(.*?)\]\]>", item, re.S)
        link = re.search(r"<link>(.*?)</link>", item)
        if title and link:
            posts.append((title.group(1).strip(), link.group(1).split("?")[0]))
    return posts


def github_stats():
    """(repos, stars, followers) as strings; '-' where unavailable."""
    try:
        user = json.loads(fetch(f"https://api.github.com/users/{USER}"))
        repos = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner"))
        stars = sum(r["stargazers_count"] for r in repos if not r["fork"])
        return str(user["public_repos"]), str(stars), str(user["followers"])
    except Exception as e:
        print("github api unavailable:", e)
        return "-", "-", "-"


def update_readme_posts(posts):
    if not posts:
        return
    lines = "\n".join(f"- [{t}]({l})" for t, l in posts)
    text = README.read_text(encoding="utf-8")
    new = re.sub(r"(<!-- BLOG-POST-LIST:START -->\n).*?(\n<!-- BLOG-POST-LIST:END -->)",
                 lambda m: m.group(1) + lines + m.group(2), text, flags=re.S)
    README.write_text(new, encoding="utf-8", newline="\n")


def clip(s, n=68):
    return s if len(s) <= n else s[: n - 3].rstrip() + "..."

# Palette
BG, PANEL, BORDER = "#0d1117", "#161b22", "#30363d"
TEXT, MUTED = "#c9d1d9", "#8b949e"
CYAN, VIOLET, GREEN, AMBER = "#36bcf7", "#a78bfa", "#3fb950", "#f2cc60"
MONO = "SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace"
SANS = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"


# ---------------------------------------------------------------- terminal
PROMPT = "shiv@neural-lab:~$ "
CYCLE = 28.0          # seconds per loop
TYPE_SPEED = 0.045    # seconds per typed character
CHAR_W = 9.0          # approx monospace glyph width at 15px


def kt(t):
    return round(min(max(t / CYCLE, 0), 1), 4)


def show_at(t):
    """Opacity animation: hidden until t, visible until the loop resets."""
    a = kt(t)
    return (f'<animate attributeName="opacity" values="0;0;1;1;0" '
            f'keyTimes="0;{a};{min(a + 0.002, 0.95)};0.97;1" dur="{CYCLE}s" repeatCount="indefinite"/>')


def grow(attr, start, end, full, t0, t1):
    a, b = kt(t0), kt(t1)
    return (f'<animate attributeName="{attr}" values="{start};{start};{full};{full};{end}" '
            f'keyTimes="0;{a};{b};0.97;1" dur="{CYCLE}s" repeatCount="indefinite"/>')


def terminal(posts, stats):
    repos, stars, followers = stats
    latest = clip(posts[0][0]) if posts else "see medium.com/@Shiv-D-Coder"
    # (kind, text, colour) ; kind: cmd | out | bar
    script = [
        ("cmd", "whoami", None),
        ("out", "Shiv Patel  //  Applied AI Engineer", CYAN),
        ("cmd", "cat focus.txt", None),
        ("out", "Agentic AI | Multimodal RAG | LLM Inference | Fine-tuning | EvalOps", VIOLET),
        ("cmd", "python finetune.py --base llama-3-8b --method lora", None),
        ("bar", ("epoch 1/3", "loss 0.842", 0.45), None),
        ("bar", ("epoch 2/3", "loss 0.317", 0.75), None),
        ("bar", ("epoch 3/3", "loss 0.051  converged", 1.0), None),
        ("cmd", 'ask "what are you building?"', None),
        ("out", "> Production agentic systems, multimodal RAG and self-hosted", GREEN),
        ("out", "  LLM inference that is fast, safe and observable.", GREEN),
        ("cmd", "gh profile --stats", None),
        ("out", f"repos {repos}   |   stars {stars}   |   followers {followers}", CYAN),
        ("cmd", "medium --latest", None),
        ("out", f'"{latest}"', VIOLET),
    ]
    W, LH, TOP, LEFT = 880, 28, 70, 28
    H = TOP + LH * (len(script) + 1) + 12
    body, t, y = [], 0.6, TOP
    for kind, text, colour in script:
        if kind == "cmd":
            n = len(text)
            cid = f"c{y}"
            body.append(
                f'<g opacity="0">{show_at(t)}'
                f'<text x="{LEFT}" y="{y}" fill="{GREEN}">{escape(PROMPT)}</text></g>'
                f'<clipPath id="{cid}"><rect x="{LEFT + len(PROMPT) * CHAR_W}" y="{y - 18}" height="24" width="0">'
                f'{grow("width", 0, 0, n * CHAR_W + 4, t + 0.3, t + 0.3 + n * TYPE_SPEED)}</rect></clipPath>'
                f'<text x="{LEFT + len(PROMPT) * CHAR_W}" y="{y}" fill="{TEXT}" clip-path="url(#{cid})">{escape(text)}</text>')
            t += 0.3 + n * TYPE_SPEED + 0.35
        elif kind == "out":
            body.append(f'<g opacity="0">{show_at(t)}<text x="{LEFT}" y="{y}" fill="{colour}">{escape(text)}</text></g>')
            t += 0.25
        elif kind == "bar":
            label, loss, frac = text
            bx, bw = LEFT + 110, 300
            body.append(
                f'<g opacity="0">{show_at(t)}'
                f'<text x="{LEFT}" y="{y}" fill="{MUTED}">{label}</text>'
                f'<rect x="{bx}" y="{y - 13}" width="{bw}" height="14" rx="3" fill="{PANEL}" stroke="{BORDER}"/>'
                f'<rect x="{bx}" y="{y - 13}" width="0" height="14" rx="3" fill="url(#barGrad)">'
                f'{grow("width", 0, 0, bw * frac, t, t + 1.1)}</rect>'
                f'<g opacity="0">{show_at(t + 1.1)}<text x="{bx + bw + 20}" y="{y}" fill="{AMBER}">{loss}</text></g></g>')
            t += 1.3
        y += LH
    # final prompt with blinking cursor
    cx = LEFT + len(PROMPT) * CHAR_W + 2
    body.append(
        f'<g opacity="0">{show_at(t)}<text x="{LEFT}" y="{y}" fill="{GREEN}">{escape(PROMPT)}</text>'
        f'<rect x="{cx}" y="{y - 15}" width="9" height="18" fill="{CYAN}">'
        f'<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect></g>')
    assert t < CYCLE * 0.9, f"script too long for the {CYCLE}s loop ({t:.1f}s)"

    dots = "".join(f'<circle cx="{24 + i * 20}" cy="22" r="6" fill="{c}"/>'
                   for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Animated terminal introducing Shiv Patel, AI and ML engineer">
<defs>
  <linearGradient id="barGrad" x1="0" x2="1"><stop offset="0" stop-color="{VIOLET}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{BG}" stroke="url(#edge)" stroke-width="1.5"/>
<path d="M1 13a12 12 0 0 1 12-12h{W - 26}a12 12 0 0 1 12 12v31H1z" fill="{PANEL}"/>
{dots}
<text x="{W / 2}" y="27" text-anchor="middle" fill="{MUTED}" font-family="{MONO}" font-size="13">shiv@neural-lab — zsh</text>
<g font-family="{MONO}" font-size="15" xml:space="preserve">
{chr(10).join(body)}
</g>
</svg>
'''


# ---------------------------------------------------------------- about card
def about():
    W, H = 880, 330
    layers = [[90, 165, 240], [60, 130, 200, 270], [110, 220], [165]]
    xs = [60, 140, 220, 290]
    nodes = [(x, y) for x, col in zip(xs, layers) for y in col]
    edges, pulses = [], []
    k = 0
    for li in range(len(layers) - 1):
        for y1 in layers[li]:
            for y2 in layers[li + 1]:
                x1, x2 = xs[li], xs[li + 1]
                edges.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{BORDER}" stroke-width="1"/>')
                if k % 3 == 0:  # a signal on every third edge, staggered
                    c = CYAN if li % 2 == 0 else VIOLET
                    pulses.append(
                        f'<circle r="3" fill="{c}"><animateMotion dur="1.6s" begin="{(k % 7) * 0.35 + li * 0.5:.2f}s" '
                        f'repeatCount="indefinite" path="M{x1},{y1} L{x2},{y2}"/>'
                        f'<animate attributeName="opacity" values="0;1;1;0" dur="1.6s" begin="{(k % 7) * 0.35 + li * 0.5:.2f}s" repeatCount="indefinite"/></circle>')
                k += 1
    node_svg = "".join(
        f'<circle cx="{x}" cy="{y}" r="9" fill="{PANEL}" stroke="{CYAN if x < 200 else VIOLET}" stroke-width="2">'
        f'<animate attributeName="r" values="8;10;8" dur="2.4s" begin="{i * 0.2:.1f}s" repeatCount="indefinite"/></circle>'
        for i, (x, y) in enumerate(nodes))

    lines = [
        ("Building", "agentic systems with LangGraph, tools and fallbacks"),
        ("Grounding", "LLMs with hybrid, multimodal RAG and knowledge graphs"),
        ("Serving", "open-weight LLMs on GPUs with vLLM and quantization"),
        ("Hardening", "models with evals, red teaming and guardrails"),
    ]
    tx = 360
    rows = []
    for i, (k_, v) in enumerate(lines):
        y = 140 + i * 34
        d = 0.4 + i * 0.35
        rows.append(
            f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{d}s" dur="0.6s" fill="freeze"/>'
            f'<rect x="{tx}" y="{y - 12}" width="4" height="16" rx="2" fill="{CYAN if i % 2 == 0 else VIOLET}"/>'
            f'<text x="{tx + 16}" y="{y + 1}" font-family="{SANS}" font-size="15"><tspan fill="{TEXT}" font-weight="600">{k_}</tspan>'
            f'<tspan fill="{MUTED}"> {escape(v)}</tspan></text></g>')

    chips, cx = [], tx
    for i, label in enumerate(["Agents", "RAG", "LLM Inference", "Fine-tuning", "EvalOps"]):
        w = len(label) * 8.5 + 24
        c = [CYAN, VIOLET, GREEN][i % 3]
        chips.append(
            f'<g><rect x="{cx}" y="282" width="{w}" height="26" rx="13" fill="{c}" fill-opacity="0.12" stroke="{c}">'
            f'<animate attributeName="fill-opacity" values="0.12;0.3;0.12" dur="3s" begin="{i * 0.5}s" repeatCount="indefinite"/></rect>'
            f'<text x="{cx + w / 2}" y="299" text-anchor="middle" fill="{c}" font-family="{MONO}" font-size="13">{label}</text></g>')
        cx += w + 10

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="About Shiv Patel: builds agentic systems, multimodal RAG, LLM inference and evaluation for production">
<defs>
  <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>
  <radialGradient id="glow" cx="0.2" cy="0.5" r="0.5"><stop offset="0" stop-color="{CYAN}" stop-opacity="0.10"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{BG}" stroke="url(#edge)" stroke-width="1.5"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="url(#glow)"/>
{"".join(edges)}
{"".join(pulses)}
{node_svg}
<text x="{tx}" y="56" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{CYAN}">ABOUT ME</text>
<text x="{tx}" y="92" font-family="{SANS}" font-size="23" font-weight="700" fill="{TEXT}">I build AI that works in production.</text>
{"".join(rows)}
{"".join(chips)}
</svg>
'''


if __name__ == "__main__":
    posts, stats = medium_posts(), github_stats()
    (OUT / "terminal.svg").write_text(terminal(posts, stats), encoding="utf-8", newline="\n")
    (OUT / "about.svg").write_text(about(), encoding="utf-8", newline="\n")
    update_readme_posts(posts)
    print(f"wrote terminal.svg, about.svg; {len(posts)} posts, stats {stats}")
