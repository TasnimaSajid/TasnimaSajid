"""Draw the profile images from live GitHub data (standard library only).

Usage: GITHUB_TOKEN=... python3 stats.py OUTPUT_DIR

  header.svg, header-mobile.svg  title and 3D contribution view
  skills.svg, skills-mobile.svg  moving skill cards
  project-*.svg                  project panels, from projects.py
  game.svg                       space shooter played on the contribution graph

Text is drawn as outlines from glyphs.json, so it looks the same on every device.
"""
import json
import math
import os
import sys
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

from draw import CREAM, INK, MOSS, MUTED, RAMP, ROSE, icon, shade, svg, text, text_width
from projects import project_panels

USER = "TasnimaSajid"
EXTRA_REPOS = ["Loom-Dev-2026/LOOM"]  # projects that live outside the profile account
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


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
    # empty repositories have no languages and are not counted
    projects = sum(bool(call(f"repos/{name}/languages")) for name in names + EXTRA_REPOS)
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
    return {"projects": projects, "days": days, "total": calendar["totalContributions"]}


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


RISE_CSS = ".t{animation:t 1.4s cubic-bezier(.2,.8,.3,1) backwards}@keyframes t{from{transform:scaleY(.02)}}"


def header(data):
    title = f"Software developer, AI creative. {data['total']} contributions in the past year, shown in 3D."
    numbers = ((data["total"], "contributions, past year"), (data["projects"], "projects"))
    wide = text(64, 122, "Software developer,", "serif", 80, spacing=-1)
    wide += text(64 + text_width("Software developer, ", "serif", 80, -1), 122, "AI creative", "serif", 80, ROSE, spacing=-1)
    wide += landscape(data["days"], 84, 408, 20.4, 120)
    for x, (number, label) in zip((880, 1130), numbers):
        wide += text(x, 470, str(number), "serif", 58) + text(x + 1, 500, label, size=18, fill=MUTED)
    tall = text(36, 92, "Software developer,", "serif", 66, spacing=-0.8)
    tall += text(36, 164, "AI creative", "serif", 66, ROSE, spacing=-0.8)
    tall += landscape(data["days"], 36, 378, 10.6, 90, labels=False)
    for x, (number, label) in zip((38, 400), numbers):
        tall += text(x, 506, str(number), "serif", 60) + text(x + 1, 540, label, size=24, fill=MUTED)
    return svg(1280, 540, title, wide, RISE_CSS), svg(640, 576, title, tall, RISE_CSS)


# ---------------------------------------------------------------- moving skill cards

ROWS = [  # (name on the card, icon file); the first row moves left, the second moves right
    [("C#", "csharp"), ("C", "c"), ("C++", "cpp"), ("Dart", "dart"), ("JavaScript", "javascript"),
     ("SQL", "sqlserver"), ("HTML", "html"), ("CSS", "css")],
    [(".NET", "dotnet"), ("Blazor", "blazor"), ("Flutter", "flutter"), ("Firebase", "firebase"), ("SQLite", "sqlite"),
     ("Git", "git"), ("GitHub", "github"), ("Visual Studio", "visualstudio"), ("VS Code", "vscode"),
     ("Figma", "figma"), ("Photoshop", "photoshop"), ("Canva", "canva")],
]


def skill_cards(width, height, icon_size, size):
    """Two rows of cards that glide in from one side and out of the other."""
    gap, pad, css, defs, out = 16, 24, "", "", ""
    for r, row in enumerate(ROWS):
        x, y, cards = 0, r * (height + gap), ""
        for name, icon_name in row:
            card = round(pad * 2 + icon_size + 16 + text_width(name, "bold", size))
            cards += (
                f'<rect x="{x + 1}" y="{y + 1}" width="{card - 2}" height="{height - 2}" rx="14" fill="{INK}" stroke="{MOSS}" stroke-opacity=".45" stroke-width="1.5"/>'
                + icon(icon_name, x + pad, y + (height - icon_size) / 2, icon_size)
                + text(x + pad + icon_size + 16, y + height / 2 + size * 0.36, name, "bold", size)
            )
            x += card + gap
        defs += f'<g id="row{r}">{cards}</g>'
        copies = math.ceil(width / x) + 1
        there, back = ("none", f"translateX(-{x}px)") if r == 0 else (f"translateX(-{x}px)", "none")
        css += f".m{r}{{animation:m{r} {x / 42:.0f}s linear infinite}}@keyframes m{r}{{from{{transform:{there}}}to{{transform:{back}}}}}"
        out += f'<g class="m{r}">' + "".join(f'<use href="#row{r}" x="{k * x}"/>' for k in range(copies)) + "</g>"
    total = 2 * height + gap
    defs += (
        '<linearGradient id="fade"><stop stop-color="#000"/><stop offset=".09" stop-color="#fff"/>'
        '<stop offset=".91" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
        f'<mask id="edges" maskUnits="userSpaceOnUse" x="0" y="0" width="{width}" height="{total}"><rect width="{width}" height="{total}" fill="url(#fade)"/></mask>'
    )
    title = "Skills: " + ", ".join(name for row in ROWS for name, _ in row) + "."
    return svg(width, total, title, f'<defs>{defs}</defs><g mask="url(#edges)">{out}</g>', css, background=None)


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
    wide, tall = header(data)
    images = {
        "header.svg": wide,
        "header-mobile.svg": tall,
        "skills.svg": skill_cards(1280, 104, 56, 28),
        "skills-mobile.svg": skill_cards(640, 104, 56, 30),
        "game.svg": game(data),
        **project_panels(),
    }
    for name, image in images.items():
        (folder / name).write_text(image)
    print({name: len(image) for name, image in images.items()})


if __name__ == "__main__":
    main(sys.argv[1])
