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
import urllib.request
from pathlib import Path
from string import Template
from xml.sax.saxutils import escape

from art import CRAYONS, DANCE_CSS, GLYPHS, LOGOS, contrast, crayon, readable, slow, stroke

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# =============================== CONFIG ===============================
USER = "Nimaai2007"
SITE = "https://ritwiknimaai.vercel.app/"
PHOTO_URL = SITE + "images/image.png"
PHOTO_FOCUS = 0.5    # crop a square from a tall photo: 0 = top, 1 = bottom
PHOTO_PX = 416       # embedded photo size: 2x the 208px circle in the hero
PHOTO_QUALITY = 78   # JPEG quality: lower = smaller file
SLOWDOWN = 2.5       # animation pace for every SVG: 1 = original speed, higher = slower
CONTACT = SITE + "#contact"

NAME_TOP, NAME_BOTTOM = "RITWIK", "NIMAAI"
ROLE = "M.Sc. Artificial Intelligence & Machine Learning"
SCHOOL = "Coimbatore Institute of Technology"
TAGLINE = "I build ML systems and full-stack apps."
STATUS = "Open to AI/ML internships"
ORBIT = ["Python", "FastAPI", "Neo4j"]   # labels circling the photo

NOW_1 = "Now: fine-tuning an LLM to summarize documents and extract information from a Neo4j graph."
NOW_2 = "Open to remote or on-site AI/ML internships across India."

# (label, url, pill width)
LINKS = [
    ("Website", SITE, 128),
    ("GitHub", f"https://github.com/{USER}", 118),
    ("LinkedIn", "https://www.linkedin.com/in/ritwik-nimaai-8b8585374", 128),
    ("Email", "mailto:ritwiknimaai@gmail.com", 108),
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

# Hero colours (same on both GitHub themes)
HERO_BG, HERO_CREAM, HERO_GREY = "#363636", "#F3F1EC", "#96969C"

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


def svg(w, h, inner, t, alt, css="", defs=""):
    return slow((
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(alt)}">'
        f'<title>{esc(alt)}</title><defs>{defs}</defs>'
        f'<style>{BASE_CSS.safe_substitute(t)}{css}</style>{inner}</svg>'
    ), SLOWDOWN)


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
def shine(key, texts, width, height, colour, seconds=3.2, delay=0.0, y=0, x=0):
    """A soft band of colour that keeps sweeping across some text. Returns (defs, body, css)."""
    band = 110
    defs = (f'<clipPath id="{key}">{texts}</clipPath>'
            f'<linearGradient id="{key}g"><stop offset="0" stop-color="{colour}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{colour}"/><stop offset="1" stop-color="{colour}" stop-opacity="0"/></linearGradient>')
    body = (f'<g clip-path="url(#{key})"><rect x="{x - band}" y="{y}" width="{band}" height="{height}" fill="url(#{key}g)" '
            f'style="animation:{key} {seconds}s ease-in-out {delay}s infinite"/></g>')
    css = f"@keyframes {key}{{0%{{transform:translateX(0)}}65%,100%{{transform:translateX({width + band}px)}}}}"
    return defs, body, css


# Hand-lettered script for the name. Cap top 0, x-height 70, baseline 170.
# letter: (advance width, x of the dot or None, [(tone, path)]) with "c" = off-white, "k" = light grey
SCRIPT = {
    "R": (112, None, [("c", "M30 8C32 60 26 122 14 170"),
                      ("c", "M10 56C-6 52-10 34 2 21C16 4 46-3 70 4C100 14 110 46 90 68C76 84 52 90 28 86"),
                      ("k", "M40 87C68 92 72 134 86 156C96 172 112 170 120 154")]),
    "i": (30, 11, [("c", "M12 74C13 104 6 134 10 154C14 174 30 172 38 158")]),
    "t": (62, None, [("c", "M28 24C30 70 18 130 25 153C32 176 56 172 66 154"),
                     ("k", "M2 76C16 62 34 80 58 68")]),
    "w": (118, None, [("c", "M6 74C-2 116 0 170 28 170C52 170 56 128 56 98"),
                      ("k", "M56 98C54 134 58 170 82 170C112 170 118 120 106 92C98 72 112 60 130 68")]),
    "k": (76, None, [("c", "M20 6C22 60 16 120 8 170"),
                     ("k", "M70 72C56 102 36 118 14 122"),
                     ("c", "M30 118C56 118 44 170 68 170C76 170 82 164 86 154")]),
    "N": (146, None, [("c", "M2 46C-4 18 24 0 34 20C40 36 30 120 20 170"),
                      ("k", "M34 22C52 64 76 124 94 160"),
                      ("c", "M94 160C102 176 112 160 112 134C112 98 112 66 120 38C127 12 144 2 158 14")]),
    "m": (130, None, [("c", "M10 72C12 104 8 138 6 170"),
                      ("k", "M9 108C18 74 62 60 62 100C62 126 60 150 60 170"),
                      ("c", "M62 108C72 74 116 60 114 100C113 126 108 146 116 160C122 172 136 168 140 156")]),
    "a": (96, None, [("c", "M74 92C62 68 28 66 12 96C-4 128 6 170 40 170C68 170 82 144 76 120C70 100 44 100 38 118C34 132 46 142 58 134"),
                     ("k", "M84 72C86 104 74 140 82 160C90 176 104 168 108 156")]),
}


def hero(t, photo):
    """The name writes itself in script, dots bounce in, a flourish underlines it, then it unwrites."""
    W, H = 900, 458
    cx, cy, r = 716, 220, 108
    scale, left, gap = 0.7, 58, 26
    cream, grey, bg = HERO_CREAM, HERO_GREY, HERO_BG
    cycle = 4.8  # SLOWDOWN stretches this to 12 s

    words = [(NAME_TOP.title(), 70), (NAME_BOTTOM.title(), 200)]
    missing = sorted(set("".join(w for w, _ in words)) - set(SCRIPT))
    if missing:
        raise SystemExit(f"add these letters to SCRIPT in tools/build.py: {missing}")
    total = sum(len(SCRIPT[ch][2]) for word, _ in words for ch in word)
    frames = []

    def line(key, d, colour, width, start, length, end, fade=4):
        """One stroke that draws from `start` to `start+length` % and retracts at `end` %."""
        frames.append(f"@keyframes {key}{{0%,{start:.2f}%{{stroke-dashoffset:101}}"
                      f"{start + length:.2f}%,{end:.2f}%{{stroke-dashoffset:0}}"
                      f"{end + fade:.2f}%,100%{{stroke-dashoffset:101}}}}")
        return (f'<path d="{d}" pathLength="100" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" '
                f'stroke-linejoin="round" stroke-dasharray="100 200" style="animation:{key} {cycle}s ease-in-out infinite"/>')

    def sparks(key, x, y, at, angles=(-150, -112, -68, -30), inner=20, outer=34):
        frames.append(f"@keyframes {key}{{0%,{at - .1:.2f}%{{opacity:0;transform:scale(.4)}}"
                      f"{at:.2f}%{{opacity:1;transform:scale(.75)}}{at + 7:.2f}%{{opacity:0;transform:scale(1.4)}}100%{{opacity:0}}}}")
        rays = "".join(
            f'<line x1="{inner * math.cos(math.radians(a)):.1f}" y1="{inner * math.sin(math.radians(a)):.1f}" '
            f'x2="{outer * math.cos(math.radians(a)):.1f}" y2="{outer * math.sin(math.radians(a)):.1f}"/>' for a in angles)
        return (f'<g transform="translate({x},{y})"><g opacity="0" stroke="{cream}" stroke-width="4.5" stroke-linecap="round" '
                f'style="animation:{key} {cycle}s ease-out infinite">{rays}</g></g>')

    name, n, dots = "", 0, 0
    for word, top in words:
        x, ink = 0, ""
        for ch in word:
            advance, dot, strokes = SCRIPT[ch]
            letter = ""
            for tone, d in strokes:
                a = 3 + 29 * n / (total - 1)            # written in reading order
                u = 83 + 9 * (total - 1 - n) / (total - 1)  # unwritten last-first
                if tone == "c":  # a grey line runs just ahead of the off-white one
                    letter += line(f"g{n}", d, grey, 14, a - 2, 7, u + 1.6)
                letter += line(f"s{n}", d, cream if tone == "c" else grey, 17, a, 7, u)
                n += 1
            if dot is not None:
                land = a + 8
                frames.append(f"@keyframes d{dots}{{0%,{land - 4:.2f}%{{opacity:0;transform:translateY(-70px)}}"
                              f"{land - 3.9:.2f}%{{opacity:1}}{land:.2f}%{{transform:translateY(0)}}"
                              f"{land + 2:.2f}%{{transform:translateY(-18px)}}{land + 4:.2f}%{{transform:translateY(0)}}"
                              f"{land + 5.2:.2f}%{{transform:translateY(-5px)}}{land + 6.4:.2f}%,{u:.2f}%{{opacity:1;transform:translateY(0)}}"
                              f"{u + 3:.2f}%,100%{{opacity:0;transform:translateY(0)}}}}")
                letter += (f'<circle cx="{dot}" cy="34" r="12.5" fill="{cream}" style="animation:d{dots} {cycle}s ease-in infinite"/>'
                           + sparks(f"b{dots}", dot, 34, land))
                dots += 1
            ink += f'<g transform="translate({x},0)">{letter}</g>'
            x += advance + gap
        name += f'<g transform="translate({left},{top}) scale({scale}) skewX(-7)">{ink}</g>'

    # the flourish: a wave under the name that ends in a curl
    flourish = line("fl", "M46 348C116 330 176 356 260 344S420 328 480 342C512 350 532 330 520 320",
                    grey, 7, 40, 9, 81, 6)
    flourish += sparks("fs", 524, 322, 49, (-70, -30, 10, 50), 16, 28)

    if photo:
        face = (f'<clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
                f'<image xlink:href="data:{photo[0]};base64,{photo[1]}" x="{cx - r}" y="{cy - r}" '
                f'width="{2 * r}" height="{2 * r}" clip-path="url(#pc)" preserveAspectRatio="xMidYMid slice"/>')
    else:
        face = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{bg}"/>'
                f'<text x="{cx}" y="{cy + 26}" text-anchor="middle" class="d" font-size="76" fill="{cream}">RN</text>')

    # rings and orbiting labels, as in the first version of this hero
    chips = ""
    for i, label in enumerate(ORBIT):
        angle = math.radians(-90 + i * 360 / len(ORBIT))
        x, y = cx + (r + 24) * math.cos(angle), cy + (r + 24) * math.sin(angle)
        cw = len(label) * 8 + 24
        box = f'x="{-cw / 2}" y="-13" width="{cw}" height="26" rx="13"'
        chips += (f'<g transform="translate({x:.1f},{y:.1f})"><g class="ring" style="animation:spinr 32s linear infinite">'
                  f'<rect {box} fill="{bg}" fill-opacity=".85" stroke="{cream}" stroke-opacity=".45" stroke-width="1.5"/>'
                  f'<rect {box} pathLength="100" fill="none" stroke="{cream}" stroke-width="2" stroke-linecap="round" '
                  f'stroke-dasharray="20 30" style="animation:runp 3s linear {i * -.6:.1f}s infinite"/>'
                  f'<text x="0" y="4.5" text-anchor="middle" class="s" font-size="12.5" font-weight="700" fill="{cream}">{esc(label)}</text></g></g>')
    circle = f'cx="{cx}" cy="{cy}"'
    behind = (f'<circle {circle} r="{r + 20}" fill="none" stroke="{cream}" stroke-opacity=".45" stroke-width="1.5" '
              f'stroke-dasharray="3 9" stroke-linecap="round" class="ring" style="animation:spin 20s linear infinite"/>'
              f'<circle {circle} r="{r + 5}" fill="none" stroke="{cream}" stroke-width="2" class="ring" style="animation:halo 2.8s ease-out infinite"/>'
              f'<circle {circle} r="{r + 5}" fill="none" stroke="{cream}" stroke-width="2" stroke-opacity=".45"/>'
              f'<circle {circle} r="{r + 5}" pathLength="100" fill="none" stroke="{cream}" stroke-width="4.5" stroke-linecap="round" '
              f'stroke-dasharray="22 28" style="animation:runp 3.6s linear infinite"/>')
    orbit = f'<g class="ring" style="transform-origin:{cx}px {cy}px;transform-box:view-box;animation:spin 32s linear infinite">{chips}</g>'

    # sub heading and school line: rise in, then light keeps sweeping across them
    role = f'<text x="46" y="388" textLength="412" class="s" font-size="18" font-weight="600">{esc(ROLE)}</text>'
    school = f'<text x="46" y="412" textLength="238" class="s" font-size="14.5">{esc(SCHOOL)}</text>'
    sweep_defs, sweep, sweep_css = shine("sweep", role + school, 420, 48, grey, 3, .6, 370, 46)

    # tagline: typed out, held, erased. The cover slides off the text one letter at a time
    typed = 296
    tagline = (f'<text x="46" y="438" textLength="{typed}" class="s" font-size="15" fill="{cream}">{esc(TAGLINE)}</text>'
               f'<rect x="46" y="422" width="{typed + 6}" height="22" fill="{bg}" transform="translate({typed + 6},0)" '
               f'style="animation:typing 4.8s steps({len(TAGLINE)},end) infinite"/>'
               f'<g transform="translate({typed},0)" style="animation:typing 4.8s steps({len(TAGLINE)},end) infinite">'
               f'<rect x="50" y="424" width="8" height="17" fill="{cream}" style="animation:blink .5s step-end infinite"/></g>')

    css = "".join(frames) + sweep_css + (
        "@keyframes runp{to{stroke-dashoffset:-100}}"
        "@keyframes halo{0%{transform:scale(1);opacity:.7}100%{transform:scale(1.24);opacity:0}}"
        "@keyframes rise{from{transform:translateY(14px);opacity:0}}"
        "@keyframes blink{50%{opacity:0}}"
        f"@keyframes typing{{0%,4%{{transform:translateX(0)}}30%,90%{{transform:translateX({typed + 6}px)}}98%,100%{{transform:translateX(0)}}}}")
    defs = (f'<clipPath id="card"><rect width="{W}" height="{H}" rx="24"/></clipPath>'
            f'<radialGradient id="glow"><stop offset="0" stop-color="{cream}" stop-opacity=".2"/>'
            f'<stop offset="1" stop-color="{cream}" stop-opacity="0"/></radialGradient>') + sweep_defs
    inner = f'''<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="{bg}"/>
<circle cx="{cx + 40}" cy="{cy - 70}" r="230" fill="url(#glow)" style="animation:drift 14s ease-in-out infinite"/>
<rect x="44" y="22" width="240" height="34" rx="17" fill="none" stroke="{cream}" stroke-opacity=".2"/>
<rect x="44" y="22" width="240" height="34" rx="17" pathLength="100" fill="none" stroke="{cream}" stroke-width="2" stroke-linecap="round" stroke-dasharray="18 32" style="animation:runp 4s linear infinite"/>
<circle cx="66" cy="39" r="5" fill="{cream}"/>
<circle cx="66" cy="39" r="5" fill="{cream}" class="ring" style="animation:ping 2.2s ease-out infinite"/>
<text x="82" y="44" class="s" font-size="14" font-weight="600" fill="{cream}">{esc(STATUS)}</text>
{name}
{flourish}
<g style="animation:rise .7s cubic-bezier(.22,1,.36,1) .2s backwards"><g fill="{cream}">{role}</g></g>
<g style="animation:rise .7s cubic-bezier(.22,1,.36,1) .35s backwards"><g fill="{cream}" fill-opacity=".72">{school}</g></g>
{sweep}
{tagline}
{behind}
{face}
{orbit}
</g>'''
    return svg(W, H, inner, t, f"{NAME_TOP.title()} {NAME_BOTTOM.title()}: {ROLE}. {TAGLINE}", css, defs)


def pill(label, w, t):
    glyph = {"Website": "globe", "GitHub": "code", "LinkedIn": "person", "Email": "mail"}.get(label, "star")
    inner = (f'<rect x=".5" y=".5" width="{w - 1}" height="39" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/>'
             f'<g class="dance">{stroke(GLYPHS[glyph], t["mark"], 14, 11, 18)}</g>'
             f'<text x="40" y="25" class="s t" font-size="14" font-weight="700">{esc(label)}</text>')
    return svg(w, 40, inner, t, label, DANCE_CSS)


def now(t):
    line1 = f'<text x="64" y="42" class="s" font-size="16" font-weight="600">{esc(NOW_1)}</text>'
    defs, sweep, css = shine("sweep", line1, 800, 28, HERO_GREY, 3.6, .8, 24, 64)
    css += "@keyframes runp{to{stroke-dashoffset:-100}}@keyframes rise{from{transform:translateY(12px);opacity:0}}"
    inner = f'''<rect x=".5" y=".5" width="899" height="91" rx="18" fill="{t["card"]}" stroke="{t["line"]}"/>
<rect x="1" y="1" width="898" height="90" rx="18" pathLength="100" fill="none" stroke="{t["accent"]}" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="10 40" style="animation:runp 6s linear infinite"/>
<circle cx="38" cy="46" r="6" fill="{t["accent"]}"/>
<circle cx="38" cy="46" r="6" fill="{t["accent"]}" class="ring" style="animation:ping 2.2s ease-out infinite"/>
<g style="animation:rise .7s ease-out backwards"><g class="t">{line1}</g>{sweep}</g>
<text x="64" y="66" class="s mu" font-size="14.5" style="animation:rise .7s ease-out .25s backwards">{esc(NOW_2)}</text>'''
    return svg(900, 92, inner, t, f"{NOW_1} {NOW_2}", css, defs)


def section(title, meta, t):
    heading = f'<text x="0" y="36" class="h" font-size="28">{esc(title)}</text>'
    defs, sweep, css = shine("sweep", heading, len(title) * 16, 44, HERO_GREY, 3, .4)
    mw = len(meta) * 7.5  # monospace
    css += ("@keyframes travel{50%{transform:translateX(836px)}}"
            "@keyframes rise{from{transform:translateY(12px);opacity:0}}") + DANCE_CSS
    inner = f'''<g style="animation:rise .7s ease-out backwards"><g class="t">{heading}</g>{sweep}</g>
<circle cx="{900 - mw - 12:g}" cy="30" r="3.5" fill="{t["accent"]}"/>
<circle cx="{900 - mw - 12:g}" cy="30" r="3.5" fill="{t["accent"]}" class="ring" style="animation:ping 2.2s ease-out infinite"/>
<text x="900" y="34" text-anchor="end" textLength="{mw:g}" class="m mu" font-size="12.5">{esc(meta)}</text>
<line x1="0" y1="52" x2="900" y2="52" stroke="{t["line"]}" stroke-width="1.5"/>
<rect x="0" y="50" width="64" height="4" rx="2" fill="{t["accent"]}" style="animation:travel 4s cubic-bezier(.65,0,.35,1) infinite"/>
{crayon(CRAYONS[len(title) % len(CRAYONS)], len(title) * 16 + 28, 26, .85, 30)}'''
    return svg(900, 62, inner, t, title, css, defs)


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
             "s-tools": section("Tools I work with", f"{sum(len(i) for _, i in TOOL_GROUPS)} and counting", t),
             "s-analytics": section("GitHub analytics", "refreshes every 12 hours", t),
             "s-public": section("Building in public", "live contribution graph", t),
             "tools": tools(t), "cta": cta(t)}
    for label, _u, w in LINKS:
        files[f"l-{label.lower()}"] = pill(label, w, t)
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
