from math import asin, atan2, cos, degrees, hypot, radians, sin, tan
import numpy as np
from .flow import cubic, flow, places, solve
from .letters import Pen

CELL, HALF, STEP = 1200, 600, 11
BODY = 1100, -100, 820
STEEP = 27.5
CIRCLE = (710 - 76) / cos(radians(22)) / 11
KANA, ROUND, FLAT = .94, .6, tan(radians(38))
FREE, DENSE = ((4.4, 3.3), .6), ((3.95, 2.64), .4)
turn = lambda n: tan(radians(STEP * n))

class Brush(Pen):
    def __init__(s, weight, wide, low, high, thin=1, at=600, round=ROUND, corner=0):
        super().__init__(weight); s.weight, s.k, s.corner, s.true, s.thin, s.fine = weight, round, corner, True, thin, 2; s.V *= thin; s.B *= thin
        s.l, s.r, s.lo, s.hi = at - wide / 2, at + wide / 2, low, high; s.kept, s.plan, s.held, s.nodes = [], None, set(), {}

    def keep(s, value): s.kept.append(value); return value if s.plan is None else s.plan[len(s.kept) - 1]
    def told(s): return None if s.plan is None else s.plan[len(s.kept)]

    def z(s, v): return v[0] + (v[1] - v[0]) * (s.weight - 400) / 300 if isinstance(v, tuple) else v
    def x(s, u): return s.l + s.V / 2 + s.z(u) / 100 * (s.r - s.l - s.V)
    def y(s, u): return s.hi - s.B / 2 - s.z(u) / 100 * (s.hi - s.lo - s.B)
    def ux(s, x): return (x - s.l - s.V / 2) / (s.r - s.l - s.V) * 100
    def uy(s, y): return (s.hi - s.B / 2 - y) / (s.hi - s.lo - s.B) * 100
    def fall(s, x, y, to, n): return s.uy(s.y(y) - abs(s.x(to) - s.x(x)) / tan(radians(STEP * n)))

    def bar(s, a, b, y, f=1): s.box(s.x(a) - s.V / 2, s.y(y) - s.B * f / 2, s.x(b) + s.V / 2, s.y(y) + s.B * f / 2)
    def post(s, x, a, b, f=1): s.box(s.x(x) - s.V * f / 2, s.y(b) - s.B / 2, s.x(x) + s.V * f / 2, s.y(a) + s.B / 2)

    def near(s, u, half): m = s.V / 2 if half is None else half; return s.l + m + s.z(u) / 100 * (s.r - s.l - 2 * m)

    def tall(s, v, half): m = s.B / 2 if half is None else half; return s.hi - m - s.z(v) / 100 * (s.hi - s.lo - 2 * m)

    def d(s, x0, y0, x1, y1, f=1, cut=None):
        b0, b1 = s.y(y0), s.y(y1); a0, a1 = s.x(x0), s.x(x1); cuts = cut; cut, step = s.told() or (cut, None)
        for _ in range(12):
            dx, dy = a1 - a0, b1 - b0; n = hypot(dx, dy); ux, uy = dx / n, dy / n; w = s.thick((0, 0), (dx, dy), f) / 2; cuts = cut or (('y' if abs(uy) >= FLAT * abs(ux) else 'x') * 2)
            a0, a1 = (s.near(u, w / abs(uy) + s.B / 2 * abs(ux / uy) if c == 'y' else None) for u, c in ((x0, cuts[0]), (x1, cuts[1]))); b0, b1 = (s.tall(v, w / abs(ux) + s.V / 2 * abs(uy / ux) if c == 'x' else None) for v, c in ((y0, cuts[0]), (y1, cuts[1])))
        if s.true:
            dx, dy = a1 - a0, b1 - b0; step = round(degrees(atan2(abs(dx), abs(dy))) / STEP * 2) if step is None else step; lean = tan(radians(step * STEP / 2))
            if cuts[1] == 'y': a1 = a0 + abs(dy) * lean * (1 if dx > 0 else -1)
            else: b1 = b0 + abs(dx) / lean * (1 if dy > 0 else -1)
            dx, dy = a1 - a0, b1 - b0; n = hypot(dx, dy); ux, uy = dx / n, dy / n; w = s.thick((0, 0), (dx, dy), f) / 2
        s.keep((cuts, step)); ends = []
        for (px, py), way, c in (((a0, b0), -1, cuts[0]), ((a1, b1), 1, cuts[1])):
            row = []
            for side in (1, -1):
                qx, qy = px - uy * w * side, py + ux * w * side; ey = py + way * (1 if uy > 0 else -1) * s.B / 2
                t = (ey - qy) / uy if c == 'y' else (px + way * (1 if ux > 0 else -1) * s.V / 2 - qx) / ux
                row.append((qx + ux * t, qy + uy * t))
            ends.append(row)
        s.poly([ends[0][0], ends[1][0], ends[1][1], ends[0][1]]); return lambda u: s.uy(b0 + (s.x(u) - a0) * (b1 - b0) / (a1 - a0) - s.B / 2), lambda t: (s.ux(a1 + (a0 - a1) * t), s.uy(b1 + (b0 - b1) * t), degrees(atan2(b0 - b1, a0 - a1)))

    def fold(s, a, b, y, to, foot, f=1, stop=0):
        s.bar(a, b, y, f); top, low = s.y(y) - s.B * f / 2 + 1, s.y(foot) - s.B / 2; right, w = s.x(b) + s.V / 2, s.V
        for _ in range(12): x0 = right - w / 2; x1 = s.near(to, w / 2 + s.B / 2 * abs(x0 - s.x(to)) / (top - low)); w = s.thick((x0, top), (x1, low), f) * hypot(x1 - x0, top - low) / (top - low)
        s.held.add(len(s.P)); s.slant(x0, top, x1 + (x0 - x1) * stop, low + (top - low) * stop, f); return lambda t: (s.ux(x1 + (x0 - x1) * t), s.uy(low + (top - low) * t), degrees(atan2(top - low, x0 - x1)))

    def c(s, nodes, cut=None, f=1, shut=False):
        put, ends = [], []; n = len(nodes); cut = cut or ''.join('y' if abs(sin(radians(a))) >= FLAT * abs(cos(radians(a))) else 'x' for _, _, a in (nodes[0], nodes[-1]))
        for i, (x, y, a) in enumerate(nodes):
            up, on = sin(radians(a)), cos(radians(a)); c = cut[0] if i == 0 else cut[1] if i == n - 1 else ''; w = hypot(s.V * up, s.B * on) * f / 2; half = w / abs(up) + s.B / 2 * abs(on / up) if c == 'y' else None; rise = w / abs(on) + s.V / 2 * abs(up / on) if c == 'x' else None
            py = s.tall(y, rise); px = put[-1][0] + (py - put[-1][1]) * on / up if x is None else s.near(x, half); put.append((px, py, a, s.k, s.k)); way = -1 if i == 0 else 1
            if i in (0, n - 1): ends.append(('y', py + way * (1 if up > 0 else -1) * s.B / 2) if c == 'y' else ('x', px + way * (1 if on > 0 else -1) * s.V / 2) if c == 'x' else 0)
        s.run(put, cut=tuple(ends), f=f, shut=shut)

    def ink(s, *nodes, cut=None, f=1):
        put = [[s.x(n[0]), s.y(n[1]), radians(n[2]) if len(n) > 2 else None] for n in nodes]; whole = solve(put); lines = []; rows = [places(p) for p in whole]
        way = lambda a: 'y' if abs(sin(a)) >= FLAT * abs(cos(a)) else 'x'; first, last = rows[0][1][0], rows[-1][1][-1]; cut = s.keep(cut or way(first) + way(last)); stops = []
        for k, (z, a), sign in ((0, rows[0], -1), (-1, rows[-1], 1)):
            i, j = (0, 0) if k == 0 else (-1, -1); c = cut[k]; up, on = sin(a[i]), cos(a[i]); stops.append(None if c == '-' else ('y', z[i].imag) if c == '=' else ('y', z[i].imag + sign * (1 if up > 0 else -1) * s.B / 2) if c == 'y' else ('x', z[i].real + sign * (1 if on > 0 else -1) * s.V / 2))
        def level(q, u, stop):
            if stop is None: return q
            part = (lambda c: c.imag) if stop[0] == 'y' else (lambda c: c.real); go = (stop[1] - part(q[-1])) / part(u)
            if go >= 0: return np.append(q[:-1], q[-1] + u * go)
            k = len(q) - 1
            while k and (stop[1] - part(q[k])) / part(u) < 0: k -= 1
            t = (stop[1] - part(q[k])) / (part(q[k + 1]) - part(q[k])); r = np.append(q[:k + 1], q[k] + t * (q[k + 1] - q[k])); far = np.append(0, np.cumsum(np.abs(np.diff(r)))); at = np.linspace(0, far[-1], len(q)); return np.interp(at, far, r.real) + 1j * np.interp(at, far, r.imag)
        for sign in (1, -1):
            row = []
            for i, (z, a) in enumerate(rows):
                u = np.exp(1j * a); q = z + 1j * u * np.hypot(s.V * u.imag, s.B * u.real) * f / 2 * sign
                if i == 0: q = level(q[::-1], -u[0], stops[0])[::-1]
                if i == len(rows) - 1: q = level(q, u[-1], stops[1])
                go = np.gradient(q); go /= np.abs(go); go[0], go[-1] = u[0], u[-1]; row += [cubic(q[lo:hi + 1], go[lo], go[hi]) for lo, hi in ((0, 32), (32, 64))]
            lines.append(row)
        left, right = lines; back = [c[::-1] for c in right[::-1]]; s.put(left + [[left[-1][-1], back[0][0]]] + back + [[back[-1][-1], left[0][0]]]); z, a = (np.concatenate([r[i] for r in rows]) for i in (0, 1))
        def on(t): k = round((1 - t) * (len(z) - 1)); return s.ux(z[k].real), s.uy(z[k].imag), degrees(a[k]) + 180
        return on

    def arc(s, x0, y0, x1, y1, bend=8, cut=None):
        way = degrees(atan2(s.y(y1) - s.y(y0), s.x(x1) - s.x(x0))); bend = bend if x1 < x0 else -bend; return s.ink((x0, y0, way + bend), (x1, y1, way - bend), cut=cut)

    def ring(s, l, r, t, b, f=1): x, y = (l + r) / 2, (t + b) / 2; s.c([(x, t, 0), (r, y, -90), (x, b, 180), (l, y, 90)], '--', f, True)
    def frame(s, l, r, t, b): c = min(s.corner, .3 * (s.x(r) - s.x(l)), .3 * (s.y(t) - s.y(b))); s.path([(s.x(x), s.y(y), *([c] * 2 if c else [])) for x, y in ((l, t), (r, t), (r, b), (l, b))], True)
    def bent(s, *points):
        q = [(s.x(x), s.y(y)) for x, y in points]
        for i, j in ((0, 1), (-1, -2)):
            (a, b), (c, d) = q[i], q[j]; n = hypot(a - c, b - d); q[i] = a + (a - c) / n * s.V / 2, b + (b - d) / n * s.B / 2
        room = [hypot(a - c, b - d) for (a, b), (c, d) in zip(q, q[1:])]; c = min(s.corner, *(.4 * r for r in room)) if s.corner else 0
        s.path([q[0], *((*p, c, c) if c else p for p in q[1:-1]), q[-1]])
    def chevron(s, a, b, t, m, d):
        x0, x1, y0, y1, y = s.x(a) - s.V / 2, s.x(b) + s.V / 2, s.y(t) + s.B / 2, s.y(d) - s.B / 2, s.y(m); w = s.V
        for _ in range(12): dx, dy = x1 - w - x0, y0 - y; w = s.thick((0, 0), (dx, dy)) * hypot(dx, dy) / dy
        s.poly([(x1 - w, y0), (x0, y), (x1 - w, y1), (x1, y1), (x0 + w, y), (x1, y0)])
    def roof(s, l, m, r, a, t, b):
        q = []
        for u, v in ((l, a), (r, b)): p, z = (s.x(m), s.y(t)), (s.near(u, s.V), s.y(v)); dx, dy = z[0] - p[0], z[1] - p[1]; q.append((p, z, dy / dx, s.thick(p, z) * hypot(dx, dy) / abs(dx) / 2))
        (p, z, i, h), (_, y, j, k) = q; f = lambda g: (p[0] + g * (k - h) / (i - j), p[1] + g * h + i * g * (k - h) / (i - j)); e = lambda z, i, g: (z[0] + (z[1] - s.B / 2 - g - z[1]) / i, z[1] - s.B / 2)
        s.poly([e(z, i, h), f(1), e(y, j, k), e(y, j, -k), f(-1), e(z, i, -h)])
    def flip(s): m = s.l + s.r; s.P[:] = [[[(m - x, y) for x, y in c[::-1]] for c in p[::-1]] for p in s.P]
    def flop(s): m = s.lo + s.hi; s.P[:] = [[[(x, m - y) for x, y in c[::-1]] for c in p[::-1]] for p in s.P]
    def spot(s, x, y): h = s.dot / 2; s.square(max(s.l + h, min(s.r - h, s.x(x))), max(s.lo + h, min(s.hi - h, s.y(y))), h * 2)

SIGNS = {}
def on(signs):
    def keep(f): SIGNS.update(dict.fromkeys(signs, f)); return f
    return keep

HOOK, FOOT = 150, (120, 126)

def bowl(s, top, low=100, end=60): return [(52, top, 0), (100, (top + low) / 2, -90), (end, low, 180)]
def loop(s, x, y, down, n, top, low=100, deep=100, turn=20): s.c([(x, y, -90 - STEP * n), (None, down, -90 - STEP * n), (turn, deep, 180), (0, (top + deep) / 2 + 6, 90), *bowl(s, top, low)])
def knot(s, x, low=100): t = s.uy(s.y(low) + s.z((225, 232))); return [(x + 20, low, 180), (x, (t + low) / 2, 90), (x + 18, t, 0)]
def foot(s, x, low=100): e = s.z(FOOT); return [(x, s.uy(s.y(low) + e), -90), (s.ux(s.x(x) + e), low, 0), (100, low, 0)]
def hook(s, x, top, low=100, stop=-99): s.bent((x, top), (x, low), (min(x - 5, max(stop, min(-1, x - 12), s.ux(s.x(x) - HOOK))), low))
def tub(s): s.c([(8, 68, -90), (46, 100, 0), (88, 100, 0)])
def rise(s): s.c([(4, 97, 11), (100, 14, 66)])
def sweep(s): s.c([(98, 0, -101), (28, 100, -156)])
def lying(s, x, y): s.d(x, y, x + 34, y + 13)
def standing(s, x, y): s.d(x, y, x + 15, y + 38)

def leaf(s, x, y, to, foot=100, straight=None, edge='', land=0):
    top, low = s.y(y) + s.B / 2 - (s.B - 1) * (edge == 'r'), s.y(foot) - s.B / 2; first = last = 0; upright = straight is not None and edge != 'r'; straight = (straight or 0) * (edge != 'r'); upright, post = s.told() or (upright, None)
    for _ in range(16):
        a, b = (s.thick((0, 0), (sin(radians(n)), cos(radians(n)))) / cos(radians(n)) / 2 for n in (first, last)); mid = top - (top - low) * straight
        x0 = s.near(x, a) if not edge else s.x(x) + (s.V / 2 - a) * (1 if edge == 'r' else -1); x1 = s.near(to, b); far = x0 - x1
        if upright and not land and far > tan(radians(STEEP)) * (mid - low): straight = 1 - far / tan(radians(STEEP)) / (top - low)
        if post: straight = max(straight, .01)
        elif straight <= 0 and post is None: straight = 0; upright = upright and far <= tan(radians(STEEP)) * (top - low)
        if post is False: straight = 0
        mid = top - (top - low) * straight; lean = degrees(atan2(far, mid - low)); bend = lean if upright else hypot(far, mid - low) / CIRCLE; first, last = (0, STEP * land) if land else (lean - bend, lean + bend)
    upright, post = s.keep((upright, straight > 0)); s.held |= {len(s.P)} if edge else set(); flow(s, [(x0, top, -90 - first), *([(x0, mid, -90)] if post else []), (x1, low, -90 - last)], (1, 1), cuts=2)

def bead(s, x, y, h, f=1): s.run([(x, y + h, 0, s.k, s.k), (x + h, y, -90, s.k, s.k), (x, y - h, 180, s.k, s.k), (x - h, y, 90, s.k, s.k)], shut=True, f=f)

def sprung(bones):
    for kind, v in bones:
        if kind != 'd' or v[2] - v[0] < 8 or v[3] - v[1] < 25 or any(k in 'bk' and w[0] - 3 < v[0] < w[1] + 3 and abs(w[2] - v[1]) < 4 for k, w in bones): continue
        for k, w in bones:
            if k not in 'lph': continue
            low = w[3] if k == 'l' else w[2]
            if abs(w[0] - v[0]) < 7 and -6 < v[1] - w[1] < .2 * (v[3] - v[1]) and low > v[1] + 20: v[1] += .3 * (v[3] - v[1]); v[0] = w[0] - (w[0] - w[2]) * ((v[1] - w[1]) / (low - w[1])) ** 1.4 if k == 'l' else w[0]; break

def met(bones):
    for (j, a), (k, b) in zip(bones, bones[1:]):
        if j == k == 'd' and a[2] < a[0] - 5 and b[2] > b[0] + 10 and a[3] > a[1] + 10 and b[3] > b[1] + 5 and 0 < hypot(b[0] - a[2], b[1] - a[3]) < 9: a[2:] = b[:2] = [(a[2] + b[0]) / 2, (a[3] + b[1]) / 2]

def otsu(s, a, b, y, left, low, right, up):
    s.bar(a, b, y); top, edge, lx, by, rx, uy = s.y(y) - s.B / 2 + 1, s.x(b) + s.V / 2, s.x(left), s.y(low), s.x(right), s.y(up); span, h = rx - lx, top - by
    rl, rr = min(.25 * h, .30 * span), min(.28 * h, .32 * span, .60 * (uy - by)); cx, cy, x0 = lx + rl, by + rl, edge - s.V
    for _ in range(12):
        rad = atan2(cy - top, cx - x0) - asin(rl / hypot(cx - x0, cy - top)); x0 = edge - hypot(s.V * sin(rad), s.B * cos(rad)) / abs(sin(rad)) / 2
    ang = degrees(rad); px, py = cx + rl * sin(rad), cy - rl * cos(rad); s.held.add(len(s.P))
    flow(s, [(x0, top, ang), (px, py, ang), (lx, cy, -90), (cx, by, 0), (rx - rr, by, 0), (rx, by + rr, 90), (rx, uy, 90)], (1, 1))

def boned(s, row):
    bones = [(bone[0], [float(n) for n in bone[1:].split(',')]) for bone in row.split(';')]
    bones = [(kind, [*sorted(v[:2]), *v[2:]]) if kind in 'bk' else ('b', [*sorted((v[0], v[2])), (v[1] + v[3]) / 2]) if kind == 'd' and abs(v[3] - v[1]) < .06 * abs(v[2] - v[0]) else (kind, v) for kind, v in bones]; sprung(bones); met(bones); bars = [v for kind, v in bones if kind in 'bk']; posts = [(x, v[1], v[2]) for kind, v in bones if kind in 'ph' for x in v[:1]] + [(x, v[2], v[3]) for kind, v in bones if kind == 'q' for x in v[:2]]
    def corner(x, y): return next(((at, h, e) for a, b, h, *_ in bars for e, at in (('l', a), ('r', b)) if abs(h - y) < 2.5 and abs(at - x) < 2.5), next(((at, y, 'l') for at, a, b in posts if abs(at - x) < 2.5 and a - 3 < y < b + 3), (x, y, '')))
    for kind, v in bones:
        at = {'b': lambda: ((v[0], v[2]), (v[1], v[2])), 'p': lambda: ((v[0], v[1]), (v[0], v[2])), 'h': lambda: ((v[0], v[1]),), 'd': lambda: (v[:2], v[2:4]), 'l': lambda: (v[:2], v[2:4]), 'f': lambda: (v[:2], (v[3], v[2])), 's': lambda: (v[:2], v[2:4])}.get(kind)
        if at: s.nodes[len(s.P)] = [(s.x(x), s.y(y)) for x, y in at()]
        if kind in 'kc': s.nodes[len(s.P)], s.nodes[len(s.P) + 1] = [(s.x(x), s.y(v[2])) for x in v[:2]], [(s.x(v[1]), s.y(v[2])), (s.x(v[3]), s.y(v[4]))]
        if kind == 'b': s.bar(*v)
        if kind == 'p': s.post(*v)
        if kind == 'h': hook(s, *v)
        if kind == 'd': s.d(*v)
        if kind == 'l': x, y, edge = corner(*v[:2]); leaf(s, x, y, *v[2:4], v[4] or None, edge, *v[5:])
        if kind == 'f': x, top, low, to = v; to = max(to, min(100, x + 22), x + 15); s.c([(x, top, -90), *foot(s, x, low)[:2], (to, low, 0)])
        if kind == 'o': s.spot(*v)
        if kind == 'k': s.fold(*v)
        if kind == 'c': s.fold(*v)
        if kind == 'r': s.roof(*v)
        if kind == 'q': s.frame(*v)
        if kind == 's': x, y, to, low = v; s.c([(x, y, -90), (to, low, -33)], 'yx')
        if kind == 'z': otsu(s, *v)
