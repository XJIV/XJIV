"""Draws the profile art: assets/header.svg and one card per tool.

    python tools/make_art.py --fonts <folder with VT323-Regular.ttf and IBMPlexMono-*.ttf>

Needs PySide6 (only to turn text into outlines, so the SVGs need no fonts and look the same
everywhere). The SVGs are self-contained: no scripts, no links, no outside services.
Every element is drawn in its finished place; the CSS animation only adds movement, and it
switches itself off for people who ask their system for reduced motion.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import living  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF, QGuiApplication, QPainterPath  # noqa: E402

BG, INK, DIM, LINE, GREEN, RED, HOT = "#010302", "#5fe6b0", "#3aa57e", "#1c5a45", "#4DA843", "#ff2a40", "#d6ffee"
OUT = Path(__file__).resolve().parent.parent / "assets"
FACE = Path(__file__).resolve().parent / "face.svgpart"      # the picture's characters as outlines
VT, MONO = "VT323", "IBM Plex Mono"


# ---------------------------------------------------------------- text as outlines
def _font(family: str, px: float) -> QFont:
    f = QFont(family)
    f.setPixelSize(int(px))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def width(s: str, px: float, family: str = VT) -> float:
    return QFontMetricsF(_font(family, px)).horizontalAdvance(s)


def text(s: str, x: float, y: float, px: float, fill: str = INK, family: str = VT, anchor: str = "start",
         extra: str = "") -> str:
    """`s` with its baseline at y, as one SVG path."""
    if anchor != "start":
        x -= width(s, px, family) / (2 if anchor == "middle" else 1)
    p = QPainterPath()
    p.addText(x, y, _font(family, px), s)
    n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")  # noqa: E731
    d, i, count = [], 0, p.elementCount()
    while i < count:
        e = p.elementAt(i)
        if e.isMoveTo():
            d.append(f"M{n(e.x)} {n(e.y)}")
        elif e.isLineTo():
            d.append(f"L{n(e.x)} {n(e.y)}")
        else:                                   # a cubic: this element and the next two
            b, c = p.elementAt(i + 1), p.elementAt(i + 2)
            d.append(f"C{n(e.x)} {n(e.y)} {n(b.x)} {n(b.y)} {n(c.x)} {n(c.y)}")
            i += 2
        i += 1
    return f'<path fill="{fill}" {extra} d="{"".join(d)}"/>'


def svg(w: int, h: int, label: str, css: str, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{label}"><title>{label}</title><style>{css}'
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
            '<defs><filter id="glow" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="7" '
            'result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
            '<rect width="4" height="1" fill="#000" opacity=".35"/></pattern>'
            f'<radialGradient id="neb"><stop offset="0" stop-color="{INK}" stop-opacity=".30"/>'
            f'<stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="neb2"><stop offset="0" stop-color="{GREEN}" stop-opacity=".34"/>'
            f'<stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient></defs>{body}</svg>\n')


def frame(w: int, h: int) -> str:
    """The double BIOS frame, plus the scanlines over everything."""
    return (f'<rect width="{w}" height="{h}" fill="url(#scan)"/>'
            f'<rect x="7" y="7" width="{w - 14}" height="{h - 14}" fill="none" stroke="{LINE}" stroke-width="2"/>'
            f'<rect x="13" y="13" width="{w - 26}" height="{h - 26}" fill="none" stroke="{LINE}"/>')


def glyphs(w: int, h: int, count: int, seed: int, keep_out: tuple[int, int, int, int]) -> str:
    """Drifting blocks. keep_out (x1, y1, x2, y2) is the text area: no block is drawn there."""
    rnd, out = random.Random(seed), []
    x1, y1, x2, y2 = keep_out
    while len(out) < count:
        s, gx, gy = rnd.choice((6, 8, 11, 14)), rnd.randrange(20, w - 30), rnd.randrange(20, h - 30)
        if x1 < gx + s and gx < x2 and y1 < gy + 45 and gy - 45 < y2:      # 45: how far they drift
            continue
        out.append(f'<rect class="g" x="{gx}" y="{gy}" '
                   f'width="{s}" height="{int(s * rnd.choice((.5, 1, 1.5)))}" fill="{INK}" '
                   f'opacity="{rnd.uniform(.10, .32):.2f}" style="animation-duration:{rnd.randrange(9, 19)}s;'
                   f'animation-delay:-{rnd.randrange(0, 18)}s"/>')
    return "".join(out)


# ---------------------------------------------------------------- the banner
def header() -> str:
    w, h, cx, cy, r = 1200, 430, 955, 215, 168
    turn = 12.0
    css = (f".sw{{transform-origin:{cx}px {cy}px;animation:sw {turn:g}s linear infinite}}"
           "@keyframes sw{to{transform:rotate(360deg)}}"
           ".n1{animation:n1 17s ease-in-out infinite alternate}@keyframes n1{to{transform:translate(120px,40px)}}"
           ".n2{animation:n2 23s ease-in-out infinite alternate}@keyframes n2{to{transform:translate(-150px,-50px)}}"
           ".g{animation:g 12s linear infinite}@keyframes g{from{transform:translateY(26px)}"
           "to{transform:translateY(-46px)}}"
           f".b{{animation:b {turn:g}s linear infinite}}@keyframes b{{0%{{opacity:1}}30%,99%{{opacity:.35}}100%{{opacity:1}}}}"
           ".cur{animation:cur 1.2s steps(1) infinite}@keyframes cur{50%{opacity:0}}")
    o = [f'<rect width="{w}" height="{h}" fill="{BG}"/>',
         '<ellipse class="n1" cx="250" cy="110" rx="430" ry="260" fill="url(#neb)"/>',
         '<ellipse class="n2" cx="820" cy="330" rx="520" ry="270" fill="url(#neb2)"/>', glyphs(w, h, 34, 7, (30, 40, 640, 420))]

    # the profile picture, faint behind the words and faded out at its edges
    o.append('<defs><radialGradient id="fm"><stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#fff" '
             'stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
             '<mask id="fmask" maskUnits="userSpaceOnUse" x="0" y="0" width="1200" height="430">'
             '<ellipse cx="520" cy="215" rx="300" ry="250" fill="url(#fm)"/></mask></defs>'
             '<g mask="url(#fmask)" opacity=".5"><g transform="translate(200 -52) scale(.5717)">'
             + FACE.read_text(encoding="utf-8").strip() + "</g></g>")

    # radar: rings, spokes, sweep (a fan of thin slices that fade out), blips
    for k in range(1, 6):
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r * k / 5:.1f}" fill="none" stroke="{INK}" opacity=".38"/>')
    for k, a in ((1.35, .20), (1.8, .14), (2.4, .10)):
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r * k:.1f}" fill="none" stroke="{INK}" opacity="{a}" '
                 'stroke-dasharray="2 7"/>')
    pt = lambda deg, rad: (cx + math.sin(math.radians(deg)) * rad, cy - math.cos(math.radians(deg)) * rad)  # noqa: E731
    for deg in range(0, 360, 12):
        (x1, y1), (x2, y2) = pt(deg, r * 1.04), pt(deg, r * (1.13 if deg % 60 == 0 else 1.08))
        o.append(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{INK}" opacity=".7"/>')
    fan = []
    for k in range(18):
        (x1, y1), (x2, y2) = pt(-4 * k, r * 1.06), pt(-4 * (k + 1) - .3, r * 1.06)
        fan.append(f'<path d="M{cx} {cy}L{x2:.1f} {y2:.1f}A{r * 1.06:.1f} {r * 1.06:.1f} 0 0 1 {x1:.1f} {y1:.1f}Z" '
                   f'fill="{INK}" opacity="{.36 * (1 - k / 18) ** 1.6:.3f}"/>')
    (tx, ty) = pt(0, r * 1.06)
    fan.append(f'<path d="M{cx} {cy}L{tx:.1f} {ty:.1f}" stroke="{HOT}" stroke-width="2.5"/>')
    o.append(f'<g class="sw">{"".join(fan)}</g>')
    for deg, ring, red in ((38, 3, 0), (74, 2, 0), (118, 4, 0), (163, 3, 0), (207, 5, 0), (236, 2, 0), (281, 4, 0),
                           (309, 3, 0), (331, 5, 1)):
        x, y = pt(deg, r * ring / 5)
        col = RED if red else INK
        o.append(f'<g class="b" style="animation-delay:{deg / 360 * turn - turn:.2f}s">'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="{col}" opacity=".22"/>'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{col}"/></g>')

    # words
    o.append(text("XJIV", 52, 172, 190, GREEN, extra='filter="url(#glow)"'))
    o.append(text("FREE WINDOWS TOOLS FOR EVERYONE", 58, 222, 44))
    y = 272
    for key, val in (("ADS", "NONE"), ("TELEMETRY", "NONE"), ("PRICE", "FREE"), ("SOURCE", "OPEN, READ EVERY LINE")):
        x0, x1 = 58 + width(f"XV> {key} ", 30), 330
        o.append(text(f"XV> {key}", 58, y, 30, DIM))
        o.append(f'<path d="M{x0 + 4:.0f} {y - 3}H{x1}" stroke="#5d6862" stroke-width="3" stroke-dasharray="3 9"/>')
        o.append(text(val, 344, y, 30))
        y += 32
    o.append(text("XV>", 58, y + 2, 30, DIM))
    o.append(f'<rect class="cur" x="104" y="{y - 18}" width="14" height="22" fill="{INK}"/>')
    o.append(frame(w, h))
    return svg(w, h, "XJIV: free Windows tools for everyone. No ads, no telemetry, open source.", css, "".join(o))


# ---------------------------------------------------------------- the cards
def bar(x: float, y: float, w: float, h: float, fill: str = INK, cls: str = "", style: str = "", op: float = 1) -> str:
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"'
            + (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
            + (f' opacity="{op:g}"' if op != 1 else "") + "/>")


ART_CSS = (".p{animation:p 3s ease-in-out infinite}@keyframes p{50%{opacity:.45}}"
           ".r{animation:r 9s linear infinite}@keyframes r{to{transform:rotate(360deg)}}"
           ".s{animation:s 4s ease-in-out infinite alternate}@keyframes s{to{transform:translateX(64px)}}"
           ".u{animation:u 5s ease-in-out infinite}@keyframes u{50%{transform:scaleY(.55)}}"
           ".g{animation:g 12s linear infinite}@keyframes g{from{transform:translateY(20px)}to{transform:translateY(-30px)}}")


def art(kind: str, x: float, y: float) -> str:
    """A 130 x 130 picture with its top left corner at x, y."""
    cx, cy, o = x + 65, y + 65, []
    org = f"transform-origin:{cx:g}px {cy:g}px"
    if kind == "toolkit":
        for i in range(9):
            col, row_ = i % 3, i // 3
            o.append(bar(x + 8 + col * 40, y + 8 + row_ * 40, 32, 32, GREEN if i == 4 else INK, "p",
                         f"animation-delay:-{(col + row_) * .5:g}s", 1 if i == 4 else .8))
    elif kind == "blackbox":
        for k in (20, 38, 56):
            o.append(f'<circle cx="{cx}" cy="{cy}" r="{k}" fill="none" stroke="{INK}" stroke-width="2" opacity=".6"/>')
        o.append(f'<g class="r" style="{org}"><path d="M{cx} {cy}V{y + 7}A58 58 0 0 1 {cx + 41} {y + 24}Z" fill="{INK}" '
                 f'opacity=".35"/><path d="M{cx} {cy}L{cx + 41} {y + 24}" stroke="{HOT}" stroke-width="3"/></g>')
        for bx, by, col in ((-30, -22, INK), (14, 34, INK), (-14, 12, GREEN), (40, -38, RED)):
            o.append(f'<circle class="p" cx="{cx + bx}" cy="{cy + by}" r="6" fill="{col}"/>')
    elif kind == "crosshair":
        o.append(f'<circle cx="{cx}" cy="{cy}" r="56" fill="none" stroke="{INK}" opacity=".45" stroke-dasharray="10 8" '
                 f'class="r" style="{org}"/>')
        o += [bar(cx - 4, y + 18, 8, 32, GREEN), bar(cx - 4, y + 80, 8, 32, GREEN), bar(x + 18, cy - 4, 32, 8, GREEN),
              bar(x + 80, cy - 4, 32, 8, GREEN), bar(cx - 3, cy - 3, 6, 6, HOT)]
    elif kind == "saturation":
        for i, c in enumerate(("#ff3b5c", "#ffb02e", "#4DA843", "#35c9ff", "#a45cff")):
            o.append(bar(x + 8 + i * 24, y + 12, 18, 76, c, "p", f"animation-delay:-{i * .4:g}s"))
        o += [bar(x + 8, y + 108, 114, 4, LINE), bar(x + 14, y + 99, 12, 22, INK, "s")]
    elif kind == "profile":
        o += [f'<rect x="{x + 6}" y="{y + 18}" width="118" height="76" fill="none" stroke="{INK}" stroke-width="4"/>',
              bar(cx - 26, y + 108, 52, 6), bar(cx - 5, y + 94, 10, 14),
              f'<path class="p" d="M{cx - 14} {y + 36}L{cx + 22} {y + 56}L{cx - 14} {y + 76}Z" fill="{GREEN}"/>']
    elif kind == "ping":
        for i, v in enumerate((34, 40, 36, 58, 42, 104, 44, 38, 50, 36)):
            red = v > 90
            o.append(bar(x + 6 + i * 12, y + 118 - v, 9, v, RED if red else INK, "u",
                         f"transform-origin:0 {y + 118:g}px;animation-delay:-{i * .45:g}s", 1 if red else .85))
    elif kind == "cache":
        for i in range(5):
            o.append(bar(x + 8 + i * 6, y + 100 - i * 22, 114 - i * 12, 15, INK if i < 3 else GREEN, "p" if i >= 3 else "",
                         f"animation-delay:-{i * .7:g}s" if i >= 3 else "", .9 - .12 * (2 - min(i, 2))))
    elif kind == "booster":
        for i in range(3):
            yy = y + 92 - i * 34
            o.append(f'<path class="p" style="animation-delay:-{2.4 - i * .5:g}s" d="M{x + 14} {yy}L{cx} {yy - 34}L{x + 116} {yy}'
                     f'V{yy + 16}L{cx} {yy - 18}L{x + 14} {yy + 16}Z" fill="{GREEN if i == 2 else INK}"/>')
    elif kind == "debloat":
        for i in range(16):
            col, row_ = i % 4, i // 4
            gone = i in (2, 3, 7, 6, 11)
            o.append(bar(x + 8 + col * 30, y + 8 + row_ * 30, 24, 24, RED if gone else INK, "p" if gone else "",
                         f"animation-delay:-{i * .3:g}s" if gone else "", .75 if gone else .85))
    elif kind == "shield":
        o.append(f'<path d="M{cx} {y + 6}L{x + 116} {y + 26}V{y + 68}Q{x + 112} {y + 104} {cx} {y + 124}'
                 f'Q{x + 18} {y + 104} {x + 14} {y + 68}V{y + 26}Z" fill="none" stroke="{INK}" stroke-width="5"/>')
        o += [bar(cx - 5, y + 34, 10, 42, RED, "p"), bar(cx - 5, y + 84, 10, 10, RED, "p")]
    elif kind == "tripsnare":
        o.append(f'<path d="M{x + 6} {cy + 26}H{x + 124}" stroke="{RED}" stroke-width="3" class="p"/>')
        o += [bar(x + 4, y + 40, 8, 74), bar(x + 118, y + 40, 8, 74),
              f'<circle cx="{cx}" cy="{cy + 26}" r="22" fill="none" stroke="{RED}" stroke-width="2" class="p"/>',
              text("AI", cx, y + 60, 54, GREEN, anchor="middle")]
    return "".join(o)


# ---------------------------------------------------------------- the ProcEYE eye, drawn with characters
def _hash(x: int, y: int) -> float:
    h = (x * 374761393 + y * 668265263) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return (h ^ (h >> 16)) / 4294967296


def _step(a: float, b: float, x: float) -> float:
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def _noise(x: float, y: float) -> float:
    i, j = math.floor(x), math.floor(y)
    f, g = _step(0, 1, x - i), _step(0, 1, y - j)
    return ((_hash(i, j) * (1 - f) + _hash(i + 1, j) * f) * (1 - g)
            + (_hash(i, j + 1) * (1 - f) + _hash(i + 1, j + 1) * f) * g)


def eye(w: int, h: int, cx: float, cy: float, size: float, gx: float, gy: float) -> str:
    """The living eye of ProcEYE as one still, looking towards the words. A light walks round the iris."""
    ramp, cw, ch = " .':;!i|l1I$%#@", 5.0, 7.4
    cyaw, syaw, cp, sp = math.cos(gx), math.sin(gx), math.cos(gy), math.sin(gy)
    g, r = (syaw * cp, sp, cyaw * cp), (cyaw, 0.0, -syaw)
    up = (g[1] * r[2] - g[2] * r[1], g[2] * r[0] - g[0] * r[2], g[0] * r[1] - g[1] * r[0])
    groups: dict[tuple[str, int], list[str]] = {}
    used: set[int] = set()

    def put(c: int, row: int, b: float, col: str, part: int = -1) -> None:
        if b < .05 or not (15 <= c * cw <= w - 20 and 14 <= row * ch <= h - 21):      # inside the frame
            return
        k = max(1, min(len(ramp) - 1, round(b * (len(ramp) - 1))))
        used.add(k)
        groups.setdefault((col, part), []).append(f'<use href="#e{k}" x="{c * cw:g}" y="{row * ch:g}"/>')

    for row in range(math.ceil(h / ch)):
        for c in range(math.ceil(w / cw)):
            u = ((c + .5) * cw - cx) / size
            v = ((row + .5) * ch - cy) / size + u * .09
            e, h1 = 1 - u * u, _hash(c, row)
            uu = e ** .72 if e > 0 else 0
            top, bot = -.55 * uu, .38 * (e ** .85 if e > 0 else 0)
            if e > 0 and top < v < bot:
                nx, ny = u / 1.06, v / 1.06
                q = 1 - nx * nx - ny * ny
                if q <= 0:
                    continue
                nz = math.sqrt(q)
                lx, ly = nx * r[0] + nz * r[2], nx * up[0] + ny * up[1] + nz * up[2]
                a = math.acos(max(-1, min(1, nx * g[0] + ny * g[1] + nz * g[2])))
                th = math.atan2(ly, lx)
                shade, edge = min(1, (v - top) / .13) * .55 + .45, _step(0, .35, uu)
                if math.hypot(u - gx * .75 + .09, v - gy * .75 + .09) < .062:
                    put(c, row, .95, HOT)
                elif a < .2:
                    continue
                elif a < .485:
                    f = (a - .2) / .285
                    n = _noise((th + 4) * 7.5, f * 1.6 + 5)
                    spoke = abs(math.cos(th * 8 + (n - .5) * .7)) ** (1 + f * 3)
                    if a <= .455:
                        b = .95 if f < .1 else .42 + .55 * spoke + .08 * n
                        put(c, row, b * shade, "#9ff5d4" if f < .1 else INK if spoke > .42 else DIM,
                            int((th + math.pi) / (2 * math.pi) * 12) % 12)
                elif a >= .515:
                    light = max(0, nx * -.25 + ny * -.35 + nz * .95)
                    vein, side = _noise(u * 9 + 20, v * 26 + _noise(u * 5, v * 5) * 6), _step(.5, 1, abs(u))
                    b = (light * .78 + .12) * shade * (.45 + .55 * edge) + (h1 - .5) * .14
                    if vein > .66 - side * .18 and side > .25:
                        put(c, row, b * .95, RED if h1 > .45 else "#97202f")
                    else:
                        put(c, row, b, "#e2fff4" if b > .7 else "#9ff5d4" if b > .5 else DIM if b > .32 else "#23664f")
                continue
            above, below = (top - v, v - bot) if e > 0 else (1, 1)
            strand = (u - above * u * .9) * 42
            if e > 0 and 0 <= above < .022 + .02 * uu:
                put(c, row, .95, INK)
            elif e > 0 and 0 < above < .17 * uu * (.6 + .8 * _hash(math.floor(strand), 9)) and abs(math.fmod(strand, 1)) < .38:
                put(c, row, .75 - above * 2, DIM)
            elif e > 0 and 0 < below < .014 and h1 > .35:
                put(c, row, .55, DIM)
            else:
                n = _noise(u * 5 + 3, v * 8 + 9) * .62 + _noise(u * 15 + 40, v * 24) * .38
                n += _step(1.35, .35, math.hypot(u * .82, v * 1.15)) * .13
                if n > .655:
                    put(c, row, min(.95, .25 + (n - .655) * 4.2) * .8, "#23664f")
    defs = "".join(text(ramp[k], 0, 6.2, 8, "", MONO).replace('fill=""  ', f'id="e{k}" stroke-width=".55" ') for k in sorted(used))
    body = "".join(f'<g fill="{col}" stroke="{col}"' + (f' class="p" style="animation-duration:6s;animation-delay:-{part / 2:g}s"' if part >= 0 else "")
                   + f'>{"".join(cells)}</g>' for (col, part), cells in groups.items())
    return (f'<defs>{defs}<linearGradient id="em"><stop offset=".42" stop-color="#fff" stop-opacity=".08"/>'
            '<stop offset=".64" stop-color="#fff" stop-opacity=".55"/><stop offset=".76" stop-color="#fff"/></linearGradient>'
            f'<mask id="emask" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
            f'<rect width="{w}" height="{h}" fill="url(#em)"/></mask></defs><g mask="url(#emask)" opacity=".85">{body}</g>')


FADE = ('<linearGradient id="em"><stop offset=".44" stop-color="#fff" stop-opacity=".08"/>'
        '<stop offset=".64" stop-color="#fff" stop-opacity=".5"/><stop offset=".78" stop-color="#fff"/></linearGradient>'
        '<mask id="emask" maskUnits="userSpaceOnUse" x="0" y="0" width="600" height="190">'
        '<rect width="600" height="190" fill="url(#em)"/></mask>')


def picture(kind: str) -> tuple[str, str]:
    """The program's own living picture, moving. Returns CSS and SVG.

    A letter that stays the same for some frames is drawn once and shown for that long. Without
    motion only the first frame is there.
    """
    ramp = " .':;!i|l1I$%#@"
    cols = ("#16392c", "#23664f", DIM, INK, "#9ff5d4", "#e2fff4")
    used, css, out = set(), {}, []
    for sec, frames in living.PICTURES[kind]():
        n, groups = len(frames), {}
        look = [{k: min(14, round(b * 14)) for k, b in f.items() if b >= .05} for f in frames]
        for place in sorted(set().union(*look)):
            line = [f.get(place, 0) for f in look]
            starts = [i for i in range(n) if line[i] != line[i - 1]] or [0]
            for j, a in enumerate(starts):
                size = (starts[(j + 1) % len(starts)] - a) % n or n
                if line[a]:
                    groups.setdefault((a, size), {}).setdefault(line[a], []).append(place)
        for (a, size), by in sorted(groups.items()):
            style = ""
            if size < n:
                css[f"k{size}_{n}"] = f"@keyframes k{size}_{n}{{0%{{opacity:1}}{100 * size / n:.4g}%,100%{{opacity:0}}}}"
                first = a == 0 or a + size > n
                style = (f' style="opacity:{int(first)};animation:k{size}_{n} {sec * n:g}s step-end '
                         f'{(a - n) * sec if a else 0:.4g}s infinite"')
            body = []
            for k, places in sorted(by.items()):
                used.add(k)
                col = cols[min(5, k * 6 // 15)]
                body.append(f'<g fill="{col}" stroke="{col}">' + "".join(
                    f'<use href="#e{k}" x="{c * living.CW:g}" y="{r_ * living.CH:g}"/>' for c, r_ in places) + "</g>")
            out.append(f"<g{style}>{''.join(body)}</g>")
    defs = "".join(text(ramp[k], 0, 5, 7, "", MONO).replace('fill=""  ', f'id="e{k}" stroke-width=".5" ') for k in sorted(used))
    return "".join(css.values()), f'<defs>{defs}{FADE}</defs><g mask="url(#emask)" opacity=".85">{"".join(out)}</g>'


def big(kind: str) -> str:
    """The moving sign of a tool without a living picture: large and faded, behind the words."""
    return f'<defs>{FADE}</defs><g mask="url(#emask)" opacity=".62"><g transform="translate(396 1) scale(1.45)">{art(kind, 0, 0)}</g></g>'


CARDS = [  # file, name, two short lines, picture
    ("xv-toolkit", "XV TOOLKIT", ("Five small tools,", "one window, one download"), "toolkit"),
    ("blackbox", "BLACKBOX", ("What changed on my PC?", "Read-only recorder"), "blackbox"),
    ("crosshair", "CROSSHAIR", ("A light crosshair for the", "middle of your screen"), "crosshair"),
    ("saturation", "SATURATION", ("More colour, past the", "normal 100% limit"), "saturation"),
    ("game-profile", "GAME PROFILE", ("PC settings per game,", "put back when it closes"), "profile"),
    ("ping-check", "PING CHECK", ("Is the lag Wi-Fi, your", "internet or the server?"), "ping"),
    ("cache-cleaner", "CACHE CLEANER", ("Frees disk space safely,", "shows sizes first"), "cache"),
    ("game-booster", "GAME BOOSTER", ("Frees up your PC, then", "puts the settings back"), "booster"),
    ("windows-debloat", "WINDOWS DEBLOAT", ("Removes Windows bloat.", "Every change has undo"), "debloat"),
    ("browserai-guard", "BROWSERAI GUARD", ("Stops hidden multi-GB AI", "downloads in Chrome"), "shield"),
    ("tripsnare", "TRIPSNARE", ("Safety checks for AI", "coding agents"), "tripsnare"),
    ("proceye", "ProcEYE", ("Downloaded free RAM?", "See who moved in."), "eye"),
]


def card(name: str, lines: tuple[str, str], kind: str, seed: int) -> str:
    w, h = 600, 190
    css, back = "", ""
    if kind == "eye":
        back = eye(w, h, 436, 104, 166, -.13, .02)
    elif kind in living.PICTURES:
        css, back = picture(kind)
    else:
        back = big(kind)
    o = [f'<rect width="{w}" height="{h}" fill="{BG}"/>',
         f'<ellipse cx="{w - 95}" cy="95" rx="250" ry="150" fill="url(#neb)"/>', glyphs(w, h, 9, seed, (20, 0, 430, 190)),
         back,                                                               # behind the words
         text(name, 34, 72, 56, INK, extra='filter="url(#glow)"')]
    for i, line in enumerate(lines):
        o.append(text(line, 36, 114 + i * 31, 22, "#a9d9c4", MONO))
    o.append(frame(w, h))
    return svg(w, h, f"{name if kind == 'eye' else name.title()}: {lines[0]} {lines[1]}", ART_CSS + css, "".join(o))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", required=True)
    fonts = Path(ap.parse_args().fonts)
    app = QGuiApplication([])                                    # noqa: F841  (fonts need it)
    for f in ("VT323-Regular.ttf", "IBMPlexMono-Regular.ttf", "IBMPlexMono-Medium.ttf"):
        if QFontDatabase.addApplicationFont(str(fonts / f)) < 0:
            raise SystemExit(f"could not load {f}")
    OUT.mkdir(exist_ok=True)
    (OUT / "header.svg").write_text(header(), encoding="utf-8", newline="\n")
    for i, (file, name, lines, kind) in enumerate(CARDS):
        (OUT / f"{file}.svg").write_text(card(name, lines, kind, 20 + i), encoding="utf-8", newline="\n")
    for p in sorted(OUT.glob("*.svg")):
        print(f"{p.name:<22} {p.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
