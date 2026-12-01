"""Build language_matrix.svg from the real language stats of a GitHub user.

Uses only the Python standard library, so no install step is needed.
Environment variables (set automatically by GitHub Actions):
  GITHUB_REPOSITORY_OWNER  the user whose repos are counted
  GITHUB_TOKEN             token used to call the GitHub API
"""
import json
import os
import urllib.request

API = "https://api.github.com"
OUT = "language_matrix.svg"
TOP_N = 6
R, SW = 92, 20          # ring radius and stroke width (same geometry as the design)
CX, CY = 160, 190
W, H = 600, 340
FONT = "Consolas, 'SFMono-Regular', Menlo, monospace"

# Fixed colours so a language keeps its colour from run to run
PALETTE = {
    "Python": "#B56CFF", "R": "#7C83FF", "JavaScript": "#63E6FF",
    "Go": "#34D399", "Ruby": "#F472B6", "HTML": "#FBBF24",
    "TypeScript": "#3B82F6", "Shell": "#A3E635", "CSS": "#FB923C",
    "Java": "#F87171", "C": "#94A3B8", "C++": "#38BDF8",
}
FALLBACK = ["#E879F9", "#2DD4BF", "#FACC15", "#60A5FA", "#F97316"]


def get(url, token):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "language-matrix",
    })
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode("utf-8"))


def fetch_totals(owner, token):
    """Sum the bytes of every non-fork repo of the owner, per language."""
    totals, page = {}, 1
    while True:
        repos = get(f"{API}/users/{owner}/repos?type=owner&per_page=100&page={page}", token)
        if not repos:
            break
        for repo in repos:
            if repo.get("fork"):
                continue
            langs = get(f"{API}/repos/{repo['full_name']}/languages", token)
            for lang, nbytes in langs.items():
                totals[lang] = totals.get(lang, 0) + nbytes
        page += 1
    return totals


def build_svg(totals):
    top = sorted(totals.items(), key=lambda kv: -kv[1])[:TOP_N]
    shown = sum(n for _, n in top)
    if shown == 0:
        raise SystemExit("No language data found")

    # Percentages among the shown languages, so the donut is a full circle
    rows = []
    fallback_i = 0
    for name, nbytes in top:
        if name in PALETTE:
            color = PALETTE[name]
        else:
            color = FALLBACK[fallback_i % len(FALLBACK)]
            fallback_i += 1
        rows.append((name, nbytes / shown, color))

    circ = 2 * 3.141592653589793 * R
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs>',
        '<radialGradient id="bg" cx="0.3" cy="0.2" r="1"><stop offset="0%" stop-color="#1a0b2e"/>'
        '<stop offset="100%" stop-color="#03000A"/></radialGradient>',
        '<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10"/></filter>',
        '</defs>',
        f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>',
        f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18" fill="none" stroke="#B56CFF" stroke-opacity="0.25"/>',
        f'<text x="28" y="44" fill="#B56CFF" font-family="{FONT}" font-size="15" font-weight="700" letter-spacing="3">LANGUAGE MATRIX</text>',
        f'<text x="28" y="62" fill="#E6D9FF" fill-opacity="0.45" font-family="{FONT}" font-size="11" letter-spacing="1">// usage distribution</text>',
        f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="#7C83FF" stroke-opacity="0.18" stroke-width="{SW+18}" filter="url(#soft)"/>',
        f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="#ffffff" stroke-opacity="0.06" stroke-width="{SW}"/>',
    ]

    cum = 0.0
    for name, frac, color in rows:
        seg = frac * circ
        dash = max(seg - 3, 0)   # small gap between segments
        out.append(
            f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="{color}" stroke-width="{SW}" '
            f'stroke-dasharray="{dash:.2f} {circ:.2f}" stroke-dashoffset="{-cum:.2f}" '
            f'transform="rotate(-90 {CX} {CY})" filter="url(#glow)"/>'
        )
        cum += seg

    out += [
        f'<circle cx="{CX}" cy="{CY}" r="{R-SW/2-8}" fill="none" stroke="#B56CFF" stroke-opacity="0.25" stroke-dasharray="2 4"/>',
        f'<text x="{CX}" y="{CY+4}" text-anchor="middle" fill="#E6D9FF" font-family="{FONT}" font-size="26" font-weight="700">{len(rows)}</text>',
        f'<text x="{CX}" y="{CY+22}" text-anchor="middle" fill="#B56CFF" font-family="{FONT}" font-size="10" letter-spacing="2">LANGS</text>',
    ]

    LX, LY, STEP, BAR = 318, 118, 34, 170
    for i, (name, frac, color) in enumerate(rows):
        y = LY + i * STEP
        pct = round(frac * 100)
        out += [
            f'<circle cx="{LX+5}" cy="{y-4}" r="4.5" fill="{color}" filter="url(#glow)"/>',
            f'<text x="{LX+18}" y="{y}" fill="#E6D9FF" font-family="{FONT}" font-size="13">{name}</text>',
            f'<text x="{LX+BAR+4}" y="{y}" text-anchor="end" fill="{color}" font-family="{FONT}" font-size="13" font-weight="700">{pct}%</text>',
            f'<rect x="{LX}" y="{y+8}" width="{BAR}" height="4" rx="2" fill="#ffffff" fill-opacity="0.06"/>',
            f'<rect x="{LX}" y="{y+8}" width="{BAR*frac:.2f}" height="4" rx="2" fill="{color}"/>',
        ]
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "celes26protein-lab")
    token = os.environ.get("GITHUB_TOKEN", "")
    totals = fetch_totals(owner, token)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build_svg(totals))
    print(f"wrote {OUT} from {len(totals)} languages")


if __name__ == "__main__":
    main()
