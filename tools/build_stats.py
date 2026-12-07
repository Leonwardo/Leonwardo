#!/usr/bin/env python3
"""Gera a secção de atividade do perfil, sempre com dados reais e atuais.

    assets/activity.svg       KPIs + skyline 3D dos últimos 12 meses
    assets/activity-feed.svg  últimos commits na organização + repositórios + linguagens

Combina duas fontes:
  1. o calendário público de contribuições do utilizador (github.com/users/<u>/contributions)
  2. os commits do utilizador nos repositórios públicos da organização (API REST)
Por dia usa-se o MAIOR dos dois valores, para não contar o mesmo commit duas vezes.

Corre a cada 6 horas via .github/workflows/profile-stats.yml. Só usa a biblioteca padrão;
GITHUB_TOKEN é opcional (aumenta o limite da API).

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

from xdc_style import (CARD, CARD2, EDGE, EDGE2, GOLD, GOLD_L, GREEN, MONO, MUTED, SANS, SOFT,
                       TXT, card, doc, gold_defs, n, write)

USER = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PROFILE_USER", "Leonwardo")
ORGS = [o.strip() for o in os.environ.get("PROFILE_ORGS", "X-Delta-Core").split(",") if o.strip()]
MONTHS = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
LANG_COLORS = {
    "Python": "#4B8BBE", "TypeScript": "#3178C6", "JavaScript": "#E9D44D", "PHP": "#8892BF",
    "HTML": "#E34C26", "CSS": "#7E57C2", "Shell": "#89E051", "C#": "#7C5CE0", "Dockerfile": "#2496ED",
}
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = NOW.date()


# ───────────── fontes de dados ─────────────
def get(url: str, accept: str = "application/vnd.github+json") -> bytes:
    headers = {"User-Agent": "xdc-profile-stats", "Accept": accept}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read()


def api(path: str):
    return json.loads(get(f"https://api.github.com{path}"))


def calendar(user: str) -> dict[dt.date, int]:
    page = get(f"https://github.com/users/{user}/contributions", "text/html").decode("utf-8", "replace")
    cells = {}
    for m in re.finditer(r"<td\b[^>]*ContributionCalendar-day[^>]*>", page):
        tag = m.group(0)
        d = re.search(r'data-date="([\d-]+)"', tag)
        cid = re.search(r'id="([^"]+)"', tag)
        lvl = re.search(r'data-level="(\d)"', tag)
        if d and cid:
            cells[cid.group(1)] = [dt.date.fromisoformat(d.group(1)), int(lvl.group(1)) if lvl else 0, None]
    for m in re.finditer(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        if m.group(1) in cells:
            c = re.match(r"\s*([\d,]+)\s+contribution", html.unescape(m.group(2)))
            cells[m.group(1)][2] = int(c.group(1).replace(",", "")) if c else 0
    if len(cells) < 300:
        raise RuntimeError(f"calendário inesperado ({len(cells)} dias)")
    return {d: (cnt if cnt is not None else lvl) for d, lvl, cnt in cells.values()}


def org_data(user: str, orgs: list[str]):
    since = (NOW - dt.timedelta(days=366)).strftime("%Y-%m-%dT%H:%M:%SZ")
    repos, commits = [], []
    for org in orgs:
        for r in api(f"/orgs/{org}/repos?per_page=100&type=public&sort=pushed"):
            if r["fork"] or r["archived"]:
                continue
            mine = []
            for page in range(1, 11):
                batch = api(f"/repos/{r['full_name']}/commits?author={user}&since={since}&per_page=100&page={page}")
                mine += batch
                if len(batch) < 100:
                    break
            for c in mine:
                when = dt.datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00"))
                commits.append({"repo": r["name"], "date": when, "sha": c["sha"][:7],
                                "msg": c["commit"]["message"].split("\n")[0].strip()})
            repos.append({"name": r["name"], "full": r["full_name"], "desc": r.get("description") or "",
                          "lang": r.get("language") or "", "pushed": r.get("pushed_at"), "mine": len(mine)})
    commits.sort(key=lambda c: c["date"], reverse=True)
    return repos, commits


def languages(user: str, org_repos: list[dict]):
    full = [r["full_name"] for r in api(f"/users/{user}/repos?per_page=100&type=owner") if not r["fork"]]
    full += [r["full"] for r in org_repos]
    total: dict[str, int] = {}
    for name in dict.fromkeys(full):
        try:
            for lang, b in api(f"/repos/{name}/languages").items():
                total[lang] = total.get(lang, 0) + b
        except Exception as e:  # noqa: BLE001
            print("aviso:", name, e)
    s = sum(total.values()) or 1
    return [(k, v / s * 100) for k, v in sorted(total.items(), key=lambda kv: -kv[1])[:5]]


# ───────────── métricas ─────────────
def streaks(series: list[int]):
    longest = run = 0
    for c in series:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur, i = 0, len(series) - 1
    if i >= 0 and series[i] == 0:
        i -= 1                                   # hoje ainda sem atividade não quebra a sequência
    while i >= 0 and series[i]:
        cur += 1
        i -= 1
    return cur, longest


def shade(hex_color: str, f: float) -> str:
    h = hex_color.lstrip("#")
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(int(h[i:i + 2], 16) * f))) for i in (0, 2, 4)))


def ago(d: dt.datetime) -> str:
    s = (NOW - d).total_seconds()
    if s < 3600:
        return f"há {max(1, int(s // 60))} min"
    if s < 86400:
        return f"há {int(s // 3600)} h"
    days = int(s // 86400)
    return "ontem" if days == 1 else f"há {days} dias"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ───────────── activity.svg ─────────────
def render_activity(days: list[tuple[dt.date, int]], org_commits: int, org_repo_count: int):
    W, H = 1200, 600
    counts = [c for _, c in days]
    total, active = sum(counts), sum(1 for c in counts if c)
    cur, longest = streaks(counts)
    best_d, best_c = max(days, key=lambda x: x[1])
    mx = max(1, best_c)

    kpis = [(f"{total}", "CONTRIBUIÇÕES", "últimos 12 meses"),
            (f"{org_commits}", "COMMITS X-DELTA-CORE", f"em {org_repo_count} repositórios públicos"),
            (f"{cur}", "SEQUÊNCIA ATUAL", "dias consecutivos"),
            (f"{longest}", "MAIOR SEQUÊNCIA", "recorde em dias"),
            (f"{active}", "DIAS ATIVOS", f"de {len(days)} dias")]
    tiles = []
    tw, tg = 212, 15
    for i, (v, lab, sub) in enumerate(kpis):
        x = 36 + i * (tw + tg)
        tiles.append(
            f'<g class="t" style="animation-delay:{i * 0.1:.1f}s">'
            f'<rect x="{x}" y="96" width="{tw}" height="104" rx="14" fill="{CARD2}" stroke="{EDGE}"/>'
            f'<rect x="{x + 20}" y="96" width="30" height="2" fill="{GOLD}"/>'
            f'<text x="{x + 20}" y="146" font-family="{SANS}" font-size="38" font-weight="800" letter-spacing="-1" fill="{TXT}">{v}</text>'
            f'<text x="{x + 20}" y="170" font-family="{SANS}" font-size="10.5" font-weight="800" letter-spacing="1.8" fill="{GOLD}">{lab}</text>'
            f'<text x="{x + 20}" y="188" font-family="{SANS}" font-size="12.5" fill="{MUTED}">{esc(sub)}</text></g>')

    # skyline oblíqua: semanas na horizontal, dias em profundidade
    first = days[0][0]
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)   # domingo
    weeks = (days[-1][0] - start).days // 7 + 1
    sx = (1200 - 72 - 46) / weeks
    cw = sx * 0.74
    ddx, ddy = 6.2, 7.0
    ox, base_y = 40, 534
    tops = ["#1A2023", "#4D3F22", "#7E6A3A", "#B79A58", GOLD_L]

    def level(c):
        if not c:
            return 0
        r = c / mx
        return 1 if r <= .25 else 2 if r <= .5 else 3 if r <= .75 else 4

    cells = []
    for d, c in days:
        idx = (d - start).days
        cells.append((idx // 7, idx % 7, c, d))
    cells.sort(key=lambda t: (t[1], t[0]))          # fila de trás (domingo) primeiro, esquerda → direita
    bars = []
    for w, dw, c, d in cells:
        back = 6 - dw
        X = ox + w * sx + back * ddx
        Y = base_y - back * ddy
        h = 3.0 if not c else 10 + 200 * math.sqrt(c / mx)
        col = tops[level(c)]

        def pts(*p):
            return " ".join(f"{n(a)},{n(b)}" for a, b in p)

        front = pts((X, Y - h), (X + cw, Y - h), (X + cw, Y), (X, Y))
        side = pts((X + cw, Y - h), (X + cw + ddx, Y - h - ddy), (X + cw + ddx, Y - ddy), (X + cw, Y))
        top = pts((X, Y - h), (X + ddx, Y - h - ddy), (X + cw + ddx, Y - h - ddy), (X + cw, Y - h))
        bars.append(f'<g class="b" style="animation-delay:{w * 0.022 + back * 0.01:.2f}s">'
                    f'<polygon points="{front}" fill="{shade(col, .62)}"/><polygon points="{side}" fill="{shade(col, .4)}"/>'
                    f'<polygon points="{top}" fill="{col}"/></g>')
        if d == best_d and c:
            bars.append(f'<g class="t" style="animation-delay:1.6s"><line x1="{n(X + cw / 2 + ddx / 2)}" y1="{n(Y - h - ddy - 6)}" '
                        f'x2="{n(X + cw / 2 + ddx / 2)}" y2="{n(Y - h - 34)}" stroke="{GOLD}" stroke-opacity=".6"/>'
                        f'<text x="{n(X + cw / 2 + ddx / 2)}" y="{n(Y - h - 40)}" text-anchor="middle" font-family="{SANS}" font-size="12" '
                        f'font-weight="800" fill="{GOLD_L}">{c} · {d.day} {MONTHS[d.month - 1]}</text></g>')
        if d == days[-1][0]:
            bars.append(f'<circle cx="{n(X + cw / 2 + ddx / 2)}" cy="{n(Y - h - ddy / 2)}" r="3" fill="none" stroke="#FFFFFF">'
                        f'<animate attributeName="r" values="3;14" dur="2s" repeatCount="indefinite"/>'
                        f'<animate attributeName="stroke-opacity" values=".9;0" dur="2s" repeatCount="indefinite"/></circle>')
    months = []
    seen = set()
    for w, dw, c, d in sorted(cells):
        if d.day <= 7 and dw == 0 and (d.year, d.month) not in seen:
            seen.add((d.year, d.month))
            months.append(f'<text x="{n(ox + w * sx)}" y="{base_y + 22}" font-family="{SANS}" font-size="10.5" '
                          f'font-weight="700" letter-spacing="1.5" fill="{MUTED}">{MONTHS[d.month - 1]}</text>')
    legend = "".join(f'<rect x="{1016 + i * 18}" y="566" width="12" height="12" rx="3" fill="{c}"/>' for i, c in enumerate(tops))

    body = (
        "<defs>" + gold_defs()
        + f'<radialGradient id="gl" cx=".5" cy="1" r=".8"><stop offset="0" stop-color="#16130C"/><stop offset="1" stop-color="{CARD}"/></radialGradient>'
        + f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="20"/></clipPath></defs>'
        + card(W, H, 20, "url(#gl)")
        + '<g clip-path="url(#frame)">'
        + f'<text x="36" y="52" font-family="{SANS}" font-size="22" font-weight="800" letter-spacing="-.3" fill="{TXT}">Atividade combinada</text>'
        + f'<text x="36" y="74" font-family="{SANS}" font-size="13.5" fill="{MUTED}">Contribuições públicas no GitHub e commits na organização X-Delta-Core · últimos 12 meses</text>'
        + f'<g transform="translate(1164 52)"><text text-anchor="end" font-family="{SANS}" font-size="12" font-weight="700" letter-spacing="1.5" fill="{GREEN}">'
          f'ATUALIZAÇÃO AUTOMÁTICA</text></g>'
        + f'<circle cx="936" cy="48" r="3.5" fill="{GREEN}"><animate attributeName="opacity" values="1;.25;1" dur="1.6s" repeatCount="indefinite"/></circle>'
        + "".join(tiles)
        + f'<line x1="36" y1="{base_y + 1}" x2="{W - 36}" y2="{base_y + 1}" stroke="{EDGE2}"/>'
        + "".join(bars) + "".join(months)
        + f'<text x="36" y="576" font-family="{SANS}" font-size="11" fill="{MUTED}">Atualizado a {NOW:%d/%m/%Y, %H:%M} UTC · gerado por GitHub Actions a cada 6 horas</text>'
        + f'<text x="1008" y="576" text-anchor="end" font-family="{SANS}" font-size="11" fill="{MUTED}">Menos</text>' + legend
        + f'<text x="1110" y="576" font-family="{SANS}" font-size="11" fill="{MUTED}">Mais</text>'
        + "</g>"
    )
    style = (".b{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1.1s cubic-bezier(.2,.8,.2,1) both}"
             "@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
             ".t{animation:up .8s ease-out both}@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}")
    write("activity.svg", doc(W, H, f"Atividade: {total} contribuições, {org_commits} commits na X-Delta-Core, sequência atual {cur} dias", body, style), static=False)


# ───────────── activity-feed.svg ─────────────
def render_feed(commits: list[dict], repos: list[dict], langs):
    W, H = 1200, 470
    rows = []
    for i, c in enumerate(commits[:7]):
        y = 104 + i * 49
        msg = c["msg"] if len(c["msg"]) <= 58 else c["msg"][:56].rstrip(" ,.:;") + "…"
        rows.append(
            f'<g class="t" style="animation-delay:{i * 0.08:.2f}s">'
            f'<rect x="36" y="{y - 22}" width="46" height="40" rx="9" fill="{CARD2}" stroke="{EDGE}"/>'
            f'<text x="59" y="{y - 2}" text-anchor="middle" font-family="{SANS}" font-size="16" font-weight="800" fill="{TXT}">{c["date"].day:02d}</text>'
            f'<text x="59" y="{y + 12}" text-anchor="middle" font-family="{SANS}" font-size="9" font-weight="800" letter-spacing="1" fill="{GOLD}">{MONTHS[c["date"].month - 1]}</text>'
            f'<text x="98" y="{y - 4}" font-family="{SANS}" font-size="14.5" font-weight="600" fill="{TXT}">{esc(msg)}</text>'
            f'<text x="98" y="{y + 14}" font-family="{SANS}" font-size="11.5" fill="{MUTED}"><tspan fill="{GOLD}" font-weight="700">{esc(c["repo"])}</tspan>'
            f'  ·  {ago(c["date"])}  ·  <tspan font-family="{MONO}">{c["sha"]}</tspan></text></g>')
    if not rows:
        rows.append(f'<text x="36" y="110" font-family="{SANS}" font-size="14" fill="{MUTED}">Sem commits públicos no último ano.</text>')

    right_x = 760
    repo_rows = []
    for i, r in enumerate(sorted(repos, key=lambda r: -r["mine"])[:3]):
        y = 104 + i * 54
        pushed = dt.datetime.fromisoformat(r["pushed"].replace("Z", "+00:00")) if r["pushed"] else None
        repo_rows.append(
            f'<g class="t" style="animation-delay:{0.3 + i * 0.1:.2f}s">'
            f'<text x="{right_x}" y="{y}" font-family="{SANS}" font-size="15" font-weight="800" fill="{TXT}">{esc(r["name"])}</text>'
            f'<text x="1164" y="{y}" text-anchor="end" font-family="{SANS}" font-size="13" font-weight="800" fill="{GOLD}">{r["mine"]}'
            f'<tspan fill="{MUTED}" font-weight="500"> commits</tspan></text>'
            f'<text x="{right_x}" y="{y + 19}" font-family="{SANS}" font-size="11.5" fill="{MUTED}">'
            f'{esc(r["lang"] or "—")}  ·  último push {ago(pushed) if pushed else "—"}</text>'
            f'<line x1="{right_x}" y1="{y + 33}" x2="1164" y2="{y + 33}" stroke="{EDGE}"/></g>')
    lang_rows = [f'<text x="{right_x}" y="290" font-family="{SANS}" font-size="11" font-weight="800" letter-spacing="2.4" fill="{GOLD}">LINGUAGENS</text>']
    for i, (lang, pct) in enumerate(langs):
        y = 318 + i * 30
        col = LANG_COLORS.get(lang, SOFT)
        bw = max(4.0, 404 * pct / 100)
        lang_rows.append(
            f'<circle cx="{right_x + 5}" cy="{y - 4}" r="4.5" fill="{col}"/>'
            f'<text x="{right_x + 18}" y="{y}" font-family="{SANS}" font-size="13.5" font-weight="600" fill="{TXT}">{esc(lang)}</text>'
            f'<text x="1164" y="{y}" text-anchor="end" font-family="{SANS}" font-size="12.5" font-weight="700" fill="{SOFT}">{pct:.1f}%</text>'
            f'<rect x="{right_x}" y="{y + 7}" width="404" height="4" rx="2" fill="#1A2023"/>'
            f'<rect x="{right_x}" y="{y + 7}" width="0" height="4" rx="2" fill="{col}">'
            f'<animate attributeName="width" from="0" to="{n(bw)}" begin="{0.5 + i * 0.12:.2f}s" dur="1.2s" fill="freeze" '
            f'calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"/></rect>')

    body = (
        f'<defs><clipPath id="frame"><rect width="{W}" height="{H}" rx="20"/></clipPath></defs>'
        + card(W, H)
        + '<g clip-path="url(#frame)">'
        + f'<text x="36" y="52" font-family="{SANS}" font-size="11" font-weight="800" letter-spacing="2.4" fill="{GOLD}">ÚLTIMOS COMMITS · X-DELTA-CORE</text>'
        + f'<line x1="728" y1="36" x2="728" y2="{H - 36}" stroke="{EDGE}"/>'
        + f'<text x="{right_x}" y="52" font-family="{SANS}" font-size="11" font-weight="800" letter-spacing="2.4" fill="{GOLD}">REPOSITÓRIOS DA ORGANIZAÇÃO</text>'
        + "".join(rows) + "".join(repo_rows) + "".join(lang_rows)
        + "</g>"
    )
    style = ".t{animation:up .7s ease-out both}@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
    write("activity-feed.svg", doc(W, H, "Últimos commits na X-Delta-Core, repositórios e linguagens", body, style), static=False)


def main():
    cal = calendar(USER)
    try:
        repos, commits = org_data(USER, ORGS)
    except Exception as e:  # noqa: BLE001
        print("aviso: dados da organização indisponíveis:", e)
        repos, commits = [], []
    per_day: dict[dt.date, int] = {}
    for c in commits:
        d = c["date"].date()
        per_day[d] = per_day.get(d, 0) + 1
    days = [(d, max(cal[d], per_day.get(d, 0))) for d in sorted(cal)]
    try:
        langs = languages(USER, repos)
    except Exception as e:  # noqa: BLE001
        print("aviso: linguagens indisponíveis:", e)
        langs = []
    year_commits = [c for c in commits if c["date"] >= NOW - dt.timedelta(days=366)]
    render_activity(days, len(year_commits), len(repos))
    render_feed(commits, repos, langs)
    print(f"OK · {sum(c for _, c in days)} contribuições · {len(year_commits)} commits na organização")


if __name__ == "__main__":
    main()
