"""Build stats.svg (repos, stars, followers) for a GitHub user.

Standard library only. Reuses the API helper from language_matrix.py.
Environment variables (set automatically by GitHub Actions):
  GITHUB_REPOSITORY_OWNER  the user to report on
  GITHUB_TOKEN             token used to call the GitHub API
"""
import os

from language_matrix import API, get

OUT = "stats.svg"
W, H = 600, 150
FONT = "Consolas, 'SFMono-Regular', Menlo, monospace"


def fetch_stats(owner, token):
    user = get(f"{API}/users/{owner}", token)
    repos_count, stars, page = 0, 0, 1
    while True:
        repos = get(f"{API}/users/{owner}/repos?type=owner&per_page=100&page={page}", token)
        if not repos:
            break
        for repo in repos:
            if repo.get("fork"):
                continue
            repos_count += 1
            stars += repo.get("stargazers_count", 0)
        page += 1
    return {
        "Repositories": repos_count,
        "Stars": stars,
        "Followers": user.get("followers", 0),
    }


def build_svg(stats):
    items = list(stats.items())
    col_w = (W - 56) / len(items)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs>',
        '<radialGradient id="bg" cx="0.3" cy="0.2" r="1"><stop offset="0%" stop-color="#1a0b2e"/>'
        '<stop offset="100%" stop-color="#03000A"/></radialGradient>',
        '<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '</defs>',
        f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>',
        f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18" fill="none" stroke="#B56CFF" stroke-opacity="0.25"/>',
        f'<text x="28" y="40" fill="#B56CFF" font-family="{FONT}" font-size="15" font-weight="700" letter-spacing="3">GITHUB STATS</text>',
        f'<text x="28" y="58" fill="#E6D9FF" fill-opacity="0.45" font-family="{FONT}" font-size="11" letter-spacing="1">// live from the GitHub API</text>',
    ]
    colors = ["#B56CFF", "#63E6FF", "#34D399"]
    for i, (label, value) in enumerate(items):
        x = 28 + i * col_w
        color = colors[i % len(colors)]
        out += [
            f'<text x="{x:.0f}" y="102" fill="{color}" font-family="{FONT}" font-size="30" font-weight="700" filter="url(#glow)">{value:,}</text>',
            f'<text x="{x:.0f}" y="124" fill="#E6D9FF" fill-opacity="0.7" font-family="{FONT}" font-size="12" letter-spacing="2">{label.upper()}</text>',
        ]
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "celes26protein-lab")
    token = os.environ.get("GITHUB_TOKEN", "")
    stats = fetch_stats(owner, token)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build_svg(stats))
    print(f"wrote {OUT}: {stats}")


if __name__ == "__main__":
    main()
