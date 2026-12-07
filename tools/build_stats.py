#!/usr/bin/env python3
"""Gera assets/stats.svg — cidade 3D isométrica de contribuições + métricas.

Corre diariamente via GitHub Actions (.github/workflows/profile-stats.yml).
Só usa a biblioteca padrão. GITHUB_TOKEN é opcional (aumenta o rate limit).

    python tools/build_stats.py [utilizador]
"""
from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PROFILE_USER", "Leonwardo")
ORGS = [o for o in os.environ.get("PROFILE_ORGS", "X-Delta-Core").split(",") if o]
OUT = Path(__file__).resolve().parent.parent / "assets" / "stats.svg"

RED = "#FF2E2E"
BG = "#07080D"
PANEL = "#0B0E14"
EDGE = "#1C2230"
TXT = "#E8EAF0"
MUTED = "#8A93A6"
SANS = "'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Fira Code','Cascadia Code',Consolas,'Courier New',monospace"
LANG_COLORS = {
    "Python": "#3776AB", "TypeScript": "#3178C6", "JavaScript": "#F1E05A", "PHP": "#777BB4",
    "HTML": "#E34C26", "CSS": "#663399", "Shell": "#89E051", "Dockerfile": "#384D54",
    "Vue": "#41B883", "Go": "#00ADD8", "Rust": "#DEA584", "Java": "#B07219", "C#": "#178600",
}
MONTHS_PT = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]


def get(url: str, accept: str = "application/vnd.github+json") -> bytes:
    headers = {"User-Agent": "profile-stats-builder", "Accept": accept}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read()


def api(path: str):
    return json.loads(get(f"https://api.github.com{path}"))


# ───────────── dados ─────────────
def contributions(user: str):
    page = get(f"https://github.com/users/{user}/contributions", "text/html").decode("utf-8", "replace")
    cells = {}
    for m in re.finditer(r"<td\b[^>]*ContributionCalendar-day[^>]*>", page):
        tag = m.group(0)
        date = re.search(r'data-date="([\d-]+)"', tag)
        cid = re.search(r'id="([^"]+)"', tag)
        lvl = re.search(r'data-level="(\d)"', tag)
        if date and cid:
            cells[cid.group(1)] = [dt.date.fromisoformat(date.group(1)), int(lvl.group(1)) if lvl else 0, 0]
    for m in re.finditer(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        cid, text = m.group(1), html.unescape(m.group(2))
        if cid in cells:
            c = re.match(r"\s*([\d,]+)\s+contribution", text)
            cells[cid][2] = int(c.group(1).replace(",", "")) if c else 0
    days = sorted((d, lvl, cnt) for d, lvl, cnt in cells.values())
    if len(days) < 300:
        raise RuntimeError(f"calendário inesperado ({len(days)} dias)")
    # tooltip em falta → estimar pelo nível
    days = [(d, lvl, cnt if cnt or not lvl else lvl) for d, lvl, cnt in days]
    return days


def streaks(days):
    counts = [c for _, _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    cur = 0
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:              # hoje ainda sem commits não quebra a sequência
        i -= 1
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    return cur, longest


def languages(user: str, orgs: list[str]):
    repos = [r for r in api(f"/users/{user}/repos?per_page=100&type=owner") if not r["fork"]]
    for org in orgs:
        try:
            repos += [r for r in api(f"/orgs/{org}/repos?per_page=100&type=public") if not r["fork"]]
        except Exception as e:  # noqa: BLE001
            print("aviso: org", org, e)
    total: dict[str, int] = {}
    for r in repos:
        if r.get("archived"):
            continue
        try:
            for lang, b in api(f"/repos/{r['full_name']}/languages").items():
                total[lang] = total.get(lang, 0) + b
        except Exception as e:  # noqa: BLE001
            print("aviso: langs", r["full_name"], e)
    s = sum(total.values()) or 1
    top = sorted(total.items(), key=lambda kv: -kv[1])[:5]
    return [(k, v / s * 100) for k, v in top], len(repos)


# ───────────── render ─────────────
def n(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def shade(hex_color: str, f: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(c * f))) for c in (r, g, b)))


def render(days, langs, repo_count):
    W, H = 1200, 600
    total = sum(c for _, _, c in days)
    active = sum(1 for _, _, c in days if c)
    cur, longest = streaks(days)
    best = max(days, key=lambda d: d[2])
    mx = max(1, best[2])

    # ── cidade isométrica ──
    first = days[0][0]
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)       # domingo
    s = 11.2
    cos30, sin30 = 0.866, 0.5
    weeks = (days[-1][0] - start).days // 7 + 1
    ox = 806 - ((weeks - 1) - 6) * cos30 * s / 2
    oy = 196
    tops = ["#1A1F29", "#5A0F15", "#9A1A20", "#D4262C", "#FF3B3B"]
    cells = []
    for d, lvl, cnt in days:
        w = (d - start).days // 7
        dw = (d - start).days % 7
        cells.append((w, dw, lvl, cnt, d))
    cells.sort(key=lambda c: (c[0] + c[1], c[0]))
    city = []
    g = 0.86
    for w, dw, lvl, cnt, d in cells:
        X = ox + (w - dw) * cos30 * s
        Y = oy + (w + dw) * sin30 * s
        h = 3 if not cnt else 6 + 112 * math.sqrt(cnt / mx)
        hx, hy = cos30 * s * g, sin30 * s * g
        top_c = tops[lvl if cnt else 0]
        T = [(X, Y - hy - h), (X + hx, Y - h), (X, Y + hy - h), (X - hx, Y - h)]
        Lf = [(X - hx, Y - h), (X, Y + hy - h), (X, Y + hy), (X - hx, Y)]
        Rf = [(X, Y + hy - h), (X + hx, Y - h), (X + hx, Y), (X, Y + hy)]

        def pts(p):
            return " ".join(f"{n(a)},{n(b)}" for a, b in p)

        delay = w * 0.035 + dw * 0.01
        is_last = d == days[-1][0]
        extra = ""
        if is_last:
            extra = (f'<ellipse cx="{n(X)}" cy="{n(Y - h)}" rx="{n(hx)}" ry="{n(hy)}" fill="none" stroke="#FFFFFF">'
                     f'<animate attributeName="rx" values="{n(hx)};{n(hx * 3)}" dur="1.8s" repeatCount="indefinite"/>'
                     f'<animate attributeName="ry" values="{n(hy)};{n(hy * 3)}" dur="1.8s" repeatCount="indefinite"/>'
                     f'<animate attributeName="stroke-opacity" values=".9;0" dur="1.8s" repeatCount="indefinite"/></ellipse>')
        city.append(
            f'<g class="b" style="animation-delay:{delay:.2f}s">'
            f'<polygon points="{pts(Lf)}" fill="{shade(top_c, .62)}"/>'
            f'<polygon points="{pts(Rf)}" fill="{shade(top_c, .42)}"/>'
            f'<polygon points="{pts(T)}" fill="{top_c}"/></g>{extra}')

    # meses ao longo da aresta frontal-esquerda
    labels = []
    seen = set()
    for w, dw, lvl, cnt, d in sorted(cells):
        if d.day <= 7 and dw == 0 and (d.year, d.month) not in seen:
            seen.add((d.year, d.month))
            X = ox + (w - 7.9) * cos30 * s
            Y = oy + (w + 7.9) * sin30 * s
            labels.append(f'<text x="{n(X)}" y="{n(Y + 4)}" text-anchor="start" font-family="{MONO}" '
                          f'font-size="10" letter-spacing="1" fill="{MUTED}" '
                          f'transform="rotate(30 {n(X)} {n(Y)})">{MONTHS_PT[d.month - 1]}</text>')

    # ── painel esquerdo ──
    tiles = [
        (f"{total:,}".replace(",", " "), "CONTRIBUIÇÕES", "últimos 12 meses"),
        (str(cur), "SEQUÊNCIA ATUAL", "dias seguidos"),
        (str(longest), "MAIOR SEQUÊNCIA", "recorde em dias"),
        (str(active), "DIAS ATIVOS", f"em {len(days)} dias"),
    ]
    tile_svg = []
    for i, (val, lab, sub) in enumerate(tiles):
        x = 36 + (i % 2) * 186
        y = 96 + (i // 2) * 122
        tile_svg.append(
            f'<g class="t" style="animation-delay:{0.15 * i:.2f}s">'
            f'<rect x="{x}" y="{y}" width="174" height="110" rx="12" fill="{PANEL}" stroke="{EDGE}"/>'
            f'<rect x="{x}" y="{y + 18}" width="3" height="34" rx="1.5" fill="{RED}"/>'
            f'<text x="{x + 18}" y="{y + 50}" font-family="{SANS}" font-size="38" font-weight="900" fill="#FFFFFF">{val}</text>'
            f'<text x="{x + 18}" y="{y + 76}" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.5" fill="{RED}">{lab}</text>'
            f'<text x="{x + 18}" y="{y + 95}" font-family="{SANS}" font-size="12.5" fill="{MUTED}">{sub}</text></g>')

    lang_svg = [f'<text x="36" y="372" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{MUTED}">'
                f'LINGUAGENS · {repo_count} REPOS</text>']
    for i, (lang, pct) in enumerate(langs):
        y = 400 + i * 34
        col = LANG_COLORS.get(lang, "#C9CED8")
        bw = max(4.0, 346 * pct / 100)
        lang_svg.append(
            f'<circle cx="41" cy="{y - 4}" r="4.5" fill="{col}"/>'
            f'<text x="54" y="{y}" font-family="{SANS}" font-size="14" font-weight="600" fill="{TXT}">{html.escape(lang)}</text>'
            f'<text x="382" y="{y}" text-anchor="end" font-family="{MONO}" font-size="12.5" fill="{MUTED}">{pct:.1f}%</text>'
            f'<rect x="36" y="{y + 8}" width="346" height="5" rx="2.5" fill="#161B22"/>'
            f'<rect x="36" y="{y + 8}" width="0" height="5" rx="2.5" fill="{col}">'
            f'<animate attributeName="width" from="0" to="{n(bw)}" begin="{0.4 + i * 0.15:.2f}s" dur="1.2s" fill="freeze" '
            f'calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"/></rect>')

    today = dt.date.today()
    best_txt = f"MELHOR DIA: {best[2]} · {best[0].day} {MONTHS_PT[best[0].month - 1]} {best[0].year}"
    legend = "".join(f'<rect x="{1040 + i * 18}" y="562" width="13" height="13" rx="3" fill="{c}"/>' for i, c in enumerate(tops))
    body = (
        "<defs>"
        f'<radialGradient id="gl" cx=".68" cy=".55" r=".55"><stop offset="0" stop-color="#22070B"/>'
        f'<stop offset="1" stop-color="{BG}"/></radialGradient>'
        f'<linearGradient id="sweep" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
        "</defs>"
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="url(#gl)" stroke="{EDGE}"/>'
        f'<g clip-path="url(#frame)">'
        f'<line x1="410" y1="40" x2="410" y2="{H - 40}" stroke="{EDGE}"/>'
        f'<text x="36" y="58" font-family="{SANS}" font-size="22" font-weight="800" fill="#FFFFFF">@{html.escape(USER)}</text>'
        f'<text x="36" y="78" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{MUTED}">GITHUB ACTIVITY REPORT</text>'
        + "".join(tile_svg) + "".join(lang_svg)
        + f'<text x="440" y="58" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{MUTED}">'
          f'CONTRIBUTION CITY · {weeks} SEMANAS</text>'
        + f'<text x="440" y="80" font-family="{MONO}" font-size="12" letter-spacing="2" fill="{RED}">{best_txt}</text>'
        + "".join(city) + "".join(labels)
        + f'<text x="1032" y="573" text-anchor="end" font-family="{MONO}" font-size="10" fill="{MUTED}">MENOS</text>'
        + legend
        + f'<text x="1136" y="573" font-family="{MONO}" font-size="10" fill="{MUTED}">MAIS</text>'
        + f'<text x="440" y="573" font-family="{MONO}" font-size="10" letter-spacing="1.5" fill="{MUTED}">'
          f'ATUALIZADO {today.isoformat()} · AUTO-GERADO POR GITHUB ACTIONS</text>'
        + f'<rect x="-300" y="0" width="300" height="{H}" fill="url(#sweep)" transform="skewX(-20)">'
          f'<animate attributeName="x" values="-300;1500" dur="6s" repeatCount="indefinite"/></rect>'
        + "</g>"
    )
    style = (".b{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1.1s cubic-bezier(.2,.8,.2,1) both}"
             "@keyframes grow{from{transform:scaleY(0);opacity:0}to{transform:scaleY(1);opacity:1}}"
             ".t{animation:up .8s ease-out both}@keyframes up{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" '
            f'role="img" aria-label="GitHub activity: {total} contributions, current streak {cur}, longest {longest}">'
            f"<title>GitHub activity — {total} contribuições no último ano</title><style>{style}</style>{body}</svg>\n")


def main():
    days = contributions(USER)
    try:
        langs, repo_count = languages(USER, ORGS)
    except Exception as e:  # noqa: BLE001
        print("aviso: linguagens indisponíveis:", e)
        langs, repo_count = [], 0
    svg = render(days, langs, repo_count)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"stats.svg: {len(svg) // 1024} KB · {sum(c for *_, c in days)} contribuições · {len(days)} dias")


if __name__ == "__main__":
    main()
