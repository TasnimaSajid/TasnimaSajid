"""Draw the profile statistics panel from the GitHub API (standard library only).

Usage: GITHUB_TOKEN=... python3 stats.py OUTPUT_DIR
Text is drawn as outlines from glyphs.json, so it looks the same on every device.
"""
import json
import os
import sys
import urllib.request
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

USER = "TasnimaSajid"
EXTRA_REPOS = ["Loom-Dev-2026/LOOM"]  # projects that live outside the profile account
TOP_LANGUAGES = 7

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
        contributionCalendar { totalContributions
          weeks { contributionDays { date contributionCount } } } } } }"""
    result = call("graphql", {"query": query, "variables": {"login": USER}})
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    months = Counter()
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            months[day["date"][:7]] += day["contributionCount"]
    return {
        "projects": projects,
        "contributions": calendar["totalContributions"],
        "months": sorted(months.items())[-12:],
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


def activity(data, x, y, width):
    out = text(x, y + 56, str(data["projects"]), size=68)
    out += text(x, y + 90, "public projects", size=22, fill=MUTED)
    out += text(x + width * 0.45, y + 56, str(data["contributions"]), size=68)
    out += text(x + width * 0.45, y + 90, "contributions, past year", size=22, fill=MUTED)
    base, height, step = y + 232, 84, width / 12
    peak = max([count for _, count in data["months"]] + [1])
    out += f'<path d="M{x} {base}h{width}" stroke="{MOSS}" stroke-opacity=".5" stroke-width="1.5"/>'
    for i, (month, count) in enumerate(data["months"]):
        centre = x + step * (i + 0.5)
        if count:
            bar = max(6, height * count / peak)
            out += f'<rect class="v" x="{centre - 11:.1f}" y="{base - bar:.1f}" width="22" height="{bar:.1f}" rx="4" fill="{ROSE}"/>'
            out += text(centre, round(base - bar - 8), str(count), "mono", 18, anchor="middle")
        label = date(int(month[:4]), int(month[5:]), 1).strftime("%b")
        out += text(centre, base + 26, label, "mono", 18, MUTED, "middle")
    return out


def language_bars(data, x, y, width):
    total = sum(data["languages"].values()) or 1
    top = data["languages"].most_common(TOP_LANGUAGES)
    rows = top + [("Other", total - sum(size for _, size in top))]
    peak, track = max(size for _, size in rows) or 1, width - 230
    out = text(x, y + 14, "LANGUAGES BY CODE SIZE", "mono", 19, MUTED, spacing=1.5)
    for i, (name, size) in enumerate(rows):
        top_edge = y + 36 + i * 28
        out += text(x, top_edge + 16, name, size=21)
        out += f'<rect class="h" x="{x + 140}" y="{top_edge + 2}" width="{max(4, track * size / peak):.1f}" height="14" rx="4" fill="{MOSS}"/>'
        out += text(x + width, top_edge + 16, f"{100 * size / total:.0f}%", "mono", 21, anchor="end")
    return out


def panel(width, height, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<style>.h,.v{{transform-box:fill-box;animation:h 1s ease-out}}.h{{transform-origin:left}}.v{{transform-origin:bottom;animation-name:v}}
@keyframes h{{from{{transform:scaleX(0)}}}}@keyframes v{{from{{transform:scaleY(0)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><radialGradient id="a" cx=".1" cy=".2" r=".6"><stop stop-color="{MOSS}" stop-opacity=".24"/><stop offset="1" stop-color="{MOSS}" stop-opacity="0"/></radialGradient>
<radialGradient id="b" cx=".92" cy=".75" r=".6"><stop stop-color="{ROSE}" stop-opacity=".2"/><stop offset="1" stop-color="{ROSE}" stop-opacity="0"/></radialGradient></defs>
<rect width="{width}" height="{height}" rx="14" fill="{INK}"/><rect width="{width}" height="{height}" rx="14" fill="url(#a)"/><rect width="{width}" height="{height}" rx="14" fill="url(#b)"/>
{body}</svg>'''


def main(folder):
    data = fetch()
    title = f'{data["projects"]} public projects and {data["contributions"]} contributions in the past year.'
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    wide = activity(data, 44, 34, 560) + language_bars(data, 690, 34, 546)
    tall = activity(data, 36, 30, 568) + language_bars(data, 36, 330, 568)
    (folder / "stats.svg").write_text(panel(1280, 324, title, wide))
    (folder / "stats-mobile.svg").write_text(panel(640, 620, title, tall))
    print(title, data["months"], data["languages"].most_common())


if __name__ == "__main__":
    main(sys.argv[1])
