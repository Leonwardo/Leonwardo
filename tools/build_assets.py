#!/usr/bin/env python3
"""Gera os SVGs animados (pseudo-3D) do perfil em assets/.

Sem dependências externas. Tudo é SVG puro com animações SMIL/CSS, que o
GitHub renderiza dentro de <img> (o GitHub remove CSS/JS do README, mas não
de ficheiros SVG servidos como imagem).

    python tools/build_assets.py
"""
from __future__ import annotations

import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

RED = "#FF2E2E"
RED_SOFT = "#FF6B6B"
RED_DEEP = "#8B0F14"
BG = "#07080D"
PANEL = "#0B0E14"
EDGE = "#1C2230"
TXT = "#E8EAF0"
MUTED = "#8A93A6"
SANS = "'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Fira Code','Cascadia Code',Consolas,'Courier New',monospace"
TAU = math.tau


# ───────────────────────── helpers ─────────────────────────
def n(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def n2(v: float) -> str:
    return f"{v:.2f}"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def doc(w: int, h: int, title: str, body: str, style: str = "") -> str:
    css = f"<style>{style}</style>" if style else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(title)}">'
        f"<title>{esc(title)}</title>{css}{body}</svg>\n"
    )


def write(name: str, content: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")
    print(f"  {name:<22} {len(content.encode()) / 1024:7.1f} KB")


def keyed(attr: str, dur: float, pairs: list[tuple[float, object]], extra: str = "") -> str:
    """<animate> com keyTimes a partir de pares (fração, valor)."""
    clean: list[tuple[float, object]] = []
    for t, v in pairs:
        t = min(max(t, 0.0), 1.0)
        if clean and t <= clean[-1][0]:
            t = clean[-1][0] + 0.0001
        clean.append((min(t, 1.0), v))
    kt = ";".join(f"{t:.4f}" for t, _ in clean)
    vs = ";".join(str(v) for _, v in clean)
    return (f'<animate attributeName="{attr}" dur="{dur}s" repeatCount="indefinite" '
            f'keyTimes="{kt}" values="{vs}"{extra}/>')


def anim(attr: str, dur: float, values: list, begin: float = 0, extra: str = "") -> str:
    b = f' begin="{n2(begin)}s"' if begin else ""
    return (f'<animate attributeName="{attr}" dur="{dur}s"{b} repeatCount="indefinite" '
            f'values="{";".join(str(v) for v in values)}"{extra}/>')


# ───────────────────────── 3D ─────────────────────────
def rotate(p, ax, ay, az=0.0):
    x, y, z = p
    c, s = math.cos(ax), math.sin(ax)
    y, z = y * c - z * s, y * s + z * c
    c, s = math.cos(ay), math.sin(ay)
    x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(az), math.sin(az)
    x, y = x * c - y * s, x * s + y * c
    return x, y, z


def project(p, cx, cy, scale, dist=4.0):
    x, y, z = p
    k = dist / (dist - z)
    return cx + x * scale * k, cy + y * scale * k, z


def icosahedron():
    phi = (1 + 5 ** 0.5) / 2
    v = []
    for a in (-1, 1):
        for b in (-phi, phi):
            v += [(0, a, b), (a, b, 0), (b, 0, a)]
    ln = math.sqrt(1 + phi * phi)
    v = [(x / ln, y / ln, z / ln) for x, y, z in v]
    edge = 2 / ln
    e = [(i, j) for i in range(12) for j in range(i + 1, 12)
         if abs(math.dist(v[i], v[j]) - edge) < 1e-6]
    assert len(e) == 30
    return v, e


def cube(size=0.55):
    v = [(x * size, y * size, z * size) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    e = [(i, j) for i in range(8) for j in range(i + 1, 8)
         if abs(math.dist(v[i], v[j]) - 2 * size) < 1e-6]
    return v, e


def wireframe(verts, edges, cx, cy, scale, frames, dur, angles, color, width,
              op=(0.12, 1.0), dot_r=0.0):
    P = []
    for i in range(frames + 1):
        ax, ay, az = angles(i / frames)
        P.append([project(rotate(v, ax, ay, az), cx, cy, scale) for v in verts])

    def depth(z):
        return n2(op[0] + (op[1] - op[0]) * (z + 1) / 2)

    out = []
    for a, b in edges:
        ds = [f"M{n(P[f][a][0])} {n(P[f][a][1])}L{n(P[f][b][0])} {n(P[f][b][1])}"
              for f in range(frames + 1)]
        os_ = [depth((P[f][a][2] + P[f][b][2]) / 2) for f in range(frames + 1)]
        out.append(
            f'<path d="{ds[0]}" stroke="{color}" stroke-width="{width}" stroke-linecap="round">'
            f'{anim("d", dur, ds)}{anim("stroke-opacity", dur, os_)}</path>')
    if dot_r:
        for k in range(len(verts)):
            xs = [n(P[f][k][0]) for f in range(frames + 1)]
            ys = [n(P[f][k][1]) for f in range(frames + 1)]
            os_ = [depth(P[f][k][2]) for f in range(frames + 1)]
            out.append(
                f'<circle cx="{xs[0]}" cy="{ys[0]}" r="{dot_r}" fill="#FFFFFF">'
                f'{anim("cx", dur, xs)}{anim("cy", dur, ys)}{anim("opacity", dur, os_)}</circle>')
    return "".join(out)


def perspective_grid(w, h, hz, vx, color=RED, lines=12, dur=3.2):
    """Chão em perspetiva (estilo synthwave) com linhas a avançar."""
    out = [f'<g mask="url(#gridmask)" stroke="{color}">']
    for i in range(-26, 27):
        out.append(f'<line x1="{n(vx + i * 4)}" y1="{hz}" x2="{n(vx + i * 64)}" y2="{h}" '
                   f'stroke-opacity=".32" stroke-width="1"/>')
    samples = 24
    ys, ops = [], []
    for k in range(samples + 1):
        z = 16 - 15 * (k / samples)
        ys.append(n(hz + (h - hz) / z))
        ops.append(n2(0.15 + 0.55 * (1 / z)))
    for i in range(lines):
        begin = -i * dur / lines
        out.append(
            f'<line x1="0" x2="{w}" y1="{ys[0]}" y2="{ys[0]}" stroke-width="1.2">'
            f'{anim("y1", dur, ys, begin)}{anim("y2", dur, ys, begin)}'
            f'{anim("stroke-opacity", dur, ops, begin)}</line>')
    out.append("</g>")
    return "".join(out)


def grid_defs(w, h, hz):
    return (f'<linearGradient id="fadeY" x1="0" y1="{hz}" x2="0" y2="{h}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".35" stop-color="#fff" stop-opacity=".85"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>'
            f'<mask id="gridmask"><rect x="0" y="{hz}" width="{w}" height="{h - hz}" fill="url(#fadeY)"/></mask>')


def particles(w, h, count, seed, color="#FF8A8A"):
    rnd = random.Random(seed)
    out = []
    for _ in range(count):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.choice((0.8, 1.1, 1.4, 1.8))
        dur = rnd.uniform(6, 13)
        b = -rnd.uniform(0, dur)
        rise = rnd.uniform(40, 110)
        out.append(
            f'<circle cx="{n(x)}" cy="{n(y)}" r="{r}" fill="{color}">'
            f'{anim("cy", dur, [n(y), n(y - rise)], b)}'
            f'{anim("opacity", dur, [0, 0.85, 0], b)}</circle>')
    return "".join(out)


def card_bg(w, h, rx=18, fill=BG, stroke=EDGE):
    return (f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}"/>')


def hud_corners(w, h, m=14, l=22, color=RED):
    p = (f"M{m} {m + l}V{m}H{m + l} M{w - m - l} {m}H{w - m}V{m + l} "
         f"M{w - m} {h - m - l}V{h - m}H{w - m - l} M{m + l} {h - m}H{m}V{h - m - l}")
    return f'<path d="{p}" stroke="{color}" stroke-width="2" stroke-opacity=".7"/>'


def chip(x, y, text, w=None, dot=None, pulse=False):
    w = w or int(len(text) * 9.1 + (42 if dot else 24))
    tx = x + (30 if dot else 13)
    out = [f'<g><rect x="{x}" y="{y}" width="{w}" height="28" rx="14" fill="#0D1017" '
           f'stroke="{RED}" stroke-opacity=".35"/>']
    if dot:
        out.append(f'<circle cx="{x + 16}" cy="{y + 14}" r="4" fill="{dot}"/>')
        if pulse:
            out.append(f'<circle cx="{x + 16}" cy="{y + 14}" r="4" fill="none" stroke="{dot}">'
                       f'{anim("r", 1.6, [4, 11])}{anim("stroke-opacity", 1.6, [0.9, 0])}</circle>')
    out.append(f'<text x="{tx}" y="{y + 18.5}" font-family="{MONO}" font-size="12.5" '
               f'letter-spacing="1.5" fill="#C9CED8">{esc(text)}</text></g>')
    return "".join(out), w


# ───────────────────────── header ─────────────────────────
def header():
    W, H, HZ = 1200, 420, 318
    cx, cy = 935, 172

    ico_v, ico_e = icosahedron()
    cub_v, cub_e = cube(0.5)
    solid = wireframe(
        ico_v, ico_e, cx, cy, 128, 72, 18,
        lambda t: (0.42 + 0.22 * math.sin(TAU * t), TAU * t, 0.12 * math.sin(2 * TAU * t)),
        RED, 2, op=(0.12, 1.0), dot_r=3.2)
    inner = wireframe(
        cub_v, cub_e, cx, cy, 128, 72, 18,
        lambda t: (0.6 - 0.3 * math.sin(TAU * t), -TAU * t, 0.4),
        "#FFFFFF", 1.2, op=(0.05, 0.55))

    phrases = ["Enterprise Systems Architecture.",
               "Business Automation at Scale.",
               "Intelligent Platforms for the Future.",
               "XDC Core | System Initialized."]
    T = 4.0 * len(phrases)
    type_x, type_y, fs = 94, 304, 21
    typing = [f'<text x="70" y="{type_y}" font-family="{MONO}" font-size="{fs}" fill="{RED}" '
              f'font-weight="700">&gt;</text>']
    clips = []
    for i, ph in enumerate(phrases):
        tw = len(ph) * fs * 0.6 + 4
        s = i * 4.0 / T
        pairs_w = [(0, 0), (s, 0), (s + 1.9 / T, n(tw)), (s + 3.3 / T, n(tw)),
                   (s + 3.8 / T, 0), (1, 0)]
        if i == 0:
            pairs_w = pairs_w[1:]
        pairs_x = [(t, n(type_x + float(v) + 3)) for t, v in pairs_w]
        pairs_o = [(0, 0), (s, 0), (s + 0.001, 1), (s + 3.85 / T, 1), (s + 3.9 / T, 0), (1, 0)]
        if i == 0:
            pairs_o = [(0, 1), (3.85 / T, 1), (3.9 / T, 0), (1, 0)]
        clips.append(f'<clipPath id="tc{i}"><rect x="{type_x}" y="{type_y - 26}" width="0" '
                     f'height="34">{keyed("width", T, pairs_w)}</rect></clipPath>')
        typing.append(f'<text x="{type_x}" y="{type_y}" clip-path="url(#tc{i})" font-family="{MONO}" '
                      f'font-size="{fs}" fill="{TXT}">{esc(ph)}</text>')
        typing.append(f'<rect class="cur" x="{type_x}" y="{type_y - 19}" width="11" height="23" '
                      f'fill="{RED}" opacity="0">{keyed("x", T, pairs_x)}{keyed("opacity", T, pairs_o)}</rect>')

    chips, x = [], 70
    for text, dot, pulse in (("ONLINE", "#2EE59D", True), ("FARO · PORTUGAL", None, False),
                             ("FOUNDER @ XDC", None, False), ("EST. 2023", None, False)):
        c, w = chip(x, 338, text, dot=dot, pulse=pulse)
        chips.append(c)
        x += w + 10

    defs = (
        "<defs>"
        f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#040508"/>'
        f'<stop offset="1" stop-color="#0B0D14"/></linearGradient>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{RED}" stop-opacity=".34"/>'
        f'<stop offset=".45" stop-color="{RED}" stop-opacity=".07"/>'
        f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="ttl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/>'
        f'<stop offset="1" stop-color="#FFB3B3"/></linearGradient>'
        f'<linearGradient id="hzl" x1="0" x2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{RED}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{RED}" stop-opacity=".09"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
        f'<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#fff" opacity=".022"/></pattern>'
        f'<clipPath id="frame"><rect x="0" y="0" width="{W}" height="{H}" rx="18"/></clipPath>'
        + grid_defs(W, H, HZ) + "".join(clips) + "</defs>"
    )

    ring = (f'<g transform="rotate(-14 {cx} {cy})">'
            f'<ellipse cx="{cx}" cy="{cy}" rx="232" ry="50" stroke="{RED}" stroke-opacity=".3" stroke-dasharray="3 7">'
            f'{anim("stroke-dashoffset", 6, [0, -100])}</ellipse>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="268" ry="64" stroke="#FFFFFF" stroke-opacity=".07"/>'
            f'<circle r="4.5" fill="#FFFFFF"><animateMotion dur="7s" repeatCount="indefinite" '
            f'path="M{cx - 232} {cy}a232 50 0 1 0 464 0a232 50 0 1 0 -464 0"/></circle>'
            f'<circle r="3" fill="{RED}"><animateMotion dur="11s" begin="-4s" repeatCount="indefinite" '
            f'path="M{cx + 268} {cy}a268 64 0 1 1 -536 0a268 64 0 1 1 536 0"/></circle></g>')

    title = (
        f'<text x="70" y="114" font-family="{MONO}" font-size="15" letter-spacing="4" fill="{RED}">'
        f'// FOUNDER &amp; CHAIRMAN</text>'
        f'<g font-family="{SANS}" font-size="98" font-weight="900" letter-spacing="3">'
        f'<text class="g1" x="70" y="208" fill="{RED}">LEONWARDO</text>'
        f'<text class="g2" x="70" y="208" fill="#7FE7FF">LEONWARDO</text>'
        f'<text x="70" y="208" fill="url(#ttl)">LEONWARDO</text></g>'
        f'<text x="73" y="250" font-family="{MONO}" font-size="18" letter-spacing="9" fill="#C9CED8">'
        f'X DELTA CORE <tspan fill="{RED}">(XDC)</tspan></text>'
        f'<rect x="70" y="266" width="0" height="2" fill="{RED}">{anim("width", 5, [0, 420, 420, 0], extra=" keyTimes=\"0;.35;.8;1\"")}</rect>'
    )

    hud = (
        f'<text x="{W - 34}" y="40" text-anchor="end" font-family="{MONO}" font-size="11" '
        f'letter-spacing="2" fill="{MUTED}">LAT 37.0194 N · LON 7.9322 W</text>'
        f'<text x="34" y="40" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{MUTED}">'
        f'SYS.ID XDC-001 <tspan fill="{RED}">■</tspan> <tspan class="blink">REC</tspan></text>'
        + hud_corners(W, H)
    )

    style = (
        ".g1{animation:g1 5s infinite steps(1)}.g2{animation:g2 5s infinite steps(1)}"
        "@keyframes g1{0%,88%,100%{opacity:0;transform:translate(0,0)}89%{opacity:.85;transform:translate(-5px,2px)}"
        "91%{opacity:.85;transform:translate(4px,-2px)}93%{opacity:.6;transform:translate(-2px,1px)}95%{opacity:0}}"
        "@keyframes g2{0%,88%,100%{opacity:0;transform:translate(0,0)}89%{opacity:.5;transform:translate(5px,-1px)}"
        "91%{opacity:.5;transform:translate(-3px,2px)}93%{opacity:.35;transform:translate(2px,0)}95%{opacity:0}}"
        ".cur{animation:bl 1s infinite steps(1)}.blink{animation:bl 1.2s infinite steps(1)}"
        "@keyframes bl{50%{fill-opacity:0}}"
    )

    body = (
        defs
        + f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#bg)"/>'
        + f'<circle cx="{cx}" cy="{cy}" r="300" fill="url(#glow)"/>'
        + f'<ellipse cx="600" cy="{HZ}" rx="700" ry="60" fill="url(#glow)"/>'
        + perspective_grid(W, H, HZ, 600)
        + f'<rect x="0" y="{HZ - 1}" width="{W}" height="2" fill="url(#hzl)"/>'
        + particles(W, H, 42, 11)
        + ring + inner + solid
        + title + "".join(typing) + "".join(chips) + hud
        + f'<rect width="{W}" height="90" fill="url(#beam)">{anim("y", 7, [-90, H])}</rect>'
        + f'<rect width="{W}" height="{H}" fill="url(#scan)"/></g>'
        + f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" stroke="{RED}" stroke-opacity=".25"/>'
    )
    write("header.svg", doc(W, H, "Leonwardo — Founder & Chairman · X Delta Core", body, style))


# ───────────────────────── section titles ─────────────────────────
def section(idx: int, title: str, kicker: str):
    W, H = 1200, 92
    tw = len(title) * 17.5
    lx = 88 + tw + 26
    body = (
        f'<defs><linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="{RED}"/>'
        f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
        f'<g transform="translate(40 46)"><rect x="-22" y="-22" width="44" height="44" rx="10" '
        f'fill="#120609" stroke="{RED}" stroke-opacity=".6" transform="rotate(45)">'
        f'<animateTransform attributeName="transform" type="rotate" values="45;135;45" dur="8s" repeatCount="indefinite"/></rect>'
        f'<text y="6" text-anchor="middle" font-family="{MONO}" font-size="16" font-weight="700" fill="{RED}">0{idx}</text></g>'
        f'<text x="88" y="52" font-family="{SANS}" font-size="30" font-weight="800" fill="{TXT}">{esc(title)}</text>'
        f'<text x="89" y="76" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{MUTED}">{esc(kicker)}</text>'
        f'<rect x="{n(lx)}" y="43" width="{n(W - lx - 10)}" height="1.5" fill="url(#ln)" opacity=".7"/>'
        f'<rect x="{n(lx)}" y="41" width="120" height="5" rx="2.5" fill="url(#sh)" opacity=".8">'
        f'{anim("x", 4.5, [n(lx - 120), W])}</rect>'
    )
    write(f"sec-{idx:02d}.svg", doc(W, H, f"{idx:02d} — {title}", body))


# ───────────────────────── about (terminal + globo) ─────────────────────────
def about():
    W, H = 1200, 500
    T = 20.0
    tx0, ty0, lh = 52, 102, 29

    P = [("leonwardo@xdc", RED), (":", MUTED), ("~", "#7FB8FF"), ("$ ", MUTED)]
    S = "#E8EAF0"
    K = "#FF8A8A"
    lines = [
        ("cmd", "whoami"),
        ("out", [("Leonwardo", "#FFFFFF"), (" — Founder & Chairman @ ", MUTED), ("X Delta Core", RED)]),
        ("cmd", "cat ./profile.json"),
        ("out", [("{", MUTED)]),
        ("out", [('  "base"', K), (":      ", MUTED), ('"Faro, Portugal"', S), (",", MUTED)]),
        ("out", [('  "role"', K), (":      ", MUTED), ('"Founder & Chairman"', S), (",", MUTED)]),
        ("out", [('  "company"', K), (":   ", MUTED), ('"X Delta Core (XDC)"', S), (",", MUTED)]),
        ("out", [('  "focus"', K), (":     ", MUTED), ('["Enterprise", "Automation", "AI"]', S), (",", MUTED)]),
        ("out", [('  "building"', K), (":  ", MUTED), ('"XDC Control — Linux server panel"', S), (",", MUTED)]),
        ("out", [('  "motto"', K), (":     ", MUTED), ('"Digitalize · Automate · Dominate"', S)]),
        ("out", [("}", MUTED)]),
        ("cmd", ""),
    ]
    t = 0.6
    end_hold, end_fade = 18.2, 19.0
    rows, clips = [], []
    for i, (kind, data) in enumerate(lines):
        y = ty0 + i * lh
        ta = t / T
        op = keyed("opacity", T, [(0, 0), (ta, 0), (ta + 0.0005, 1), (end_hold / T, 1),
                                   (end_fade / T, 0), (1, 0)])
        if kind == "cmd":
            prompt = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in P)
            px = tx0 + len("leonwardo@xdc:~$ ") * 17 * 0.6
            seg = (f'<g opacity="0">{op}<text x="{tx0}" y="{y}" xml:space="preserve" '
                   f'font-family="{MONO}" font-size="17">{prompt}</text>')
            if data:
                tw = len(data) * 17 * 0.6 + 4
                t_type = 0.35 + len(data) * 0.07
                clips.append(
                    f'<clipPath id="ac{i}"><rect x="{n(px)}" y="{y - 20}" height="28" width="0">'
                    + keyed("width", T, [(0, 0), (ta + 0.35 / T, 0), (ta + t_type / T, n(tw)),
                                         (end_fade / T, n(tw)), (end_fade / T + 0.001, 0), (1, 0)])
                    + "</rect></clipPath>")
                seg += (f'<text x="{n(px)}" y="{y}" clip-path="url(#ac{i})" font-family="{MONO}" '
                        f'font-size="17" fill="#FFFFFF">{esc(data)}</text>')
                t += t_type + 0.45
            else:
                seg += (f'<rect class="cur" x="{n(px + 2)}" y="{y - 15}" width="10" height="19" fill="{RED}"/>')
                t += 0.4
            rows.append(seg + "</g>")
        else:
            spans = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in data)
            rows.append(f'<g opacity="0">{op}<text x="{tx0}" y="{y}" xml:space="preserve" '
                        f'font-family="{MONO}" font-size="17">{spans}</text></g>')
            t += 0.16

    term = (
        f'<rect x="24" y="24" width="740" height="452" rx="14" fill="{PANEL}" stroke="{EDGE}"/>'
        f'<path d="M24 64V38a14 14 0 0 1 14-14h712a14 14 0 0 1 14 14v26z" fill="#10141C"/>'
        f'<line x1="24" y1="64" x2="764" y2="64" stroke="{EDGE}"/>'
        f'<circle cx="48" cy="44" r="6" fill="#FF5F57"/><circle cx="68" cy="44" r="6" fill="#FEBC2E"/>'
        f'<circle cx="88" cy="44" r="6" fill="#28C840"/>'
        f'<text x="394" y="49" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MUTED}">'
        f'leonwardo@xdc: ~ — zsh</text>'
        + "".join(rows)
    )

    # globo
    gx, gy, R = 985, 238, 150
    frames, gdur = 48, 28
    thetas = [TAU * f / frames for f in range(frames + 1)]
    glob = [f'<circle cx="{gx}" cy="{gy}" r="250" fill="url(#gglow)"/>',
            f'<circle cx="{gx}" cy="{gy}" r="{R}" fill="url(#sphere)" stroke="{RED}" stroke-opacity=".55"/>']
    for lat in (-60, -30, 0, 30, 60):
        yy = gy - R * math.sin(math.radians(lat))
        hw = R * math.cos(math.radians(lat))
        glob.append(f'<line x1="{n(gx - hw)}" y1="{n(yy)}" x2="{n(gx + hw)}" y2="{n(yy)}" '
                    f'stroke="{RED}" stroke-opacity="{".4" if lat == 0 else ".18"}"/>')
    for k in range(6):
        lam = math.radians(k * 30)
        rxs = [n(R * abs(math.sin(lam + th))) for th in thetas]
        glob.append(f'<ellipse cx="{gx}" cy="{gy}" rx="{rxs[0]}" ry="{R}" stroke="{RED}" stroke-opacity=".22">'
                    f'{anim("rx", gdur, rxs)}</ellipse>')
    # pontos (esfera de Fibonacci)
    N = 110
    ga = math.pi * (3 - 5 ** 0.5)
    for i in range(N):
        yv = 1 - 2 * (i + 0.5) / N
        lat = math.asin(yv)
        lon = i * ga
        xs, os_ = [], []
        for th in thetas:
            xs.append(n(gx + R * math.cos(lat) * math.sin(lon + th)))
            z = math.cos(lat) * math.cos(lon + th)
            os_.append(n2(max(0.0, z) ** 0.8 * 0.95))
        glob.append(f'<circle cx="{xs[0]}" cy="{n(gy - R * yv)}" r="1.9" fill="#FFB3B3">'
                    f'{anim("cx", gdur, xs)}{anim("opacity", gdur, os_)}</circle>')
    # marcador Faro
    flat, flon = math.radians(37.02), math.radians(-40)
    mx, mo = [], []
    for th in thetas:
        mx.append(f"{n(R * math.cos(flat) * math.sin(flon + th))} 0")
        z = math.cos(flat) * math.cos(flon + th)
        mo.append(n2(min(1.0, max(0.0, z * 3))))
    my = gy - R * math.sin(flat)
    glob.append(
        f'<g><animateTransform attributeName="transform" type="translate" dur="{gdur}s" '
        f'repeatCount="indefinite" values="{";".join(mx)}"/>{anim("opacity", gdur, mo)}'
        f'<circle cx="{gx}" cy="{n(my)}" r="5" fill="{RED}"/>'
        f'<circle cx="{gx}" cy="{n(my)}" r="5" stroke="{RED}" stroke-width="2">'
        f'{anim("r", 1.8, [5, 20])}{anim("stroke-opacity", 1.8, [1, 0])}</circle>'
        f'<line x1="{gx}" y1="{n(my)}" x2="{gx + 26}" y2="{n(my - 30)}" stroke="#FFFFFF" stroke-opacity=".6"/>'
        f'<text x="{gx + 30}" y="{n(my - 34)}" font-family="{MONO}" font-size="13" font-weight="700" '
        f'fill="#FFFFFF">FARO · PT</text></g>')
    glob.append(
        f'<g transform="rotate(-16 {gx} {gy})"><ellipse cx="{gx}" cy="{gy}" rx="200" ry="44" '
        f'stroke="#FFFFFF" stroke-opacity=".12" stroke-dasharray="2 6"/>'
        f'<circle r="4" fill="{RED}"><animateMotion dur="9s" repeatCount="indefinite" '
        f'path="M{gx - 200} {gy}a200 44 0 1 0 400 0a200 44 0 1 0 -400 0"/></circle></g>')
    glob.append(
        f'<text x="{gx}" y="432" text-anchor="middle" font-family="{MONO}" font-size="12" '
        f'letter-spacing="3" fill="{MUTED}">BASE OF OPERATIONS</text>'
        f'<text x="{gx}" y="454" text-anchor="middle" font-family="{MONO}" font-size="13" '
        f'letter-spacing="1" fill="{TXT}">37.0194° N · 7.9322° W</text>')

    defs = (
        "<defs>"
        f'<radialGradient id="sphere" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#2A0C10"/>'
        f'<stop offset=".6" stop-color="#0E0709"/><stop offset="1" stop-color="#050507"/></radialGradient>'
        f'<radialGradient id="gglow"><stop offset="0" stop-color="{RED}" stop-opacity=".22"/>'
        f'<stop offset=".6" stop-color="{RED}" stop-opacity=".04"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
        + "".join(clips) + "</defs>"
    )
    style = ".cur{animation:bl 1s infinite steps(1)}@keyframes bl{50%{opacity:0}}"
    body = defs + card_bg(W, H) + particles(W, H, 18, 5) + term + "".join(glob)
    write("about.svg", doc(W, H, "Terminal: whoami — Leonwardo, Founder & Chairman @ X Delta Core, Faro, Portugal", body, style))


# ───────────────────────── XDC Control (isométrico) ─────────────────────────
def xdc_control():
    W, H = 1200, 540

    def iso(ox, oy):
        return f"matrix(.866 .5 -.866 .5 {ox} {oy})"

    S = 250                     # lado do painel em coordenadas locais
    half_w, half_h = S * 0.866, S * 0.5
    OX = 905

    def slab(oy, thick, top_fill, l_fill, r_fill, stroke_op=".55"):
        T = (OX, oy)
        Rt = (OX + half_w, oy + half_h)
        B = (OX, oy + 2 * half_h)
        L = (OX - half_w, oy + half_h)
        lf = f"{n(L[0])},{n(L[1])} {n(B[0])},{n(B[1])} {n(B[0])},{n(B[1] + thick)} {n(L[0])},{n(L[1] + thick)}"
        rf = f"{n(B[0])},{n(B[1])} {n(Rt[0])},{n(Rt[1])} {n(Rt[0])},{n(Rt[1] + thick)} {n(B[0])},{n(B[1] + thick)}"
        return (f'<polygon points="{lf}" fill="{l_fill}"/><polygon points="{rf}" fill="{r_fill}"/>'
                f'<g transform="{iso(*T)}"><rect width="{S}" height="{S}" rx="14" fill="{top_fill}" '
                f'stroke="{RED}" stroke-opacity="{stroke_op}" stroke-width="1.4"/>')

    def float_layer(dy, amp, dur, begin, content):
        return (f'<g transform="translate(0 {dy})"><g>'
                f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" begin="{begin}s" '
                f'repeatCount="indefinite" values="0 0;0 {-amp};0 0" keyTimes="0;.5;1" calcMode="spline" '
                f'keySplines=".45 0 .55 1;.45 0 .55 1"/>{content}</g></g>')

    # camada base: grelha + nós
    base = slab(0, 16, "#0C0708", "#1A080B", "#2A0B10", ".35")
    for i in range(1, 10):
        p = i * S / 10
        base += (f'<line x1="{n(p)}" y1="8" x2="{n(p)}" y2="{S - 8}" stroke="{RED}" stroke-opacity=".12"/>'
                 f'<line x1="8" y1="{n(p)}" x2="{S - 8}" y2="{n(p)}" stroke="{RED}" stroke-opacity=".12"/>')
    for k, (x, y) in enumerate(((40, 40), (170, 50), (60, 170), (180, 180), (115, 112))):
        base += (f'<rect x="{x}" y="{y}" width="34" height="34" rx="6" fill="{RED}" fill-opacity=".18" '
                 f'stroke="{RED}" stroke-opacity=".7">{anim("fill-opacity", 2.4, [0.1, 0.55, 0.1], begin=-k * 0.5)}</rect>')
    base += "</g>"

    # camada do meio: gráfico de linha
    pts = [(16, 190), (40, 150), (64, 165), (88, 110), (112, 128), (136, 80), (160, 98),
           (184, 60), (208, 76), (234, 40)]
    line_d = "M" + "L".join(f"{x} {y}" for x, y in pts)
    area_d = line_d + f"L234 {S - 16}L16 {S - 16}Z"
    mid = slab(0, 12, "#0D0A0D", "#18070A", "#250A0E")
    mid += (f'<path d="{area_d}" fill="url(#area)"/>'
            f'<path d="{line_d}" stroke="{RED}" stroke-width="3" stroke-linejoin="round" '
            f'stroke-dasharray="400" stroke-dashoffset="400">'
            f'{anim("stroke-dashoffset", 5, [400, 0, 0, 400], extra=" keyTimes=\"0;.45;.85;1\"")}</path>'
            f'<text x="16" y="28" font-family="{MONO}" font-size="13" font-weight="700" fill="#FFFFFF">LIVE METRICS</text>'
            f'<text x="16" y="44" font-family="{MONO}" font-size="10" fill="{MUTED}">cpu · ram · net · disk</text></g>')

    # camada superior: barras + gauge
    top = slab(0, 10, "#100A0C", "#1C070A", "#2C0A0F", ".8")
    for i in range(7):
        x = 22 + i * 20
        hs = [30 + ((i * 37) % 60), 70 + ((i * 53) % 70), 25 + ((i * 29) % 50), 30 + ((i * 37) % 60)]
        ys = [n(S - 24 - h) for h in hs]
        top += (f'<rect x="{x}" y="{ys[0]}" width="13" height="{hs[0]}" rx="3" fill="{RED}" '
                f'fill-opacity="{n2(0.45 + i * 0.07)}">{anim("height", 3.6, hs, begin=-i * 0.3)}'
                f'{anim("y", 3.6, ys, begin=-i * 0.3)}</rect>')
    top += (f'<circle cx="190" cy="72" r="38" stroke="#2A1215" stroke-width="10"/>'
            f'<circle cx="190" cy="72" r="38" stroke="{RED}" stroke-width="10" stroke-linecap="round" '
            f'stroke-dasharray="239" transform="rotate(-90 190 72)">'
            f'{anim("stroke-dashoffset", 6, [239, 70, 120, 239])}</circle>'
            f'<text x="190" y="78" text-anchor="middle" font-family="{SANS}" font-size="18" font-weight="800" fill="#FFFFFF">XDC</text>'
            f'<text x="22" y="32" font-family="{MONO}" font-size="13" font-weight="700" fill="#FFFFFF">CONTROL</text>'
            f'<text x="22" y="48" font-family="{MONO}" font-size="10" fill="{RED}">● deploy ok</text></g>')

    y_base, y_mid, y_top = 230, 150, 70
    beams = ""
    for dx, dy in ((-half_w, half_h), (half_w, half_h), (0, 2 * half_h)):
        beams += (f'<line x1="{n(OX + dx)}" y1="{n(y_top + dy)}" x2="{n(OX + dx)}" y2="{n(y_base + dy)}" '
                  f'stroke="{RED}" stroke-opacity=".35" stroke-dasharray="3 5">'
                  f'{anim("stroke-dashoffset", 1.5, [0, -16])}</line>')
    shadow = f'<ellipse cx="{OX}" cy="{y_base + 2 * half_h + 34}" rx="250" ry="34" fill="url(#shadow)"/>'
    scene = (shadow + beams
             + float_layer(y_base, 4, 7, 0, base)
             + float_layer(y_mid, 7, 6, -2, mid)
             + float_layer(y_top, 10, 5, -1, top))

    def callout(x, y, x2, y2, label, anchor="start"):
        return (f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="#FFFFFF" stroke-opacity=".35"/>'
                f'<circle cx="{x}" cy="{y}" r="3" fill="{RED}"/>'
                f'<text x="{x2 + (6 if anchor == "start" else -6)}" y="{y2 + 4}" text-anchor="{anchor}" '
                f'font-family="{MONO}" font-size="11" letter-spacing="2" fill="#C9CED8">{label}</text>')

    callouts = (callout(1112, 214, 1150, 186, "DASHBOARD", "end")
                + callout(1100, 300, 1150, 330, "METRICS", "end")
                + callout(700, 380, 668, 412, "INFRA", "end"))

    # texto à esquerda
    feats = ["Monitorização em tempo real", "Deploy direto do GitHub", "Domínios &amp; HTTPS",
             "Bases de dados", "Docker &amp; firewall", "Terminal e ficheiros web"]
    ftxt = ""
    for i, f in enumerate(feats):
        x = 58 + (i % 2) * 262
        y = 268 + (i // 2) * 38
        ftxt += (f'<rect x="{x}" y="{y - 10}" width="9" height="9" fill="{RED}" transform="rotate(45 {x + 4.5} {y - 5.5})"/>'
                 f'<text x="{x + 20}" y="{y}" font-family="{SANS}" font-size="16.5" fill="{TXT}">{f}</text>')
    c1, w1 = chip(58, 46, "FLAGSHIP · OPEN SOURCE", dot=RED, pulse=True)
    c2, w2 = chip(58, 476, "v0.9.1")
    c3, w3 = chip(58 + w2 + 10, 476, "LINUX · SYSTEMD")
    c4, _ = chip(58 + w2 + w3 + 20, 476, "SSH TUNNEL")
    left = (
        c1
        + f'<text x="56" y="136" font-family="{SANS}" font-size="58" font-weight="900" fill="#FFFFFF">'
          f'XDC <tspan fill="{RED}">Control</tspan></text>'
        + f'<text x="58" y="178" font-family="{SANS}" font-size="18.5" fill="#B7BFCC">'
          f'Painel de gestão para servidores Linux, instalado</text>'
        + f'<text x="58" y="204" font-family="{SANS}" font-size="18.5" fill="#B7BFCC">'
          f'na própria máquina — leve, seguro e em tempo real.</text>'
        + ftxt
        + f'<text x="58" y="392" font-family="{MONO}" font-size="13" letter-spacing="1" fill="{MUTED}">'
          f'Python · FastAPI · Uvicorn · psutil · Nginx · Docker</text>'
        + f'<rect x="58" y="412" width="520" height="44" rx="10" fill="#05060A" stroke="{RED}" stroke-opacity=".3"/>'
        + f'<text x="76" y="439" font-family="{MONO}" font-size="14" fill="#C9CED8" xml:space="preserve">'
          f'<tspan fill="{RED}">$</tspan> curl -fsSL …/install.sh | sudo bash</text>'
        + f'<rect class="cur" x="404" y="425" width="9" height="18" fill="{RED}"/>'
        + c2 + c3 + c4
    )

    defs = (
        "<defs>"
        f'<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity=".45"/>'
        f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
        f'<radialGradient id="shadow"><stop offset="0" stop-color="{RED}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="bgl" cx=".75" cy=".5" r=".6"><stop offset="0" stop-color="#1A070A"/>'
        f'<stop offset="1" stop-color="{BG}"/></radialGradient>'
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1" cy="1" r="1" fill="#FFFFFF" opacity=".06"/></pattern>'
        "</defs>"
    )
    style = ".cur{animation:bl 1s infinite steps(1)}@keyframes bl{50%{opacity:0}}"
    body = (defs + card_bg(W, H, fill="url(#bgl)") + f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="url(#dots)"/>'
            + hud_corners(W, H, color=RED) + scene + callouts + left)
    write("xdc-control.svg", doc(W, H, "XDC Control — painel de gestão para servidores Linux", body, style))


# ───────────────────────── core systems ─────────────────────────
def systems():
    W, H = 1200, 312
    cards = [
        ("SYS-01", "XDC Core Platform", "LIVE", "#2EE59D", "ONLINE",
         ["Infraestrutura principal para gestão", "de empresas e automação de processos."]),
        ("SYS-02", "XDC Control", "BETA", "#FFB547", "v0.9.1",
         ["Painel para servidores Linux: deploy,", "domínios, bases de dados, Docker e firewall."]),
        ("SYS-03", "XDC AI Engine", "IN PROGRESS", RED, "TRAINING",
         ["Motor de IA para otimização e criação", "automática de sistemas."]),
    ]
    cw, gap, x0, y0, ch = 376, 12, 0, 6, 300
    defs, body = [], []
    rnd = random.Random(3)
    for i, (sid, name, status, col, foot, desc) in enumerate(cards):
        x = x0 + i * (cw + gap)
        defs.append(
            f'<linearGradient id="bd{i}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{col}" stop-opacity=".9"/><stop offset=".35" stop-color="{col}" stop-opacity="0"/>'
            f'<stop offset=".65" stop-color="{col}" stop-opacity="0"/><stop offset="1" stop-color="{col}" stop-opacity=".9"/>'
            f'<animateTransform attributeName="gradientTransform" type="rotate" from="0 .5 .5" to="360 .5 .5" '
            f'dur="{7 + i}s" repeatCount="indefinite"/></linearGradient>'
            f'<radialGradient id="cg{i}" cx=".85" cy="0" r="1"><stop offset="0" stop-color="{col}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
        sw = len(status) * 7.6 + 40
        g = [f'<g transform="translate({x} {y0})">',
             f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="16" fill="{PANEL}"/>',
             f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="16" fill="url(#cg{i})"/>',
             f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="16" stroke="{EDGE}"/>',
             f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="16" stroke="url(#bd{i})" stroke-width="1.6"/>',
             f'<text x="26" y="42" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{MUTED}">{sid}</text>',
             f'<rect x="{n(cw - 24 - sw)}" y="24" width="{n(sw)}" height="26" rx="13" fill="{col}" fill-opacity=".1" '
             f'stroke="{col}" stroke-opacity=".5"/>',
             f'<circle cx="{n(cw - 24 - sw + 15)}" cy="37" r="4" fill="{col}">{anim("opacity", 1.4, [1, 0.25, 1])}</circle>',
             f'<text x="{n(cw - 24 - sw + 27)}" y="41.5" font-family="{MONO}" font-size="11.5" font-weight="700" '
             f'letter-spacing="1.5" fill="{col}">{status}</text>',
             f'<text x="26" y="104" font-family="{SANS}" font-size="27" font-weight="800" fill="#FFFFFF">{esc(name)}</text>',
             ]
        for k, line in enumerate(desc):
            g.append(f'<text x="26" y="{140 + k * 23}" font-family="{SANS}" font-size="15.5" fill="#AEB6C4">{esc(line)}</text>')
        # equalizador
        for b in range(16):
            hs = [rnd.randint(4, 34) for _ in range(4)]
            hs.append(hs[0])
            g.append(f'<rect x="{26 + b * 9}" y="{268 - hs[0]}" width="5" height="{hs[0]}" rx="1.5" fill="{col}" fill-opacity=".75">'
                     f'{anim("height", 2.2 + (b % 3) * 0.4, hs)}{anim("y", 2.2 + (b % 3) * 0.4, [268 - h for h in hs])}</rect>')
        g.append(f'<text x="{cw - 26}" y="266" text-anchor="end" font-family="{MONO}" font-size="13" '
                 f'font-weight="700" letter-spacing="2" fill="{TXT}">{foot}</text>')
        g.append(f'<line x1="26" y1="214" x2="{cw - 26}" y2="214" stroke="{EDGE}"/>')
        g.append(f'<rect x="26" y="213" width="60" height="3" rx="1.5" fill="{col}">'
                 f'{anim("x", 3 + i * 0.6, [26, cw - 86, 26])}</rect>')
        g.append("</g>")
        body.append("".join(g))
    write("systems.svg", doc(W, H, "Core Systems — XDC Core Platform, XDC Control, XDC AI Engine",
                             "<defs>" + "".join(defs) + "</defs>" + "".join(body)))


# ───────────────────────── tech stack orbit ─────────────────────────
def orbit():
    W, H = 1200, 500
    cx, cy = 600, 250
    inner = [("Python", "#3776AB"), ("FastAPI", "#009688"), ("Node.js", "#5FA04E"),
             ("TypeScript", "#3178C6"), ("PHP", "#777BB4"), ("React", "#61DAFB")]
    outer = [("PostgreSQL", "#4169E1"), ("MySQL", "#4479A1"), ("Docker", "#2496ED"),
             ("Nginx", "#009639"), ("Linux", "#FCC624"), ("Tailwind", "#06B6D4"),
             ("Vite", "#646CFF"), ("Git", "#F05032")]
    F = 64

    def ring_nodes(items, rx, ry, tilt_deg, dur, direction):
        tilt = math.radians(tilt_deg)
        back, front = [], []
        for idx, (name, col) in enumerate(items):
            a0 = TAU * idx / len(items)
            tr, sc, ob, of = [], [], [], []
            for f in range(F + 1):
                a = a0 + direction * TAU * f / F
                ex, ey = rx * math.cos(a), ry * math.sin(a)
                x = cx + ex * math.cos(tilt) - ey * math.sin(tilt)
                y = cy + ex * math.sin(tilt) + ey * math.cos(tilt)
                d = math.sin(a)                          # >0 = à frente
                tr.append(f"{n(x)} {n(y)}")
                sc.append(n2(0.72 + 0.36 * (d + 1) / 2))
                ob.append(n2(0.28 + 0.4 * (1 + d)) if d < 0 else "0")
                of.append(n2(0.62 + 0.38 * d) if d >= 0 else "0")
            w = len(name) * 9.9 + 46
            node = (f'<rect x="{n(-w / 2)}" y="-19" width="{n(w)}" height="38" rx="19" fill="#0D1017" '
                    f'stroke="{col}" stroke-opacity=".75"/>'
                    f'<circle cx="{n(-w / 2 + 18)}" cy="0" r="6" fill="{col}"/>'
                    f'<text x="{n(-w / 2 + 32)}" y="6" font-family="{SANS}" font-size="17" '
                    f'font-weight="600" fill="#F1F3F7">{name}</text>')
            mv = (f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" '
                  f'repeatCount="indefinite" values="{";".join(tr)}"/>'
                  f'<animateTransform attributeName="transform" type="scale" additive="sum" dur="{dur}s" '
                  f'repeatCount="indefinite" values="{";".join(sc)}"/>')
            back.append(f'<g transform="translate({tr[0].replace(" ", " ")}) scale({sc[0]})" opacity="{ob[0]}">'
                        f'{mv}{anim("opacity", dur, ob)}{node}</g>')
            front.append(f'<g transform="translate({tr[0]}) scale({sc[0]})" opacity="{of[0]}">'
                         f'{mv}{anim("opacity", dur, of)}{node}</g>')
        path = (f'<g transform="rotate({tilt_deg} {cx} {cy})"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
                f'stroke="{RED}" stroke-opacity=".28" stroke-dasharray="2 7">'
                f'{anim("stroke-dashoffset", 4, [0, -90 * direction])}</ellipse></g>')
        return path, "".join(back), "".join(front)

    p1, b1, f1 = ring_nodes(inner, 292, 78, -7, 26, 1)
    p2, b2, f2 = ring_nodes(outer, 520, 158, 5, 40, -1)

    rnd = random.Random(21)
    stars = "".join(
        f'<circle cx="{n(rnd.uniform(10, W - 10))}" cy="{n(rnd.uniform(10, H - 10))}" '
        f'r="{rnd.choice((0.7, 1, 1.3))}" fill="#FFFFFF" opacity="{n2(rnd.uniform(.1, .5))}">'
        + (anim("opacity", round(rnd.uniform(2, 5), 1), [0.1, 0.7, 0.1], begin=-rnd.uniform(0, 4))
           if rnd.random() < .4 else "")
        + "</circle>" for _ in range(90))

    core = (
        f'<circle cx="{cx}" cy="{cy}" r="190" fill="url(#cglow)">{anim("r", 4, [170, 200, 170])}</circle>'
        f'<circle cx="{cx}" cy="{cy}" r="88" stroke="{RED}" stroke-opacity=".5" stroke-dasharray="10 6 2 6">'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="16s" repeatCount="indefinite"/></circle>'
        f'<circle cx="{cx}" cy="{cy}" r="100" stroke="#FFFFFF" stroke-opacity=".12" stroke-dasharray="1 9">'
        f'<animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="24s" repeatCount="indefinite"/></circle>'
        f'<circle cx="{cx}" cy="{cy}" r="68" fill="url(#core)"/>'
        f'<ellipse cx="{cx - 20}" cy="{cy - 26}" rx="26" ry="14" fill="#FFFFFF" opacity=".18" transform="rotate(-30 {cx - 20} {cy - 26})"/>'
        f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-family="{SANS}" font-size="30" font-weight="900" '
        f'letter-spacing="2" fill="#FFFFFF">XDC</text>'
        f'<text x="{cx}" y="{cy + 24}" text-anchor="middle" font-family="{MONO}" font-size="10" letter-spacing="3" '
        f'fill="#FFD0D0">CORE</text>'
    )
    defs = (
        "<defs>"
        f'<radialGradient id="core" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#FF7A7A"/>'
        f'<stop offset=".5" stop-color="{RED}"/><stop offset="1" stop-color="#4A060A"/></radialGradient>'
        f'<radialGradient id="cglow"><stop offset="0" stop-color="{RED}" stop-opacity=".35"/>'
        f'<stop offset=".5" stop-color="{RED}" stop-opacity=".08"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
        "</defs>"
    )
    body = (defs + card_bg(W, H) + f'<g clip-path="url(#frame)">' + stars + p2 + p1 + b2 + b1 + core + f1 + f2
            + f'<text x="34" y="{H - 28}" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{MUTED}">'
              f'TECH ORBIT · 14 MODULES LOADED</text>'
            + f'<text x="{W - 34}" y="{H - 28}" text-anchor="end" font-family="{MONO}" font-size="11" '
              f'letter-spacing="3" fill="{MUTED}">BACKEND · FRONTEND · DATA · INFRA</text>'
            + "</g>" + hud_corners(W, H))
    write("tech-orbit.svg", doc(W, H, "Tech stack: Python, FastAPI, Node.js, TypeScript, PHP, React, PostgreSQL, MySQL, Docker, Nginx, Linux, Tailwind, Vite, Git", body))


# ───────────────────────── footer ─────────────────────────
def footer():
    W, H, HZ = 1200, 250, 128
    body = (
        "<defs>"
        f'<radialGradient id="glow"><stop offset="0" stop-color="{RED}" stop-opacity=".3"/>'
        f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="hzl" x1="0" x2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{RED}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
        + grid_defs(W, H, HZ) + "</defs>"
        + card_bg(W, H, fill="#050609")
        + f'<g clip-path="url(#frame)"><ellipse cx="600" cy="{HZ}" rx="620" ry="70" fill="url(#glow)"/>'
        + perspective_grid(W, H, HZ, 600, lines=10, dur=2.6)
        + f'<rect x="0" y="{HZ - 1}" width="{W}" height="2" fill="url(#hzl)"/>'
        + particles(W, HZ, 20, 8)
        + f'<text x="600" y="66" text-anchor="middle" font-family="{MONO}" font-size="26" font-weight="700" '
          f'letter-spacing="4" fill="{RED}">&gt;_ XDC NETWORK READY<tspan class="cur">█</tspan></text>'
        + f'<text x="600" y="98" text-anchor="middle" font-family="{MONO}" font-size="13" letter-spacing="7" '
          f'fill="#C9CED8">DIGITALIZE · AUTOMATE · DOMINATE</text>'
        + f'<text x="600" y="232" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="3" '
          f'fill="{MUTED}">© X DELTA CORE · FARO, PORTUGAL</text></g>'
        + f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" stroke="{RED}" stroke-opacity=".25"/>'
    )
    style = ".cur{animation:bl 1s infinite steps(1)}@keyframes bl{50%{opacity:0}}"
    write("footer.svg", doc(W, H, "XDC Network Ready — Digitalize · Automate · Dominate", body, style))


if __name__ == "__main__":
    print("A gerar assets/ …")
    header()
    for i, (t, k) in enumerate([
        ("Quem sou", "WHOAMI · VISÃO · MISSÃO"),
        ("Projeto principal", "FLAGSHIP · XDC CONTROL"),
        ("Core Systems", "ECOSSISTEMA X DELTA CORE"),
        ("Tech Stack", "FERRAMENTAS · LINGUAGENS · INFRA"),
        ("Atividade", "CONTRIBUIÇÕES EM 3D · ATUALIZADO DIARIAMENTE"),
        ("Contacto", "CANAIS · REDE · PARCERIAS"),
    ], start=1):
        section(i, t, k)
    about()
    xdc_control()
    systems()
    orbit()
    footer()
    print("OK")
