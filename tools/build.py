#!/usr/bin/env python3
"""
Profile generator for github.com/Nimaai2007, themed after ritwiknimaai.vercel.app.

    pip install -r tools/requirements.txt
    python tools/build.py                 rebuild assets/*.svg and README.md
    python tools/build.py --no-download   do not try to fetch photos from the site

Photos (transparent PNG cut-outs look best, like on the site):
    assets/photo.png    hero portrait, standing in front of the scrolling name
    assets/photo2.png   optional second photo for the gold-cornered frame (falls back to photo.png)
If a photo is missing the script tries your site, then draws a silhouette placeholder.

Every word, link and colour is in the CONFIG block below.
"""
import argparse
import base64
import io
import math
import random
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_DIR = Path(__file__).resolve().parent / "fonts"
W = 900

# =============================== CONFIG ===============================
USER = "Nimaai2007"
SITE = "https://ritwiknimaai.vercel.app/"
PHOTO_URLS = {"photo": SITE + "images/image.png", "photo2": SITE + "images/image2.png"}

# palette copied from css/style.css
INK, CREAM, GOLD, MUTED = "#0A0A0A", "#F0EBE0", "#E4B36D", "#888888"
HERO_GRADIENT = ["#E2E0DC", "#D8E0DC", "#E9DDD7", "#E2E0DC"]
TEAL, CORAL = "#4A7068", "#DC8468"

NAME = "RITWIK NIMAAI"
HERO_LABEL = ("Student", "Artificial Intelligence & Machine Learning")
ABOUT = ("Second-year M.Sc. student in Artificial Intelligence and Machine Learning at the Coimbatore "
         "Institute of Technology. I like the place where computer science, mathematics and engineering meet: "
         "building intelligent systems that learn from data and make predictions. My coursework covers "
         "programming fundamentals, data structures, algorithms and introductory AI concepts.")
LOOKING = "Currently looking for internship opportunities."
NOW = "Fine-tuning an LLM for document summarization and information extraction from a Neo4j graph data model."
OPEN_TO = "Open to AI/ML internships"

NAV = [  # (label, url, filled)
    ("About", SITE + "#about", False), ("Projects", SITE + "#Projects", False),
    ("Skills", SITE + "#Skills", False), ("Contact", SITE + "#contact", False),
    ("GitHub", f"https://github.com/{USER}", False),
    ("LinkedIn", "https://www.linkedin.com/in/ritwik-nimaai-8b8585374", False),
    ("Email", "mailto:ritwiknimaai@gmail.com", False), ("Hire Me", SITE + "#contact", True),
]

PROJECTS = [  # (number, title, description, stack, url)
    ("01", "TRACE", "Enterprise compliance intelligence platform that retrieves organizational documents, normalizes "
     "obligations, detects cross-document conflicts and regulatory gaps, and provides evidence-backed reasoning "
     "with verifiable citations.", "Next.js 15 \u00b7 FastAPI \u00b7 Neo4j \u00b7 PostgreSQL \u00b7 AI",
     "https://github.com/hayk015/TRACE"),
    ("02", "AERIS", "Autonomous emergency-route intelligence prototype that uses A* initial routing, D* Lite dynamic "
     "replanning, vehicle capability reasoning, and safe-stop selection on a local transportation network.",
     "Python \u00b7 A* \u00b7 D* Lite \u00b7 FastAPI \u00b7 Leaflet", f"https://github.com/{USER}/AERIS"),
    ("04", "Event Scrapper", "Multi-platform event discovery pipeline that scrapes college fests, hackathons and "
     "workshops, normalizes listings with an LLM, deduplicates events, geocodes locations and serves structured "
     "results through FastAPI.", "Python \u00b7 FastAPI \u00b7 Temporal \u00b7 PostgreSQL \u00b7 Gemini",
     f"https://github.com/{USER}/Event_Scapper"),
    ("05", "Signify", "Continuous sign language recognition and translation system that extracts skeletal landmarks "
     "from video, classifies sign sequences, translates them into grammatical English, and provides text-to-speech "
     "output.", "Python \u00b7 OpenCV \u00b7 MediaPipe \u00b7 CNN + LSTM \u00b7 TTS", f"https://github.com/{USER}/Signify"),
    ("06", "Portfolio", "Personal portfolio website showcasing engineering projects, technical skills, and a focus "
     "on Artificial Intelligence and Machine Learning.", "HTML5 \u00b7 CSS3 \u00b7 JavaScript \u00b7 Vercel",
     f"https://github.com/{USER}/Ritwiknimaai"),
    ("07", "Job Trend Analyzer", "Offline-capable resume intelligence and job matching system that extracts skills, "
     "experience and education, matches candidates against local job data, and explains skill gaps and job-match "
     "scores.", "Python \u00b7 FastAPI \u00b7 spaCy \u00b7 TF-IDF \u00b7 LightGBM",
     f"https://github.com/{USER}/Resume-Job-analyzer-ML-model"),
]
EXT_NOTE = "More projects, experiments, and engineering work."

TICKER_1 = ["Python", "JavaScript", "React", "n8n", "FastAPI", "Streamlit", "TinyML", "IoT Design", "IEEE Research",
            "Automation"]
TICKER_2 = ["PostgreSQL", "SQLite", "ESP32", "Machine Learning", "ANN", "SPC Charts", "WiFi CSI", "Claude API",
            "Tkinter", "BiLSTM"]
SKILLS = [("Python & Machine Learning", 90), ("React & JavaScript", 78), ("FastAPI & Backend", 82)]
RULES = ["Code like someone will maintain it.", "Design matters as much as logic.",
         "If it breaks in production, fix it tonight.", "Learn something new every sprint."]
FAQ = [
    ("Are you available for internships?",
     "Yes. Actively seeking AI / ML internship opportunities. Comfortable with both remote and on-site roles across India."),
    ("What\u2019s your primary tech stack?",
     "Python for ML and backend. React + FastAPI + Next.js for full-stack builds. I pick whatever the problem actually needs."),
    ("What are you currently building?", NOW),
    ("How do I reach you?", "Email is always the best first move. Drop a line and I\u2019ll reply within 24 hours."),
]
FOOTER = ("NIMAAI\u2014\u00a92026", "CIT \u00b7 Coimbatore \u00b7 AI & ML", "ritwiknimaai@gmail.com")
CONTACT = SITE + "#contact"
# =============================== /CONFIG ==============================

FONT_SPEC = {  # class -> (file, family, fallback, weight)
    "bd": ("barlow-latin-900-normal.woff2", "RNBarlow", "'Barlow','Arial Black','Helvetica Neue',Arial,sans-serif", 900),
    "bc": ("barlow-condensed-latin-900-normal.woff2", "RNBarlowC", "'Barlow Condensed','Arial Narrow',Arial,sans-serif", 900),
    "bc7": ("barlow-condensed-latin-700-normal.woff2", "RNBarlowC7", "'Barlow Condensed','Arial Narrow',Arial,sans-serif", 700),
    "i4": ("inter-latin-400-normal.woff2", "RNInter4", "Inter,-apple-system,'Segoe UI',Arial,sans-serif", 400),
    "i5": ("inter-latin-500-normal.woff2", "RNInter5", "Inter,-apple-system,'Segoe UI',Arial,sans-serif", 500),
    "i6": ("inter-latin-600-normal.woff2", "RNInter6", "Inter,-apple-system,'Segoe UI',Arial,sans-serif", 600),
}


class Metric:
    """Measures text with the real font files so wrapping and marquee loops are exact."""

    def __init__(self, key):
        self.key = key
        self.path = FONT_DIR / FONT_SPEC[key][0]
        tt = TTFont(self.path)
        self.cmap, self.hmtx, self.upm = tt.getBestCmap(), tt["hmtx"], tt["head"].unitsPerEm

    def width(self, s, size, tr=0.0):
        total = 0
        for ch in s:
            g = self.cmap.get(ord(ch)) or self.cmap.get(ord("?"))
            total += self.hmtx[g][0]
        return total * size / self.upm + tr * len(s)

    def subset_b64(self, chars):
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga"]
        tt = TTFont(self.path)
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(set(chars) | {" ", "?"})))
        sub.subset(tt)
        buf = io.BytesIO()
        tt.flavor = "woff2"
        tt.save(buf)
        return base64.b64encode(buf.getvalue()).decode()


METRICS = {k: Metric(k) for k in FONT_SPEC}


def esc(s):
    return escape(s, {'"': "&quot;"})


def wrap(key, size, text, max_w, max_lines, tr=0.0):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and METRICS[key].width(trial, size, tr) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    lines.append(cur)
    if len(lines) > max_lines:
        print(f"  warning: '{text[:36]}...' needs {len(lines)} lines (max {max_lines}); trimmed")
        lines = lines[:max_lines]
    return lines


def fit(key, text, max_w, cap, tr_em=0.0):
    unit = METRICS[key].width(text, 1.0, tr_em)
    return min(cap, max_w / unit)


class Doc:
    def __init__(self, w, h, alt):
        self.w, self.h, self.alt = w, h, alt
        self.parts, self.defs, self.css, self.used = [], [], [], {}

    def use(self, key, s):
        self.used.setdefault(key, set()).update(s)

    def text(self, x, y, s, key, size, fill, op=1.0, anchor="start", tr=0.0, extra=""):
        self.use(key, s)
        a = f'x="{x:.1f}" y="{y:.1f}" class="{key}" font-size="{size:.1f}" fill="{fill}"'
        if op != 1:
            a += f' fill-opacity="{op}"'
        if anchor != "start":
            a += f' text-anchor="{anchor}"'
        if tr:
            a += f' letter-spacing="{tr:.2f}"'
        self.parts.append(f"<text {a} {extra}>{esc(s)}</text>")
        return METRICS[key].width(s, size, tr)

    def add(self, raw):
        self.parts.append(raw)

    def render(self):
        faces, classes = "", ""
        for key, chars in self.used.items():
            _f, fam, fallback, wt = FONT_SPEC[key]
            faces += (f"@font-face{{font-family:'{fam}';font-weight:{wt};"
                      f"src:url(data:font/woff2;base64,{METRICS[key].subset_b64(chars)}) format('woff2')}}")
            classes += f".{key}{{font-family:'{fam}',{fallback};font-weight:{wt}}}"
        base = ("@keyframes fadein{from{opacity:0}to{opacity:1}}"
                "@keyframes spin{to{transform:rotate(360deg)}}"
                "@keyframes ping{0%{transform:scale(1);opacity:.7}100%{transform:scale(3.2);opacity:0}}"
                "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
                "@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-16px)}}"
                "@keyframes draw{from{stroke-dashoffset:var(--len)}to{stroke-dashoffset:0}}"
                "@keyframes rise{from{transform:translateY(150px)}to{transform:translateY(0)}}"
                ".fb{transform-box:fill-box;transform-origin:center}"
                "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.alt)}">'
                f"<title>{esc(self.alt)}</title><defs>{''.join(self.defs)}</defs>"
                f"<style>{faces}{classes}{base}{''.join(self.css)}</style>{''.join(self.parts)}</svg>")


# ------------------------------- photos -------------------------------
def prep_image(raw, max_h=None, max_w=None, crop_alpha=False):
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    alpha = im.getchannel("A")
    has_alpha = alpha.getextrema()[0] < 255
    if crop_alpha and has_alpha:
        bbox = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
        if bbox:
            im = im.crop(bbox)
    scale = min(1.0, (max_h / im.height) if max_h else 1.0, (max_w / im.width) if max_w else 1.0)
    if scale < 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    buf = io.BytesIO()
    if has_alpha:
        im.save(buf, "PNG", optimize=True)
        mime = "image/png"
    else:
        im.convert("RGB").save(buf, "JPEG", quality=86, optimize=True)
        mime = "image/jpeg"
    return dict(mime=mime, b64=base64.b64encode(buf.getvalue()).decode(), w=im.width, h=im.height,
                kb=len(buf.getvalue()) // 1024)


def find_photo(name, allow_download):
    for ext in ("png", "jpg", "jpeg", "webp"):
        p = ASSETS / f"{name}.{ext}"
        if p.exists():
            return p.read_bytes(), p.name
    if allow_download:
        try:
            req = urllib.request.Request(PHOTO_URLS[name], headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=20).read()
            Image.open(io.BytesIO(data)).verify()
            ASSETS.mkdir(exist_ok=True)
            (ASSETS / f"{name}.png").write_bytes(data)
            return data, f"{name}.png (downloaded)"
        except Exception as exc:
            print(f"  {name}: download failed ({type(exc).__name__}); put the file at assets/{name}.png")
    return None, None


def load_photos(allow_download):
    out = {}
    raw1, n1 = find_photo("photo", allow_download)
    raw2, n2 = find_photo("photo2", allow_download)
    out["hero"] = prep_image(raw1, max_h=900, crop_alpha=True) if raw1 else None
    src2 = raw2 or raw1
    out["frame"] = prep_image(src2, max_w=640) if src2 else None
    hero_note = f"{n1} ({out['hero']['kb']} KB)" if n1 else "MISSING (silhouette placeholder drawn)"
    frame_note = n2 if n2 else (f"{n1} (reused)" if n1 else "MISSING (placeholder drawn)")
    print("  hero photo: " + hero_note)
    print("  frame photo: " + frame_note)
    return out


# ------------------------------- helpers ------------------------------
def tile(d, h, fill, stroke=None, op=1.0):
    s = f' stroke="{stroke}" stroke-opacity="{op}"' if stroke else ""
    d.add(f'<rect x=".5" y=".5" width="{d.w - 1}" height="{h - 1}" rx="20" fill="{fill}"{s}/>')


def eyebrow(d, y, label, counter, color, counter_color, cx=None):
    d.text(44, y, label.upper(), "i5", 11, color, tr=1.55)
    if counter:
        d.text((cx or d.w - 44), y, counter, "bc7", 12.5, counter_color, anchor="end", tr=1.0)


def heading(d, x, y, lines, key, size, fill, lh=0.9, op=1.0):
    for i, ln in enumerate(lines):
        d.text(x, y + i * size * lh, ln, key, size, fill, op=op, tr=-size * 0.02)
    return y + (len(lines) - 1) * size * lh


def silhouette(cx, top, bottom, color, op=.88):
    hr = (bottom - top) * 0.13
    return (f'<circle cx="{cx}" cy="{top + hr * 1.6:.0f}" r="{hr:.0f}" fill="{color}" opacity="{op}"/>'
            f'<path d="M{cx - 150} {bottom} C{cx - 150} {top + 250} {cx - 70} {top + 190} {cx} {top + 186} '
            f'C{cx + 70} {top + 190} {cx + 150} {top + 250} {cx + 150} {bottom} Z" fill="{color}" opacity="{op}"/>')


# -------------------------------- assets ------------------------------
def hero(photo):
    H = 560
    d = Doc(W, H, "Ritwik Nimaai, student of Artificial Intelligence and Machine Learning, with his name scrolling behind his portrait")
    stops = "".join(f'<stop offset="{i / 3:.2f}" stop-color="{c}"/>' for i, c in enumerate(HERO_GRADIENT))
    d.defs.append(f'<linearGradient id="hg" x1="0" y1="0" x2="1" y2=".35">{stops}</linearGradient>'
                  f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="20"/></clipPath>')
    shift = W * 1.4
    d.css.append(f"@keyframes gm{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX(-{shift:.0f}px)}}}}")
    d.add('<g clip-path="url(#hc)">')
    d.add(f'<rect width="{W * 2.4:.0f}" height="{H}" fill="url(#hg)" style="animation:gm 18s ease infinite"/>')
    # drifting particles
    rnd = random.Random(11)
    for i in range(16):
        x, y, r = rnd.uniform(30, 870), rnd.uniform(70, 480), rnd.uniform(1.2, 2.6)
        d.add(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="#000" opacity=".16" class="fb" '
              f'style="animation:float {rnd.uniform(6, 11):.1f}s ease-in-out {rnd.uniform(0, 5):.1f}s infinite"/>')
    # decorative arcs (same geometry as .arc-1 / .arc-2 in the site css)
    d.add('<g class="fb" style="transform-origin:364px 80px;transform-box:view-box;animation:spin 70s linear infinite">'
          '<circle cx="364" cy="80" r="219" fill="none" stroke="#000" stroke-opacity=".16" stroke-dasharray="1376" '
          'style="--len:1376;animation:draw 1.8s cubic-bezier(.16,1,.3,1) .4s both"/></g>')
    d.add('<circle cx="145" cy="93" r="4" fill="#E2E0DC" stroke="#000" stroke-opacity=".3" stroke-width="1.5" '
          'style="animation:fadein .5s ease 1.9s both"/>')
    d.add('<circle cx="716" cy="408" r="129" fill="none" stroke="#000" stroke-opacity=".16" stroke-dasharray="811" '
          'style="--len:811;animation:draw 1.8s cubic-bezier(.16,1,.3,1) .6s both"/>')
    # scrolling name
    size = 168
    unit_w = METRICS["bd"].width(NAME, size, -size * 0.01)
    period = unit_w + 110
    d.use("bd", NAME)
    d.css.append(f"@keyframes mq{{from{{transform:translateX(0)}}to{{transform:translateX(-{period:.0f}px)}}}}")
    names = "".join(f'<text x="{x:.0f}" y="500" class="bd" font-size="{size}" fill="{INK}" letter-spacing="{-size * 0.01:.2f}">{NAME}</text>'
                    for x in (0, period))
    d.add(f'<g style="animation:fadein .9s ease .25s both"><g style="animation:mq 13s linear infinite">{names}</g></g>')
    # portrait, revealed bottom-to-top like the site
    ph = H * 0.9
    if photo:
        pw = photo["w"] * ph / photo["h"]
        px, py = W / 2 - pw / 2, H - ph
        shape = (f'<image xlink:href="data:{photo["mime"]};base64,{photo["b64"]}" x="{px:.1f}" y="{py:.1f}" '
                 f'width="{pw:.1f}" height="{ph:.1f}" preserveAspectRatio="xMidYMax meet"/>')
    else:
        pw, px, py = 340, W / 2 - 170, H - ph
        shape = silhouette(W / 2, py, H, INK, .13)
    d.defs.append(f'<clipPath id="rev"><rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}">'
                  f'<animate attributeName="y" values="{H};{H};{py:.1f}" keyTimes="0;.15;1" dur="1.3s" fill="freeze" '
                  f'calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1"/>'
                  f'<animate attributeName="height" values="0;0;{ph:.1f}" keyTimes="0;.15;1" dur="1.3s" fill="freeze" '
                  f'calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1"/></rect></clipPath>')
    d.add(f'<g clip-path="url(#rev)">{shape}</g>')
    d.text(38, 52, HERO_LABEL[0], "i4", 13, "#2A2A2A")
    d.text(38, 71, HERO_LABEL[1], "i4", 13, "#2A2A2A")
    d.text(W - 38, 52, "01 / 05", "bc7", 12.5, INK, anchor="end", tr=1.0)
    d.add("</g>")
    d.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="20" fill="none" stroke="#000" stroke-opacity=".1"/>')
    return d.render()


def pill(label, filled):
    key = "i6"
    text = label.upper()
    tw = METRICS[key].width(text, 11, 1.2)
    w = round(tw + 44)
    d = Doc(w, 36, label)
    fill, stroke, tc = (INK, INK, CREAM) if filled else (CREAM, INK, INK)
    d.add(f'<rect x=".75" y=".75" width="{w - 1.5}" height="34.5" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
    d.text(w / 2 + 0.6, 23, text, key, 11, tc, anchor="middle", tr=1.2)
    return d.render(), w


def about():
    H = 440
    d = Doc(W, H, f"About. {ABOUT} {LOOKING}")
    tile(d, H, INK, "#fff", .08)
    d.text(W - 44, 48, "02 / 05", "i4", 11.5, "#555555", anchor="end", tr=0.7)
    d.defs.append('<clipPath id="mk"><rect x="30" y="52" width="840" height="138"/></clipPath>')
    d.add('<g clip-path="url(#mk)">')
    d.text(40, 168, "/ABOUT", "bd", 128, "#FFFFFF", tr=-2.5, extra='style="animation:rise .9s cubic-bezier(.16,1,.3,1) .1s both"')
    d.add("</g>")
    y = 226
    for ln in wrap("i4", 15, ABOUT, 520, 6):
        d.text(44, y, ln, "i4", 15, CREAM, op=.74)
        y += 25
    d.text(44, y + 14, LOOKING, "i6", 15, GOLD)
    # "now" card
    cx, cy, cw, ch = 624, 214, 232, 182
    d.add(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="14" fill="{CREAM}" fill-opacity=".04" '
          f'stroke="{CREAM}" stroke-opacity=".16"/>')
    d.text(cx + 20, cy + 30, "NOW", "i5", 10.5, GOLD, tr=1.8)
    yy = cy + 54
    for ln in wrap("i4", 13, NOW, cw - 40, 5):
        d.text(cx + 20, yy, ln, "i4", 13, CREAM, op=.82)
        yy += 19
    d.add(f'<line x1="{cx + 20}" y1="{cy + ch - 44}" x2="{cx + cw - 20}" y2="{cy + ch - 44}" stroke="{CREAM}" stroke-opacity=".12"/>')
    d.add(f'<circle cx="{cx + 25}" cy="{cy + ch - 21}" r="4.5" fill="{GOLD}"/>'
          f'<circle cx="{cx + 25}" cy="{cy + ch - 21}" r="4.5" fill="{GOLD}" class="fb" style="animation:ping 2.2s ease-out infinite"/>')
    d.text(cx + 40, cy + ch - 16.5, OPEN_TO, "i6", 12.5, CREAM, op=.92)
    return d.render()


def projects_head():
    d = Doc(W, 10, "Selected work. Things I've built that actually work.")
    lines = ["Things I\u2019ve built", "that actually work."]
    size = min(fit("bd", ln, 812, 98, -0.025) for ln in lines)
    eyebrow(d, 50, "Selected Work", "03 / 05", MUTED, INK)
    base = 78 + size * 0.82
    last = heading(d, 40, base, lines, "bd", size, INK)
    h = round(last + 40)
    d.h = h
    d.parts.insert(0, f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="20" fill="{CREAM}" stroke="{INK}" stroke-opacity=".12"/>')
    return d.render()


def project_row(idx, p):
    num, title, desc, stack, _url = p
    H = 166
    d = Doc(W, H, f"{num} {title}. {desc} {stack}")
    d.defs.append(f'<linearGradient id="hl" x1="0" y1="0" x2="1" y2=".25"><stop offset="0" stop-color="{TEAL}" stop-opacity=".18"/>'
                  f'<stop offset="1" stop-color="{CORAL}" stop-opacity=".12"/></linearGradient>')
    d.css.append("@keyframes hl{0%{opacity:0;transform:scaleX(.85)}6%{opacity:1;transform:scaleX(1)}"
                 "15%{opacity:1;transform:scaleX(1)}21%{opacity:0}100%{opacity:0}}")
    d.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="{CREAM}" stroke="{INK}" stroke-opacity=".12"/>')
    d.add(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="url(#hl)" class="fb" '
          f'style="transform-origin:left center;opacity:0;animation:hl 12s ease {idx * 2}s infinite"/>')
    d.text(30, 96, num, "bc", 54, INK, op=.15)
    d.text(118, 54, title, "bd", 27, INK, tr=-0.3)
    y = 80
    for ln in wrap("i4", 13, desc, 640, 3):
        d.text(118, y, ln, "i4", 13, "#666666")
        y += 20
    d.text(118, H - 18, stack.upper(), "i5", 10.5, MUTED, tr=1.05)
    ax, ay = 842, H / 2
    d.add(f'<circle cx="{ax}" cy="{ay}" r="21" fill="none" stroke="{INK}" stroke-opacity=".3"/>'
          f'<path d="M{ax - 6} {ay + 6} L{ax + 6} {ay - 6} M{ax - 2} {ay - 6} H{ax + 6} V{ay + 2}" fill="none" stroke="{INK}" '
          f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    return d.render()


def ext_row():
    H = 112
    d = Doc(W, H, f"03 Extended builds. {EXT_NOTE}")
    d.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="{CREAM}" stroke="{INK}" stroke-opacity=".12"/>')
    d.text(30, 80, "03", "bc", 54, INK, op=.15)
    d.text(118, 52, "Extended builds", "bd", 27, INK, tr=-0.3)
    d.text(118, 78, EXT_NOTE, "i4", 13, "#666666")
    ax, ay = 842, H / 2
    d.add(f'<circle cx="{ax}" cy="{ay}" r="21" fill="none" stroke="{INK}" stroke-opacity=".3"/>'
          f'<path d="M{ax - 7} {ay} H{ax + 7} M{ax} {ay - 7} V{ay + 7}" stroke="{INK}" stroke-width="1.6" stroke-linecap="round"/>')
    return d.render()


def ticker(d, items, y, name, reverse, size=15):
    sep_gap = 20
    sep_w = METRICS["i5"].width("\u00b7", size)
    x, out = 0.0, []
    seq = []
    for it in items:
        seq.append(("t", it))
        seq.append(("s", "\u00b7"))
    loop = sum(METRICS["i5"].width(v, size) + (0 if k == "s" else 0) for k, v in seq) + sep_gap * len(seq)
    copies = math.ceil(W / loop) + 1
    for _ in range(copies):
        for k, v in seq:
            d.use("i5", v)
            op, col = (.2, CREAM) if k == "s" else (.65, CREAM)
            out.append(f'<text x="{x + sep_gap / 2:.1f}" y="{y}" class="i5" font-size="{size}" fill="{col}" fill-opacity="{op}">{esc(v)}</text>')
            x += METRICS["i5"].width(v, size) + sep_gap
    frm, to = (f"-{loop:.0f}", "0") if reverse else ("0", f"-{loop:.0f}")
    d.css.append(f"@keyframes {name}{{from{{transform:translateX({frm}px)}}to{{transform:translateX({to}px)}}}}")
    d.add(f'<g style="animation:{name} {max(22, loop / 24):.0f}s linear infinite">{"".join(out)}</g>')


def skills(photo):
    H = 590
    d = Doc(W, H, "My stack: " + ", ".join(TICKER_1 + TICKER_2) + ". I write code that ships. "
            + ", ".join(f"{a} {b}%" for a, b in SKILLS))
    tile(d, H, INK, "#fff", .08)
    d.defs.append('<linearGradient id="fade" x1="0" x2="900" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                  '<stop offset=".07" stop-color="#fff"/><stop offset=".93" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                  '<mask id="fm"><rect width="900" height="120" fill="url(#fade)"/></mask>')
    d.add('<g mask="url(#fm)">')
    ticker(d, TICKER_1, 36, "t1", False)
    ticker(d, TICKER_2, 92, "t2", True)
    d.add("</g>")
    for ly in (58, 114):
        d.add(f'<line x1="20" y1="{ly}" x2="{W - 20}" y2="{ly}" stroke="{CREAM}" stroke-opacity=".1"/>')
    eyebrow(d, 156, "My Stack", "04 / 05", "#777777", CREAM)
    lines = ["I write code", "that ships."]
    size = min(fit("bd", ln, 520, 92, -0.025) for ln in lines)
    last = heading(d, 40, 190 + size * 0.82, lines, "bd", size, CREAM)
    y = last + 58
    for i, (label, pct) in enumerate(SKILLS):
        d.text(44, y, label.upper(), "i5", 11.5, CREAM, op=.64, tr=1.0)
        d.text(540, y, f"{pct}%", "i6", 12, GOLD, anchor="end")
        d.add(f'<rect x="44" y="{y + 12}" width="496" height="3" rx="1.5" fill="{CREAM}" fill-opacity=".14"/>'
              f'<rect x="44" y="{y + 12}" width="{496 * pct / 100:.1f}" height="3" rx="1.5" fill="{GOLD}" class="fb" '
              f'style="transform-origin:left center;animation:grow 1s cubic-bezier(.16,1,.3,1) {.15 + i * .2:.2f}s both"/>')
        y += 66
    # portrait frame with gold corners, grid and a periodic sheen
    fx, fy, fw, fh = 596, 190, 260, 360
    d.defs.append(f'<clipPath id="fc"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="4"/></clipPath>'
                  f'<linearGradient id="fg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CREAM}" stop-opacity=".08"/>'
                  f'<stop offset="1" stop-color="{CREAM}" stop-opacity=".015"/></linearGradient>'
                  f'<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset=".35" stop-color="{CREAM}" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="{CREAM}" stop-opacity=".22"/><stop offset=".65" stop-color="{CREAM}" stop-opacity="0"/></linearGradient>'
                  f'<linearGradient id="bt" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{INK}" stop-opacity=".88"/>'
                  f'<stop offset=".38" stop-color="{INK}" stop-opacity="0"/></linearGradient>'
                  f'<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse" x="{fx}" y="{fy}"><path d="M32 0H0V32" fill="none" '
                  f'stroke="{CREAM}" stroke-opacity=".12"/></pattern>')
    d.css.append("@keyframes sheen{0%{transform:translateX(-300px)}45%,100%{transform:translateX(300px)}}")
    d.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="4" fill="url(#fg)"/>')
    d.add('<g clip-path="url(#fc)">')
    d.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="url(#grid)"/>')
    if photo:
        d.add(f'<image xlink:href="data:{photo["mime"]};base64,{photo["b64"]}" x="{fx}" y="{fy}" width="{fw}" height="{fh}" '
              f'preserveAspectRatio="xMidYMin slice"/>')
    else:
        d.add(silhouette(fx + fw / 2, fy + 10, fy + fh, CREAM, .16))
    d.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="url(#bt)"/>')
    d.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="url(#sh)" style="animation:sheen 7s ease-in-out infinite"/>')
    d.add("</g>")
    d.add(f'<rect x="{fx + .5}" y="{fy + .5}" width="{fw - 1}" height="{fh - 1}" rx="4" fill="none" stroke="{CREAM}" stroke-opacity=".14"/>')
    d.add(f'<path d="M{fx} {fy + 32} V{fy} H{fx + 32} M{fx + fw} {fy + fh - 32} V{fy + fh} H{fx + fw - 32}" fill="none" '
          f'stroke="{GOLD}" stroke-width="2"/>')
    d.text(fx + 18, fy + 30, "Available to build".upper(), "i5", 9.5, CREAM, op=.68, tr=1.7)
    d.text(fx + 18, fy + fh - 18, "Ritwik / 2026".upper(), "i5", 9.5, CREAM, op=.68, tr=1.7)
    return d.render()


def rules():
    n = len(RULES)
    H = 76 + n * 48 + 20
    d = Doc(W, H, "My code of conduct: " + " ".join(RULES))
    tile(d, H, INK, "#fff", .08)
    d.text(44, 50, "My Code of Conduct".upper(), "i5", 11, "#777777", tr=1.55)
    for i, r in enumerate(RULES):
        y = 76 + i * 48
        d.add(f'<line x1="44" y1="{y}" x2="{W - 44}" y2="{y}" stroke="{CREAM}" stroke-opacity=".1"/>')
        d.text(44, y + 32, f"{i + 1:03d}", "bc", 24, CREAM, op=.18)
        d.text(120, y + 30, r.upper(), "i4", 15, CREAM, op=.72, tr=0.6)
    return d.render()


def public_head():
    H = 150
    d = Doc(W, H, "Building in public. My GitHub contribution graph, eaten by a snake.")
    tile(d, H, INK, "#fff", .08)
    d.add(f'<circle cx="52" cy="46" r="4.5" fill="{GOLD}"/><circle cx="52" cy="46" r="4.5" fill="{GOLD}" class="fb" style="animation:ping 2.2s ease-out infinite"/>')
    d.text(68, 50.5, "Live from GitHub".upper(), "i5", 11, "#777777", tr=1.55)
    heading(d, 40, 118, ["Building in public."], "bd", 62, CREAM)
    return d.render()


def contact():
    d = Doc(W, 10, "Get in touch. You've got an idea. I've got the code. " + " ".join(q + " " + a for q, a in FAQ))
    lines = ["You\u2019ve got an idea.", "I\u2019ve got the code."]
    size = min(fit("bd", ln, 812, 100, -0.025) for ln in lines)
    eyebrow(d, 50, "Get In Touch", "05 / 05", MUTED, INK)
    last = heading(d, 40, 78 + size * 0.82, lines, "bd", size, INK)
    y = last + 46
    for i, (q, a) in enumerate(FAQ):
        d.add(f'<line x1="44" y1="{y}" x2="{W - 44}" y2="{y}" stroke="{INK}" stroke-opacity=".12"/>')
        d.text(44, y + 36, f"{i + 1:03d}", "bc", 17, INK, op=.25)
        d.text(120, y + 36, q, "i6", 16.5, INK)
        d.add(f'<path d="M{W - 66} {y + 31} H{W - 50}" stroke="{INK}" stroke-opacity=".5" stroke-width="1.5" stroke-linecap="round"/>')
        yy = y + 60
        for ln in wrap("i4", 13.5, a, 620, 3):
            d.text(120, yy, ln, "i4", 13.5, "#555555")
            yy += 21
        y = yy + 14
    d.add(f'<line x1="44" y1="{y}" x2="{W - 44}" y2="{y}" stroke="{INK}" stroke-opacity=".12"/>')
    h = round(y + 30)
    d.h = h
    d.parts.insert(0, f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="20" fill="{CREAM}" stroke="{INK}" stroke-opacity=".12"/>')
    return d.render()


def cta():
    d = Doc(W, 10, "Let\u2019s build something.")
    lines = ["LET\u2019S BUILD", "SOMETHING"]
    size = min(fit("bd", ln, 812, 160, -0.02) for ln in lines)
    d.add(f'<line x1="44" y1="34" x2="{W - 44}" y2="34" stroke="{INK}" stroke-opacity=".12"/>')
    last = heading(d, 40, 58 + size * 0.8, lines, "bd", size, INK, lh=0.86)
    h = round(last + 44)
    d.h = h
    d.parts.insert(0, f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="20" fill="{CREAM}" stroke="{INK}" stroke-opacity=".12"/>')
    return d.render()


def footer():
    H = 60
    d = Doc(W, H, " ".join(FOOTER))
    tile(d, H, INK, "#fff", .08)
    d.text(30, 36, FOOTER[0], "bc7", 14.5, CREAM, tr=1.2)
    d.text(W / 2, 35, FOOTER[1], "i4", 12, CREAM, op=.6, anchor="middle", tr=.4)
    d.text(W - 30, 35, FOOTER[2], "i4", 12, CREAM, op=.6, anchor="end", tr=.4)
    return d.render()


# ------------------------------- README -------------------------------
def img(name, alt, w=W, href=None):
    tag = f'<img src="assets/{name}.svg" alt="{esc(alt)}" width="{w}">'
    return f'<a href="{esc(href)}">{tag}</a>' if href else tag


def build_readme(pill_widths):
    pills = " ".join(img(f"nav-{l.lower().replace(' ', '-')}", l, pill_widths[l], u) for l, u, _f in NAV)
    rows = lambda items: "<br>\n".join(items)
    sel, ext = PROJECTS[:2], PROJECTS[2:]
    prow = lambda i, p: img(f"proj-{p[0]}", f"{p[0]} {p[1]}: {p[2]}", W, p[4])
    snake_base = f"https://raw.githubusercontent.com/{USER}/{USER}/output"
    snake = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{snake_base}/snake-dark.svg">'
             f'<img src="{snake_base}/snake-light.svg" alt="Contribution graph being eaten by a golden snake" width="{W}"></picture>')
    return f"""<!-- Generated by tools/build.py: edit the CONFIG block there, then run python tools/build.py -->
<div align="center">

{img("hero", "Ritwik Nimaai, student of Artificial Intelligence and Machine Learning", W, SITE)}<br>
{pills}<br>
{img("about", "About Ritwik Nimaai")}<br>
{img("projects-head", "Selected work: things I've built that actually work", W, SITE + "#Projects")}<br>
{rows([prow(i, p) for i, p in enumerate(sel)])}<br>
{img("ext", "Extended builds: " + EXT_NOTE, W, SITE + "#Projects")}<br>
{rows([prow(i, p) for i, p in enumerate(ext, start=len(sel))])}<br>
{img("skills", "My stack and skill levels", W, SITE + "#Skills")}<br>
{img("rules", "My code of conduct")}<br>
{img("public-head", "Building in public")}<br>
{snake}<br>
{img("contact", "Get in touch: frequently asked questions", W, CONTACT)}<br>
{img("cta", "Let's build something", W, CONTACT)}<br>
{pills}<br>
{img("footer", " ".join(FOOTER), W, "mailto:" + FOOTER[2])}

</div>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true", help="do not fetch photos from the site")
    args = ap.parse_args()
    print("Building profile...")
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    photos = load_photos(not args.no_download)
    files = {"hero": hero(photos["hero"]), "about": about(), "projects-head": projects_head(), "ext": ext_row(),
             "skills": skills(photos["frame"]), "rules": rules(), "public-head": public_head(),
             "contact": contact(), "cta": cta(), "footer": footer()}
    for p in PROJECTS:
        files[f"proj-{p[0]}"] = project_row(PROJECTS.index(p), p)
    widths = {}
    for label, _u, filled in NAV:
        svg, w = pill(label, filled)
        files[f"nav-{label.lower().replace(' ', '-')}"] = svg
        widths[label] = w
    for name, content in files.items():
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme(widths), encoding="utf-8")
    total = sum(len(c) for c in files.values()) // 1024
    print(f"  {len(files)} svgs ({total} KB) + README.md written. Commit README.md and assets/.")


if __name__ == "__main__":
    main()
