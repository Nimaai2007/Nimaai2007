"""
Drawing helpers shared by build.py and stats.py: crayons, doodle icons,
simple glyphs, brand logos (tools/icons.json, from Simple Icons, CC0) and
the "dance" animations.
"""
import json
import re
from pathlib import Path

LOGOS = json.loads((Path(__file__).resolve().parent / "icons.json").read_text(encoding="utf-8"))

# crayon box colours (decoration only, readable on both themes)
CRAYONS = ["#E4B36D", "#E8745C", "#2FAE9B", "#4C9BE8", "#9B7BE0", "#6DAF4F"]

# overshoot easing, same family as the portfolio: cubic-bezier(.34, 1.56, .64, 1)
DANCE_CSS = """
.dance,.wig,.bob{transform-box:fill-box;transform-origin:50% 80%}
.dance{animation:dance 2.2s cubic-bezier(.34,1.56,.64,1) infinite}
.wig{animation:wig 1.8s ease-in-out infinite}
.bob{animation:bob 2.6s ease-in-out infinite}
@keyframes dance{0%,100%{transform:translateY(0) rotate(0)}18%{transform:translateY(-8px) rotate(-9deg)}36%{transform:translateY(0) rotate(7deg)}54%{transform:translateY(-4px) rotate(-4deg)}72%{transform:translateY(0) rotate(0)}}
@keyframes wig{0%,100%{transform:rotate(-8deg)}50%{transform:rotate(8deg)}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
"""

# 24x24 line glyphs, for things that have no logo
GLYPHS = {
    "window": "M3 5h18v14H3z M3 9.5h18 M6 7.2h.1 M9 7.2h.1",
    "tree": "M12 3v5 M12 8L6 13 M12 8l6 5 M6 13l-3 6 M6 13l3 6 M18 13l-3 6 M18 13l3 6",
    "network": "M5 6l7 3 7-3 M5 6l7 9 7-9 M5 18l7-9 7 9 M5 18l7-3 7 3",
    "loop": "M4 9h13 M14 5l4 4-4 4 M20 16H7 M10 12l-4 4 4 4",
    "layers": "M12 3l9 5-9 5-9-5z M3 12.5l9 5 9-5 M3 17l9 5 9-5",
    "chip": "M7 7h10v10H7z M10 10h4v4h-4z M10 3v4 M14 3v4 M10 17v4 M14 17v4 M3 10h4 M3 14h4 M17 10h4 M17 14h4",
    "wifi": "M3 9c5-5 13-5 18 0 M6 13c3.500-3.500 8.500-3.500 12 0 M9.500 16.500c1.500-1.500 3.500-1.500 5 0 M12 20h.1",
    "globe": "M12 3a9 9 0 1 0 .1 0z M3 12h18 M12 3c-5 5-5 13 0 18 M12 3c5 5 5 13 0 18",
    "code": "M8 7l-5 5 5 5 M16 7l5 5-5 5 M14 5l-4 14",
    "person": "M12 4a4 4 0 1 0 .1 0z M4 21c0-5 4-8 8-8s8 3 8 8",
    "mail": "M3 6h18v12H3z M3 7l9 7 9-7",
    "star": "M12 3l2.700 5.800 6.300.800-4.600 4.400 1.200 6.300L12 17.200 6.400 20.300l1.200-6.300L3 9.600l6.300-.800z",
    "commit": "M12 8a4 4 0 1 0 .1 0z M2 12h6 M16 12h6",
    "pull": "M6 4a2 2 0 1 0 .1 0z M6 16a2 2 0 1 0 .1 0z M18 16a2 2 0 1 0 .1 0z M6 8v8 M18 16V9c0-2-1-3-3-3h-3 M14 3l-3 3 3 3",
    "issue": "M12 3a9 9 0 1 0 .1 0z M12 8v5 M12 16.500h.1",
    "repo": "M5 4h14v14H7a2 2 0 0 0 0 4h12 M5 4v16 M9 8h6",
    "flame": "M12 2c1 5 7 7 7 13a7 7 0 0 1-14 0c0-3 2-5 3-6 0 2 1 3 2 3 2-3 0-6 2-10z",
}

# 48x48 doodles, one per project
DOODLES = {
    "TRACE": "M10 5h20l9 9v29H10z M30 5v9h9 M16 28l6 6 11-12",
    "AERIS": "M9 41c1-15 27-5 27-19 M36 5a7 7 0 0 1 7 7c0 5-7 11-7 11s-7-6-7-11a7 7 0 0 1 7-7z M9 41h.1",
    "Event Scrapper": "M7 11h34v31H7z M7 20h34 M16 5v11 M32 5v11 M15 29h4 M29 29h4 M15 36h4",
    "Signify": "M5 8h38v25H23l-11 10V33H5z M13 17h22 M13 25h13",
    "Job Trend Analyzer": "M6 6v36h37 M13 32l9-11 7 6 12-15 M32 12h9v9",
    "Portfolio": "M5 8h38v33H5z M5 18h38 M11 13h.1 M17 13h.1 M12 26h14 M12 34h23",
}


def stroke(path, color, x, y, size, box=24, width=1.9):
    k = size / box
    return (f'<path transform="translate({x},{y}) scale({k:.3f})" d="{path}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')


def doodle(path, color, x, y, size):
    """A line icon drawn twice, slightly offset, so it looks like crayon."""
    return (f'<g opacity=".4">{stroke(path, color, x + 1.8, y + 1.4, size, 48, 4.6)}</g>'
            f'{stroke(path, color, x, y, size, 48, 3)}')


def crayon(color, x, y, scale=1.0, angle=0, delay=0.0):
    """A little crayon, tip down, that dances in place."""
    return (f'<g transform="translate({x},{y}) rotate({angle}) scale({scale})">'
            f'<g class="dance" style="animation-delay:{delay:.2f}s">'
            f'<rect x="-6" y="-18" width="12" height="28" rx="2.5" fill="{color}"/>'
            f'<rect x="-6" y="-12" width="12" height="15" fill="#fff" fill-opacity=".38"/>'
            f'<path d="M-6 -8h12 M-6 -1h12" stroke="#111" stroke-opacity=".45" stroke-width="1.4"/>'
            f'<path d="M-6 10h12L2 19h-4z" fill="{color}"/>'
            f'<path d="M-2.4 17h4.8L0 21z" fill="{color}" stroke="#111" stroke-opacity=".25"/>'
            f'</g></g>')


def squiggle(color, x, y, length=60, delay=0.0):
    """A crayon scribble that keeps drawing itself."""
    step = length / 6
    d = f"M{x} {y}" + "".join(f" q{step / 2:.1f} {-6 if i % 2 == 0 else 6} {step:.1f} 0" for i in range(6))
    return (f'<path d="{d}" pathLength="100" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round" '
            f'stroke-dasharray="100" style="animation:scribble 3.6s ease-in-out {delay:.2f}s infinite"/>')


SCRIBBLE_CSS = "@keyframes scribble{0%{stroke-dashoffset:100}45%,70%{stroke-dashoffset:0}100%{stroke-dashoffset:-100}}"


def slow(text, factor):
    """Stretch every CSS animation duration and delay in an SVG by `factor`."""
    def times(m):
        return f"{float(m.group(1)) * factor:g}{m.group(2)}"

    def declaration(m):
        return m.group(1) + re.sub(r"(?<![\w.#])(-?(?:\d+(?:\.\d+)?|\.\d+))(ms|s)\b", times, m.group(2))

    return re.sub(r"""(animation(?:-delay|-duration)?\s*:)([^;{}"']+)""", declaration, text)


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable(color, background, toward, minimum=2.4):
    """Blend a brand colour toward `toward` until it shows up on the background."""
    for step in range(11):
        mixed = "#" + "".join(
            f"{round(int(color[i:i + 2], 16) * (1 - step / 10) + int(toward[i:i + 2], 16) * step / 10):02X}"
            for i in (1, 3, 5))
        if contrast(mixed, background) >= minimum:
            return mixed
    return toward
