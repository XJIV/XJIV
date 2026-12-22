"""The living pictures of three tools, drawn with letters for the profile cards.

The same shapes as in the programs (high/scene.hlsl in each repo), in plain Python: a turbine
(Game Booster), a pufferfish (Windows Debloat) and an AI brain in a cage (BrowserAI Guard).
Each function returns layers: (seconds per frame, frames). A frame is {(column, row): brightness}.
"""
from __future__ import annotations

import math

CW, CH, W, H = 4.0, 6.0, 600, 190
TAU = 2 * math.pi
LIGHT = (-.4615, .6019, .6521)


def _hash(x: int, y: int) -> float:
    h = (x * 374761393 + y * 668265263) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return (h ^ (h >> 16)) / 4294967296


def step(a: float, b: float, x: float) -> float:
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def n2(x: float, y: float) -> float:
    i, j = math.floor(x), math.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return ((_hash(i, j) * (1 - f) + _hash(i + 1, j) * f) * (1 - g)
            + (_hash(i, j + 1) * (1 - f) + _hash(i + 1, j + 1) * f) * g)


def n3(x: float, y: float, z: float) -> float:
    k = math.floor(z)
    f = z - k
    f = f * f * (3 - 2 * f)
    return n2(x + k * 37, y + k * 17) * (1 - f) + n2(x + (k + 1) * 37, y + (k + 1) * 17) * f


def ell(x, y, z, a, b, c) -> float:
    return (math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2) - 1) * min(a, b, c)


def turned(yaw: float, pitch: float):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)

    def model(x, y, z):
        y1, z1 = y * cp - z * sp, y * sp + z * cp
        return x * cy - z1 * sy, y1, x * sy + z1 * cy

    def view(x, y, z):
        x1, z1 = x * cy + z * sy, -x * sy + z * cy
        return x1, y * cp + z1 * sp, -y * sp + z1 * cp
    return model, view


def cells(cx: float, cy: float, unit: float, reach: float):
    """Letter places near the picture, inside the frame of the card: column, row, u, v."""
    for r in range(2, int((H - 21) / CH) + 1):
        for c in range(3, int((W - 20) / CW)):
            u, v = ((c + .5) * CW - cx) / unit, (cy - (r + .5) * CH) / unit
            if u * u + v * v < reach * reach:
                yield c, r, u, v


def surface(shape, model, u, v, radius, ease):
    """Walks along the line of sight. Returns (point, slope, kind, mark) or None."""
    q = u * u + v * v
    if q > radius * radius:
        return None
    z = math.sqrt(radius * radius - q)
    end = -z
    for _ in range(60):
        p = model(u, v, z)
        d, kind, mark = shape(*p)
        if d < .008:
            e = .012
            n = [shape(*model(u + e, v, z))[0] - d, shape(*model(u, v + e, z))[0] - d, shape(*model(u, v, z + e))[0] - d]
            k = math.sqrt(sum(a * a for a in n)) or 1
            return p, [a / k for a in n], kind, mark
        z -= max(.01, d * ease)
        if z < end:
            return None
    return None


# ---------------------------------------------------------------- Game Booster
def turbine():
    cx, cy, unit = 470, 96, 104
    model, view = turned(.26, .1)
    g = view(0, 0, 1)

    def at(u, v, o):
        return model(u, v, (o - u * g[0] - v * g[1]) / g[2])[:2]
    grid = list(cells(cx, cy, unit, 1.1))

    def blades(turn: float) -> dict:
        out = {}
        for c, r, u, v in grid:
            fx, fy = at(u, v, 0)
            rf = math.hypot(fx, fy)
            if .86 < rf < 1.04:
                q, th = (rf - .95) / .09, math.atan2(fy, fx)
                n = (math.cos(th) * q, math.sin(th) * q, math.sqrt(max(0, 1 - q * q)) + .05)
                k = math.sqrt(sum(a * a for a in n))
                b = .1 + .85 * max(0, sum(a * l for a, l in zip(n, LIGHT)) / k) ** 1.6
                out[c, r] = max(b, .5) if q < -.82 else b
            elif rf <= .86 and math.hypot(u - g[0] * .02, v - g[1] * .02) >= .27:
                bx, by = at(u, v, -.22)
                rb, th = math.hypot(bx, by), math.atan2(by, bx)
                if rb > .88:
                    out[c, r] = .14
                    continue
                f = ((th + rb * 1.25) * 11 / TAU - turn) % 1
                sh = .5 + .5 * math.sin(th * 2 + 1.2)
                edge = step(0, .06, f) * (1 - step(.2, .34, f))
                b = 0 if f > .74 else (.5 - .5 * f) * (.35 + .65 * sh) + edge * .55
                out[c, r] = b
        return out

    def nose(turn: float) -> dict:
        out, q = {}, .26
        for c, r, u, v in grid:
            m = math.hypot(u - g[0] * .02, v - g[1] * .02)
            if m < q:
                z = math.sqrt(q * q - m * m)
                x, y, _ = model(u, v, z)
                rr = math.hypot(x, y) / q
                s = ((math.atan2(y, x) - rr * 5) / TAU + turn) % 1
                li = max(0, (u * LIGHT[0] + v * LIGHT[1] + z * LIGHT[2]) / q)
                out[c, r] = 1 if s < .2 and rr > .12 else .1 + .6 * li * li
        return out
    return [(.1, [blades(i / 8) for i in range(8)]), (.1, [nose(i / 40) for i in range(40)])]


# ---------------------------------------------------------------- Windows Debloat
def pufferfish():
    cx, cy, unit = 470, 100, 88
    model, view = turned(-1.12, .03)
    rx, ry, rz = .62, .72, .86
    grid = list(cells(cx, cy, unit, 1.45))

    def fish(wave: float, blink: float, look) -> dict:
        def shape(x, y, z):
            d, kind, mark, s = ell(x, y, z, rx, ry, rz), 0, 0.0, abs(x)
            if d < .3 and z < rz * .4:
                k = math.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2) or 1
                a, b, e = x / rx / k * 5.4, y / ry / k * 5.4, z / rz / k * 5.4
                mark = 1 - step(0, .36, math.sqrt((a - round(a)) ** 2 + (b - round(b)) ** 2 + (e - round(e)) ** 2))
                d -= mark * mark * .24
            e = math.sqrt((s - rx * .68) ** 2 + (y - ry * .4) ** 2 + (z - rz * .6) ** 2) - .27
            if e < d:
                d, kind = e, 1
            m = ell(x, y + .05, z - rz * .97, .16, .11, .1)
            if m < d:
                d, kind = m, 2
            back = -z - rz
            wag = math.sin(wave - back * 3) * .3 * max(0, back + .2)
            f = min(ell(x - wag, y, z + rz + .24, .06, .14 + .9 * min(.45, max(0, back)), .32),
                    ell(s - rx - .1, y + .22 + math.sin(wave * 2 + z * 9) * .06, z - .12 + (s - rx) * .6, .22, .16, .06),
                    ell(x - wag * .3, y - ry - .06, z + .3, .04, .2, .24))
            return (f, 3, mark) if f < d else (d, kind, mark)
        out = {}
        lk = math.sqrt(look[0] ** 2 + look[1] ** 2 + .75 ** 2)
        for c, r, u, v in grid:
            hit = surface(shape, model, u / .97, v / .97, 1.5, .65)
            if not hit:
                continue
            (x, y, z), n, kind, fo = hit
            li, rim = max(0, sum(a * l for a, l in zip(n, LIGHT))), (1 - max(0, min(1, n[2]))) ** 2.5
            if kind == 1:
                e = view((x - math.copysign(rx * .68, x)) / .27, (y - ry * .4) / .27, (z - rz * .6) / .27)
                an = math.acos(max(-1, min(1, (e[0] * look[0] + e[1] * look[1] + e[2] * .75) / lk)))
                if abs(e[1]) > 1 - blink * 1.05:
                    b = .22 + .3 * li
                elif math.hypot(e[0] + .3, e[1] - .36) < .2:
                    b = 1
                else:
                    b = 0 if an < .5 else 1 if an < .66 else .35 if an < .9 else .8 + .2 * li
            elif kind == 2:
                b = 0 if math.hypot(x / .1, (y + .05) / .055) < 1 and z > rz * 1.02 else .3 + .7 * li
            elif kind == 3:
                b = (.34 + .6 * li) * (.35 + .6 * step(.1, .7, abs(math.sin(y * 34 + z * 20 + x * 20)))) + rim * .1
            else:
                dk = step(.5, .6, n3(x * 5.5 + 24, y * 5.5 + 21, z * 5.5 + 22)) * step(-.12, .08, y) * (1 - fo)
                b = (.12 + .5 * li + rim * .22) * (1 - .6 * dk)
                b = max(.05, (b * 1.1 + .05 if y < -.1 else b) + fo * fo * .65)
            out[c, r] = b
        return out
    away, words = (.2, .12), (-.45, .0)
    return [(.12, [fish(TAU * i / 16, {15: .6, 16: 1, 17: .6}.get(i, 0), words if i < 16 else away) for i in range(32)])]


# ---------------------------------------------------------------- BrowserAI Guard
def caged_brain():
    cx, cy, unit = 478, 95, 90
    grid = list(cells(cx, cy, unit, 1.5))

    def shape(x, y, z):
        s = abs(x) - .25
        a, b = ell(s, y - .13, z, .36, .5, .82), ell(s - .12, y + .12, z - .12, .26, .26, .42)
        k = max(.12 - abs(a - b), 0) / .12
        d, kind, fold = min(a, b) - k * k * .03, 0, 1.0
        c = ell(x, y + .4, z + .5, .42, .22, .3)
        if c < d:
            d, kind = c, 1
        t = max(math.hypot(x, z + .22 - (y + .4) * .2) - .1, abs(y + .62) - .28)
        if t < d:
            d, kind = t, 2
        if d < .1:
            if kind == 0:
                p = (x * 3.1, y * 3.1, z * 3.1)
                w = [q * 4.6 + o + 1.1 * n3(p[0] + j, p[1] + j, p[2] + j) for q, o, j in ((x, 9, 20), (y, 3, 27), (z, 5, 33))]
                fold = step(.02, .26, abs(n3(w[0] + 40, w[1] + 40, w[2] + 40) - .5) * 2)
            elif kind == 1:
                fold = step(.1, .75, abs(math.sin(y * 40 + z * 6)))
            d += (1 - fold) * .06
        return d, kind, fold

    front, back, hole = {}, {}, set()
    for c, r, u, v in grid:
        if abs(u) >= 1.06:
            continue
        dz, a, per = math.sqrt(max(0, 1 - (u / 1.04) ** 2)), math.asin(max(-1, min(1, u / 1.04))) + .13, 16 / TAU
        f = abs((a * per + .5) % 1 - .5) / per * dz
        b = abs(((TAU / 2 - a) * per + .5) % 1 - .5) / per * dz
        o = None
        if -.9 - .12 * dz < v < .92 - .12 * dz and f < .028:
            o = .95 - .4 * abs(u)
        if -.9 + .12 * dz < v < .92 + .12 * dz and b < .022:
            back[c, r] = .26
        for ring in (.92, .02, -.9):
            if abs(v - ring + .12 * dz) < .038:
                o = .92
            elif abs(v - ring - .12 * dz) < .03:
                back[c, r] = .32
        x, y = u, v + .3
        if abs(x) < .24 and -.27 < y < .28:
            o = None
            hole.add((c, r))
        if abs(x) < .18 and abs(y + .06) < .15:
            o = .06 if math.hypot(x, y + .03) < .045 or (abs(x) < .025 and -.15 < y < 0) else 1
        elif abs(math.hypot(x, y - .1) - .12) < .035 and y > .08:
            o = .95
        if o is not None:
            front[c, r] = o

    def frame(k: float) -> dict:
        model, _ = turned(1 + .28 * math.sin(TAU * k), .12)
        out = dict(back)
        for c, r, u, v in grid:
            if (c, r) in front or (c, r) in hole:
                continue
            hit = surface(shape, model, u / .98, v / .98, 1.05, .8)
            if hit:
                (_, _, z), n, _, fold = hit
                li, rim = max(0, sum(a * l for a, l in zip(n, LIGHT))), (1 - max(0, min(1, n[2]))) ** 2
                out[c, r] = max(.06, ((.22 + .8 * li) * (.14 + .86 * fold) + rim * .12) * .85)
        out.update(front)
        return out
    half = [frame(-.25 + i / 26) for i in range(14)]             # there, and the same way back
    return [(.2, half + half[-2:0:-1])]


PICTURES = {"booster": turbine, "debloat": pufferfish, "shield": caged_brain}
