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

# (title, description, stack, url, group)
PROJECTS = [
    ("TRACE", "Compliance platform that retrieves documents, detects conflicts and regulatory gaps, and cites its evidence.",
     "Next.js 15 \u00b7 FastAPI \u00b7 Neo4j \u00b7 PostgreSQL", "https://github.com/hayk015/TRACE", "Selected"),
    ("AERIS", "Emergency-route prototype using A* routing, D* Lite replanning and safe-stop selection on a local road network.",
     "Python \u00b7 A* \u00b7 D* Lite \u00b7 FastAPI \u00b7 Leaflet", f"https://github.com/{USER}/AERIS", "Selected"),
    ("Event Scrapper", "Pipeline that scrapes college fests and hackathons, cleans listings with an LLM, dedupes, geocodes and serves them via API.",
     "Python \u00b7 FastAPI \u00b7 Temporal \u00b7 PostgreSQL \u00b7 Gemini", f"https://github.com/{USER}/Event_Scapper", "Extended"),
    ("Signify", "Continuous sign language recognition: video landmarks to grammatical English, with text-to-speech output.",
     "Python \u00b7 OpenCV \u00b7 MediaPipe \u00b7 CNN + LSTM", f"https://github.com/{USER}/Signify", "Extended"),
    ("Job Trend Analyzer", "Offline resume intelligence that extracts skills, matches local jobs and explains skill gaps and match scores.",
     "Python \u00b7 FastAPI \u00b7 spaCy \u00b7 TF-IDF \u00b7 LightGBM", f"https://github.com/{USER}/Resume-Job-analyzer-ML-model", "Extended"),
    ("Portfolio", "Personal portfolio with scroll-driven motion, showcasing engineering projects and an AI/ML focus.",
     "HTML5 \u00b7 CSS3 \u00b7 JavaScript \u00b7 Vercel", f"https://github.com/{USER}/Ritwiknimaai", "Extended"),
]

SERVICES = [
    ("ML & deep learning", "ANNs, CNN + LSTM and BiLSTM models, from data prep to a working demo."),
    ("Full-stack apps", "React and Next.js frontends with FastAPI backends and Streamlit dashboards."),
    ("LLM & graph reasoning", "Retrieval, Neo4j graphs and evidence-backed answers with citations."),
    ("IoT & edge ML", "ESP32 sensing, WiFi CSI and TinyML for devices that think locally."),
    ("Automation & agents", "n8n workflows, Claude API and Temporal pipelines that run unattended."),
    ("Research & reports", "IEEE-style technical writing and SPC quality-control analysis."),
]

RULES = [
    ("001", "Code like someone will maintain it."),
    ("002", "Design matters as much as logic."),
    ("003", "If it breaks in production, fix it tonight."),
    ("004", "Learn something new every sprint."),
]

SKILLS = [("Python & Machine Learning", 90), ("React & JavaScript", 78), ("FastAPI & Backend", 82)]

STACK_ROW_1 = ["Python", "JavaScript", "React", "Next.js", "FastAPI", "Streamlit", "Tkinter",
               "PostgreSQL", "SQLite", "Neo4j", "Temporal"]
STACK_ROW_2 = ["Machine Learning", "ANN", "BiLSTM", "CNN + LSTM", "OpenCV", "MediaPipe", "spaCy",
               "LightGBM", "TinyML", "ESP32", "WiFi CSI", "n8n", "Claude API"]

CTA_1, CTA_2, CTA_BUTTON = "You\u2019ve got an idea.", "I\u2019ve got the code.", "Say hello"
FOOTER = "\u00a9 2026 Ritwik Nimaai \u00b7 CIT Coimbatore \u00b7 AI & ML"

# Colours. Change `accent` / `on_accent` and rebuild to retheme everything.
THEMES = {
    "dark": dict(bg="#0E0E11", card="#17171C", line="#2B2B33", text="#F3F1EC", muted="#9A9AA6",
                 accent="#F5F2EA", on_accent="#0E0E11"),
    "light": dict(bg="#FFFFFF", card="#F4F4F5", line="#E1E1E6", text="#15151A", muted="#5E5E69",
                  accent="#F5F2EA", on_accent="#15151A"),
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
                  f'<rect x="{-cw / 2}" y="-13" width="{cw}" height="26" rx="13" fill="{t["card"]}" fill-opacity=".62" stroke="{t["accent"]}" stroke-opacity=".82" stroke-width="1.5"/>'
                  f'<text x="0" y="4.5" text-anchor="middle" class="s t" font-size="12.5" font-weight="700" opacity=".82">{esc(label)}</text></g></g>')
    marquee = "".join(
        f'<text x="{x}" y="424" textLength="900" lengthAdjust="spacing" xml:space="preserve" class="d" '
        f'font-size="19" fill="{t["on_accent"]}">{esc(MARQUEE)}</text>' for x in (0, 900))
    css = "@keyframes slide{to{transform:translateX(-900px)}}"
    defs = (f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="24"/></clipPath>'
            f'<radialGradient id="g1"><stop offset="0" stop-color="{t["accent"]}" stop-opacity=".30"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient>'
            f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.2" fill="{t["line"]}"/></pattern>')
    inner = f'''<g clip-path="url(#hc)">
<rect width="{W}" height="{H}" fill="{t["bg"]}"/>
<rect width="{W}" height="{H}" fill="url(#dots)" opacity=".7"/>
<circle cx="760" cy="120" r="250" fill="url(#g1)" style="animation:drift 14s ease-in-out infinite"/>
<circle cx="90" cy="430" r="170" fill="url(#g1)" opacity=".6" style="animation:drift 18s ease-in-out infinite reverse"/>
<rect x="44" y="40" width="262" height="36" rx="18" fill="{t["card"]}" stroke="{t["line"]}"/>
<circle cx="66" cy="58" r="5" fill="{t["accent"]}"/>
<circle cx="66" cy="58" r="5" fill="{t["accent"]}" class="ring" style="animation:ping 2.2s ease-out infinite"/>
<text x="82" y="63" class="s t" font-size="14" font-weight="600">{esc(STATUS)}</text>
<text x="42" y="172" textLength="430" lengthAdjust="spacingAndGlyphs" class="d t" font-size="92">{esc(NAME_TOP)}</text>
<text x="42" y="260" textLength="430" lengthAdjust="spacingAndGlyphs" class="d" font-size="92" fill="none" stroke="{t["accent"]}" stroke-width="2.5" stroke-linejoin="round">{esc(NAME_BOTTOM)}</text>
<text x="44" y="302" class="s t" font-size="18" font-weight="600">{esc(ROLE)}</text>
<text x="44" y="327" class="s mu" font-size="15">{esc(SCHOOL)}</text>
<text x="44" y="362" class="s t" font-size="16">{esc(TAGLINE)}</text>
<circle cx="{cx}" cy="{cy}" r="124" fill="none" stroke="{t["line"]}" stroke-width="1.5" stroke-dasharray="3 9" stroke-linecap="round" class="ring" style="animation:spin 60s linear infinite"/>
<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="{t["accent"]}" stroke-width="3"/>
{face}
<g class="ring" style="transform-origin:{cx}px {cy}px;transform-box:view-box;animation:spin 32s linear infinite">{chips}</g>
<rect y="392" width="{W}" height="48" fill="{t["accent"]}"/>
<g style="animation:slide 26s linear infinite">{marquee}</g>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="{t["line"]}"/>'''
    return svg(W, H, inner, t, f"{NAME_TOP.title()} {NAME_BOTTOM.title()}: {ROLE}. {TAGLINE}", css, defs)


def pill(label, w, t):
    inner = (f'<rect x=".5" y=".5" width="{w - 1}" height="39" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/>'
             f'<circle cx="22" cy="20" r="4" fill="{t["accent"]}"/>'
             f'<text x="36" y="25" class="s t" font-size="14" font-weight="700">{esc(label)}</text>')
    return svg(w, 40, inner, t, label)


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
<rect x="0" y="50" width="64" height="4" rx="2" fill="{t["accent"]}"/>'''
    return svg(900, 62, inner, t, title)


def project(p, t):
    title, desc, stack, _url, group = p
    W, H = 392, 214
    d = "".join(f'<text x="28" y="{108 + i * 21}" class="s t" font-size="14">{esc(l)}</text>'
                for i, l in enumerate(wrap(desc, 44, 3)))
    s = "".join(f'<text x="28" y="{176 + i * 17}" class="m ac" font-size="12">{esc(l)}</text>'
                for i, l in enumerate(wrap(stack, 42, 2)))
    inner = f'''<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/>
<circle cx="35" cy="37" r="4" fill="{t["accent"]}"/>
<text x="46" y="41" class="m mu" font-size="12">{group}</text>
<text x="{W - 28}" y="41" text-anchor="end" class="m mu" font-size="12">GitHub</text>
<path d="M{W - 24} 38 l6 -6 m-5 0 h5 v5" fill="none" stroke="{t["muted"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" transform="translate(0,2)"/>
<text x="28" y="80" class="h t" font-size="27">{esc(title)}</text>
{d}{s}'''
    return svg(W, H, inner, t, f"{title}: {desc} Stack: {stack}")


def service(sv, t):
    title, desc = sv
    W, H = 258, 150
    d = "".join(f'<text x="22" y="{90 + i * 20}" class="s mu" font-size="13.5">{esc(l)}</text>'
                for i, l in enumerate(wrap(desc, 30, 3)))
    inner = f'''<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="{t["card"]}" stroke="{t["line"]}"/>
<rect x="22" y="24" width="30" height="4" rx="2" fill="{t["accent"]}"/>
<text x="22" y="66" class="h t" font-size="19">{esc(title)}</text>{d}'''
    return svg(W, H, inner, t, f"{title}: {desc}")


def rules(t):
    cells = ""
    for i, (num, text) in enumerate(RULES):
        y = 52 + i * 44
        if i:
            cells += f'<line x1="32" y1="{y - 28}" x2="868" y2="{y - 28}" stroke="{t["line"]}"/>'
        cells += (f'<text x="32" y="{y}" class="m ac" font-size="14" font-weight="700">{num}</text>'
                  f'<text x="92" y="{y + 1}" class="h t" font-size="21">{esc(text)}</text>')
    inner = (f'<rect x=".5" y=".5" width="899" height="203" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/>{cells}')
    return svg(900, 204, inner, t, "My code of conduct: " + " ".join(r[1] for r in RULES))


def skills(t):
    rows = ""
    for i, (label, pct) in enumerate(SKILLS):
        y = 12 + i * 56
        rows += (f'<text x="0" y="{y + 16}" class="h t" font-size="17">{esc(label)}</text>'
                 f'<text x="900" y="{y + 16}" text-anchor="end" class="m ac" font-size="15" font-weight="700">{pct}%</text>'
                 f'<rect x="0" y="{y + 28}" width="900" height="8" rx="4" fill="{t["line"]}"/>'
                 f'<rect x="0" y="{y + 28}" width="{pct * 9}" height="8" rx="4" fill="{t["accent"]}" class="ring" '
                 f'style="transform-origin:0 center;animation:grow 1.6s cubic-bezier(.2,.7,.2,1) {i * .25:.2f}s both"/>')
    return svg(900, 12 + len(SKILLS) * 56, rows, t, "Skill levels: " + ", ".join(f"{l} {p}%" for l, p in SKILLS))


def stack(t):
    def row(items, y, name, reverse):
        x, out = 0, ""
        for _ in range(2):
            for label in items:
                tw = round(len(label) * 8.1)
                cw = tw + 44
                out += (f'<rect x="{x}" y="{y}" width="{cw}" height="40" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/>'
                        f'<circle cx="{x + 18}" cy="{y + 20}" r="3.5" fill="{t["accent"]}"/>'
                        f'<text x="{x + 30}" y="{y + 25}" textLength="{tw}" lengthAdjust="spacingAndGlyphs" '
                        f'class="s t" font-size="14" font-weight="600">{esc(label)}</text>')
                x += cw + 12
        loop = x / 2
        frm, to = (f"-{loop:.1f}", "0") if reverse else ("0", f"-{loop:.1f}")
        kf = f"@keyframes {name}{{from{{transform:translateX({frm}px)}}to{{transform:translateX({to}px)}}}}"
        return f'<g style="animation:{name} {max(24, loop / 30):.0f}s linear infinite">{out}</g>', kf

    g1, k1 = row(STACK_ROW_1, 8, "r1", False)
    g2, k2 = row(STACK_ROW_2, 64, "r2", True)
    defs = (f'<linearGradient id="fade" x1="0" x2="900" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".07" stop-color="#fff"/>'
            f'<stop offset=".93" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="fm"><rect width="900" height="112" fill="url(#fade)"/></mask>')
    return svg(900, 112, f'<g mask="url(#fm)">{g1}{g2}</g>', t,
               "Tools: " + ", ".join(STACK_ROW_1 + STACK_ROW_2), k1 + k2, defs)


def cta(t):
    inner = f'''<rect x=".5" y=".5" width="899" height="219" rx="24" fill="{t["card"]}" stroke="{t["line"]}"/>
<circle cx="820" cy="30" r="190" fill="url(#g1)" style="animation:drift 14s ease-in-out infinite"/>
<text x="44" y="98" class="d t" font-size="44">{esc(CTA_1)}</text>
<text x="44" y="150" class="d" font-size="44" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linejoin="round">{esc(CTA_2)}</text>
<g transform="translate(640,120)">
<rect width="216" height="56" rx="28" fill="{t["accent"]}"/>
<rect width="216" height="56" rx="28" fill="none" stroke="{t["accent"]}" stroke-width="2" class="ring" style="animation:ping 2.4s ease-out infinite"/>
<text x="108" y="35" text-anchor="middle" class="h" font-size="18" fill="{t["on_accent"]}">{esc(CTA_BUTTON)}</text></g>'''
    defs = (f'<radialGradient id="g1"><stop offset="0" stop-color="{t["accent"]}" stop-opacity=".28"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient>')
    return svg(900, 220, inner, t, f"{CTA_1} {CTA_2} {CTA_BUTTON}", "", defs)


def build_theme(name, t, photo):
    out = ASSETS / name
    out.mkdir(parents=True, exist_ok=True)
    files = {"hero": hero(t, photo), "now": now(t),
             "s-selected": section("Selected work", "2 projects", t),
             "s-extended": section("Extended builds", "4 projects", t),
             "s-help": section("Where I can help a team", "6 areas", t),
             "s-conduct": section("My code of conduct", "4 rules", t),
             "s-tools": section("Tools I ship with", "python first", t),
             "s-public": section("Building in public", "live contribution graph", t),
             "rules": rules(t), "skills": skills(t), "stack": stack(t), "cta": cta(t)}
    for label, _u, w in LINKS:
        files[f"l-{label.lower()}"] = pill(label, w, t)
    for p in PROJECTS:
        files[f"p-{p[0].lower().replace(' ', '-')}"] = project(p, t)
    for i, sv in enumerate(SERVICES):
        files[f"sv-{i + 1}"] = service(sv, t)
    for fname, content in files.items():
        (out / f"{fname}.svg").write_text(content, encoding="utf-8")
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
    sv = [pic(f"sv-{i + 1}", f"{s[0]}: {s[1]}", 258) for i, s in enumerate(SERVICES)]
    sv_rows = "\n".join(f'<p align="center">{" ".join(sv[i:i + 3])}</p>' for i in range(0, len(sv), 3))
    hdr = lambda n, a: f'<p align="center">{pic(n, a, 900)}</p>'
    snake_base = f"https://raw.githubusercontent.com/{USER}/{USER}/output"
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

{hdr("s-help", "Where I can help a team")}
{sv_rows}

{hdr("s-conduct", "My code of conduct")}
<p align="center">{pic("rules", "My code of conduct", 900)}</p>

{hdr("s-tools", "Tools I ship with")}
<p align="center">{pic("skills", "Skill levels", 900)}</p>
<p align="center">{pic("stack", "Tools: " + ", ".join(STACK_ROW_1 + STACK_ROW_2), 900)}</p>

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
