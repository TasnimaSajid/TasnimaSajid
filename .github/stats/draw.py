"""Shared colours and SVG helpers for the profile images."""
import json
import re
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
ICONS = HERE.parent.parent / "assets" / "icons"
GLYPHS = json.loads((HERE / "glyphs.json").read_text())

INK, MOSS, ROSE, CREAM, MUTED = "#0A3323", "#839958", "#D3968C", "#F7F4D5", "#B9C49A"
RAMP = ["#174A36", "#54734A", "#839958", "#BFC98F", "#F7F4D5"]  # none, then low to high


def text_width(string, font="sans", size=24, spacing=0):
    glyphs = GLYPHS[font]
    return sum(glyphs.get(c, glyphs["?"])[0] * size / 1000 + spacing for c in string)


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
