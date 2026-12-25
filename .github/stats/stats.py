"""Draw the profile images from live GitHub data (standard library only).

Usage: GITHUB_TOKEN=... python3 stats.py OUTPUT_DIR

  hero.svg, hero-mobile.svg            name and 3D contribution view
  languages.svg, languages-mobile.svg  flipping language cards
  game.svg                             space shooter played on the contribution graph

Text is drawn as outlines from glyphs.json, so it looks the same on every device.
"""
import json
import math
import os
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from datetime import date
from html import escape
from pathlib import Path

USER = "TasnimaSajid"
EXTRA_REPOS = ["Loom-Dev-2026/LOOM"]  # projects that live outside the profile account
HERE = Path(__file__).parent
ICONS = HERE.parent.parent / "assets" / "icons"
GLYPHS = json.loads((HERE / "glyphs.json").read_text())

INK, PANEL, MOSS, ROSE, CREAM, MUTED = "#0A3323", "#0F4230", "#839958", "#D3968C", "#F7F4D5", "#B9C49A"
RAMP = ["#174A36", "#54734A", "#839958", "#BFC98F", "#F7F4D5"]  # none, then low to high
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
# GitHub language name: (name on the card, icon file)
CARDS = {
    "C#": ("C#", "csharp"), "JavaScript": ("JavaScript", "javascript"), "Dart": ("Dart", "dart"),
    "CSS": ("CSS", "css"), "C++": ("C++", "cpp"), "HTML": ("HTML", "html"), "C": ("C", "c"),
    "TSQL": ("SQL", "sqlserver"),
}
SHORT_NAMES = {"Art-Gallery-Management-System": "Art Gallery"}


# ---------------------------------------------------------------- data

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
    languages = {}
    for name in names + EXTRA_REPOS:
        found = call(f"repos/{name}/languages")
        if found:  # skip empty repositories
            languages[name.split("/")[1]] = found
    query = """query($login: String!) { user(login: $login) { contributionsCollection {
        contributionCalendar { totalContributions
          weeks { contributionDays { date weekday contributionCount contributionLevel } } } } } }"""
    result = call("graphql", {"query": query, "variables": {"login": USER}})
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [
        (week, day["weekday"], day["date"], day["contributionCount"], LEVELS[day["contributionLevel"]])
        for week, entry in enumerate(calendar["weeks"])
        for day in entry["contributionDays"]
    ]
    return {"languages": languages, "days": days, "total": calendar["totalContributions"]}


# ---------------------------------------------------------------- drawing helpers

def text(x, y, string, font="sans", size=24, fill=CREAM, anchor="start", spacing=0):
    glyphs, scale = GLYPHS[font], size / 1000
    known = [glyphs.get(c, glyphs["?"]) for c in string]
    width = sum(g[0] * scale + spacing for g in known) - spacing
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for advance, outline in known:
        if outline:
            out.append(f'<path transform="translate({x:.1f},{y:.1f}) scale({scale:.4f})" d="{outline}"/>')
        x += advance * scale + spacing
    return f'<g fill="{fill}">{"".join(out)}</g>'


def svg(width, height, title, body, css="", background=INK):
    panel = f'<rect width="{width}" height="{height}" rx="14" fill="{background}"/>' if background else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><style>{css}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f"{panel}{body}</svg>"
    )


def shade(colour, factor):
    return "#" + "".join(f"{round(int(colour[i:i + 2], 16) * factor):02X}" for i in (1, 3, 5))


# ---------------------------------------------------------------- 3D contributions

def landscape(days, x0, y0, size, tallest, labels=True):
    """Contribution calendar as towers, seen from above at an angle."""
    yaw, pitch = math.radians(15), math.radians(35)

    def point(week, day, up=0.0):
        x = (week * math.cos(yaw) + day * math.sin(yaw)) * size
        y = (day * math.cos(yaw) - week * math.sin(yaw)) * size * math.sin(pitch)
        return f"{x0 + x:.1f} {y0 + y - up:.1f}"

    def face(points, colour):
        return f'<path d="M{"L".join(points)}Z" fill="{colour}"/>'

    peak = max([d[3] for d in days] + [1])
    out, gap = "", 0.09
    # far to near, so that nearer towers cover the ones behind them
    for week, day, _, count, level in sorted(days, key=lambda d: (-d[0], d[1])):
        w0, w1, d0, d1 = week + gap, week + 1 - gap, day + gap, day + 1 - gap
        up = size * 0.35 + (tallest - size * 0.35) * math.sqrt(count / peak) if count else size * 0.1
        colour = RAMP[level]
        tower = (
            face([point(w0, d0), point(w0, d1), point(w0, d1, up), point(w0, d0, up)], shade(colour, 0.55))
            + face([point(w0, d1), point(w1, d1), point(w1, d1, up), point(w0, d1, up)], shade(colour, 0.76))
            + face([point(w0, d0, up), point(w1, d0, up), point(w1, d1, up), point(w0, d1, up)], colour)
        )
        if count:
            origin = point(week + 0.5, day + 1).split()
            tower = (
                f'<g class="t" style="transform-origin:{origin[0]}px {origin[1]}px;'
                f'animation-delay:{week * 0.03:.2f}s">{tower}</g>'
            )
        out += tower
    if labels:
        seen = None
        for week, day, when, _, _ in days:
            month = when[:7]
            if day == 0 and month != seen:
                if seen is not None or int(when[8:]) <= 7:
                    x, y = map(float, point(week + 0.2, 8.5).split())
                    out += text(x, y, date.fromisoformat(when).strftime("%b"), size=15, fill=MUTED)
                seen = month
    return out


HERO_CSS = ".t{animation:t 1.4s cubic-bezier(.2,.8,.3,1) backwards}@keyframes t{from{transform:scaleY(.02)}}"


def hero(data):
    projects, total = len(data["languages"]), data["total"]
    title = f"Tasnima Sajid, software developer and AI creative. {total} contributions in the past year, shown in 3D."
    wide = text(64, 128, "Tasnima Sajid", "serif", 104, spacing=-1.5)
    wide += text(68, 178, "Software developer and AI creative", size=27, fill=ROSE)
    wide += landscape(data["days"], 84, 432, 20.4, 120)
    for x, number, label in ((880, total, "contributions, past year"), (1130, projects, "projects")):
        wide += text(x, 494, str(number), "serif", 58) + text(x + 1, 524, label, size=18, fill=MUTED)
    tall = text(36, 104, "Tasnima Sajid", "serif", 90, spacing=-1.3)
    tall += text(39, 152, "Software developer and AI creative", size=29, fill=ROSE)
    tall += landscape(data["days"], 36, 378, 10.6, 90, labels=False)
    for x, number, label in ((38, total, "contributions, past year"), (400, projects, "projects")):
        tall += text(x, 506, str(number), "serif", 60) + text(x + 1, 540, label, size=24, fill=MUTED)
    return svg(1280, 564, title, wide, HERO_CSS), svg(640, 576, title, tall, HERO_CSS)


# ---------------------------------------------------------------- flipping language cards

def icon(name, x, y, size):
    """Embed an icon file, with its ids made unique to this image."""
    source = (ICONS / f"{name}.svg").read_text()
    source = re.sub(r"<\?xml.*?\?>", "", source, flags=re.S)
    source = re.sub(r'\bid="([^"]+)"', rf'id="{name}-\1"', source)
    source = re.sub(r"url\(#([^)]+)\)", rf"url(#{name}-\1)", source)
    source = re.sub(r'href="#([^"]+)"', rf'href="#{name}-\1"', source)
    head, rest = re.match(r"\s*<svg([^>]*)>(.*)", source, re.S).groups()
    box = re.search(r'viewBox="([^"]+)"', head).group(1)
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{box}" fill="none">{rest}'


FLIP_CSS = """.f{animation:f 9s infinite}.b{animation:b 9s infinite;transform:scaleX(0)}
@keyframes f{0%,44%{transform:none;animation-timing-function:ease-in}48%,96%{transform:scaleX(0) skewY(4deg);animation-timing-function:ease-out}100%{transform:none}}
@keyframes b{0%,48%{transform:scaleX(0) skewY(-4deg);animation-timing-function:ease-out}52%,92%{transform:none;animation-timing-function:ease-in}96%,100%{transform:scaleX(0) skewY(-4deg)}}"""


def language_cards(data, columns, width, height=210, gap=16):
    totals, where = Counter(), defaultdict(Counter)
    for repo, languages in data["languages"].items():
        for language, size in languages.items():
            totals[language] += size
            where[language][SHORT_NAMES.get(repo, repo)] += size
    everything = sum(totals.values()) or 1
    chosen = [language for language, _ in totals.most_common() if language in CARDS]
    card = (width - gap * (columns - 1)) / columns
    out = ""
    for i, language in enumerate(chosen):
        name, icon_name = CARDS[language]
        x, y = (i % columns) * (card + gap), 6 + (i // columns) * (height + gap)
        middle, style = x + card / 2, f'style="transform-origin:{x + card / 2:.1f}px {y + height / 2}px;animation-delay:{i * 0.22:.2f}s"'
        share = 100 * totals[language] / everything
        label = f"{share:.0f}%" if share >= 1 else "<1%"
        shape = f'x="{x + 1:.1f}" y="{y + 1}" width="{card - 2:.1f}" height="{height - 2}" rx="14"'
        out += (
            f'<g class="f" {style}><rect {shape} fill="{INK}" stroke="{MOSS}" stroke-opacity=".45" stroke-width="1.5"/>'
            + icon(icon_name, round(middle - 40, 1), y + 38, 80)
            + text(middle, y + 166, name, "bold", 27, anchor="middle") + "</g>"
            f'<g class="b" {style}><rect {shape} fill="{CREAM}"/>'
            + text(middle, y + 98, label, "serif", 66, INK, "middle")
            + text(middle, y + 134, "of my code", size=20, fill="#4F6B3F", anchor="middle")
            + text(middle, y + 172, "Mostly in " + where[language].most_common(1)[0][0], "bold", 20, "#8F4F45", "middle")
            + "</g>"
        )
    rows = math.ceil(len(chosen) / columns)
    title = "Languages: " + ", ".join(CARDS[language][0] for language in chosen) + "."
    return svg(width, rows * (height + gap) - gap + 12, title, out, FLIP_CSS, background=None)


# ---------------------------------------------------------------- contribution game

def game(data):
    """A ship clears every active day. Busier days take more hits."""
    pitch, cell, left, top, ground = 23, 18, 32, 86, 300
    targets = sorted((d for d in data["days"] if d[4]), key=lambda d: (d[0], -d[1]))
    centre = lambda week: left + week * pitch + cell / 2
    clock, ship_x, moves, shots, hits = 0.8, centre(26), [], [], defaultdict(list)
    moves.append((0, ship_x))
    for index, (week, day, _, count, level) in enumerate(targets):
        target_x = centre(week)
        if target_x != ship_x:
            moves.append((clock, ship_x))
            clock += 0.3 + abs(target_x - ship_x) / 700
            moves.append((clock, target_x))
            ship_x = target_x
        for _ in range(level):
            clock += 0.08
            flight = (ground - top - day * pitch) / 800
            shots.append((clock, clock + flight, target_x, top + day * pitch + cell))
            hits[index].append(clock + flight)
            clock += 0.2
        clock += 0.25
    length = clock + 2.5
    moves += [(clock, ship_x), (length - 0.6, centre(26)), (length, centre(26))]
    at = lambda seconds: f"{100 * min(seconds, length) / length:.2f}%"
    css = [f"[class]{{animation-duration:{length:.2f}s;animation-iteration-count:infinite;animation-timing-function:linear}}"]
    out = text(left, 50, "Contribution defender", "bold", 24)

    active = {(d[0], d[1]): i for i, d in enumerate(targets)}
    for week, day, _, _, level in data["days"]:
        x, y = left + week * pitch, top + day * pitch
        square = f'x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4"'
        out += f'<rect {square} fill="{RAMP[0]}"/>'
        if level:
            i = active[week, day]
            frames, previous = [f"0%{{fill:{RAMP[level]};opacity:1}}"], level
            for moment in hits[i]:
                frames.append(f"{at(moment)}{{fill:{RAMP[previous]};opacity:1}}")
                previous -= 1
                frames.append(f"{at(moment + 0.02)}{{fill:{RAMP[max(previous, 1)]};opacity:{1 if previous else 0}}}")
            frames.append(f"{at(length - 0.5)}{{fill:{RAMP[level]};opacity:0}}100%{{fill:{RAMP[level]};opacity:1}}")
            css.append(f".d{i}{{animation-name:d{i}}}@keyframes d{i}{{{''.join(frames)}}}")
            out += f'<rect class="d{i}" {square} fill="{RAMP[level]}"/>'
            end = hits[i][-1]
            css.append(
                f".x{i}{{animation-name:x{i};transform-origin:{x + cell / 2}px {y + cell / 2}px}}@keyframes x{i}{{0%,{at(end)}"
                f"{{opacity:0;transform:scale(.3)}}{at(end + 0.03)}{{opacity:1;transform:scale(.5)}}{at(end + 0.45)},100%{{opacity:0;transform:scale(1.6)}}}}"
            )
            rays = "".join(
                f"M{x + cell / 2 + 9 * math.cos(a):.1f} {y + cell / 2 + 9 * math.sin(a):.1f}"
                f"L{x + cell / 2 + 16 * math.cos(a):.1f} {y + cell / 2 + 16 * math.sin(a):.1f}"
                for a in (k * math.pi / 4 for k in range(8))
            )
            out += f'<path class="x{i}" opacity="0" d="{rays}" stroke="{ROSE}" stroke-width="2.5" stroke-linecap="round"/>'

    for i, (start, end, x, y) in enumerate(shots):
        css.append(
            f".s{i}{{animation-name:s{i}}}@keyframes s{i}{{0%,{at(start)}{{opacity:0;transform:none}}{at(start + 0.01)}{{opacity:1;transform:none}}"
            f"{at(end)}{{opacity:1;transform:translateY({y - ground:.0f}px)}}{at(end + 0.01)},100%{{opacity:0;transform:translateY({y - ground:.0f}px)}}}}"
        )
        out += f'<rect class="s{i}" opacity="0" x="{x - 2.5}" y="{ground - 18}" width="5" height="18" rx="2.5" fill="{ROSE}"/>'

    score, changes = 0, [(0, 0)]
    for i, target in enumerate(targets):
        score += target[3]
        changes.append((hits[i][-1], score))
    out += text(1160, 50, "Score", size=20, fill=MUTED, anchor="end")
    for i, (start, value) in enumerate(changes):
        end = changes[i + 1][0] if i + 1 < len(changes) else length
        before = f"0%,{at(start)}{{opacity:0}}" if i else ""
        after = f"{at(end + 0.01)},100%{{opacity:0}}" if i + 1 < len(changes) else ""
        css.append(f".n{i}{{animation-name:n{i}}}@keyframes n{i}{{{before}{at(start + 0.01) if i else '0%'},{at(end)}{{opacity:1}}{after}}}")
        out += f'<g class="n{i}" opacity="{0 if i else 1}">{text(1248, 50, f"{value:03d}", "bold", 24, anchor="end")}</g>'

    frames = "".join(f"{at(moment)}{{transform:translateX({x - centre(26):.0f}px)}}" for moment, x in moves)
    css.append(f".ship{{animation-name:ship;animation-timing-function:ease-in-out}}@keyframes ship{{{frames}}}")
    x = centre(26)
    out += (
        f'<g class="ship"><path d="M{x} {ground - 6}l5 12 13 9v7l-13-3h-10l-13 3v-7l13-9z" fill="{CREAM}"/>'
        f'<path d="M{x - 3} {ground + 21}h6l-3 9z" fill="{ROSE}"/></g>'
    )
    title = f"Animated space shooter played on the contribution graph. Final score: {data['total']} contributions."
    return svg(1280, 356, title, out, "".join(css))


def main(folder):
    data = fetch()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    wide, tall = hero(data)
    images = {
        "hero.svg": wide,
        "hero-mobile.svg": tall,
        "languages.svg": language_cards(data, 4, 1280),
        "languages-mobile.svg": language_cards(data, 2, 640),
        "game.svg": game(data),
    }
    for name, image in images.items():
        (folder / name).write_text(image)
    print({name: len(image) for name, image in images.items()})
    print(data["total"], [d for d in data["days"] if d[3]], json.dumps(data["languages"]))


if __name__ == "__main__":
    main(sys.argv[1])
