"""Draw the profile statistics panel from the GitHub API (standard library only).

Usage: GITHUB_TOKEN=... python3 stats.py OUTPUT_DIR
Text is drawn as outlines from glyphs.json, so it looks the same on every device.
"""
import json
import os
import sys
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

USER = "TasnimaSajid"
EXTRA_REPOS = ["Loom-Dev-2026/LOOM"]  # projects that live outside the profile account
TOP_LANGUAGES = 5

INK, MOSS, ROSE, CREAM, MUTED = "#0A3323", "#839958", "#D3968C", "#F7F4D5", "#B9C49A"
GLYPHS = json.loads((Path(__file__).parent / "glyphs.json").read_text())


def call(path, body=None):
    request = urllib.request.Request(
        "https://api.github.com/" + path,
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch():
    repos = call(f"users/{USER}/repos?per_page=100&type=owner")
    names = [
        r["full_name"]
        for r in repos
        if not r["fork"] and not r["private"] and r["name"].lower() != USER.lower()
    ]
    languages, projects = Counter(), 0
    for name in names + EXTRA_REPOS:
        found = call(f"repos/{name}/languages")
        languages.update(found)
        projects += bool(found)  # empty repositories do not count
    query = """query($login: String!) { user(login: $login) { contributionsCollection {
        totalCommitContributions contributionCalendar { totalContributions } } } }"""
    result = call("graphql", {"query": query, "variables": {"login": USER}})
    activity = result["data"]["user"]["contributionsCollection"]
    return {
        "projects": projects,
        "contributions": activity["contributionCalendar"]["totalContributions"],
        "commits": activity["totalCommitContributions"],
        "languages": languages,
    }


def text(x, y, string, font="sans", size=24, fill=CREAM, anchor="start", spacing=0):
    glyphs, scale = GLYPHS[font], size / 1000
    known = [glyphs.get(c, glyphs["?"]) for c in string]
    width = sum(g[0] * scale + spacing for g in known) - spacing
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for advance, outline in known:
        if outline:
            out.append(f'<path transform="translate({x:.1f},{y}) scale({scale:.4f})" d="{outline}"/>')
        x += advance * scale + spacing
    return f'<g fill="{fill}">{"".join(out)}</g>'


def numbers(data):
    rows = [
        ("Contributions, past year", data["contributions"]),
        ("Commits, past year", data["commits"]),
        ("Public projects", data["projects"]),
        ("Languages", len(significant(data))),
    ]
    out = text(44, 62, "GitHub stats", "bold", 30, ROSE)
    for i, (label, value) in enumerate(rows):
        y = 128 + i * 62
        out += text(44, y, label, size=27) + text(776, y, str(value), "bold", 32, anchor="end")
        if i < len(rows) - 1:
            out += f'<path d="M44 {y + 23}H776" stroke="{MOSS}" stroke-opacity=".3" stroke-width="1.5"/>'
    return out


def significant(data):
    """Languages that make up at least 1% of the code."""
    total = sum(data["languages"].values())
    return [name for name, size in data["languages"].items() if size >= total / 100]


def language_bars(data):
    total = sum(data["languages"].values()) or 1
    top = data["languages"].most_common(TOP_LANGUAGES)
    peak = top[0][1] if top else 1
    out = text(44, 62, "Most used languages", "bold", 30, ROSE)
    for i, (name, size) in enumerate(top):
        y = 122 + i * 48
        out += text(44, y, name, size=27)
        out += f'<rect x="210" y="{y - 15}" width="{460 * size / peak:.1f}" height="12" rx="4" fill="{MOSS}"/>'
        out += text(776, y, f"{100 * size / total:.0f}%", size=27, fill=MUTED, anchor="end")
    return out


def panel(width, height, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<rect width="{width}" height="{height}" rx="16" fill="{INK}"/>
{body}</svg>'''


def main(folder):
    data = fetch()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "card-stats.svg").write_text(panel(820, 350, "GitHub stats", numbers(data)))
    (folder / "card-languages.svg").write_text(panel(820, 350, "Most used languages", language_bars(data)))
    print({key: data[key] for key in ("projects", "contributions", "commits")}, data["languages"].most_common())


if __name__ == "__main__":
    main(sys.argv[1])
