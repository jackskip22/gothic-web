from math import atan2, cos, degrees, hypot, radians, sin, tan
from .flow import flow, solve

CAP, LOW, DEEP, OVER, MID, WAIST, AXIS = 710, 530, -164, 12, 300, 370, 300
FOOT, HEAD, HIGH = -140, 780, 562
UP, FALL, LIFT = 78.9, 101.1, 22.2
turn = lambda n: tan(radians(11.1 * n))
TILT = turn(2)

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

    ROUND, CROWN, SIDE = .6, .62, 244; PACE = (LOW / 2 + OVER) / SIDE

    LEFT, RIGHT, HIGH_, LOW_, STOP = MID - SIDE, MID + SIDE, CAP + 16, -16, 160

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
    def whole(s, l, r, lo, hi, k=ROUND): s.put(oval(l, r, lo, hi, k)); s.put(oval(l + s.V, r - s.V, lo + s.B, hi - s.B, k), True)

    def sweep(s, l, r, lo, hi, low, end, k=ROUND):
        sides = []
        for o in (oval(l, r, lo, hi, k), oval(l + s.V, r - s.V, lo + s.B, hi - s.B, k)): sides.append([till(o[2], low)[1], o[3], o[0], till(o[1], end)[0]])
        out, into = sides; into = [back(c) for c in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]]); return out[-1][-1][0]

    def bitten(s, l, r, lo, hi, up, down, k=ROUND):
        sides = []
        for o in (oval(l, r, lo, hi, k), oval(l + s.V, r - s.V, lo + s.B, hi - s.B, k)):
            first = [till(o[0], up)[1]] if up > o[0][0][1] else [till(o[3], up)[1], o[0]]; sides.append([*first, o[1], o[2], o[3] if down is None else till(o[3], down)[0]])
        out, into = sides; into = [back(c) for c in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])

    def lobe(s, l, m, r, lo, hi, k=ROUND):
        V, B = s.V, s.B; y = (lo + hi) / 2; q = lambda x, t: quarter((x, y), (m, t), k)
        s.put([[(l, hi), (m, hi)], back(q(r, hi)), q(r, lo), [(m, lo), (l, lo)], [(l, lo), (l, lo + B)], [(l, lo + B), (m, lo + B)], back(q(r - V, lo + B)), q(r - V, hi - B), [(m, hi - B), (l, hi - B)], [(l, hi - B), (l, hi)]])

    def stand(s, l, r, top, low=0):
        V, B = s.V, s.B; m = (l + r) / 2; y = top - (r - m) * PACE; q = lambda x, t: quarter((x, y), (m, t), ROUND)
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
    def hat(s, z, c): leant(s, TILT, 380, CAP, z(.88, .8))
    @on('W')
    def W_(s, z, c): zigzag(s, z(20, 10), CAP, z(.9, .8))
    @on('w')
    def w_(s, z, c): zigzag(s, z(14, 6), LOW, z(.92, .8))

    @on('M')
    def M_(s, z, c):
        f, e = z(.98, .88), z(56, 42); w = across(s, TILT, 1, f); a, b = e + w / 2, MID
        for x in (e + s.V * f / 2, 600 - e - s.V * f / 2): post(s, x, 0, CAP, f)
        twin(s, a, CAP, b, CAP - (b - a) / TILT, f)

    @on('N')
    def N_(s, z, c):
        e = z(64, 52); w = s.V
        for _ in range(8): w = across(s, 600 - 2 * e - w, CAP)
        for x in (e + s.V / 2, 600 - e - s.V / 2): post(s, x, 0, CAP)
        s.slant(e + w / 2, CAP, 600 - e - w / 2, 0)

    @on('H')
    def H_(s, z, c):
        e = z(64, 52); bar(s, e, 600 - e, WAIST)
        for x in (e + s.V / 2, 600 - e - s.V / 2): post(s, x, 0, CAP)

    @on('K')
    def K_(s, z, c): e = z(66, 52); post(s, e + s.V / 2, 0, CAP); fork(s, e, CAP, turn(3.5), z(552, 564), z(562, 578))

    @on('k')
    def k_(s, z, c): e = z(84, 66); post(s, e + s.V / 2, 0, CAP); fork(s, e, LOW, turn(4), z(546, 560), z(560, 574), z(1, .92))

    @on('Xx')
    def X_(s, z, c):
        tall, e, g = (CAP, z(42, 28), z(56, 38)) if c == 'X' else (LOW, z(70, 44), z(82, 56)); w = s.V
        for _ in range(8): w = across(s, 600 - e - g - w, tall)
        twin(s, e + w / 2, 0, 600 - g - w / 2, tall)

    @on('Y')
    def Y_(s, z, c):
        y = z(292, 286); e = MID - s.V / 2 - turn(2.5) * (CAP - y); w = across(s, turn(2.5), 1); k = 1 / turn(2.5)
        for f in (lambda x: x, lambda x: 600 - x): s.poly([(f(a), b) for a, b in ((e, CAP), (e + w, CAP), (MID, CAP - (MID - e - w) * k), (MID, y - 1), (MID - s.V / 2, y - 1), (MID - s.V / 2, y))])
        post(s, MID, 0, y)

    @on('y')
    def y_(s, z, c):
        slope = z(TILT, tan(radians(19.4))); w = across(s, slope, 1); a, foot = MID - LOW * slope, DEEP + OVER + s.B / 2; g = z(-112.2, -109.4)
        s.slant(a, LOW, MID, 0); s.run([(600 - a, LOW, g), (MID - 36 * slope, -36, g), (z(200, 196), foot, 180), (z(122, 102), foot, 180)], cut=(('y', LOW), 0))

    @on('Zz')
    def Z_(s, z, c):
        tall, e = (CAP, z(58, 48)) if c == 'Z' else (LOW, z(84, 70)); w = s.V
        for _ in range(8): w = across(s, 600 - 2 * e - w, tall - 2 * s.B)
        bar(s, e, 600 - e, tall - s.B / 2); bar(s, e, 600 - e, s.B / 2); s.slant(e + w / 2, s.B - 1, 600 - e - w / 2, tall - s.B + 1)

    @on('EFL')
    def E_(s, z, c):
        e, r = z(96, 86) + (8 if c == 'F' else 0), z(532, 540); post(s, e + s.V / 2, 0, CAP)
        if c != 'L': bar(s, e, r, CAP - s.B / 2); bar(s, e, r - 22, WAIST)
        if c != 'F': bar(s, e, r, s.B / 2)

    @on('T')
    def T_(s, z, c): bar(s, 52, 548, CAP - s.B / 2); post(s, MID, 0, CAP)
    @on('I')
    def I_(s, z, c): bar(s, 96, 504, CAP - s.B / 2); bar(s, 96, 504, s.B / 2); post(s, MID, 0, CAP)

    @on('1')
    def one(s, z, c):
        x, d = z(322, 318), 103; left = x - s.V / 2; post(s, x, 0, CAP); bar(s, LEFT, RIGHT, s.B / 2); s.box(z(88, 78), CAP - d - s.B, x, CAP - d)
        s.put([quarter((left, CAP), (left - 111, CAP - d), .8), [(left - 111, CAP - d), (left + 1, CAP - d)], [(left + 1, CAP - d), (left + 1, CAP)], [(left + 1, CAP), (left, CAP)]])

    @on('4')
    def four(s, z, c):
        y, x = STOP + s.B / 2, RIGHT - z(77, 60) - s.V / 2; top, low = x + s.V / 2, STOP + s.B - 1; w = s.V
        for _ in range(8): w = across(s, top - w / 2 - LEFT - w / 2, CAP - low)
        post(s, x, 0, CAP); bar(s, LEFT, RIGHT, y); flow(s, [(top - across(s, tan(radians(z(19, 22))), 1) / 2, CAP, -90 - z(19, 22)), (LEFT + across(s, tan(radians(z(46, 42))), 1) / 2, low, -90 - z(46, 42))], (1, 1))

    @on('r')
    def r_(s, z, c):
        l, foot, arm = z(66, 56), z(470, 492), z(576, 584); x = z(203, 182); y, m = LOW - s.B - z(196, 180), x + s.V + z(172, 166); s.box(l, 0, foot, s.B); s.box(x, 0, x + s.V, LOW); s.box(l, LOW - s.B, x + s.V, LOW)
        s.put([[(x, y), (x, y + 1)], quarter((x, y + 1), (m, LOW), ROUND), [(m, LOW), (arm, LOW)], [(arm, LOW), (arm, LOW - s.B)], [(arm, LOW - s.B), (m, LOW - s.B)], back(quarter((x + s.V, y), (m, LOW - s.B), ROUND)), [(x + s.V, y), (x, y)]])

    @on('f')
    def f_(s, z, c): x = z(264, 274); s.run([(x, 0, 90), (x, z(548, 538) + LIFT, 90), (z(384, 398), CAP + LIFT - s.B / 2, 0), (z(536, 544), CAP + LIFT - s.B / 2, 0)]); bar(s, z(64, 56), z(528, 538), LOW - s.B / 2)
    @on('t')
    def t_(s, z, c): x = z(256, 254); s.run([(x, 668 + 1.5 * LIFT, -90), (x, z(160, 182), -90), (z(376, 394), s.B / 2, 0), (z(528, 538), s.B / 2, 0)]); bar(s, z(56, 48), z(528, 538), LOW - s.B / 2)
    @on('l')
    def l_(s, z, c): x = z(306, 308); bar(s, z(66, 56), z(534, 546), s.B / 2); s.run([(z(88, 76), CAP - s.B / 2, 0), (z(186, 182), CAP - s.B / 2, 0), (x, z(552, 530), -90), (x, 4, -90)])

    @on('/\\')
    def slash(s, z, c): d = (HEAD - FOOT) * TILT / 2 * (1 if c == '/' else -1); s.slant(MID - d, FOOT, MID + d, HEAD, z(.94, .88))
    @on('|')
    def pipe(s, z, c): post(s, MID, FOOT - 8, HEAD + 8, .9)
    @on('[]')
    def square(s, z, c):
        a, b = z(154, 132), z(448, 470); f = .94
        if c == '[': x = a + s.V / 2
        else: a, b = 600 - b, 600 - a; x = b - s.V / 2
        post(s, x, FOOT, HEAD); bar(s, a, b, HEAD - s.B * f / 2, f); bar(s, a, b, FOOT + s.B * f / 2, f)
    @on('()')
    def bow(s, z, c):
        v, b = ends(s); flow(s, [(z(438, 432), HEAD, -135.6), (z(186, 170) + v, None, -90), (z(438, 432), FOOT, -44.4)], (1, 1))
        if c == ')': mirror(s)

    @on('<>')
    def wedge(s, z, c):
        a, b, rise = 80, 520, 236; h = upright(s, b - a, rise, z(.9, .82)); k = h / 2 + 3; slope = (rise - k) / (b - a); x = (lambda v: v) if c == '<' else (lambda v: 600 - v); y = AXIS
        s.poly([(x(b), y - rise), (x(a), y - k), (x(a), y + k), (x(b), y + rise), (x(b), y + rise - h), (x(b - (rise - h) / slope), y), (x(b), y - rise + h)])
    @on('=')
    def same(s, z, c): bar(s, 86, 514, AXIS + z(102, 108)); bar(s, 86, 514, AXIS - z(102, 108))
    @on('-')
    def dash(s, z, c): bar(s, 114, 486, AXIS)
    @on('+')
    def plus(s, z, c): bar(s, 68, 532, AXIS); s.box(MID - s.B / 2, AXIS - 232, MID + s.B / 2, AXIS + 232)
    @on('_')
    def rule(s, z, c): bar(s, 60, 540, -s.B / 2 - 10)
    @on('*')
    def star(s, z, c):
        for k in range(5): d, e = cos(radians(90 + 72 * k)), sin(radians(90 + 72 * k)); s.run([(MID - d * 8, 296 - e * 8, 90 + 72 * k), (MID + d * 236, 296 + e * 236, 90 + 72 * k)], f=z(.95, .8))

    @on('#')
    def grid(s, z, c):
        d = CAP * turn(1) / 2
        for x in (202, 398): s.slant(x - d, 0, x + d, CAP, z(.84, .72))
        for y, a in ((CAP / 3, -16), (CAP * 2 / 3, 16)): bar(s, 60 + a, 540 + a, y, z(.9, .8))
    @on('nhu')
    def n_(s, z, c):
        l = z(84, 64); s.box(l, 0, l + s.V, CAP if c == 'h' else LOW + OVER); stand(s, l, 600 - l, LOW + OVER)
        if c == 'u': s.P[:] = [[tuple((600 - x, LOW - y) for x, y in k) for k in p] for p in s.P]

    @on('m')
    def m_(s, z, c):
        keep = s.V, s.B; s.V, s.B = s.V * z(.9, .74), s.B * z(.96, .84); l = z(38, 24); step = (600 - 2 * l - s.V) / 2; s.box(l, 0, l + s.V, LOW + OVER)
        for x in (l, l + step): stand(s, x, x + step + s.V, LOW + OVER)
        s.V, s.B = keep

    def ends(s): return s.V / 2, s.B / 2
    def hip(a, b, full=.275): return a[0] + (b[0] - a[0]) * full, a[1] + (b[1] - a[1]) * (1 - full), None

    @on('a')
    def a_(s, z, c):
        v, b = ends(s); n = z(478, 502) - v
        flow(s, [(z(108, 116), 396, UP), (None, 542 - b, 0), (n, z(372, 378), -90)], (1, 0)); s.box(n - v, 120, n + v, z(374, 380))
        flow(s, [(n, z(376, 382), -90), (z(330, 336), z(289, 286), None), (z(54, 44) + v, None, -90), (None, b - 12, 0), (n, z(222, 228), 90)]); flow(s, [(n, 150, -90), (n + z(15, 17), -OVER, -UP)], (0, 1))

    @on('s')
    def s_(s, z, c): v, b = ends(s); flow(s, [(z(452, 452), 396, FALL), (None, 542 - b, 180), (z(114, 82) + v, None, -90), (300, 267, -11.1), (z(500, 524) - v, None, -90), (None, b - 12, 180), (z(138, 140), z(134, 136), FALL)], (1, 1))
    @on('S$')
    def S_(s, z, c):
        v, b = ends(s); flow(s, [(z(496, 490), CAP - STOP, FALL), (None, 724 - b, 180), (z(76, 58) + v, None, -90), (300, 363, -11.1), (z(540, 552) - v, None, -90), (None, b - 14, 180), (z(92, 104), STOP, FALL)], (1, 1))
        if c == '$': s.P[:] = [[tuple((x, 355 + (y - 355) * .94) for x, y in k) for k in p] for p in s.P]; s.box(300 - b * .92, -86, 300 + b * .92, 796)

    @on('o')
    def o_(s, z, c): whole(s, 300 - SIDE, 300 + SIDE, -OVER, LOW + OVER)
    @on('c')
    def c_(s, z, c): bitten(s, z(64, 58), z(540, 542), -OVER, LOW + OVER, z(370, 368), z(160, 162))
    @on('e')
    def e_(s, z, c): y = round(z(278, 275) - s.B / 2); l, r = 304 - SIDE, 296 + SIDE; bitten(s, l, r, -OVER, LOW + OVER, y, z(160, 162)); s.box(l + s.V / 2, y, r - s.V / 2, y + s.B)
    @on('OQ0')
    def O_(s, z, c):
        l = LEFT if c == '0' else 42; whole(s, l, 600 - l, *((LOW_, HIGH_) if c == '0' else (-14, 724)), CROWN)
        if c == '0': s.gem(MID, 355, z(144, 128), z(144, 128) * TILT)
        if c == 'Q': w = s.V * 1.04; x, d = MID + 36, 338 * TILT; s.poly([(x - w / 2, 226), (x + w / 2, 226), (x + w / 2 + d, -112), (x - w / 2 + d, -112)])
    @on('D')
    def D_(s, z, c): l, r = z(84, 70), z(558, 562); s.box(l, 0, l + s.V, CAP); lobe(s, l, r - 258, r, 0, CAP, CROWN)
    def cup(s, l, r, lo, hi, stop=None):
        sides = []
        for a, b, c in ((l, r, lo), (l + s.V, r - s.V, lo + s.B)): y = lo + (r - l) / 2 * PACE; near, far = quarter((b, y), ((a + b) / 2, c), ROUND), back(quarter((a, y), ((a + b) / 2, c), ROUND)); sides.append([[(b, hi), (b, y)], near, far if stop is None else till(far, stop)[0], *([[(a, y), (a, hi)]] if stop is None else [])])
        out, into = sides; into = [back(c) for c in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])
    @on('U')
    def U_(s, z, c): cup(s, 54, 546, -14, CAP)
    @on('J')
    def J_(s, z, c): r = z(508, 520); s.box(z(150, 136), CAP - s.B, r, CAP); cup(s, z(64, 68), r, -14, CAP, STOP)
    def pair(s, part): tall = (HIGH_ - LOW_ + s.B) / (1 + part); return (MID - SIDE * part, MID + SIDE * part, HIGH_ - tall * part, HIGH_), (LEFT, RIGHT, LOW_, LOW_ + tall)
    @on('8')
    def eight(s, z, c):
        for ring in pair(s, z(.82, .86)): whole(s, *ring)
    @on('C')
    def C_(s, z, c): bitten(s, z(46, 40), z(560, 562), -14, 724, z(506, 504), z(204, 206), CROWN)
    @on('G')
    def G_(s, z, c): l, r, y = z(46, 40), z(550, 558), z(300, 296); bitten(s, l, r, -14, 724, z(506, 504), None, CROWN); s.box(r - s.V, -14, r, y + s.B); s.box(300, y, r, y + s.B)

    @on('2')
    def two(s, z, c):
        v, b = ends(s); flow(s, [(z(104, 110), CAP - STOP, UP), (None, HIGH_ - b, 0), (z(530, 536) - v, None, -90), (z(292, 292), z(292, 296), None), (LEFT + v, 2 * b - 1, -90)], (1, 0)); s.box(LEFT, 0, RIGHT, 2 * b)
    @on('3')
    def three(s, z, c):
        up, low = pair(s, z(.9, .92)); V, B = s.V, s.B
        for (l, r, lo, hi), high in ((up, True), (low, False)):
            sides = []
            for o in (oval(l, r, lo, hi, ROUND), oval(l + V, r - V, lo + B, hi - B, ROUND)): sides.append([till(back(o[1]), CAP - STOP)[1], back(o[0]), back(o[3])] if high else [back(o[0]), back(o[3]), till(back(o[2]), STOP)[0]])
            out, into = sides; into = [back(q) for q in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])
        s.box(z(241, 226), up[2], MID + 1, low[3])
    @on('5')
    def five(s, z, c):
        top, lean = 470, turn(.5); y = (top + LOW_) / 2; end = 2 * y - STOP; l = sweep(s, LEFT, RIGHT, LOW_, top, STOP, end); d, w = (CAP - end) * lean, across(s, lean, 1)
        s.poly([(l, end), (l + d, CAP), (l + d + w, CAP), (l + w, end)]); s.box(l + d, CAP - s.B, z(520, 530), CAP)

    def loop(s, l, r, lo, hi, f=1):
        m = (l + r) / 2
        for a, w in ((l, 1), (r, -1)): flow(s, [(m + w, lo, 90 + 90 * w), (a, None, 90), (m + w, hi, 90 - 90 * w)], f=f)

    @on('R')
    def R_(s, z, c):
        v, b = ends(s); l, r, y = z(84, 70), z(540, 546), z(326, 318); s.box(l, 0, l + s.V, CAP); lean = turn(.5); x = z(552, 562) - across(s, lean, 1) / 2; m = z(340, 330); lobe(s, l, m, r, y - b, CAP)
        flow(s, [(m - 14, y, 0), (x - 176 * lean, 176, -84.45), (x, 0, -84.45)], (0, 1))

    @on('69')
    def nine(s, z, c):
        whole(s, LEFT, RIGHT, 240, HIGH_); sides = []
        for x, t in ((0, 0), (s.V, s.B)): sides.append([[(RIGHT - x, 483), (RIGHT - x, 227)], quarter((RIGHT - x, 227), (MID, LOW_ + t), ROUND), till(back(quarter((LEFT + x, 227), (MID, LOW_ + t), ROUND)), STOP)[0]])
        out, into = sides; into = [back(q) for q in into[::-1]]; s.put([*out, [out[-1][-1], into[0][0]], *into, [into[-1][-1], out[0][0]]])
        if c == '6': s.P[:] = [[tuple((600 - x, CAP - q) for x, q in k) for k in p] for p in s.P]
    @on('&')
    def also(s, z, c):
        v, b = ends(s); a = 46.8; far = z(286, 262); foot = z(538, 526)
        flow(s, [(foot, 0, 180 - a), (foot - far, far * tan(radians(a)), 180 - a), (z(62, 56) + v, None, 90), (None, 724 - b, 0), (z(398, 416) - v, None, -90), (z(20, 14) + v, None, -90), (None, b - 14, 0), (z(500, 494), z(366, 366), 72)], (1, 1))
    @on('?')
    def query(s, z, c):
        v, b = ends(s); flow(s, [(z(102, 110), 540, UP), (None, 724 - b, 0), (z(536, 544) - v, None, -90), (z(398, 390), z(392, 402), None), (300, z(238, 270), -90)], (1, 0)); d = v + 36; s.gem(300, d, d)

    @on('bdpq')
    def b_(s, z, c):
        L = z(84, 66); s.box(L, -OVER if c in 'bd' else DEEP + 14, L + s.V, CAP if c in 'bd' else LOW + OVER); whole(s, L, z(560, 562), -OVER, LOW + OVER)
        if c in 'dq': mirror(s)

    @on('g')
    def g_(s, z, c):
        keep = s.V, s.B; s.V, s.B = s.V * z(1, .88), s.B * z(1, .88); V, B = s.V, s.B; l, r = z(104, 92), z(474, 486); m = (l + r) / 2; whole(s, l, r, 160, LOW); s.box(m, LOW - B, 556, LOW)
        def turnabout(x, n, lo, hi, far):
            y, e = (lo + hi) / 2, (hi - lo) / 2; g = 1 if n > x else -1; q = lambda a, t, f: quarter((a, y), (x + g * f, t), .5523); out, into = e * 1.111, (e - B) * 1.111 + V
            line = [q(x, hi, out), [(x + g * out, hi), (far, hi)], [(far, hi), (far, hi - B)], [(far, hi - B), (x + g * into, hi - B)], back(q(x + g * V, hi - B, into)), q(x + g * V, lo + B, into), [(x + g * into, lo + B), (far, lo + B)], [(far, lo + B), (far, lo)], [(far, lo), (x + g * out, lo)], back(q(x, lo, out))]; s.put(line)
        for x, n in ((300 - SIDE, 1000), (300 + SIDE, 0)): turnabout(x, n, -204, B, MID + (2 if n else -2))
        turnabout(z(92, 84), 1000, 0, 160 + B, m); s.V, s.B = keep

    @on('@')
    def at(s, z, c):
        f = z(.92, .75); v, b = s.V * f / 2, s.B * f / 2; r, l, hi, lo = z(570, 578) - v, z(222, 208) + v, z(504, 512) - b, z(128, 122) + b; e, t, d = z(30, 18) + v, 672 - b, b - 48
        flow(s, [(r, z(138, 132), 90), (r, 384, 90), (None, t, 180), hip((e, 312), (330, t), .29), (e, None, -90), hip((e, 312), (330, d), .29), (None, d, 0), (z(518, 520), z(48, 42), 44.4)], f=f)
        loop(s, l, r - z(14, 10), lo, hi, f)

    @on('7')
    def seven(s, z, c): b = s.B / 2; s.box(LEFT, CAP - s.B, RIGHT, CAP); flow(s, [(RIGHT - across(s, tan(radians(33.3)), 1) / 2, CAP - 2 * b + 1, -123.3), (z(236, 238), 0, -92)], (1, 1))

    return G
