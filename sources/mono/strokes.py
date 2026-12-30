from math import atan2, cos, degrees, hypot, radians, sin, tan
from types import SimpleNamespace
from .flow import flow, places, solve
from . import shared
from .world import world

CAP, LOW, DEEP, OVER, MID, WAIST, HIP, AXIS = 710, 530, -188, 14, 300, 370, 320, 300
TALL = 737
FOOT, HEAD, HIGH = -140, 780, 562
UP, FALL, LIFT = 79, 101, 22
ARCH, CURL = .5523, 48
turn = lambda n: tan(radians(11 * n))
TILT = turn(2)
PEN = {'&': (.955, .9), 'W': (.9, .8), 'w': (.92, .8), 'M': (.98, .88), 'm': (.92, .78), 'K': (1, .95), 'k': (1, .95), 'g': (1, .88), '§': (1, .84), '@': (.92, .75), '#': (.86, .74), '*': (.95, .8), '^': (.88, .8), '/': (.94, .88), '\\': (.94, .88), '|': (.9, .9), '%': (.84, .72), '<': (.9, .82), '>': (.9, .82), '$': (.95, .86)}
BOWL, LOBE, ELBOW, STEM = 476, 455, (120, 126), (80, 64)

PARTS = {}

def strokes(track):
    G = {}

    def on(signs):
        def keep(f):
            for c in signs: G[c] = lambda s, q, c=c: f(s, lambda a, b: a + (b - a) * q, c)
            return f
        return keep

    def bar(s, a, b, y, f=1): s.box(a, y - s.B * f / 2, b, y + s.B * f / 2)
    def post(s, x, a, b, f=1): s.box(x - s.V * f / 2, a, x + s.V * f / 2, b)
    def across(s, dx, dy, f=1): return s.thick((0, 0), (dx, dy), f) * hypot(dx, dy) / abs(dy)
    def upright(s, dx, dy, f=1): return s.thick((0, 0), (dx, dy), f) * hypot(dx, dy) / abs(dx)
    def twin(s, a, y0, b, y1, f=1): s.slant(a, y0, b, y1, f); s.slant(600 - a, y0, 600 - b, y1, f)

    def peak(s, edge, y0, y1, f=1):
        w = s.V
        for _ in range(8): a, b = edge + w / 2, MID + w / 2 - f * (59 + (s.V - 77) * .4); w = across(s, b - a, y1 - y0, f)
        twin(s, a, y0, b, y1, f); return a, b, w

    def leant(s, slope, y0, y1, f=1): w = across(s, slope, 1, f); b = MID - w * .06; twin(s, b - abs(y1 - y0) * slope, y0, b, y1, f); return b - abs(y1 - y0) * slope, b, w

    def spring(x, u, y, top, k=.62, lean=TILT): h = top - u; c = x + h * lean; return [(x, u), (x + h * lean * k, u + h * k), (y - (y - c) * k, top), (y, top)]
    def quarter(a, b, k=.585): return [a, (a[0], a[1] + (b[1] - a[1]) * k), (b[0] - (b[0] - a[0]) * k, b[1]), b]
    def ring(*curves):
        curves = list(curves); done = []
        for c, d in zip(curves, curves[1:] + curves[:1]):
            done.append(c)
            if c[-1] != d[0]: done.append([c[-1], d[0]])
        return done
    back = lambda c: c[::-1]

    CROWN, SIDE = .62, 244; PACE = LOW / 2 / SIDE

    LEFT, RIGHT, HIGH_, LOW_, STOP, OPEN = MID - SIDE, MID + SIDE, CAP + 8, -8, 160, shared.OPEN

    def split(c, t):
        a = [c]
        while len(a[-1]) > 1: a.append([(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a[-1], a[-1][1:])])
        return [x[0] for x in a], [x[-1] for x in a[::-1]]
    def till(c, y):
        lo, hi = (0, 1) if c[0][1] < c[-1][1] else (1, 0)
        for _ in range(40): t = (lo + hi) / 2; lo, hi = (t, hi) if split(c, t)[0][-1][1] < y else (lo, t)
        return split(c, lo)

    def oval(l, r, lo, hi, k):
        m, y = (l + r) / 2, (lo + hi) / 2; q = lambda x, t: quarter((x, y), (m, t), k); return [q(r, hi), back(q(l, hi)), q(l, lo), back(q(r, lo))]
    def shouldered(l, r, lo, hi, k):
        m, y = (l + r) / 2, (lo + hi) / 2; q = lambda x, t: [(x, y), (x, y + (t - y) * k), (m + (x - m) * 4 / 7, t), (m, t)]; return [q(r, hi), back(q(l, hi)), q(l, lo), back(q(r, lo))]
    def whole(s, l, r, lo, hi, k=None): k = k or s.round; s.put(oval(l, r, lo, hi, k)); s.put(oval(l + s.V, r - s.V, lo + s.B, hi - s.B, k), True)

    def sweep(s, l, r, lo, hi, low, end, k=None):
        k = k or s.round
        sides = []
        for o in (oval(l, r, lo, hi, k), oval(l + s.V, r - s.V, lo + s.B, hi - s.B, k)): sides.append([till(o[2], low)[1], o[3], o[0], till(o[1], end)[0]])
        out, into = sides; into = [back(c) for c in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]]); return out[-1][-1][0]

    def slanted(ovals, way, y, lean):
        a = b = y
        for _ in range(30 if lean else 0):
            p, q = (till(o[0], v)[1][0] if way > 0 else till(o[3], v)[0][-1] for o, v in zip(ovals, (a, b))); d = (p[0] - q[0]) * tan(radians(lean)) * way / 2; a, b = y + d, y - d
        return a, b
    def bitten(s, l, r, lo, hi, up, down, k=None, cut=(0, 0)):
        k = k or s.round
        sides, ovals = [], (oval(l, r, lo, hi, k), oval(l + s.V, r - s.V, lo + s.B, hi - s.B, k))
        ups = slanted(ovals, 1, up, cut[0]) if up > ovals[0][0][0][1] else (up, up); downs = (None, None) if down is None else slanted(ovals, -1, down, cut[1])
        for o, up, down in zip(ovals, ups, downs):
            first = [till(o[0], up)[1]] if up > o[0][0][1] else [till(o[3], up)[1], o[0]]; sides.append([*first, o[1], o[2], o[3] if down is None else till(o[3], down)[0]])
        out, into = sides; into = [back(c) for c in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]]); return out[-1][-1], into[0][0]

    def lobe(s, l, r, lo, hi, k=None, m=None):
        k = k or s.round
        V, B = s.V, s.B; m = r - (hi - lo) * SIDE / LOBE if m is None else m; y = (lo + hi) / 2; q = lambda x, t: quarter((x, y), (m, t), k)
        s.put([[(l, hi), (m, hi)], back(q(r, hi)), q(r, lo), [(m, lo), (l, lo)], [(l, lo), (l, lo + B)], [(l, lo + B), (m, lo + B)], back(q(r - V, lo + B)), q(r - V, hi - B), [(m, hi - B), (l, hi - B)], [(l, hi - B), (l, hi)]])

    def stand(s, l, r, top, low=0):
        V, B = s.V, s.B; m = (l + r) / 2; y = top - (r - m) * PACE; q = lambda x, t: quarter((x, y), (m, t), ARCH)
        s.put([[(l + V, y), (l, y)], q(l, top), back(q(r, top)), [(r, y), (r, low)], [(r, low), (r - V, low)], [(r - V, low), (r - V, y)], q(r - V, top - B), back(q(l + V, top - B))])

    def mirror(s): s.P[:] = [[tuple((600 - x, y) for x, y in k)[::-1] for k in p][::-1] for p in s.P]

    def zigzag(s, edge, tall, f):
        w = s.V
        for _ in range(8): foot = MID - (MID - edge) * .46; a = edge + w / 2; w = across(s, foot - a, tall, f)
        twin(s, a, tall, foot - w * .26, 0, f); twin(s, MID, tall * .86, foot + w * .26, 0, f)

    def limb(s, a, y, b, end, f=1):
        h, w = upright(s, b - a, end - y, f), across(s, b - a, end - y, f)
        s.poly([(a, y - h / 2), (b + w / 2, end), (b - w / 2, end), (a, y + h / 2)])

    def fork(s, left, tall, slope, top, foot, f=1):
        edge = left + s.V; w = across(s, slope, 1, f); b = top - w / 2; low = tall - (b - edge) / slope; d = (foot - w / 2 - edge - low * slope) / 2
        limb(s, edge - 8, low - 8 / slope, b, tall, f); s.slant(edge + d, low + d / slope, foot - w / 2, 0, f)

    @on('A')
    def A_(s, z, c): a, b, w = peak(s, z(26, 16), 0, CAP); y = z(240, 232); x = a + (b - a) * y / CAP; bar(s, x, 600 - x, y)

    @on('V')
    def V_(s, z, c): peak(s, z(22, 14), CAP, 0)
    @on('v')
    def v_(s, z, c): leant(s, z(TILT, tan(radians(19.4))), LOW, 0)
    @on('^')
    def hat(s, z, c): leant(s, TILT, 380, CAP)
    @on('W')
    def W_(s, z, c): zigzag(s, z(20, 10), CAP, 1)
    @on('w')
    def w_(s, z, c): zigzag(s, z(14, 6), LOW, 1)

    @on('M')
    def M_(s, z, c):
        V = s.V / min(1, z(*PEN['M'])); l, r = z(56, 42), 600 - z(56, 42); flat, T, foot, half, lean = .74 * s.V, .92 * s.V, CAP * shared.FOOT, (r - l) / 2, .4
        for _ in range(40): h = T * hypot(1, lean); lean = (half - 1.5 * flat + h) / (CAP - foot)
        inner = CAP - (h - flat + V) / lean
        s.poly([(l, 0), (l, CAP), (l + flat, CAP), (MID, CAP - (half - flat) / lean), (r - flat, CAP), (r, CAP), (r, 0), (r - V, 0), (r - V, inner), (MID + flat / 2, foot), (MID - flat / 2, foot), (l + V, inner), (l + V, 0)])

    @on('NИи')
    def N_(s, z, c):
        tall, l = (LOW, z(*STEM)) if c == 'и' else (CAP, z(64, 52)); r, flat, T, k = 600 - l, .75 * s.V, .94 * s.V, .7
        for _ in range(40): d = (T * hypot(1, k) - flat) / k; k = (r - l - flat) / (tall - d)
        up = tall - (s.V - flat) / 2 / k - d / 2; s.box(l, 0, l + s.V, up); s.box(r - s.V, tall - up, r, tall); s.poly([(l, tall - d), (l, tall), (l + flat, tall), (r, d), (r, 0), (r - flat, 0)])
        if c != 'N': mirror(s)

    @on('Hн')
    def H_(s, z, c):
        tall, e, y = (LOW, z(*STEM), LOW / 2 + 10) if c == 'н' else (CAP, z(64, 52), WAIST); bar(s, e, 600 - e, y)
        for x in (e + s.V / 2, 600 - e - s.V / 2): post(s, x, 0, tall)

    @on('K')
    def K_(s, z, c): e, foot = z(64, 46), z(562, 594); post(s, e + s.V / 2, 0, CAP); fork(s, e, CAP, turn(3.5), e + (foot - e) / shared.BASIS, foot)

    @on('k')
    def k_(s, z, c): e = z(*STEM); post(s, e + s.V / 2, 0, TALL); fork(s, e, LOW, turn(4), z(546, 572), z(560, 588))

    @on('Xx')
    def X_(s, z, c):
        tall, e, g = (CAP, z(42, 28), z(56, 38)) if c == 'X' else (LOW, z(70, 44), z(82, 56)); w = s.V
        for _ in range(8): w = across(s, 600 - e - g - w, tall)
        twin(s, e + w / 2, 0, 600 - g - w / 2, tall)

    @on('Yү')
    def Y_(s, z, c):
        CAP, foot = (LOW, DEEP + 12) if c == 'ү' else (710, 0); y = z(292, 286) + CAP - 710; e = MID - s.V / 2 - turn(2.5) * (CAP - y); w = across(s, turn(2.5), 1); k = 1 / turn(2.5)
        for f in (lambda x: x, lambda x: 600 - x): s.poly([(f(a), b) for a, b in ((e, CAP), (e + w, CAP), (MID, CAP - (MID - e - w) * k), (MID, y - 1), (MID - s.V / 2, y - 1), (MID - s.V / 2, y))])
        post(s, MID, foot, y)

    @on('yУ')
    def y_(s, z, c):
        up, top = (180, CAP) if c == 'У' else (0, LOW); slope = z(TILT, tan(radians(19.4))); a, foot = MID - (top - up) * slope, (0 if up else DEEP + 12) + s.B / 2; g = z(-112, -109.4)
        s.slant(a, top, MID, up); s.run([(600 - a, top, g), (MID - 36 * slope, up - 36, g), (z(200, 196), foot, 180), (z(122, 102), foot, 180)], cut=(('y', top), 0))

    @on('Zz')
    def Z_(s, z, c):
        tall, e, (a, b) = (CAP, z(LEFT, 48), shared.DRAWN_IN) if c == 'Z' else (LOW, z(80, 66), (0, 0)); w = s.V; top = 600 - e - b
        for _ in range(8): w = across(s, top - e - w, tall - 2 * s.B)
        bar(s, e + a, top, tall - s.B / 2); bar(s, e, 600 - e, s.B / 2); s.slant(e + w / 2, s.B - 1, top - w / 2, tall - s.B + 1)

    @on('EFLГг')
    def E_(s, z, c):
        if c in 'Гг': tall = CAP if c == 'Г' else LOW; e = z(110, 100); post(s, e + s.V / 2, 0, tall); return bar(s, e, z(528, 536), tall - s.B / 2)
        e, r = z(96, 86) + (8 if c == 'F' else 0), z(532, 540); post(s, e + s.V / 2, 0, CAP)
        if c != 'L': bar(s, e, r, CAP - s.B / 2); bar(s, e, r - 22, WAIST)
        if c != 'F': bar(s, e, r, s.B / 2)

    @on('Tт')
    def T_(s, z, c): tall = LOW if c == 'т' else CAP; bar(s, LEFT, RIGHT, tall - s.B / 2); post(s, MID, 0, tall)
    @on('I')
    def I_(s, z, c): bar(s, 96, 504, CAP - s.B / 2); bar(s, 96, 504, s.B / 2); post(s, MID, 0, CAP)

    @on('1')
    def one(s, z, c):
        x, d = z(322, 318), 103; left = x - s.V / 2; post(s, x, 0, CAP); bar(s, z(88, 78), RIGHT, s.B / 2); s.box(z(88, 78), CAP - d - s.B, x, CAP - d)
        s.put([quarter((left, CAP), (left - 111, CAP - d), .8), [(left - 111, CAP - d), (left + 1, CAP - d)], [(left + 1, CAP - d), (left + 1, CAP)], [(left + 1, CAP), (left, CAP)]])

    def arc(s, lean, tall): long = lambda n, h: h / cos(radians(11 * n)); d = long(lean, tall) / long(2, CAP - s.B + 1); return turn(lean + d), turn(lean - d), 11 * (lean + d), 11 * (lean - d), tall * turn(lean)
    @on('4')
    def four(s, z, c):
        low = STOP + s.B - 1; flat, steep, a, b, far = arc(s, 3, CAP - low); x = LEFT + across(s, flat, 1) / 2; top = x + far; right = top + across(s, steep, 1) / 2
        post(s, right - s.V / 2, 0, CAP); bar(s, LEFT, RIGHT, STOP + s.B / 2); flow(s, [(top, CAP, -90 - b), (x, low, -90 - a)], (1, 1))

    @on('r')
    def r_(s, z, c):
        l, foot, arm = z(66, 56), z(470, 492), z(576, 584); x = z(203, 182); y, m = LOW - s.B - z(196, 180), x + s.V + z(172, 166); s.box(l, 0, foot, s.B); s.box(x, 0, x + s.V, LOW); s.box(l, LOW - s.B, x + s.V, LOW)
        s.put([[(x, y), (x, y + 1)], quarter((x, y + 1), (m, LOW), s.round), [(m, LOW), (arm, LOW)], [(arm, LOW), (arm, LOW - s.B)], [(arm, LOW - s.B), (m, LOW - s.B)], back(quarter((x + s.V, y), (m, LOW - s.B), s.round)), [(x + s.V, y), (x, y)]])

    def cross(s, x): y = LOW - s.B / 2; h = TALL - y; bar(s, x - h, x + h, y)
    @on('f')
    def f_(s, z, c): x, e, y = 292, z(*ELBOW), TALL - s.B / 2; s.run([(x, 0, 90), (x, y - e, 90), (x + e, y, 0), (z(536, 544), y, 0)]); cross(s, x)
    @on('t')
    def t_(s, z, c): x, e = 292, z(*ELBOW); s.run([(x, TALL, -90), (x, s.B / 2 + e, -90), (x + e, s.B / 2, 0), (z(536, 544), s.B / 2, 0)]); cross(s, x)
    @on('lι')
    def l_(s, z, c): x, e = z(286, 288), z(*ELBOW); tall = LOW if c == 'ι' else TALL; s.box(x - s.V / 2 - z(137, 126), tall - s.B, x, tall); s.run([(x, tall, -90), (x, s.B / 2 + e, -90), (x + e, s.B / 2, 0), (z(536, 544), s.B / 2, 0)])

    @on('/\\')
    def slash(s, z, c): d = (HEAD - FOOT) * TILT / 2 * (1 if c == '/' else -1); s.slant(MID - d, FOOT, MID + d, HEAD)
    @on('|')
    def pipe(s, z, c): post(s, MID, FOOT - 8, HEAD + 8)
    @on('[]')
    def square(s, z, c):
        a, b = z(154, 132), z(448, 470); f = 1
        if c == '[': x = a + s.V / 2
        else: a, b = 600 - b, 600 - a; x = b - s.V / 2
        post(s, x, FOOT, HEAD); bar(s, a, b, HEAD - s.B * f / 2, f); bar(s, a, b, FOOT + s.B * f / 2, f)
    @on('()')
    def bow(s, z, c):
        v, b = ends(s); flow(s, [(z(438, 432), HEAD, -136), (z(186, 170) + v, None, -90), (z(438, 432), FOOT, -44)], (1, 1))
        if c == ')': mirror(s)

    @on('<>')
    def wedge(s, z, c):
        a, b, rise = 80, 520, 236; h = upright(s, b - a, rise); k = h / 2 + 3; slope = (rise - k) / (b - a); x = (lambda v: v) if c == '<' else (lambda v: 600 - v); y = AXIS
        s.poly([(x(b), y - rise), (x(a), y - k), (x(a), y + k), (x(b), y + rise), (x(b), y + rise - h), (x(b - (rise - h) / slope), y), (x(b), y - rise + h)])
    @on('=')
    def same(s, z, c): bar(s, 86, 514, AXIS + z(102, 108)); bar(s, 86, 514, AXIS - z(102, 108))
    @on('-')
    def dash(s, z, c): bar(s, 114, 486, AXIS)
    @on('+')
    def plus(s, z, c): bar(s, 68, 532, AXIS); post(s, MID, AXIS - 232, AXIS + 232)
    @on('_')
    def rule(s, z, c): bar(s, 60, 540, -s.B / 2 - 10)
    @on('*')
    def star(s, z, c):
        for k in range(5): d, e = cos(radians(90 + 72 * k)), sin(radians(90 + 72 * k)); s.run([(MID - d * 8, 296 - e * 8, 90 + 72 * k), (MID + d * 236, 296 + e * 236, 90 + 72 * k)])

    @on('#')
    def grid(s, z, c):
        d = CAP * turn(1) / 2
        for x in (202, 398): s.slant(x - d, 0, x + d, CAP)
        for y, a in ((CAP / 3, -16), (CAP * 2 / 3, 16)): bar(s, 60 + a, 540 + a, y)
    @on('nhu')
    def n_(s, z, c):
        l = z(*STEM); s.box(l, 0, l + s.V, TALL if c == 'h' else LOW); stand(s, l, 600 - l, LOW)
        if c == 'u': s.P[:] = [[tuple((600 - x, LOW - y) for x, y in k) for k in p] for p in s.P]

    @on('m')
    def m_(s, z, c):
        l = z(38, 24); step = (600 - 2 * l - s.V) / 2; s.box(l, 0, l + s.V, LOW)
        for x in (l, l + step): stand(s, x, x + step + s.V, LOW)

    def ends(s): return s.V / 2, s.B / 2
    def hip(a, b, full=.275): return a[0] + (b[0] - a[0]) * full, a[1] + (b[1] - a[1]) * (1 - full), None

    def curl(s, z):
        v, b = ends(s); left, right, high = z(54, 44), z(478, 502), z(380, 366); k = (left + right + 614) / 2
        return right, k, [(k - left - 11 - v, high, FALL), (None, LOW + OVER - b, 180), (k - right + v, None, -90), (300, 267, -11), (k - left - v, None, -90), (None, b - OVER, 180), (k - right - 14 + v, LOW - high, FALL)]
    def armed(R, V, t):
        if t <= 0: return R
        (xo, _), (xi, _) = R[-1][1], R[-1][0]; (xt, yt), (xm, ym) = R[0][-1], R[-2][0]; lean = radians(shared.CUT); o = xo + 6, max(398 + V * sin(lean) / 2, 366 + V * sin(lean)); n = o[0] + V * cos(lean), o[1] - V * sin(lean); a, b, q = (yt - o[1]) * tan(lean), (ym - n[1]) * tan(lean), .6
        N = [[o, (o[0] + a * q, o[1] + (yt - o[1]) * q), (xt - (xt - o[0] - a) * q, yt), (xt, yt)], *R[1:-2], [(xm, ym), (xm - (xm - n[0] - b) * q, ym), (n[0] + b * q, n[1] + (ym - n[1]) * q), n], [n, o]]
        return [[tuple(p + (q - p) * t for p, q in zip(u, v)) for u, v in zip(e, f, strict=True)] for e, f in zip(R, N, strict=True)]
    @on('a')
    def a_(s, z, c):
        right, k, nodes = curl(s, z); v = s.V / 2; line = flow(s, [(None if x is None else k - x, y, 180 - a) for x, y, a in nodes[:5]] + [(None, s.B / 2, 0), (right - v, z(206, 214), 90)], (1, 0)); s.box(right - s.V, 0, right, line[2]['a'][1]); s.box(right - s.V / 2, 0, right + 34, s.B); s.P[0] = armed(s.P[0], s.V, z(0, 1)); s.P[:] = [[tuple((x + 14, y) for x, y in e) for e in k] for k in s.P]

    @on('s')
    def s_(s, z, c):
        v, b = ends(s); cut = 90 + shared.CUT; left, right = z(74, 62) + v, z(520, 536) - v
        flow(s, [(z(476, 482), z(399, 393), cut), (z(306, 308), LOW + OVER - b, 180), (left + z(32, 26), z(392, 388), -90), (z(300, 302), z(272, 272), None), (right, z(146, 150), -90), (z(304, 304), b - OVER, 180), (z(108, 108), z(133, 141), cut)], (0, 0))
    @on('§')
    def section(s, z, c):
        n = len(s.P); tall, mid, a = 393.5, 332.5, z(27.3, 28.4); line = lambda x: (x, z(92, 98) - x * tan(radians(a)), -a)
        way = [(z(143, 149), 208, 90), (0, tall - s.B / 2, 180), (-z(141, 147), 228, -90), line(z(-53, -49)), line(z(105, 101)), (z(175, 180), z(-42, -46), -90)]
        end = places(solve([(x, y, radians(d)) for x, y, d in way])[2], 101)[0][72]
        flow(s, [(MID + x, mid + y, d) for x, y, d in way] + [(MID - end.real, mid - end.imag, -149)], (1, 0)); s.P += [[[(600 - x, 2 * mid - y) for x, y in e] for e in p] for p in s.P[n:]]
    def swapped(n): return [(None if x is None else 600 - x, y, 180 - a) for x, y, a in n]
    @on('S$')
    def S_(s, z, c):
        v, b = ends(s); cut = 90 + shared.CUT; flow(s, [(z(478, 470), z(543, 530), cut), (z(282, 285), HIGH_ - b, 180), (z(70, 58) + v, z(529, 522), -90), (z(291, 294), z(366, 363), None), (z(540, 552) - v, z(185, 192), -90), (306, LOW_ + b, 180), (z(82, 98), z(182, 191), cut)], (0, 0))
        if c == '$': s.P[:] = [[tuple((x, 355 + (y - 355) * .94) for x, y in k) for k in p] for p in s.P]; s.box(300 - v, -86, 300 + v, 796)

    @on('o')
    def o_(s, z, c): whole(s, LEFT, RIGHT, -OVER, LOW + OVER)
    @on('c')
    def c_(s, z, c): bitten(s, LEFT, RIGHT, -OVER, LOW + OVER, z(388, 386), z(142, 144), cut=(shared.CUT, shared.CUT))
    @on('e')
    def e_(s, z, c): y = min(263, round(z(278, 275) - s.B / 2)); bitten(s, LEFT, RIGHT, -OVER, LOW + OVER, y, z(160, 162)); s.box(LEFT + s.V / 2, y, RIGHT - s.V / 2, y + s.B)
    @on('OQ0')
    def O_(s, z, c):
        if c != '0' or s.plain: l = LEFT if c == '0' else 42; whole(s, l, 600 - l, LOW_, HIGH_, CROWN)
        else: l = LEFT - 16; s.put(shouldered(l, 600 - l, LOW_, HIGH_, shared.SHOULDER)); s.put(shouldered(l + s.V, 600 - l - s.V, LOW_ + s.B, HIGH_ - s.B, 3 / 4), True)
        if c == '0': s.gem(MID, 355, z(178, 158), z(178, 158) * TILT)
        if c == 'Q': lean = radians(shared.LEAN); w, x, low = s.V / cos(lean), MID + 20, z(-42, -57); d = (231 - low) * tan(lean); s.poly([(x - w / 2, 231), (x + w / 2, 231), (x + w / 2 + d, low), (x - w / 2 + d, low)])
    @on('D')
    def D_(s, z, c): l, r = z(84, 70), z(558, 562); s.box(l, 0, l + s.V, CAP); lobe(s, l, r, 0, CAP, CROWN, r - 258)
    def cup(s, l, r, lo, hi, stop=None, inner=None, lean=0):
        sides, rims = [], ((l, r, lo), (l + s.V, r - s.V, lo + s.B)); y = lo + (r - l) / 2 * PACE; left = [back(quarter((a, y), ((a + b) / 2, c), s.round)) for a, b, c in rims]; u = v = stop
        for _ in range(30 if lean else 0): p, q = till(left[0], u)[0][-1], till(left[1], v)[0][-1]; d = (q[0] - p[0]) * tan(radians(lean)) / 2; u, v = stop - d, stop + d
        for (a, b, c), far, end in zip(rims, left, (u, v)): near = quarter((b, y), ((a + b) / 2, c), s.round); sides.append([[(b, inner or hi), (b, y)], near, far if stop is None else till(far, end)[0], *([[(a, y), (a, hi)]] if stop is None else [])])
        out, into = sides; into = [back(c) for c in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])
    @on('U')
    def U_(s, z, c): cup(s, LEFT, RIGHT, LOW_, CAP)
    @on('J')
    def J_(s, z, c): r = z(508, 522); s.box(r - s.V - z(160, 154), CAP - s.B, r, CAP); cup(s, r - 600 + 2 * z(*STEM), r, LOW_, CAP, z(140, 138), lean=OPEN)
    def pair(s, z): part = z(.9, .92); tall = (HIGH_ - LOW_ + s.B) / (1 + part); return (MID - SIDE * part, MID + SIDE * part, HIGH_ - tall * part, HIGH_), (LEFT, RIGHT, LOW_, LOW_ + tall)
    def turned_(p, q, flank, kv, kh): return [p, (p[0], p[1] + (q[1] - p[1]) * kv), (q[0] + (p[0] - q[0]) * kh, q[1]), q] if flank else [p, (p[0] + (q[0] - p[0]) * kh, p[1]), (q[0], q[1] + (p[1] - q[1]) * kv), q]
    def ring_of(l, r, lo, hi, y, up, down): return [turned_((r, y), (MID, hi), 1, *up), turned_((MID, hi), (l, y), 0, *up), turned_((l, y), (MID, lo), 1, *down), turned_((MID, lo), (r, y), 0, *down)]
    @on('8')
    def eight(s, z, c):
        if s.plain:
            for ring in pair(s, z): whole(s, *ring)
            return
        for (l, r, lo, hi), wide, move, up, down in zip(pair(s, z), (shared.SEAT * shared.HEAD / z(.9, .92), shared.SEAT), (shared.RISES, shared.SINKS), ((.6, .6), (.62, .5)), ((.62, .5), (.6, .6))):
            half = (r - l) / 2 * wide; y = (lo + hi) / 2 + (hi - lo) * move; s.put(ring_of(MID - half, MID + half, lo, hi, y, up, down)); s.put(ring_of(MID - half + s.V, MID + half - s.V, lo + s.B, hi - s.B, y, (.62, .6), (.62, .6)), True)
    @on('C')
    def C_(s, z, c): bitten(s, 42, 558, LOW_, HIGH_, z(528, 526), z(182, 184), CROWN, (OPEN, OPEN))
    @on('G')
    def G_(s, z, c):
        o, i = ovals = oval(42, 558, LOW_, HIGH_, CROWN), oval(42 + s.V, 558 - s.V, LOW_ + s.B, HIGH_ - s.B, CROWN); a, b = slanted(ovals, 1, z(528, 526), OPEN); above, inside = till(o[0], a)[1], till(i[0], b)[1]
        T, top = s.B, HIGH_ / 2; r = 42 + (above[0][0] - 42) * shared.BASIS; near = lambda e: [(MID + (x - MID) * (1 - (558 - r) / (e[-1][0] - MID)), y) for x, y in e]; swap = lambda e: [(y, x) for x, y in e]; low, rise = swap(till(swap(near(o[3])), r - T)[0]), till(near(i[3]), top - T)[0]
        s.put([above, o[1], o[2], low, [low[-1], (r - T, 0)], [(r - T, 0), (r, 0)], [(r, 0), (r, top)], [(r, top), (MID, top)], [(MID, top), (MID, top - T)], [(MID, top - T), rise[-1]], *(back(e) for e in (rise, i[2], i[1], inside)), [inside[0], above[0]]])

    def headed(s, z, *way):
        top = pair(s, z)[0]; v, y = s.V / 2, (top[2] + top[3]) / 2; sides = []
        for o in (oval(*top, s.round), oval(top[0] + s.V, top[1] - s.V, top[2] + s.B, top[3] - s.B, s.round)): sides.append([[(o[1][-1][0], CAP - STOP - CURL), o[1][-1]], back(o[1]), back(o[0])])
        out, into = sides; into = [back(q) for q in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])
        a, end = (top[1] - v, y + 1), way[-1]; flow(s, [(*a, -90), *(way[:-1] or [((a[0] + end[0]) / 2, (a[1] + end[1]) / 2, None)]), end])
    @on('2')
    def two(s, z, c):
        v, b = ends(s); headed(s, z, (LEFT + v, 2 * b - 1, -90)); s.box(LEFT, 0, RIGHT, 2 * b)
    def bows(s, up, low, above, below, x):
        V, B = s.V, s.B
        for (l, r, lo, hi), high in ((up, True), (low, False)):
            sides = []
            for o in (oval(l, r, lo, hi, s.round), oval(l + V, r - V, lo + B, hi - B, s.round)): sides.append([till(back(o[1]), above)[1], back(o[0]), back(o[3])] if high else [back(o[0]), back(o[3]), till(back(o[2]), below)[0]])
            out, into = sides; into = [back(q) for q in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])
        s.box(x, up[2], MID + 1, low[3])
    @on('3')
    def three(s, z, c):
        bows(s, *pair(s, z), CAP - STOP, STOP, z(241, 226))
    @on('5')
    def five(s, z, c):
        if s.plain:
            end, lean = 294, turn(.5); l = sweep(s, LEFT, RIGHT, LOW_, LOW_ + BOWL, STOP, end); d, w = (CAP - end) * lean, across(s, lean, 1)
            s.poly([(l, end), (l + d, CAP), (l + d + w, CAP), (l + w, end)]); s.box(l + d, CAP - s.B, z(520, 530), CAP); return
        l, r, low, top = LEFT - shared.BOWL[0], RIGHT + shared.BOWL[1], LOW_, LOW_ + BOWL; y = (low + top) / 2; ray, lean = tan(radians(shared.RAY)), tan(radians(shared.STEM)); arc = lambda x, h: [(MID, h), (MID + (x - MID) * s.round, h), (x, y + (h - y) * s.round), (x, y)]
        def cut(c, way):
            a, b = 0, 1
            for _ in range(50):
                k = (a + b) / 2; q = split(c, k)[0][-1]; a, b = (k, b) if (q[1] - y) * way > (MID - q[0]) * ray else (a, k)
            return split(c, a)[0]
        over, under, high, deep = cut(arc(l, low), -1), cut(arc(l + s.V, low + s.B), -1), cut(arc(l, top), 1), cut(arc(l + s.V, top - s.B), 1)
        s.put([[over[3], under[3]], back(under), arc(r - s.V, low + s.B), back(arc(r - s.V, top - s.B)), deep, [deep[3], high[3]], back(high), arc(r, top), back(arc(r, low)), over])
        b, by = deep[3]; xr = b + (CAP - by) * lean; x = xr - s.V; a = (x - (CAP - y - MID * ray) * lean) / (1 + ray * lean)
        s.poly([(a, y + (MID - a) * ray), (x, CAP), (xr, CAP), (b, by)]); s.box(x, CAP - s.B, r - (r - l) * shared.BAR, CAP)

    def loop(s, l, r, lo, hi, f=1):
        m = (l + r) / 2
        for a, w in ((l, 1), (r, -1)): flow(s, [(m + w, lo, 90 + 90 * w), (a, None, 90), (m + w, hi, 90 - 90 * w)], f=f)

    @on('PRB')
    def P_(s, z, c):
        l, r, hip = z(62, 52) if c == 'B' else z(84, 70), z(548, 554), HIP - s.B / 2; s.box(l, 0, l + s.V, CAP)
        if c == 'B': wide = z(566, 572); lobe(s, l, l + (wide - l) / shared.BASIS, WAIST - s.B / 2, CAP); lobe(s, l, wide, 0, WAIST + s.B / 2)
        else: lobe(s, l, r, hip, CAP)
        if c == 'R': leg(s, l, r, HIP)
    def leg(s, l, r, hip): lean = tan(radians(shared.LEAN)); w = s.V / cos(radians(shared.LEAN)); foot = l + (r - l) * shared.BASIS; s.poly([(foot - w - hip * lean, hip), (foot - hip * lean, hip), (foot, 0), (foot - w, 0)])

    @on('69')
    def nine(s, z, c):
        y, top, low = LOW_ + BOWL / 2, HIGH_ - BOWL / 2, HIGH_ - BOWL + z(0, 6); k, fall = s.round, (z(s.round, .78), z(s.round, .44))
        if s.plain: whole(s, LEFT, RIGHT, HIGH_ - BOWL, HIGH_)
        else:
            for x, t, hole in ((0, 0, False), (s.V, s.B, True)): s.put([turned_((RIGHT - x, top), (MID, HIGH_ - t), 1, k, k), turned_((MID, HIGH_ - t), (LEFT + x, top), 0, k, k), turned_((LEFT + x, top), (MID, low + t), 1, k, k), turned_((MID, low + t), (RIGHT - x, top), 0, *((k, k) if hole else fall))], hole)
        sides = []
        for x, t in ((0, 0), (s.V, s.B)): high = y + (z(0, 40) if x and not s.plain else 0); sides.append([[(RIGHT - x, top), (RIGHT - x, high)], quarter((RIGHT - x, high), (MID, LOW_ + t), s.round), till(back(quarter((LEFT + x, y), (MID, LOW_ + t), s.round)), STOP)[0]])
        out, into = sides; into = [back(q) for q in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])
        if c == '6': s.P[:] = [[tuple((600 - x, CAP - q) for x, q in k) for k in p] for p in s.P]
    @on('&')
    def also(s, z, c):
        v, b = ends(s); x, (sx, sy) = z(532, 536), (z(184, 187), z(439, 436)); a = degrees(atan2(sy, sx - x)); mid = z(386, 382)
        flow(s, [(x, 0, a), (sx, sy, a), (z(126, 130), z(566, 562), 90), (z(242, 253), HIGH_ - b, 0), (z(358, 377), z(570, 567), -90), (x + (sx - x) * mid / sy, mid, None), (z(58, 67), z(180, 184), -90), (z(236, 244), LOW_ + b, 0), (z(522, 534), z(326, 325), 90)], (1, 1))
    @on('?')
    def query(s, z, c):
        foot = s.foot(MID); low = max(z(201, 215), foot + 8); flow(s, [(z(104, 107), z(495, 488), 90), (z(322, 320), HIGH_ - s.B / 2, 0), (z(511, 509), z(518, 516), -90), (385, z(358, 362), None), (MID, low, -90)], (1, 1)); s.box(MID - s.V / 2, foot, MID + s.V / 2, low + 1)

    @on('bdpq')
    def b_(s, z, c):
        L = z(72, 60); s.box(L, 0 if c in 'bd' else DEEP + 12, L + s.V, TALL if c in 'bd' else LOW); whole(s, L, L + 478, 0, LOW, ARCH)
        if c in 'dq': mirror(s)

    @on('g')
    def g_(s, z, c):
        V, B = s.V, s.B; l, r = z(104, 92), z(474, 486); m = (l + r) / 2; whole(s, l, r, 160, LOW); s.box(m, LOW - B, 556, LOW)
        def turnabout(x, n, lo, hi, far):
            y, e = (lo + hi) / 2, (hi - lo) / 2; g = 1 if n > x else -1; q = lambda a, t, f: quarter((a, y), (x + g * f, t), .5523); out, into = e * 1.111, (e - B) * 1.111 + V
            line = [q(x, hi, out), [(x + g * out, hi), (far, hi)], [(far, hi), (far, hi - B)], [(far, hi - B), (x + g * into, hi - B)], back(q(x + g * V, hi - B, into)), q(x + g * V, lo + B, into), [(x + g * into, lo + B), (far, lo + B)], [(far, lo + B), (far, lo)], [(far, lo), (x + g * out, lo)], back(q(x, lo, out))]; s.put(line)
        for x, n in ((300 - SIDE, 1000), (300 + SIDE, 0)): turnabout(x, n, -204, B, MID + (2 if n else -2))
        turnabout(z(92, 84), 1000, 0, 160 + B, m)

    @on('@')
    def at(s, z, c):
        f = 1; v, b = s.V * f / 2, s.B * f / 2; r, l, hi, lo = z(570, 578) - v, z(222, 208) + v, z(504, 512) - b, z(128, 122) + b; e, t, d = z(30, 18) + v, 672 - b, b - 48
        flow(s, [(r, z(138, 132), 90), (r, 384, 90), (None, t, 180), hip((e, 312), (330, t), .29), (e, None, -90), hip((e, 312), (330, d), .29), (None, d, 0), (z(518, 520), z(48, 42), 44)], f=f)
        loop(s, l, r - z(14, 10), lo, hi, f)

    @on('7')
    def seven(s, z, c):
        tall = CAP - s.B + 1; flat, steep, a, b, far = arc(s, 2, tall); x = RIGHT - across(s, flat, 1) / 2; s.box(LEFT, CAP - s.B, RIGHT, CAP); flow(s, [(x, tall, -90 - a), (x - far, 0, -90 - b)], (1, 1))

    world(SimpleNamespace(**{**globals(), **locals()}))
    PARTS.update(locals()); return G
