"""Project panels: a title, a description and a small 3D model for each project.

To change a project's text, edit PROJECTS. The daily workflow redraws the images.
"""
import math

from draw import CREAM, INK, MOSS, MUTED, RAMP, ROSE, shade, svg, text

YAW, PITCH = math.radians(30), math.radians(35)
BASE, LOW, MID, HIGH = RAMP[0], RAMP[1], RAMP[2], RAMP[3]
COLUMNS, ROWS = 9, 7


class Scene:
    """Boxes and lines on a tiled floor. Draw far things (large x, small y) first."""

    def __init__(self, x0, y0, size):
        self.x0, self.y0, self.size, self.body = x0, y0, size, ""
        for x in reversed(range(COLUMNS)):
            for y in range(ROWS):
                self.box(x + 0.05, y + 0.05, 0, 0.9, 0.9, 0.08, BASE)

    def point(self, x, y, z=0.0):
        across = x * math.cos(YAW) + y * math.sin(YAW)
        down = (y * math.cos(YAW) - x * math.sin(YAW)) * math.sin(PITCH) - z * math.cos(PITCH)
        return self.x0 + across * self.size, self.y0 + down * self.size

    def path(self, points, closed=False):
        return "M" + "L".join("%.1f %.1f" % self.point(*p) for p in points) + ("Z" if closed else "")

    def add(self, markup):
        self.body += markup

    def box(self, x, y, z, w, d, h, colour, cls=""):
        X, Y, Z = x + w, y + d, z + h
        faces = (
            ([(x, y, z), (x, Y, z), (x, Y, Z), (x, y, Z)], shade(colour, 0.55)),
            ([(x, Y, z), (X, Y, z), (X, Y, Z), (x, Y, Z)], shade(colour, 0.76)),
            ([(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], colour),
        )
        drawn = "".join(f'<path d="{self.path(points, True)}" fill="{fill}"/>' for points, fill in faces)
        self.add(f'<g class="{cls}">{drawn}</g>' if cls else drawn)

    def wire(self, points, delay=0.0, colour=CREAM):
        line = self.path(points)
        self.add(
            f'<path d="{line}" fill="none" stroke="{MOSS}" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<path class="pulse" style="animation-delay:{delay}s" pathLength="100" d="{line}" fill="none" stroke="{colour}" stroke-width="5" stroke-linecap="round"/>'
        )


def loom(s):
    """Two inputs flow through an operation into a result."""
    s.wire([(5.4, 3.5, 0.1), (7.2, 3.5, 0.1)], -1.6, ROSE)
    s.box(7.1, 2.7, 0, 1.6, 1.6, 0.9, ROSE)
    s.wire([(2, 1.5, 0.1), (3, 1.5, 0.1), (3, 3.1, 0.1), (3.9, 3.1, 0.1)], 0)
    s.box(0.3, 0.8, 0, 1.8, 1.4, 0.6, MID)
    s.box(3.8, 2.6, 0, 1.8, 1.8, 1.7, CREAM)
    s.wire([(2, 5.5, 0.1), (3, 5.5, 0.1), (3, 4, 0.1), (3.9, 4, 0.1)], -0.5)
    s.box(0.3, 4.8, 0, 1.8, 1.4, 0.6, MID)


def loadforge(s):
    """One balancer feeding three server racks."""
    def rack(y, units, colour):
        for i in range(units):
            s.box(6.6, y, i * 0.52, 1.6, 1.4, 0.4, colour)

    rack(0.3, 5, MID)
    s.wire([(2, 3.5, 0.1), (4.2, 3.5, 0.1), (4.2, 1, 0.1), (6.6, 1, 0.1)], 0)
    s.wire([(2, 3.5, 0.1), (6.6, 3.5, 0.1)], -0.9)
    rack(2.8, 4, HIGH)
    s.wire([(2, 3.5, 0.1), (4.2, 3.5, 0.1), (4.2, 6, 0.1), (6.6, 6, 0.1)], -1.7)
    rack(5.3, 2, ROSE)
    s.box(0.4, 2.6, 0, 1.8, 1.8, 2.3, CREAM)


def promptq(s):
    """A stack of quiz cards with one answer picked out."""
    for i, colour in enumerate((LOW, MID, HIGH)):
        s.box(2, 1, 0.25 + i * 0.75, 5, 5, 0.14, colour, f"float f{i}")
    s.add('<g class="float f3">')
    z = 2.5
    s.box(2, 1, z, 5, 5, 0.14, CREAM)
    top = z + 0.15
    for i, length in enumerate((3.4, 2.4, 3.9, 2.9)):
        y = 1.6 + i * 1.05
        colour = ROSE if i == 2 else shade(CREAM, 0.72)
        s.add(f'<path d="{s.path([(2.5, y, top), (2.5 + length, y, top), (2.5 + length, y + 0.5, top), (2.5, y + 0.5, top)], True)}" fill="{colour}"/>')
    s.add("</g>")


def hydra(s):
    """A walled keep around a protected core."""
    for x in reversed(range(1, 8)):
        for y in range(7):
            edge = x in (1, 7) or y in (0, 6)
            if edge:
                corner = x in (1, 7) and y in (0, 6)
                height = 1.7 if corner else (0.95 if (x + y) % 2 else 0.65)
                s.box(x + 0.05, y + 0.05, 0, 0.9, 0.9, height, HIGH if corner else MID)
            elif (x, y) == (4, 3):
                s.box(3.6, 2.6, 0, 1.8, 1.8, 2.5, CREAM)
                s.box(4, 3, 2.5, 1, 1, 0.45, ROSE)


def colorbridge(s):
    """Two towers joined by a bridge."""
    s.box(6.8, 2.5, 0, 2, 2, 2, MID)
    s.box(2.2, 3.15, 1.82, 4.6, 0.7, 0.18, ROSE)
    s.box(0.2, 2.5, 0, 2, 2, 2, HIGH)
    start, end = s.point(1.2, 3.5, 2.35), s.point(7.8, 3.5, 2.35)
    s.add(
        f"<style>.walk{{animation:walk 5s ease-in-out infinite alternate}}@keyframes walk{{0%,12%{{transform:none}}"
        f"88%,100%{{transform:translate({end[0] - start[0]:.0f}px,{end[1] - start[1]:.0f}px)}}}}</style>"
        f'<circle class="walk" cx="{start[0]:.1f}" cy="{start[1]:.1f}" r="{s.size * 0.36:.1f}" fill="{CREAM}"/>'
    )


def dros(s):
    """A route through mountains to the place that needs help."""
    route = {(0, 5), (1, 5), (2, 5), (2, 4), (3, 4), (4, 4), (4, 3), (4, 2), (5, 2), (6, 2), (7, 2), (7, 1)}
    for x in reversed(range(COLUMNS)):
        for y in range(ROWS):
            peaks = 2.3 * math.exp(-((x - 2) ** 2 + (y - 1.5) ** 2) / 3.2) + 1.9 * math.exp(-((x - 6.5) ** 2 + (y - 5) ** 2) / 3.4)
            if (x, y) == (8, 1):
                s.box(x + 0.05, y + 0.05, 0, 0.9, 0.9, 1.7, ROSE)
            elif (x, y) in route:
                s.box(x + 0.05, y + 0.05, 0, 0.9, 0.9, 0.22, CREAM)
            else:
                colour = HIGH if peaks > 1.5 else MID if peaks > 0.7 else LOW
                s.box(x + 0.05, y + 0.05, 0, 0.9, 0.9, 0.15 + peaks, colour)


def gallery(s):
    """Framed works standing in a room."""
    for x, y, height, colour in ((6.4, 1, 2.6, MID), (3.6, 2.4, 2.2, HIGH), (0.8, 3.8, 2.5, CREAM)):
        width = 2.1
        s.box(x, y, 0, width, 0.35, height, colour)
        front, inset = y + 0.35, 0.28
        s.add(f'<path d="{s.path([(x + inset, front, inset), (x + width - inset, front, inset), (x + width - inset, front, height - inset), (x + inset, front, height - inset)], True)}" fill="{INK}"/>')
        s.add(f'<path d="{s.path([(x + 0.6, front, 0.62), (x + width - 0.6, front, 0.62), (x + width - 0.6, front, height - 0.75), (x + 0.6, front, height - 0.75)], True)}" fill="{ROSE}"/>')


# file name: (title, description lines, technologies, model)
PROJECTS = {
    "loom": ("LOOM", ["Draw a program as a node graph, run it", "in the browser, and export it as C#."], "C#, .NET 8, Blazor", loom),
    "loadforge": ("LoadForge", ["A TCP load balancer from scratch that", "routes around slow and failed servers."], "C, POSIX sockets, pthreads", loadforge),
    "promptq": ("PromptQ", ["Turns any topic into a quiz, then", "explains each answer."], "Flutter, Firebase, Gemini", promptq),
    "hydra": ("Hydra", ["File encryption, image steganography", "and port scanning in one toolkit."], "C++17, OpenSSL, SQLite", hydra),
    "colorbridge": ("ColorBridge", ["A one-touch browser game with all of", "its art and sound made in code."], "JavaScript, Canvas, Web Audio", colorbridge),
    "dros": ("DROS", ["Ranks disasters and finds the fastest", "open road across northern Pakistan."], "C++, SFML", dros),
    "gallery": ("Art Gallery", ["A 17-table database for artists,", "exhibitions, auctions and bookings."], "SQL Server, T-SQL", gallery),
}

CSS = (
    ".pulse{stroke-dasharray:6 94;stroke-dashoffset:6;animation:pulse 2.8s linear infinite}"
    "@keyframes pulse{to{stroke-dashoffset:-94}}"
    ".float{animation:float 4s ease-in-out infinite alternate}.f1{animation-delay:-.5s}.f2{animation-delay:-1s}.f3{animation-delay:-1.5s}"
    "@keyframes float{to{transform:translateY(-9px)}}"
)


def project_panels():
    images = {}
    for index, (key, (name, lines, tech, model)) in enumerate(PROJECTS.items()):
        title = f"{name}. {' '.join(lines)} {tech}."
        # the model alternates between the right and the left
        words, floor = (72, 770) if index % 2 == 0 else (650, 72)
        scene = Scene(floor, 206, 37)
        model(scene)
        wide = scene.body + text(words, 138, name, "serif", 76, spacing=-1)
        wide += "".join(text(words + 2, 196 + i * 36, line, size=27) for i, line in enumerate(lines))
        wide += text(words + 2, 290, tech, size=22, fill=ROSE)
        images[f"project-{key}.svg"] = svg(1280, 350, title, wide, CSS)
        scene = Scene(94, 222, 40)
        model(scene)
        tall = scene.body + text(38, 446, name, "serif", 78, spacing=-1)
        tall += "".join(text(40, 502 + i * 40, line, size=30) for i, line in enumerate(lines))
        tall += text(40, 600, tech, size=26, fill=ROSE)
        images[f"project-{key}-mobile.svg"] = svg(640, 640, title, tall, CSS)
    return images
