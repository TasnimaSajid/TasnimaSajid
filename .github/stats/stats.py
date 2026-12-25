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
        contributionCalendar { totalContributions } } } }"""
    result = call("graphql", {"query": query, "variables": {"login": USER}})
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {
        "projects": projects,
        "contributions": calendar["totalContributions"],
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


def figure(x, y, number, label):
    return text(x, y, str(number), "serif", 76) + text(x + 2, y + 38, label, size=22, fill=MUTED)


def language_bars(data, x, y, width):
    total = sum(data["languages"].values()) or 1
    top = data["languages"].most_common(TOP_LANGUAGES)
    peak = top[0][1] if top else 1
    out, track = "", width - 210
    for i, (name, size) in enumerate(top):
        line = y + i * 36
        out += text(x, line, name, size=22)
        out += f'<rect x="{x + 130}" y="{line - 10}" width="{track * size / peak:.1f}" height="4" rx="2" fill="{MOSS}"/>'
        out += text(x + width, line, f"{100 * size / total:.0f}%", size=22, fill=MUTED, anchor="end")
    return out


def panel(width, height, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<rect width="{width}" height="{height}" rx="8" fill="{INK}"/>
{body}</svg>'''


def main(folder):
    data = fetch()
    title = f'{data["projects"]} public projects and {data["contributions"]} contributions in the past year.'
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    numbers = [(data["projects"], "public projects"), (data["contributions"], "contributions, past year")]
    wide = figure(72, 142, *numbers[0]) + figure(290, 142, *numbers[1]) + language_bars(data, 690, 66, 518)
    tall = figure(40, 110, *numbers[0]) + figure(260, 110, *numbers[1]) + language_bars(data, 40, 220, 560)
    (folder / "summary.svg").write_text(panel(1280, 268, title, wide))
    (folder / "summary-mobile.svg").write_text(panel(640, 406, title, tall))
    print(title, data["languages"].most_common())


if __name__ == "__main__":
    main(sys.argv[1])
