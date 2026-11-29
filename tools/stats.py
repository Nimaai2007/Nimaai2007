#!/usr/bin/env python3
"""
GitHub analytics cards (stats, languages, contributions, streaks).

    python tools/stats.py dist              real data, needs GITHUB_TOKEN
    python tools/stats.py out --sample      layout preview with made-up numbers

The GitHub Actions workflow runs this every 12 hours and publishes the SVGs
to the `output` branch, next to the contribution snake.
"""
import argparse
import json
import os
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from art import CRAYONS, DANCE_CSS, GLYPHS, crayon, readable, stroke
from build import THEMES, USER, esc, svg

API = "https://api.github.com/graphql"

PROFILE_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    createdAt
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}
"""

YEAR_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


# ------------------------------- data ----------------------------------
def graphql(token, query, variables):
    req = urllib.request.Request(
        API, data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats"})
    body = json.load(urllib.request.urlopen(req, timeout=60))
    user = (body.get("data") or {}).get("user")
    if not user:
        raise SystemExit(f"GitHub API error: {body.get('errors')}")
    for err in body.get("errors", []):
        print(f"  warning: {err.get('message')}")
    return user


def fetch(token, login, now):
    repos, cursor = [], None
    while True:
        user = graphql(token, PROFILE_QUERY, {"login": login, "cursor": cursor})
        page = user["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    created = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    days, commits = {}, 0
    for year in range(created.year, now.year + 1):
        start = max(created, datetime(year, 1, 1, tzinfo=timezone.utc))
        end = min(now, datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc))
        col = graphql(token, YEAR_QUERY, {"login": login, "from": start.isoformat(),
                                          "to": end.isoformat()})["contributionsCollection"]
        commits += col["totalCommitContributions"]
        for week in col["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                day = date.fromisoformat(d["date"])
                if day <= now.date():
                    days[day] = d["contributionCount"]

    # each repository counts equally, so one huge notebook cannot swamp the chart
    share = {}
    for repo in repos:
        edges = repo["languages"]["edges"]
        size = sum(e["size"] for e in edges)
        for e in edges:
            share[e["node"]["name"]] = share.get(e["node"]["name"], 0) + e["size"] / size if size else 0
    total = sum(share.values()) or 1

    def count(key):
        return (user.get(key) or {}).get("totalCount")

    return {
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits": commits,
        "prs": count("pullRequests"),
        "issues": count("issues"),
        "contributed": count("repositoriesContributedTo"),
        "languages": sorted(((n, v / total * 100) for n, v in share.items()), key=lambda x: -x[1])[:5],
        "days": days,
    }


def sample(now):
    """Made-up numbers, only for checking the layout. Cards are watermarked."""
    today = now.date()
    days = {today - timedelta(n): (0 if n % 9 in (4, 5) else (n * 7) % 5) for n in range(500)}
    return {"stars": 12, "commits": 345, "prs": 7, "issues": 3, "contributed": 9,
            "languages": [("Python", 46.0), ("JavaScript", 21.0), ("HTML", 15.0), ("TypeScript", 11.0), ("CSS", 7.0)],
            "days": days}


def streaks(days):
    """Return (current, longest), each as (length, first_day, last_day)."""
    ordered = sorted(days)
    longest, run, prev = (0, None, None), (0, None, None), None
    for d in ordered:
        if days[d] > 0:
            if run[0] and prev and d - prev == timedelta(1):
                run = (run[0] + 1, run[1], d)
            else:
                run = (1, d, d)
            if run[0] > longest[0]:
                longest = run
        else:
            run = (0, None, None)
        prev = d
    # an empty today does not break the streak yet
    if ordered and days[ordered[-1]] == 0:
        ordered = ordered[:-1]
    current = (0, None, None)
    for d in reversed(ordered):
        if days[d] == 0 or (current[0] and current[1] - d != timedelta(1)):
            break
        current = (current[0] + 1, d, current[2] or d)
    return current, longest


def monthly(days, today):
    months = []
    y, m = today.year, today.month
    for _ in range(12):
        months.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    months.reverse()
    return [(date(y, m, 1), sum(c for d, c in days.items() if (d.year, d.month) == (y, m))) for y, m in months]


# ------------------------------ drawing --------------------------------
def fmt_day(d, with_year=False):
    return f"{d:%b} {d.day}" + (f", {d.year}" if with_year else "")


def span(streak):
    length, a, b = streak
    if not length:
        return "start one today"
    return fmt_day(a) if a == b else f"{fmt_day(a)} – {fmt_day(b)}"


def card(x, y, w, h, t):
    return f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="20" fill="{t["card"]}" stroke="{t["line"]}"/>'


def render(data, t, today, is_sample):
    W, H = 900, 632
    mark = t["mark"]
    out = card(0, 0, 442, 224, t) + card(458, 0, 442, 224, t) + card(0, 240, 900, 224, t) + card(0, 480, 900, 152, t)

    def text(x, y, value, cls="s t", size=14, extra=""):
        return f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" {extra}>{esc(str(value))}</text>'

    # stats
    out += text(28, 40, "Stats", "h t", 20)
    rows = [("star", "Total stars", "stars"), ("commit", "Total commits", "commits"), ("pull", "Pull requests", "prs"),
            ("issue", "Issues", "issues"), ("repo", "Contributed to", "contributed")]
    for i, (glyph, label, key) in enumerate(rows):
        y = 72 + i * 32
        value = "–" if data[key] is None else f"{data[key]:,}"
        color = readable(CRAYONS[i], t["card"], t["text"])
        out += f'<g class="dance" style="animation-delay:{i * -.4:.2f}s">{stroke(GLYPHS[glyph], color, 28, y - 15, 20)}</g>'
        out += text(60, y, label, "s mu") + text(272, y, value, "h t", 17, 'text-anchor="end"')
    for i, (x, y, angle) in enumerate(((328, 124, -22), (362, 108, 0), (396, 124, 22))):
        out += crayon(CRAYONS[(i * 2) % len(CRAYONS)], x, y, 2.1, angle, i * -.45)

    # languages: one hue, length shows the share
    out += text(486, 40, "Top languages", "h t", 20)
    out += text(872, 40, "public repos", "m mu", 11, 'text-anchor="end"')
    top = max((v for _, v in data["languages"]), default=1) or 1
    if not data["languages"]:
        out += text(486, 80, "No language data yet", "s mu")
    for i, (name, pct) in enumerate(data["languages"]):
        y = 72 + i * 32
        width = max(4, 220 * pct / top)
        out += text(486, y, name[:16], "s t", 13.5)
        out += f'<rect x="600" y="{y - 9}" width="{width:.1f}" height="8" rx="4" fill="{mark}"/>'
        out += (f'<rect x="600" y="{y - 9}" width="10" height="8" rx="4" fill="#fff" fill-opacity=".45" '
                f'style="--run:{max(0, width - 10):.1f}px;animation:glide 2.8s ease-in-out {i * .25:.2f}s infinite alternate"/>')
        out += text(872, y, f"{pct:.1f}%", "m mu", 12, 'text-anchor="end"')

    # contributions per month
    months = monthly(data["days"], today)
    peak = max(v for _, v in months)
    step = max(1, -(-peak // 3))
    if step > 10:
        mag = 10 ** (len(str(step)) - 1)
        step = -(-step // (mag // 2)) * (mag // 2)
    ymax = step * 3
    x0, x1, y0, y1 = 70, 852, 428, 318
    pts = [(x0 + i * (x1 - x0) / 11, y0 - v / ymax * (y0 - y1)) for i, (_, v) in enumerate(months)]
    year_total = sum(v for _, v in months)
    out += text(28, 280, "Contributions", "h t", 20)
    out += text(872, 280, f"{year_total:,} in the last 12 months", "m mu", 12, 'text-anchor="end"')
    for k in range(4):
        gy = y0 - k * (y0 - y1) / 3
        out += f'<line x1="{x0}" y1="{gy:.1f}" x2="{x1}" y2="{gy:.1f}" stroke="{t["line"]}"/>'
        out += text(x0 - 12, f"{gy + 4:.1f}", k * step, "m mu", 11, 'text-anchor="end"')
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    out += f'<path d="{line} L{x1} {y0} L{x0} {y0}Z" fill="{mark}" fill-opacity=".16"/>'
    out += (f'<path d="{line}" fill="none" stroke="{mark}" stroke-width="2.5" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')
    out += (f'<path d="{line}" pathLength="100" fill="none" stroke="{t["text"]}" stroke-width="3" '
            f'stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="4 96" class="travel"/>')
    for i, ((month, v), (x, y)) in enumerate(zip(months, pts)):
        label = f"{month:%b}" + (f" {month:%y}" if i == 0 or month.month == 1 else "")
        out += text(f"{x:.1f}", y0 + 20, label, "m mu", 11, 'text-anchor="middle"')
        out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{mark}" stroke="{t["card"]}" stroke-width="2"><title>{month:%B %Y}: {v}</title></circle>'
    if peak:
        i = max(range(12), key=lambda n: months[n][1])
        if i < 11:
            out += text(f"{pts[i][0]:.1f}", f"{pts[i][1] - 10:.1f}", peak, "h t", 13, 'text-anchor="middle"')
    ex, ey = pts[-1]
    out += (f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="none" stroke="{mark}" stroke-width="2" class="ring" '
            f'style="animation:ping 2s ease-out infinite"/>')
    out += text(f"{ex + 12:.1f}", f"{ey + 4:.1f}", months[-1][1], "h t", 13)
    out += crayon(CRAYONS[1], f"{ex:.1f}", f"{ey - 25:.1f}", 1.0, 0)

    # streaks
    current, longest = streaks(data["days"])
    active = [d for d, c in data["days"].items() if c]
    total = sum(data["days"].values())
    since = f"since {fmt_day(min(active), True)}" if active else "no contributions yet"
    for cx, value, label, sub in ((150, f"{total:,}", "Total contributions", since),
                                  (750, str(longest[0]), "Longest streak", span(longest))):
        out += text(cx, 546, value, "h t", 40, 'text-anchor="middle"')
        out += text(cx, 576, label, "s t", 14, 'text-anchor="middle" font-weight="600"')
        out += text(cx, 600, sub, "m mu", 11.5, 'text-anchor="middle"')
    out += f'<path d="M300 506v100 M600 506v100" stroke="{t["line"]}" stroke-width="1.5"/>'
    out += (f'<circle cx="450" cy="536" r="38" fill="none" stroke="{mark}" stroke-width="4" stroke-linecap="round" '
            f'stroke-dasharray="46 14" class="ring" style="animation:spin 12s linear infinite"/>')
    out += f'<rect x="436" y="484" width="28" height="28" fill="{t["card"]}"/>'
    out += f'<g class="dance">{stroke(GLYPHS["flame"], readable("#E8745C", t["card"], t["text"]), 438, 484, 24)}</g>'
    out += text(450, 548, current[0], "h t", 32, 'text-anchor="middle"')
    out += text(450, 598, "Current streak", "s t", 14, 'text-anchor="middle" font-weight="600"')
    out += text(450, 618, span(current), "m mu", 11.5, 'text-anchor="middle"')

    if is_sample:
        out += (f'<g transform="translate(450,316) rotate(-18)" opacity=".28"><text text-anchor="middle" class="d t" '
                f'font-size="104">SAMPLE DATA</text></g>')

    css = (DANCE_CSS +
           ".travel{animation:travel 4s linear infinite}"
           "@keyframes travel{from{stroke-dashoffset:4}to{stroke-dashoffset:-96}}"
           "@keyframes glide{to{transform:translateX(var(--run))}}")
    alt = (("Sample data, not real. " if is_sample else "") +
           ". ".join(f"{label}: {'unknown' if data[k] is None else data[k]}" for _, label, k in rows) +
           ". Top languages: " + ", ".join(f"{n} {v:.1f}%" for n, v in data["languages"]) +
           ". Contributions by month: " + ", ".join(f"{m:%b %Y} {v}" for m, v in months) +
           f". Total contributions: {total}. Current streak: {current[0]} days. Longest streak: {longest[0]} days.")
    return svg(W, H, out, t, alt, css)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", help="folder for analytics-dark.svg and analytics-light.svg")
    ap.add_argument("--sample", action="store_true", help="use made-up numbers (layout preview only)")
    args = ap.parse_args()
    now = datetime.now(timezone.utc)
    if args.sample:
        data = sample(now)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("Set GITHUB_TOKEN (the workflow does this), or use --sample.")
        data = fetch(token, USER, now)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (out / f"analytics-{name}.svg").write_text(render(data, theme, now.date(), args.sample), encoding="utf-8")
    print(f"  analytics written to {out}")


if __name__ == "__main__":
    main()
