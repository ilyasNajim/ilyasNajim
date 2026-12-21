#!/usr/bin/env python3
"""Generate two animated SVG visuals for a GitHub profile README.

  activity-3d.svg      isometric 3D contribution calendar
  languages-rings.svg  rings showing the main language of each project

Only the Python standard library is used. Data comes from public GitHub pages,
so no token is needed.
"""
import html
import math
import os
import random
import re
import sys
import urllib.request
from collections import Counter

USER = os.environ.get("PROFILE_USER", "ilyasNajim")
WEEKS = int(os.environ.get("CALENDAR_WEEKS", "26"))
OUT_DIR = os.environ.get("OUT_DIR", ".")
HEADERS = {"User-Agent": "profile-stats-generator"}

ICE = "#7fd3ff"

LANG_COLORS = {
    "HTML": "#e34c26", "CSS": "#8a63d2", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "Python": "#4b8bbe", "Java": "#d9822b", "C++": "#f34b7d", "C": "#8d8d8d", "PHP": "#8892bf",
    "Jupyter Notebook": "#f37726", "Shell": "#89e051", "Vue": "#41b883", "C#": "#9b4f96",
    "Dart": "#00b4ab", "Go": "#00add8", "Rust": "#dea584", "Kotlin": "#a97bff", "Swift": "#f05138",
}
FALLBACK_COLORS = ["#7fd3ff", "#ffb454", "#9be564", "#ff7a90", "#c792ea", "#5eead4", "#fbbf24"]


# --------------------------------------------------------------------------- data
def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def get_contributions():
    page = fetch(f"https://github.com/users/{USER}/contributions")
    tips = dict(re.findall(r'<tool-tip[^>]*?for="([^"]+)"[^>]*?>\s*([^<]*?)\s*</tool-tip>', page))
    days = []
    pattern = r'<td[^>]*?data-date="([0-9-]+)"[^>]*?id="([^"]+)"[^>]*?data-level="(\d)"'
    for date, cell_id, level in re.findall(pattern, page):
        match = re.match(r"(\d+) contribution", tips.get(cell_id, ""))
        count = int(match.group(1)) if match else 0
        row, col = map(int, re.search(r"-(\d+)-(\d+)$", cell_id).groups())
        days.append({"date": date, "level": int(level), "count": count, "row": row, "col": col})
    if not days:
        raise RuntimeError("no contribution data found")
    days.sort(key=lambda d: d["date"])
    return days


def get_languages():
    counts = Counter()
    total_projects = 0
    for page_number in range(1, 6):
        page = fetch(f"https://github.com/{USER}?tab=repositories&page={page_number}")
        blocks = re.split(r'<li[^>]*itemprop="owns"', page)[1:]
        if not blocks:
            break
        for block in blocks:
            block = block.split("</li>")[0]
            name = re.search(r'href="/%s/([^"]+)"' % re.escape(USER), block)
            if not name or name.group(1).lower() == USER.lower():
                continue  # skip the profile repository itself
            total_projects += 1
            language = re.search(r'itemprop="programmingLanguage">([^<]+)<', block)
            if language:
                counts[language.group(1).strip()] += 1
    if not counts:
        raise RuntimeError("no language data found")
    return counts, total_projects


def compute_metrics(days):
    longest = run = 0
    for day in days:
        run = run + 1 if day["count"] > 0 else 0
        longest = max(longest, run)
    sequence = days[:-1] if days and days[-1]["count"] == 0 else days
    current = 0
    for day in reversed(sequence):
        if day["count"] > 0:
            current += 1
        else:
            break
    return longest, current


# --------------------------------------------------------------------------- shared
def plexus(width, height, count, seed, opacity=0.10):
    rnd = random.Random(seed)
    points = [(rnd.uniform(20, width - 20), rnd.uniform(20, height - 20)) for _ in range(count)]
    seen, parts = set(), []
    for i, (x1, y1) in enumerate(points):
        order = sorted(range(len(points)), key=lambda j: (points[j][0] - x1) ** 2 + (points[j][1] - y1) ** 2)
        for j in order[1:3]:
            key = tuple(sorted((i, j)))
            if key in seen:
                continue
            seen.add(key)
            x2, y2 = points[j]
            parts.append(
                f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
                f'stroke="{ICE}" stroke-opacity="{opacity}" stroke-width="1"/>'
            )
    for i, (x, y) in enumerate(points):
        delay = (i * 0.53) % 4
        parts.append(
            f'<circle class="tw" cx="{x:.0f}" cy="{y:.0f}" r="1.8" fill="#bff0ff" '
            f'style="animation-delay:{delay:.2f}s"/>'
        )
    return "\n".join(parts)


def header(width, height, label):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#0a2238"/><stop offset="1" stop-color="#040c16"/>
  </linearGradient>
  <radialGradient id="glow" cx=".5" cy=".5" r=".5">
    <stop offset="0" stop-color="{ICE}" stop-opacity=".22"/><stop offset="1" stop-color="{ICE}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="card"><rect x="4" y="4" width="{width - 8}" height="{height - 8}" rx="20"/></clipPath>
  <filter id="soft" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>
<style>
  text {{ font-family: 'Helvetica Neue', Arial, sans-serif; fill: #eaf8ff; }}
  .mono {{ font-family: 'JetBrains Mono','SFMono-Regular',Consolas,monospace; }}
  .tw {{ animation: tw 4s ease-in-out infinite; }}
  @keyframes tw {{ 0%,100% {{ opacity: .15 }} 50% {{ opacity: .9 }} }}
</style>
<g clip-path="url(#card)">
  <rect x="4" y="4" width="{width - 8}" height="{height - 8}" fill="url(#bg)"/>
  <ellipse cx="{width * 0.68:.0f}" cy="{height * 0.5:.0f}" rx="{width * 0.38:.0f}" ry="{height * 0.55:.0f}" fill="url(#glow)"/>
  {plexus(width, height, 38, 7)}
</g>
<rect x="4" y="4" width="{width - 8}" height="{height - 8}" rx="20" fill="none" stroke="{ICE}" stroke-opacity=".3" stroke-width="1.5"/>
<line x1="50" y1="52" x2="84" y2="52" stroke="{ICE}" stroke-width="2"/>
<text class="mono" x="98" y="57" font-size="13" font-weight="700" letter-spacing="5" style="fill:{ICE}">{label}</text>
"""


# --------------------------------------------------------------------------- 3D calendar
LEVEL_COLORS = {
    1: ("#2a6f9e", "#1d4f74", "#235f88"),
    2: ("#3fa0d6", "#2b78a3", "#348db9"),
    3: ("#7fd3ff", "#4fa8d4", "#66bfe8"),
    4: ("#e2f7ff", "#8fd2f0", "#b3e5f8"),
}


def render_calendar(days):
    width, height = 1000, 450
    latest_col = max(d["col"] for d in days)
    first_col = max(0, latest_col - WEEKS + 1)
    window = [d for d in days if d["col"] >= first_col]
    total = sum(d["count"] for d in window)
    best = max(window, key=lambda d: d["count"])
    longest, current = compute_metrics(days)
    active_days = sum(1 for d in window if d["count"] > 0)

    u = 16.0
    w, hh = u * 0.866, u * 0.5
    columns = latest_col - first_col + 1
    span_x = (columns - 1 + 6) * w
    span_y = (6 + columns - 1) * hh
    x0 = 700 - span_x / 2
    y0 = 170  # top of the grid: leaves room above for the tallest bars
    y_base = y0 + (columns - 1) * hh

    cells = []
    for d in window:
        c, r = d["col"] - first_col, d["row"]
        x = x0 + (c + r) * w
        y = y_base + (r - c) * hh
        cells.append((r - c, c + r, d, x, y))
    cells.sort(key=lambda t: (t[0], t[1]))

    inset = 0.9
    body = []
    tallest = None
    for _, _, d, x, y in cells:
        top_w, top_h = w * inset, hh * inset
        if d["count"] == 0 or d["level"] == 0:
            body.append(
                f'<polygon points="{x:.1f},{y - top_h:.1f} {x + top_w:.1f},{y:.1f} {x:.1f},{y + top_h:.1f} {x - top_w:.1f},{y:.1f}" '
                f'fill="#10263b" stroke="{ICE}" stroke-opacity=".10" stroke-width=".6"/>'
            )
            continue
        height_px = 5 + min(d["count"], 15) * 5.4
        top, left, right = LEVEL_COLORS[min(d["level"], 4)]
        delay = (d["col"] - first_col) * 0.045 + d["row"] * 0.012
        ty = y - height_px
        group = (
            f'<g style="transform-origin:{x:.1f}px {y + top_h:.1f}px;animation:rise 1.2s cubic-bezier(.2,.8,.2,1) both;'
            f'animation-delay:{delay:.2f}s">'
            f'<polygon points="{x - top_w:.1f},{y:.1f} {x:.1f},{y + top_h:.1f} {x:.1f},{y + top_h - height_px:.1f} {x - top_w:.1f},{ty:.1f}" fill="{left}"/>'
            f'<polygon points="{x:.1f},{y + top_h:.1f} {x + top_w:.1f},{y:.1f} {x + top_w:.1f},{ty:.1f} {x:.1f},{y + top_h - height_px:.1f}" fill="{right}"/>'
            f'<polygon points="{x:.1f},{ty - top_h:.1f} {x + top_w:.1f},{ty:.1f} {x:.1f},{ty + top_h:.1f} {x - top_w:.1f},{ty:.1f}" fill="{top}"/>'
            f"</g>"
        )
        body.append(group)
        if d is best and d["count"] > 0:
            tallest = (x, ty - top_h, d["count"])

    peak = ""
    if tallest:
        px, py, count = tallest
        peak = (
            f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{px:.1f}" y2="{py - 34:.1f}" stroke="{ICE}" stroke-opacity=".6" stroke-dasharray="2 4"/>'
            f'<circle class="pulse" cx="{px:.1f}" cy="{py - 38:.1f}" r="4.5" fill="#ffffff" filter="url(#soft)"/>'
            f'<text class="mono" x="{px + 12:.1f}" y="{py - 34:.1f}" font-size="12" font-weight="700" style="fill:{ICE}">{count}</text>'
        )

    out = header(width, height, "PUBLIC CONTRIBUTIONS")
    out = out.replace(
        "</style>",
        "  @keyframes rise { from { transform: scaleY(0); opacity: 0 } to { transform: scaleY(1); opacity: 1 } }\n"
        "  .pulse { animation: pu 2.4s ease-in-out infinite; }\n"
        "  @keyframes pu { 0%,100% { opacity: .5; r: 3.5 } 50% { opacity: 1; r: 6 } }\n"
        "  .stat { animation: fadeup .9s ease-out both; }\n"
        "  @keyframes fadeup { from { opacity: 0; transform: translateY(8px) } to { opacity: 1; transform: translateY(0) } }\n"
        "</style>",
    )
    out += f"""
<text class="stat" x="48" y="150" font-size="84" font-weight="800" letter-spacing="-2">{total}</text>
<text class="mono stat" x="52" y="178" font-size="12" letter-spacing="3" fill-opacity=".75" style="animation-delay:.15s">IN THE LAST {columns} WEEKS</text>
<line x1="52" y1="204" x2="300" y2="204" stroke="{ICE}" stroke-opacity=".35"/>
<g class="stat" style="animation-delay:.3s">
  <text x="52" y="248" font-size="30" font-weight="800">{best['count']}</text>
  <text class="mono" x="52" y="268" font-size="11" letter-spacing="3" fill-opacity=".7">BEST DAY</text>
  <text x="232" y="248" font-size="30" font-weight="800">{active_days}</text>
  <text class="mono" x="232" y="268" font-size="11" letter-spacing="3" fill-opacity=".7">ACTIVE DAYS</text>
</g>
<g class="stat" style="animation-delay:.45s">
  <text x="52" y="324" font-size="30" font-weight="800">{longest}</text>
  <text class="mono" x="52" y="344" font-size="11" letter-spacing="3" fill-opacity=".7">LONGEST STREAK</text>
  <text x="232" y="324" font-size="30" font-weight="800">{current}</text>
  <text class="mono" x="232" y="344" font-size="11" letter-spacing="3" fill-opacity=".7">CURRENT STREAK</text>
</g>
"""
    out += "\n".join(body) + "\n" + peak + "\n</svg>\n"
    return out


# --------------------------------------------------------------------------- language rings
def render_rings(counts, total_projects):
    width, height = 1000, 400
    items = counts.most_common(7)
    total_langs = sum(counts.values())
    max_count = items[0][1]
    cx, cy = 250, 226
    radius0, step, stroke = 148, 19, 12

    keyframes, rings, legend = [], [], []
    for i, (name, count) in enumerate(items):
        color = LANG_COLORS.get(name, FALLBACK_COLORS[i % len(FALLBACK_COLORS)])
        r = radius0 - i * step
        circumference = 2 * math.pi * r
        arc = circumference * 0.78 * (count / max_count)
        delay = 0.15 * i
        keyframes.append(
            f"@keyframes arc{i} {{ from {{ stroke-dasharray: 0 {circumference:.1f} }} to {{ stroke-dasharray: {arc:.1f} {circumference:.1f} }} }}"
        )
        rings.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ICE}" stroke-opacity=".10" stroke-width="{stroke}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
            f'transform="rotate(-90 {cx} {cy})" filter="url(#soft)" '
            f'style="stroke-dasharray:{arc:.1f} {circumference:.1f};animation:arc{i} 1.6s cubic-bezier(.2,.8,.2,1) both;animation-delay:{delay:.2f}s"/>'
        )
        share = 100 * count / total_langs
        y = 112 + i * 38
        label = "project" if count == 1 else "projects"
        legend.append(
            f'<g class="row" style="animation-delay:{0.2 + delay:.2f}s">'
            f'<rect x="560" y="{y - 12}" width="14" height="14" rx="4" fill="{color}"/>'
            f'<text x="588" y="{y}" font-size="16" font-weight="700">{html.escape(name)}</text>'
            f'<text class="mono" x="940" y="{y}" font-size="12" text-anchor="end" fill-opacity=".75">{count} {label} · {share:.0f}%</text>'
            f'<rect x="588" y="{y + 9}" width="352" height="3" rx="1.5" fill="{ICE}" fill-opacity=".12"/>'
            f'<rect x="588" y="{y + 9}" width="{352 * count / max_count:.0f}" height="3" rx="1.5" fill="{color}"/>'
            f"</g>"
        )

    out = header(width, height, "MAIN LANGUAGE OF EACH PROJECT")
    out = out.replace(
        "</style>",
        "\n".join(keyframes)
        + "\n  .row { animation: slide .8s ease-out both; }\n"
        "  @keyframes slide { from { opacity: 0; transform: translateX(16px) } to { opacity: 1; transform: translateX(0) } }\n"
        "</style>",
    )
    out += "\n".join(rings) + "\n"
    out += (
        f'<text x="{cx}" y="{cy + 6}" text-anchor="middle" font-size="38" font-weight="800">{total_projects}</text>'
        f'<text class="mono" x="{cx}" y="{cy + 25}" text-anchor="middle" font-size="10" letter-spacing="4" fill-opacity=".7">PROJECTS</text>\n'
    )
    out += "\n".join(legend) + "\n</svg>\n"
    return out


# --------------------------------------------------------------------------- main
def main():
    days = get_contributions()
    counts, total_projects = get_languages()
    with open(os.path.join(OUT_DIR, "activity-3d.svg"), "w", encoding="utf-8") as f:
        f.write(render_calendar(days))
    with open(os.path.join(OUT_DIR, "languages-rings.svg"), "w", encoding="utf-8") as f:
        f.write(render_rings(counts, total_projects))
    print("ok:", len(days), "days,", dict(counts), "projects:", total_projects)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # keep the previous SVG files if anything goes wrong
        print("generation failed:", error, file=sys.stderr)
        sys.exit(1)