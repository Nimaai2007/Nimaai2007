#!/usr/bin/env python3
"""
Profile generator: writes every animated SVG in assets/{dark,light}/ and README.md.

    python tools/build.py                 rebuild everything
    python tools/build.py --photo me.png  use a specific photo
    python tools/build.py --no-download   never try to fetch the photo

Photo order: assets/photo.(png|jpg|jpeg|webp) -> PHOTO_URL download -> "RN" monogram.
Edit the CONFIG block below, run the script, commit assets/ and README.md.
"""
import argparse
import base64
import io
import math
import textwrap
import urllib.request
from pathlib import Path
from string import Template
from xml.sax.saxutils import escape

from art import (CRAYONS, DANCE_CSS, DOODLES, GLYPHS, LOGOS, SCRIBBLE_CSS,
                 contrast, crayon, doodle, readable, squiggle, stroke)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# =============================== CONFIG ===============================
USER = "Nimaai2007"
SITE = "https://ritwiknimaai.vercel.app/"
PHOTO_URL = SITE + "images/image.png"
PHOTO_FOCUS = 0.5    # crop a square from a tall photo: 0 = top, 1 = bottom
PHOTO_PX = 416       # embedded photo size: 2x the 208px circle in the hero
PHOTO_QUALITY = 78   # JPEG quality: lower = smaller file
CONTACT = SITE + "#contact"

NAME_TOP, NAME_BOTTOM = "RITWIK", "NIMAAI"
ROLE = "M.Sc. Artificial Intelligence & Machine Learning"
SCHOOL = "Coimbatore Institute of Technology"
TAGLINE = "I build ML systems and full-stack apps."
STATUS = "Open to AI/ML internships"
MARQUEE = "RITWIK NIMAAI \u00a0\u2022\u00a0 AI & ML \u00a0\u2022\u00a0 OPEN TO INTERNSHIPS \u00a0\u2022\u00a0 "
ORBIT = ["Python", "FastAPI", "Neo4j"]

NOW_1 = "Now: fine-tuning an LLM to summarize documents and extract information from a Neo4j graph."
NOW_2 = "Open to remote or on-site AI/ML internships across India."

# (label, url, pill width)
LINKS = [
    ("Website", SITE, 128),
    ("GitHub", f"https://github.com/{USER}", 118),
    ("LinkedIn", "https://www.linkedin.com/in/ritwik-nimaai-8b8585374", 128),
    ("Email", "mailto:ritwiknimaai@gmail.com", 108),
]

# (title, short description, stack, url, group)
PROJECTS = [
    ("TRACE", "Compliance platform that finds conflicts and gaps, and cites its evidence.",
     "Next.js \u00b7 FastAPI \u00b7 Neo4j", "https://github.com/hayk015/TRACE", "Selected"),
    ("AERIS", "Emergency routing prototype with A*, D* Lite replanning and safe stops.",
     "Python \u00b7 FastAPI \u00b7 Leaflet", f"https://github.com/{USER}/AERIS", "Selected"),
    ("Event Scrapper", "Scrapes fests and hackathons, cleans them with an LLM, serves an API.",
     "Python \u00b7 Temporal \u00b7 Gemini", f"https://github.com/{USER}/Event_Scapper", "Extended"),
    ("Signify", "Sign language video to grammatical English, with speech output.",
     "OpenCV \u00b7 MediaPipe \u00b7 CNN + LSTM", f"https://github.com/{USER}/Signify", "Extended"),
    ("Job Trend Analyzer", "Offline resume skill extraction, job matching and gap scores.",
     "spaCy \u00b7 TF-IDF \u00b7 LightGBM", f"https://github.com/{USER}/Resume-Job-analyzer-ML-model", "Extended"),
    ("Portfolio", "Personal site with scroll-driven motion and an AI/ML focus.",
     "HTML5 \u00b7 CSS3 \u00b7 JavaScript", f"https://github.com/{USER}/Ritwiknimaai", "Extended"),
]

# "Tools I work with": (group, [(label, icon)]). An icon is a key in
# tools/icons.json (brand logo) or in art.GLYPHS (line drawing).
TOOL_GROUPS = [
    ("Languages & Web", [("Python", "python"), ("JavaScript", "javascript"), ("HTML5", "html5"), ("CSS3", "css")]),
    ("Frontend & Backend", [("React", "react"), ("Next.js", "nextdotjs"), ("FastAPI", "fastapi"),
                            ("Streamlit", "streamlit"), ("Tkinter", "window")]),
    ("AI, ML & Vision", [("OpenCV", "opencv"), ("MediaPipe", "mediapipe"), ("spaCy", "spacy"),
                         ("LightGBM", "tree"), ("ANN", "network"), ("BiLSTM", "loop"),
                         ("CNN + LSTM", "layers"), ("TinyML", "chip")]),
    ("Data, Hardware & Automation", [("PostgreSQL", "postgresql"), ("SQLite", "sqlite"), ("Neo4j", "neo4j"),
                                     ("Temporal", "temporal"), ("ESP32", "espressif"), ("WiFi CSI", "wifi"),
                                     ("n8n", "n8n"), ("Claude API", "claude")]),
]

CTA_1, CTA_2, CTA_BUTTON = "You\u2019ve got an idea.", "I\u2019ve got the code.", "Say hello"
FOOTER = "\u00a9 2026 Ritwik Nimaai \u00b7 CIT Coimbatore \u00b7 AI & ML"

# Colours, from the portfolio stylesheet: ink #0A0A0A, cream #F0EBE0, gold #E4B36D.
# `mark` is the gold used for data (darker on light so it stays readable).
THEMES = {
    "dark": dict(bg="#0E0E11", card="#17171C", line="#2B2B33", text="#F3F1EC", muted="#9A9AA6",
                 accent="#F5F2EA", on_accent="#0E0E11", gold="#E4B36D", mark="#E4B36D", glow="#F5F2EA"),
    "light": dict(bg="#FFFFFF", card="#F4F4F5", line="#E1E1E6", text="#15151A", muted="#5E5E69",
                  accent="#0A0A0A", on_accent="#F0EBE0", gold="#E4B36D", mark="#9A6A1F", glow="#E4B36D"),
}
# =============================== /CONFIG ==============================

BASE_CSS = Template("""
.d{font-family:'Arial Black','Helvetica Neue',Arial,sans-serif;font-weight:900}
.h{font-family:'Helvetica Neue',Arial,sans-serif;font-weight:800}
.s{font-family:-apple-system,'Segoe UI','Helvetica Neue',Arial,sans-serif}
.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace}
.t{fill:$text}.mu{fill:$muted}.ac{fill:$accent}
.ring{transform-box:fill-box;transform-origin:center}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes spinr{to{transform:rotate(-360deg)}}
@keyframes ping{0%{transform:scale(1);opacity:.7}100%{transform:scale(3.4);opacity:0}}
@keyframes drift{50%{transform:translate(34px,-24px)}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media (prefers-reduced-motion: reduce){*{animation:none!important}}
""")


def esc(s):
    return escape(s, {'"': "&quot;"})


def wrap(text, width, max_lines):
    lines = textwrap.wrap(text, width)
    if len(lines) > max_lines:
        print(f"  warning: text too long ({len(lines)} lines > {max_lines}): {text[:40]}...")
        lines = lines[:max_lines]
    return lines


def svg(w, h, inner, t, alt, css="", defs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(alt)}">'
        f'<title>{esc(alt)}</title><defs>{defs}</defs>'
        f'<style>{BASE_CSS.safe_substitute(t)}{css}</style>{inner}</svg>'
    )


# ------------------------------- photo --------------------------------
def load_photo(explicit, allow_download):
    path = Path(explicit) if explicit else None
    if path is None:
        path = next((ASSETS / f"photo.{e}" for e in ("png", "jpg", "jpeg", "webp")
                     if (ASSETS / f"photo.{e}").exists()), None)
    if path is None and allow_download:
        try:
            req = urllib.request.Request(PHOTO_URL, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=20).read()
            ASSETS.mkdir(exist_ok=True)
            path = ASSETS / "photo.png"
            path.write_bytes(data)
            print(f"  photo downloaded from {PHOTO_URL}")
        except Exception as exc:  # network, 404, anything
            print(f"  photo download failed ({exc}); using the RN monogram")
    if path is None:
        return None
    try:
        from PIL import Image
    except ImportError:
        # never embed the original file: a camera photo makes hero.svg many MB
        raise SystemExit("Pillow is required: pip install -r tools/requirements.txt")
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    side = min(w, h)
    left, top = (w - side) // 2, int((h - side) * PHOTO_FOCUS)
    im = im.crop((left, top, left + side, top + side)).resize((PHOTO_PX, PHOTO_PX), Image.LANCZOS)
    buf = io.BytesIO()
    if im.getchannel("A").getextrema()[0] < 255:
        im.save(buf, "WEBP", quality=PHOTO_QUALITY, method=6)  # keeps transparency, far smaller than PNG
        mime = "image/webp"
    else:
        im.convert("RGB").save(buf, "JPEG", quality=PHOTO_QUALITY, optimize=True, progressive=True)
        mime = "image/jpeg"
    raw = buf.getvalue()
    print(f"  photo: {path.name} ({len(raw) // 1024} KB embedded)")
    return mime, base64.b64encode(raw).decode()


# ------------------------------- assets -------------------------------
def hero(t, photo):
    W, H = 900, 440
    cx, cy, r = 722, 190, 104
    if photo:
        face = (f'<clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{t["card"]}"/>'
                f'<image xlink:href="data:{photo[0]};base64,{photo[1]}" x="{cx - r}" y="{cy - r}" '
                f'width="{2 * r}" height="{2 * r}" clip-path="url(#pc)" preserveAspectRatio="xMidYMid slice"/>')
    else:
        face = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{t["card"]}"/>'
                f'<text x="{cx}" y="{cy + 26}" text-anchor="middle" class="d" font-size="76" fill="{t["accent"]}">RN</text>')
    chips = ""
    for i, label in enumerate(ORBIT):
        a = math.radians(-90 + i * 360 / len(ORBIT))
        x, y = cx + 128 * math.cos(a), cy + 128 * math.sin(a)
        cw = len(label) * 8 + 24
        chips += (f'<g transform="translate({x:.1f},{y:.1f})"><g class="ring" style="animation:spinr 32s linear infinite">'
                  f'<rect x="{-cw / 2}" y="-13" width="{cw}" height="26" rx="13" fill="{t["card"]}" fill-opacity=".62" stroke="{t["accent"]}" stroke-opacity=".45" stroke-width="1.5"/>'
                  f'<rect x="{-cw / 2}" y="-13" width="{cw}" height="26" rx="13" pathLength="100" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linecap="round" stroke-dasharray="20 30" style="animation:runp 3s linear {i * -.6:.1f}s infinite"/>'
                  f'<text x="0" y="4.5" text-anchor="middle" class="s t" font-size="12.5" font-weight="700" opacity=".82">{esc(label)}</text></g></g>')
    marquee = "".join(
        f'<text x="{x}" y="424" textLength="900" lengthAdjust="spacing" xml:space="preserve" class="d" '
        f'font-size="19" fill="{t["on_accent"]}">{esc(MARQUEE)}</text>' for x in (0, 900))
    # moving lines, all in the accent colour. Each dash pattern repeats exactly over its keyframe.
    css = ("@keyframes slide{to{transform:translateX(-900px)}}"
           "@keyframes run{to{stroke-dashoffset:-200}}"
           "@keyframes runp{to{stroke-dashoffset:-100}}"
           "@keyframes stripes{to{transform:translateX(64px)}}"
           "@keyframes halo{0%{transform:scale(1);opacity:.7}100%{transform:scale(1.24);opacity:0}}"
           "@keyframes blink{50%{opacity:0}}")
    flow = "".join(
        f'<path d="{d}" fill="none" stroke="{t["accent"]}" stroke-width="1.6" stroke-linecap="round" '
        f'stroke-opacity=".28" stroke-dasharray="130 70" style="animation:run {sec}s linear infinite {way}"/>'
        for d, sec, way in (
            ("M-20 112C170 40 330 170 520 96S800 20 930 96", 5, "normal"),
            ("M-20 342C190 420 370 300 560 356S800 396 930 300", 7, "reverse"),
            ("M470 -20C560 90 500 250 610 410", 6, "normal")))
    stripes = "".join(f'<path d="M{x} 180l50 -90" stroke="{t["bg"]}" stroke-width="3.5" stroke-opacity=".3"/>'
                      for x in range(-86, 480, 32))
    top_name = (f'x="42" y="172" textLength="430" lengthAdjust="spacingAndGlyphs" class="d" font-size="92"')
    low_name = (f'x="42" y="260" textLength="430" lengthAdjust="spacingAndGlyphs" class="d" font-size="92" '
                f'fill="none" stroke="{t["accent"]}" stroke-linejoin="round" stroke-linecap="round"')
    defs = (f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="24"/></clipPath>'
            f'<radialGradient id="g1"><stop offset="0" stop-color="{t["glow"]}" stop-opacity=".30"/>'
            f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>'
            f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.2" fill="{t["line"]}"/></pattern>'
            f'<clipPath id="nc"><text {top_name}>{esc(NAME_TOP)}</text></clipPath>')
    inner = f'''<g clip-path="url(#hc)">
<rect width="{W}" height="{H}" fill="{t["bg"]}"/>
<rect width="{W}" height="{H}" fill="url(#dots)" opacity=".7"/>
<circle cx="760" cy="120" r="250" fill="url(#g1)" style="animation:drift 14s ease-in-out infinite"/>
<circle cx="90" cy="430" r="170" fill="url(#g1)" opacity=".6" style="animation:drift 18s ease-in-out infinite reverse"/>
{flow}
<rect x="44" y="40" width="262" height="36" rx="18" fill="{t["card"]}" stroke="{t["line"]}"/>
<rect x="44" y="40" width="262" height="36" rx="18" pathLength="100" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linecap="round" stroke-dasharray="18 32" style="animation:runp 4s linear infinite"/>
<circle cx="66" cy="58" r="5" fill="{t["accent"]}"/>
<circle cx="66" cy="58" r="5" fill="{t["accent"]}" class="ring" style="animation:ping 2.2s ease-out infinite"/>
<text x="82" y="63" class="s t" font-size="14" font-weight="600">{esc(STATUS)}</text>
<text {top_name} transform="translate(6,6)" style="fill:none" stroke="{t["accent"]}" stroke-opacity=".65" stroke-width="1.6" stroke-dasharray="34 16" stroke-linecap="round"><animate attributeName="stroke-dashoffset" from="0" to="-200" dur="5s" repeatCount="indefinite"/>{esc(NAME_TOP)}</text>
<text {top_name} style="fill:{t["text"]}">{esc(NAME_TOP)}</text>
<g clip-path="url(#nc)"><g style="animation:stripes 1.6s linear infinite">{stripes}</g></g>
<text {low_name} stroke-width="2" stroke-opacity=".4">{esc(NAME_BOTTOM)}</text>
<text {low_name} stroke-width="3.2" stroke-dasharray="120 80" style="animation:run 3.2s linear infinite">{esc(NAME_BOTTOM)}</text>
<path d="M44 275H472" stroke="{t["accent"]}" stroke-width="3" stroke-linecap="round" stroke-dasharray="60 14 6 20" style="animation:run 4s linear infinite"/>
<text x="44" y="302" class="s t" font-size="18" font-weight="600">{esc(ROLE)}</text>
<text x="44" y="327" class="s mu" font-size="15">{esc(SCHOOL)}</text>
<text x="44" y="362" textLength="296" class="s t" font-size="16">{esc(TAGLINE)}</text>
<rect x="346" y="348" width="9" height="17" fill="{t["accent"]}" style="animation:blink 1s step-end infinite"/>
<circle cx="{cx}" cy="{cy}" r="124" fill="none" stroke="{t["accent"]}" stroke-opacity=".45" stroke-width="1.5" stroke-dasharray="3 9" stroke-linecap="round" class="ring" style="animation:spin 20s linear infinite"/>
<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="{t["accent"]}" stroke-width="2" class="ring" style="animation:halo 2.8s ease-out infinite"/>
<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-opacity=".45"/>
<circle cx="{cx}" cy="{cy}" r="{r + 5}" pathLength="100" fill="none" stroke="{t["accent"]}" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="22 28" style="animation:runp 3.6s linear infinite"/>
{face}
<g class="ring" style="transform-origin:{cx}px {cy}px;transform-box:view-box;animation:spin 32s linear infinite">{chips}</g>
<rect y="392" width="{W}" height="48" fill="{t["accent"]}"/>
<g style="animation:slide 26s linear infinite">{marquee}</g>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="{t["line"]}"/>'''
    return svg(W, H, inner, t, f"{NAME_TOP.title()} {NAME_BOTTOM.title()}: {ROLE}. {TAGLINE}", css, defs)


def pill(label, w, t):
    glyph = {"Website": "globe", "GitHub": "code", "LinkedIn": "person", "Email": "mail"}.get(label, "star")
    inner = (f'<rect x=".5" y=".5" width="{w - 1}" height="39" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/>'
             f'<g class="dance">{stroke(GLYPHS[glyph], t["mark"], 14, 11, 18)}</g>'
             f'<text x="40" y="25" class="s t" font-size="14" font-weight="700">{esc(label)}</text>')
    return svg(w, 40, inner, t, label, DANCE_CSS)


def now(t):
    inner = f'''<rect x=".5" y=".5" width="899" height="91" rx="18" fill="{t["card"]}" stroke="{t["line"]}"/>
<circle cx="38" cy="46" r="6" fill="{t["accent"]}"/>
<circle cx="38" cy="46" r="6" fill="{t["accent"]}" class="ring" style="animation:ping 2.2s ease-out infinite"/>
<text x="64" y="42" class="s t" font-size="16" font-weight="600">{esc(NOW_1)}</text>
<text x="64" y="66" class="s mu" font-size="14.5">{esc(NOW_2)}</text>'''
    return svg(900, 92, inner, t, f"{NOW_1} {NOW_2}")


def section(title, meta, t):
    inner = f'''<text x="0" y="36" class="h t" font-size="28">{esc(title)}</text>
<text x="900" y="34" text-anchor="end" class="m mu" font-size="12.5">{esc(meta)}</text>
<line x1="0" y1="52" x2="900" y2="52" stroke="{t["line"]}" stroke-width="1.5"/>
<rect x="0" y="50" width="64" height="4" rx="2" fill="{t["accent"]}"/>
{crayon(CRAYONS[len(title) % len(CRAYONS)], len(title) * 16 + 28, 26, .85, 30)}'''
    return svg(900, 62, inner, t, title, DANCE_CSS)


def project(p, t):
    title, desc, stack_text, _url, _group = p
    W, H = 392, 132
    i = [x[0] for x in PROJECTS].index(title)
    color = CRAYONS[i % len(CRAYONS)]
    icon = readable(color, t["card"], t["text"])
    d = "".join(f'<text x="88" y="{65 + n * 18}" class="s t" font-size="12.5">{esc(l)}</text>'
                for n, l in enumerate(wrap(desc, 40, 2)))
    inner = f'''<g clip-path="url(#cc)">
<rect width="{W}" height="{H}" fill="{t["card"]}"/>
<rect class="sheen" x="-130" y="-20" width="90" height="{H + 40}" fill="url(#sh)" style="animation-delay:{i * .55:.2f}s"/>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
<rect x="1.5" y="1.5" width="{W - 3}" height="{H - 3}" rx="17.5" pathLength="100" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-dasharray="16 34" style="animation:run 7s linear infinite"/>
<circle cx="44" cy="62" r="29" fill="{color}" fill-opacity=".14" class="ring" style="animation:pulse 2.6s ease-in-out {i * .3:.2f}s infinite"/>
<g class="dance" style="animation-delay:{i * -.35:.2f}s">{doodle(DOODLES.get(title, GLYPHS["star"]), icon, 24, 42, 40)}</g>
<text x="88" y="38" class="h t" font-size="20">{esc(title)}</text>
{d}
<text x="88" y="109" class="m mu" font-size="11">{esc(stack_text)}</text>
{squiggle(color, 24, 109, 40, i * .4)}
{crayon(color, W - 30, 30, .8, 28, i * -.4)}'''
    css = (DANCE_CSS + SCRIBBLE_CSS +
           ".sheen{animation:sheen 5.5s ease-in-out infinite}"
           "@keyframes sheen{0%{transform:translateX(0) skewX(-14deg)}55%,100%{transform:translateX(640px) skewX(-14deg)}}"
           "@keyframes run{to{stroke-dashoffset:-100}}"
           "@keyframes pulse{50%{transform:scale(1.16)}}")
    defs = (f'<clipPath id="cc"><rect width="{W}" height="{H}" rx="19"/></clipPath>'
            f'<linearGradient id="sh"><stop offset="0" stop-color="{color}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{color}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient>')
    return svg(W, H, inner, t, f"{title}: {desc} Stack: {stack_text}", css, defs)


def tools(t):
    W, GROUP_H, STEP, TILE = 900, 150, 102, 64
    out = ""
    n = 0
    for g, (group, items) in enumerate(TOOL_GROUPS):
        top = g * GROUP_H
        out += f'<text x="{W / 2}" y="{top + 24}" text-anchor="middle" class="h t" font-size="18">{esc(group)}</text>'
        out += crayon(CRAYONS[g % len(CRAYONS)], W / 2 - len(group) * 5.2 - 28, top + 17, .62, -32, g * -.3)
        out += crayon(CRAYONS[(g + 3) % len(CRAYONS)], W / 2 + len(group) * 5.2 + 28, top + 17, .62, 32, g * -.7)
        left = (W - (len(items) * STEP - (STEP - TILE))) / 2
        for i, (label, key) in enumerate(items):
            x, y = left + i * STEP, top + 42
            if key in LOGOS:
                brand = LOGOS[key]["hex"]
                backing = ""
                if key == "javascript":  # keep the real yellow, with dark letters behind it
                    color = brand
                    backing = f'<rect x="{x + 16}" y="{y + 16}" width="32" height="32" fill="#222222"/>'
                elif contrast(brand, "#000000") < 1.6 and contrast(brand, t["card"]) < 2.4:  # black logos on dark
                    color = t["text"]
                else:
                    color = readable(brand, t["card"], t["text"])
                mark = backing + f'<path transform="translate({x + 15},{y + 15}) scale({34 / 24:.4f})" d="{LOGOS[key]["path"]}" fill="{color}"/>'
            else:
                color = readable(CRAYONS[n % len(CRAYONS)], t["card"], t["text"])
                mark = stroke(GLYPHS[key], color, x + 14, y + 14, 36)
            out += (f'<g class="dance" style="animation-delay:{n * -.17:.2f}s">'
                    f'<rect x="{x}" y="{y}" width="{TILE}" height="{TILE}" rx="16" fill="{t["card"]}" stroke="{t["line"]}"/>'
                    f'{mark}</g>'
                    f'<text x="{x + TILE / 2}" y="{y + TILE + 18}" text-anchor="middle" class="s mu" font-size="11.5" font-weight="600">{esc(label)}</text>')
            n += 1
    alt = "Tools I work with. " + " ".join(f"{g}: {', '.join(l for l, _ in items)}." for g, items in TOOL_GROUPS)
    return svg(W, GROUP_H * len(TOOL_GROUPS), out, t, alt, DANCE_CSS)


def cta(t):
    inner = f'''<rect x=".5" y=".5" width="899" height="219" rx="24" fill="{t["card"]}" stroke="{t["line"]}"/>
<circle cx="820" cy="30" r="190" fill="url(#g1)" style="animation:drift 14s ease-in-out infinite"/>
<text x="44" y="98" class="d t" font-size="44">{esc(CTA_1)}</text>
<text x="44" y="150" class="d" font-size="44" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linejoin="round">{esc(CTA_2)}</text>
<g transform="translate(640,120)">
<rect width="216" height="56" rx="28" fill="{t["accent"]}"/>
<rect width="216" height="56" rx="28" fill="none" stroke="{t["accent"]}" stroke-width="2" class="ring" style="animation:ping 2.4s ease-out infinite"/>
<text x="108" y="35" text-anchor="middle" class="h" font-size="18" fill="{t["on_accent"]}">{esc(CTA_BUTTON)}</text></g>'''
    defs = (f'<radialGradient id="g1"><stop offset="0" stop-color="{t["glow"]}" stop-opacity=".28"/>'
            f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>')
    return svg(900, 220, inner, t, f"{CTA_1} {CTA_2} {CTA_BUTTON}", "", defs)


def build_theme(name, t, photo):
    out = ASSETS / name
    out.mkdir(parents=True, exist_ok=True)
    files = {"hero": hero(t, photo), "now": now(t),
             "s-selected": section("Selected work", "2 projects", t),
             "s-extended": section("Extended builds", "4 projects", t),
             "s-tools": section("Tools I work with", f"{sum(len(i) for _, i in TOOL_GROUPS)} and counting", t),
             "s-analytics": section("GitHub analytics", "refreshes every 12 hours", t),
             "s-public": section("Building in public", "live contribution graph", t),
             "tools": tools(t), "cta": cta(t)}
    for label, _u, w in LINKS:
        files[f"l-{label.lower()}"] = pill(label, w, t)
    for p in PROJECTS:
        files[f"p-{p[0].lower().replace(' ', '-')}"] = project(p, t)
    for fname, content in files.items():
        (out / f"{fname}.svg").write_text(content, encoding="utf-8")
    for old in out.glob("*.svg"):  # drop panels that are no longer generated
        if old.stem not in files:
            old.unlink()
    return len(files)


# ------------------------------- README -------------------------------
def pic(name, alt, w, href=None):
    img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/dark/{name}.svg">'
           f'<img src="assets/light/{name}.svg" alt="{esc(alt)}" width="{w}"></picture>')
    return f'<a href="{esc(href)}">{img}</a>' if href else img


def build_readme():
    links = " ".join(pic(f"l-{l.lower()}", l, w, u) for l, u, w in LINKS)

    def cards(projects):
        imgs = [pic("p-" + p[0].lower().replace(" ", "-"), f"{p[0]}: {p[1]}", 392, p[3]) for p in projects]
        return "\n".join(f'<p align="center">{imgs[i]} {imgs[i + 1]}</p>' for i in range(0, len(imgs), 2))

    sel = [p for p in PROJECTS if p[4] == "Selected"]
    ext = [p for p in PROJECTS if p[4] != "Selected"]
    hdr = lambda n, a: f'<p align="center">{pic(n, a, 900)}</p>'
    snake_base = f"https://raw.githubusercontent.com/{USER}/{USER}/output"
    tool_alt = "Tools I work with. " + " ".join(f"{g}: {', '.join(l for l, _ in i)}." for g, i in TOOL_GROUPS)
    analytics = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{snake_base}/analytics-dark.svg">'
                 f'<img src="{snake_base}/analytics-light.svg" alt="GitHub analytics: stats, top languages, contributions and streaks" width="900"></picture>')
    snake = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{snake_base}/snake-dark.svg">'
             f'<img src="{snake_base}/snake-light.svg" alt="Contribution graph being eaten by a snake" width="900"></picture>')

    return f"""<!-- Generated by tools/build.py. Edit the CONFIG block there, then run: python tools/build.py -->
<p align="center">{pic("hero", f"{NAME_TOP.title()} {NAME_BOTTOM.title()}: {ROLE}. {TAGLINE}", 900, SITE)}</p>
<p align="center">{links}</p>
<p align="center">{pic("now", NOW_1 + " " + NOW_2, 900)}</p>

{hdr("s-selected", "Selected work")}
{cards(sel)}

{hdr("s-extended", "Extended builds")}
{cards(ext)}

{hdr("s-tools", "Tools I work with")}
<p align="center">{pic("tools", tool_alt, 900)}</p>

{hdr("s-analytics", "GitHub analytics")}
<p align="center">{analytics}</p>

{hdr("s-public", "Building in public")}
<p align="center">{snake}</p>

<p align="center">{pic("cta", f"{CTA_1} {CTA_2} {CTA_BUTTON}", 900, CONTACT)}</p>

<p align="center"><sub>{esc(FOOTER)}</sub></p>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo", help="path to a photo to embed in the hero")
    ap.add_argument("--no-download", action="store_true", help="skip fetching the photo from PHOTO_URL")
    args = ap.parse_args()
    print("Building profile...")
    photo = load_photo(args.photo, not args.no_download)
    for name, theme in THEMES.items():
        n = build_theme(name, theme, photo)
        print(f"  assets/{name}: {n} svgs")
    (ROOT / "README.md").write_text(build_readme(), encoding="utf-8")
    print("  README.md written. Commit README.md and assets/.")


if __name__ == "__main__":
    main()
