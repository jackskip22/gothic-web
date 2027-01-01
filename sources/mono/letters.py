import math
from types import SimpleNamespace
from .heights import LEVEL, LONG, SHORT, level
from .italic import FORMS, leans
from .lean import leaned
from .more import more
from .strokes import ELBOW, LIFT, TALL, strokes
from .world import SAME

SINK = 5

X, C, A, D, O = (530, 710, 722, -188, 12)
Q = 0.62
TILT = 22

def mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def part(c, t):
    a, b, d = (mix(c[0], c[1], t), mix(c[1], c[2], t), mix(c[2], c[3], t))
    e, f = (mix(a, b, t), mix(b, d, t))
    return [c[0], a, e, mix(e, f, t)]

def across(c, d, h):
    side = 1 if c[3][0] > c[0][0] else -1
    w = 1 if c[0][1] > c[3][1] else -1
    u = (side * math.cos(math.radians(TILT)), w * math.sin(math.radians(TILT)))
    x = (c[3][0] + d[3][0]) / 2

    def cross(c):
        f = lambda t: (lambda z: (z[0] - x) * u[1] - (z[1] - h) * u[0])(part(c, t)[3])
        lo, hi = (0, 1)
        g = f(0)
        for _ in range(40):
            t = (lo + hi) / 2
            lo, hi = (t, hi) if f(t) * g > 0 else (lo, t)
        return part(c, t)
    for _ in range(14):
        p, r = (cross(c), cross(d))
        x = (p[3][0] + r[3][0]) / 2
    return (p, r)

RISE, SLIM, FULL, GAP, MORE, DOT = 1 / 3, 2 / 3, 1.14, 72, 1.22, 1.14

def stroke(q):
    return (77 + 48 * q, 77 + 27 * q) if q > 0 else (77 + 51 * q,) * 2

class Pen:

    def __init__(s, w, plain=False, own=None):
        q = s.q = (w - 400) / 300
        s.plain = plain
        s.fine = 1
        s.more = MORE
        s.V, s.B = stroke(q)
        if own:
            s.V, s.B, s.q, k = (*own, 1)[:4]
            s.more = (MORE - max(0, s.V * k - 116) * .0022) * k
        t = max(0, (-s.q - 1 / 3) * 1.5)
        s.round = .6 - .0477 * t
        s.more *= 1 + .8 * t
        s.h = 0
        s.P = []
        s.up = RISE

    def take(s, c):
        from .strokes import PEN
        a, b = PEN.get(c, (1, 1))
        k = min(1, a + (b - a) * s.q)
        s.V, s.B = s.V * k, s.B * k
        return s

    def thick(s, a, b, f=1):
        dx, dy = (b[0] - a[0], b[1] - a[1])
        n = math.hypot(dx, dy) or 1
        return math.hypot(s.V * dy / n, s.B * dx / n) * f

    def put(s, pieces, hole=False):
        pts = []
        for c in pieces:
            if len(c) == 2:
                pts += c
            else:
                pts += [tuple((sum((k * p[i] for k, p in zip(((1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3), c))) for i in (0, 1))) for u in (0, 0.25, 0.5, 0.75, 1)]
        a = sum((x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])))
        s.P.append(pieces if (a < 0) != hole else [c[::-1] for c in pieces[::-1]])

    def poly(s, p):
        s.put([[a, b] for a, b in zip(p, p[1:] + p[:1])])

    def poly_hole(s, p):
        s.put([[a, b] for a, b in zip(p, p[1:] + p[:1])], True)

    def box(s, a, b, c, d):
        s.poly([(a, b), (a, d), (c, d), (c, b)])

    def square(s, x, y, a=None, whole=False):
        if s.plain or whole or a == s.dot:
            r = (a or s.V * s.more) / 2
            k = r * .5523
            return s.put([[(x + a * r, y + b * r), (x + a * r - b * k, y + b * r + a * k), (x - b * r + a * k, y + a * r + b * k), (x - b * r, y + a * r)] for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))])
        a = (a or s.V) / 2
        s.box(x - a, y - a, x + a, y + a)

    def foot(s, x):
        if s.plain:
            s.square(x, s.V * s.more / 2)
            return s.V * s.more + GAP - 12 * s.q
        s.square(x, s.dot / 2 - SINK, s.dot)
        return s.dot - SINK + GAP - 12 * s.q

    dot = property(lambda s: 1.88 * min(s.V, 77))
    tail = property(lambda s: s.V * (1.44 - .22 * min(1, max(0, (s.V - 77) / 55))))
    def spark(s, x, y): s.gem(x, y, s.V / 2 + 36) if s.plain else s.square(x, y, s.dot)

    def gem(s, x, y, h, w=None):
        if s.plain:
            d = s.V * s.more
            return s.square(x, max(714 + 26 * s.q - d / 2, 582 + max(0, s.V - 116) * .6 + d / 2) if y > 560 else y, h * 1.1 if h < 50 else s.V * 1.9 if y == 310 else None)
        if w is None:
            h *= FULL
            w = h * SLIM
        s.poly([(x - w, y + h * s.up), (x, y + h), (x + w, y + h * s.up), (x, y - h)])

    def path(s, pts, shut=False, cut=(0, 0), f=1):
        n = len(pts)
        seg = [(pts[i], pts[(i + 1) % n]) for i in range(n if shut else n - 1)]
        unit = []
        for a, b in seg:
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            unit.append(((b[0] - a[0]) / d, (b[1] - a[1]) / d))

        def line(i, sd):
            a, b = seg[i]
            h = s.thick(a, b, f) / 2 * sd
            ux, uy = unit[i]
            return ((a[0] - uy * h, a[1] + ux * h), (b[0] - uy * h, b[1] + ux * h))

        def meet(u, v):
            (a, b), (c, d) = (u, v)
            r = (b[0] - a[0], b[1] - a[1])
            w = (d[0] - c[0], d[1] - c[1])
            z = r[0] * w[1] - r[1] * w[0]
            if abs(z) < 1e-06:
                return b
            t = ((c[0] - a[0]) * w[1] - (c[1] - a[1]) * w[0]) / z
            return (a[0] + r[0] * t, a[1] + r[1] * t)
        out = []
        for sd in (1, -1):
            row = []
            for i in range(n):
                if not shut and i in (0, n - 1):
                    e = line(0 if i == 0 else n - 2, sd)[0 if i == 0 else 1]
                    u = unit[0 if i == 0 else n - 2]
                    k = (cut[0] if i == 0 else cut[1]) * sd * s.h
                    row.append([(e[0] + u[0] * k, e[1] + u[1] * k)] * 2)
                    continue
                j = (i - 1) % len(seg)
                M = meet(line(j, sd), line(i % len(seg), sd))
                p = pts[i]
                if len(p) < 4:
                    row.append([M, M])
                    continue
                u, v = (unit[j], unit[i % len(seg)])
                z = u[0] * v[1] - u[1] * v[0]
                g = -1 if sd * z > 0 else 1
                L = lambda e: max(3, p[2] + g * s.V * f / 2 if abs(e[0]) > 0.5 else p[3] + g * s.B * f / 2)
                a, b = (L(u), L(v))
                row.append([(M[0] - u[0] * a, M[1] - u[1] * a), (M[0] - u[0] * a * (1 - Q), M[1] - u[1] * a * (1 - Q)), (M[0] + v[0] * b * (1 - Q), M[1] + v[1] * b * (1 - Q)), (M[0] + v[0] * b, M[1] + v[1] * b)])
            out.append(row)

        def ring(row):
            r = []
            for i, c in enumerate(row):
                if len(c) == 4:
                    r.append(c)
                r.append([c[-1], row[(i + 1) % len(row)][0]])
            return [c for c in r if len(c) == 4 or math.hypot(c[0][0] - c[1][0], c[0][1] - c[1][1]) > 0.6]
        if shut:
            size = lambda row: abs(sum((a[0][0] * b[0][1] - b[0][0] * a[0][1] for a, b in zip(row, row[1:] + row[:1]))))
            o, i = sorted(out, key=size)[::-1]
            s.put(ring(o))
            s.put(ring(i), True)
        else:
            s.put(ring(out[0] + [c[::-1] for c in out[1][::-1]]))

    def run(s, nodes, cut=(0, 0), f=1, shut=False):
        nodes = [tuple(n) + (Q,) * (4 - len(n)) for n in nodes]
        nodes = [n if len(n) > 4 else n + (n[3],) for n in nodes]
        segs = list(zip(nodes, nodes[1:] + (nodes[:1] if shut else [])))
        L, Rr = ([], [])
        d = lambda a: (math.cos(math.radians(a)), math.sin(math.radians(a)))

        def side(pt, u, sd):
            h = math.hypot(s.V * u[1], s.B * u[0]) * f / 2 * sd
            return (pt[0] - u[1] * h, pt[1] + u[0] * h)
        for a, b in segs:
            A0, B0 = (a[:2], b[:2])
            ua, ub = (d(a[2]), d(b[2]))
            c = (B0[0] - A0[0], B0[1] - A0[1])
            n = math.hypot(*c)
            un = (c[0] / n, c[1] / n)
            if ua[0] * un[0] + ua[1] * un[1] > 0.99995 and ub[0] * un[0] + ub[1] * un[1] > 0.99995:
                for row, sd in ((L, 1), (Rr, -1)):
                    row.append([side(A0, un, sd), side(B0, un, sd)])
                continue
            z = ua[0] * ub[1] - ua[1] * ub[0]
            k1, k2 = (n * 0.38 * a[4] / Q, n * 0.38 * b[3] / Q)
            if abs(z) > 0.05:
                x = (c[0] * ub[1] - c[1] * ub[0]) / z
                y = (ua[0] * c[1] - ua[1] * c[0]) / z * -1
                y = (c[0] * ua[1] - c[1] * ua[0]) / z * -1
                y = (ua[0] * c[1] - ua[1] * c[0]) / z
                if x > 0 and y > 0:
                    th = math.acos(max(-1, min(1, ua[0] * ub[0] + ua[1] * ub[1])))
                    kk = 4 / 3 * math.tan(th / 4) / math.tan(th / 2) / 0.5523
                    k1, k2 = (x * a[4] * kk, y * b[3] * kk)
            P = [A0, (A0[0] + ua[0] * k1, A0[1] + ua[1] * k1), (B0[0] - ub[0] * k2, B0[1] - ub[1] * k2), B0]

            def at(t, sd):
                w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
                q = [sum((g * o[i] for g, o in zip(w, P))) for i in (0, 1)]
                v = [3 * ((1 - t) ** 2 * (P[1][i] - P[0][i]) + 2 * t * (1 - t) * (P[2][i] - P[1][i]) + t * t * (P[3][i] - P[2][i])) for i in (0, 1)]
                m = math.hypot(*v)
                return side(q, (v[0] / m, v[1] / m), sd)
            for row, sd, lo, hi in ((row, sd, k / s.fine, (k + 1) / s.fine) for row, sd in ((L, 1), (Rr, -1)) for k in range(s.fine)):
                e = 0.001
                o0, o1, g0, g1 = (at(lo, sd), at(hi, sd), at(lo + e, sd), at(hi - e, sd))
                t0 = (g0[0] - o0[0], g0[1] - o0[1])
                t1 = (g1[0] - o1[0], g1[1] - o1[1])
                m0, m1 = (math.hypot(*t0), math.hypot(*t1))
                t0 = (t0[0] / m0, t0[1] / m0)
                t1 = (t1[0] / m1, t1[1] / m1)
                a11 = a12 = a22 = b1 = b2 = 0
                for _ in range(3):
                    a11 = a12 = a22 = b1 = b2 = 0
                    for i in range(1, 12):
                        t = i / 12
                        q = at(lo + (hi - lo) * t, sd)
                        w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
                        e1 = (t0[0] * w[1], t0[1] * w[1])
                        e2 = (t1[0] * w[2], t1[1] * w[2])
                        rs = [q[j] - o0[j] * (w[0] + w[1]) - o1[j] * (w[2] + w[3]) for j in (0, 1)]
                        a11 += e1[0] ** 2 + e1[1] ** 2
                        a12 += e1[0] * e2[0] + e1[1] * e2[1]
                        a22 += e2[0] ** 2 + e2[1] ** 2
                        b1 += rs[0] * e1[0] + rs[1] * e1[1]
                        b2 += rs[0] * e2[0] + rs[1] * e2[1]
                D0 = a11 * a22 - a12 * a12
                h0, h1 = ((b1 * a22 - b2 * a12) / D0, (a11 * b2 - a12 * b1) / D0)
                row.append([o0, (o0[0] + t0[0] * h0, o0[1] + t0[1] * h0), (o1[0] + t1[0] * h1, o1[1] + t1[1] * h1), o1])
        if shut:
            size = lambda row: abs(sum((c[0][0] * c[-1][1] - c[-1][0] * c[0][1] for c in row)))
            o, i = sorted((L, Rr), key=size)[::-1]
            s.put(o)
            s.put(i, True)
            return

        def trim(c, y, keep):
            mix = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            lo, hi = (0, 1)
            up = c[3][1] > c[0][1]
            if len(c) < 4 or not min(c[0][1], c[3][1]) < y < max(c[0][1], c[3][1]):
                return c
            for _ in range(40):
                t = (lo + hi) / 2
                Y = (1 - t) ** 3 * c[0][1] + 3 * t * (1 - t) ** 2 * c[1][1] + 3 * t * t * (1 - t) * c[2][1] + t ** 3 * c[3][1]
                if (Y < y) == up:
                    lo = t
                else:
                    hi = t
            a, b, d_ = (mix(c[0], c[1], t), mix(c[1], c[2], t), mix(c[2], c[3], t))
            e, f_ = (mix(a, b, t), mix(b, d_, t))
            g = mix(e, f_, t)
            return [g, f_, d_, c[3]] if keep else [c[0], a, e, g]
        for k, i in ((0, 0), (1, -1)):
            if isinstance(cut[k], tuple) and cut[k][0] == 'r':
                a, b = [c[::-1] if k == 0 else c for c in (L[i], Rr[i])]
                L[i], Rr[i] = [c[::-1] if k == 0 else c for c in across(a, b, cut[k][1])]
        for row in (L, Rr):
            if len(row[0]) == 4 and isinstance(cut[0], tuple) and (cut[0][0] == 'y'):
                row[0] = trim(row[0], cut[0][1], 1)
            if len(row[-1]) == 4 and isinstance(cut[1], tuple) and (cut[1][0] == 'y'):
                row[-1] = trim(row[-1], cut[1][1], 0)

        def end(pt, u, sd, c, way):
            if isinstance(c, tuple) and c[0] == 'r':
                return pt
            if isinstance(c, tuple):
                i = 'xy'.index(c[0])
                t = (c[1] - pt[i]) / u[i]
                return (pt[0] + u[0] * t, pt[1] + u[1] * t)
            k = (c * sd + abs(c) * way) * s.h
            return (pt[0] + u[0] * k, pt[1] + u[1] * k)
        u0, u1 = (d(nodes[0][2]), d(nodes[-1][2]))
        a0, b0 = (end(L[0][0], u0, 1, cut[0], -1), end(Rr[0][0], u0, -1, cut[0], -1))
        a1, b1 = (end(L[-1][-1], u1, 1, cut[1], 1), end(Rr[-1][-1], u1, -1, cut[1], 1))
        for row, x, y in ((L, a0, a1), (Rr, b0, b1)):
            if len(row[0]) == 2:
                row[0] = [x, row[0][1]]
            if len(row[-1]) == 2:
                row[-1] = [row[-1][0], y]
        s.put([[a0, L[0][0]]] + L + [[L[-1][-1], a1], [a1, b1], [b1, Rr[-1][-1]]] + [c[::-1] for c in Rr[::-1]] + [[Rr[0][0], b0], [b0, a0]])

    def slant(s, x0, y0, x1, y1, f=1):
        w = s.thick((x0, y0), (x1, y1), f) * math.hypot(x1 - x0, y1 - y0) / abs(y1 - y0) / 2
        s.poly([(x0 - w, y0), (x0 + w, y0), (x1 + w, y1), (x1 - w, y1)])

def _swiss():
    m = 300
    G = {}

    def on(cs):

        def keep(f):
            for c in cs:
                G[c] = f
            return f
        return keep
    NY, NH = (476, 562)
    LY, LH = (320, 393)

    def tools(s, q):
        z = lambda a, b: a + (b - a) * q
        V, B = (s.V, s.B)
        return (z, V, B, V / 2, X + O - B / 2, -O + B / 2)

    def bar(s, a, b, y):
        s.box(a, y - s.B / 2, b, y + s.B / 2)

    def dot(s, x, y):
        s.square(x, TALL - s.dot / 2, s.dot)

    def mirror(s):
        s.P[:] = [[tuple(((600 - x, y) for x, y in k))[::-1] for k in p][::-1] for p in s.P]

    def square(s, x, y):
        a = s.V * s.more if s.plain else s.dot; s.square(x, y + a / 2 - SINK * (y == 0 and not s.plain), a)

    @on(',')
    def comma(s, q):
        a = s.V if s.plain else s.tail; v, low = a / 2, -88 - 12 * q
        d = (a - low) * math.tan(math.radians(TILT))
        s.poly([(m - v, a), (m + v, a), (m + v - d, low), (m - v - d, low)])

    @on(';')
    def semi(s, q):
        comma(s, q)
        square(s, m, X - (s.V * s.more if s.plain else s.dot))

    @on('i')
    def i_(s, q):
        z, V, B, v, T, b = tools(s, q)
        x = z(326, 328)
        bar(s, z(66, 56), z(540, 552), B / 2)
        bar(s, x - v - z(137, 126), x + v, X - B / 2)
        s.box(x - v, 0, x + v, X)
        dot(s, x, X + LIFT + z(60, 40) + s.V * 0.5 + 36)

    @on('j')
    def j_(s, q):
        z, V, B, v, T, b = tools(s, q)
        x = z(390, 394)
        bar(s, x - v - z(137, 126), x + v, X - B / 2)
        e, y = z(*ELBOW), D + O + B / 2; s.run([(x, X, -90), (x, y + e, -90), (x - e, y, 180), (z(102, 90), y, 180)])
        dot(s, x, X + LIFT + z(60, 40) + s.V * 0.5 + 36)


    dg = lambda t: (math.cos(math.radians(t)), math.sin(math.radians(t)))

    def ell(cx, cy, a, b, t0, t1):
        w = 1 if t1 > t0 else -1
        st = [t0] + [t * w for t in range(-720, 721, 90) if min(t0, t1) + 1e-06 < t * w < max(t0, t1) - 1e-06] + [t1]
        r = []
        for x, y in zip(st, st[1:]):
            k = 4 / 3 * math.tan(math.radians(y - x) / 4)
            (c0, s0), (c1, s1) = (dg(x), dg(y))
            r.append([(cx + a * c0, cy + b * s0), (cx + a * (c0 - k * s0), cy + b * (s0 + k * c0)), (cx + a * (c1 + k * s1), cy + b * (s1 - k * c1)), (cx + a * c1, cy + b * s1)])
        return r

    def shape(s, *parts):
        r = []
        last = None
        for p in list(parts) + [parts[0]]:
            a = p[0][0] if isinstance(p, list) else p
            if last and math.hypot(a[0] - last[0], a[1] - last[1]) > 0.01:
                r.append([last, a])
            if len(r) and p is parts[0] and last:
                break
            if isinstance(p, list):
                r += p
                last = p[-1][-1]
            else:
                last = p
        s.put(r)

    def arc(s, cx, cy, a, b, t0, t1, i0=None, i1=None):
        o, n = (ell(cx, cy, a, b, t0, t1), ell(cx, cy, a - s.V, b - s.B, t1 if i1 is None else i1, t0 if i0 is None else i0))
        s.put(o + [[o[-1][-1], n[0][0]]] + n + [[n[-1][-1], o[0][0]]])

    def ring(s, cx, cy, a, b):
        s.put(ell(cx, cy, a, b, 0, 360))
        s.put(ell(cx, cy, a - s.V, b - s.B, 0, 360), True)

    def brace(d):

        def f(s, q):
            z = lambda a, b: a + (b - a) * q
            x = lambda a: a if d > 0 else 600 - a
            g = lambda a: a if d > 0 else 180 - a
            h = s.B / 2 * 0.98
            for u in (1, -1):
                y = lambda a: 320 + (a - 320) * u
                k = lambda a: g(a) * u
                s.run([(x(504), y(780 - h), k(180)), (x(300 + z(84, 90)), y(780 - h), k(180)), (x(300), y(780 - h - z(84, 90)), k(-90)), (x(300), y(z(440, 434)), k(-90)), (x(z(180, 176)), y(320), k(180)), (x(z(56, 52)), y(320), k(180))], f=0.96)
        return f
    G['{'] = brace(1)
    G['}'] = brace(-1)

    G["'"] = lambda s, q: s.box(m - s.V / 2, 372, m + s.V / 2, C)
    G['"'] = lambda s, q: (s.box(212 - s.V * 0.5, 372, 212 + s.V * 0.5, C), s.box(388 - s.V * 0.5, 372, 388 + s.V * 0.5, C))

    @on('`')
    def grave(s, q):
        w = s.V * 1.3
        d = 216 * math.tan(math.radians(33)) / 2; s.poly([(m - d - w / 2, 728), (m - d + w / 2, 728), (m + d + w / 2, 512), (m + d - w / 2, 512)])

    @on('~')
    def tilde(s, q):
        s.run([(118, 246, 90), (211, 391 - s.B * 0.05, 0), (300, 333, -42), (389, 275 + s.B * 0.05, 0), (482, 420, 90)])

    @on('!')
    def bang(s, q):
        s.box(m - s.V / 2, s.foot(m), m + s.V / 2, C)
    RX = RY = 277
    U = 14
    TAN = math.tan(math.radians(22))
    NH, LH = (562, 393)
    m = 300

    def track(s, pts, shut=False, hook=(None, None), f=1, rx=None, ry=None, k=None):
        KK = k or 0.585
        rx, ry = (rx or RX, ry or RY)
        V, B = (s.V * f, s.B * f)
        n = len(pts)
        sharp = lambda i: len(pts[i]) > 2 or (not shut and i in (0, n - 1))
        P = [p[:2] for p in pts]
        seg = [(P[i], P[(i + 1) % n]) for i in range(n if shut else n - 1)]
        un = [((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1])) for a, b in seg]
        ln = [abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in seg]

        def room(j, i, o):
            flat = un[j][0] != 0
            t = V if flat else B
            full = (ln[j] + t) / 2 if not sharp(o) else ln[j] + t / 2 - (8 if hook == (None, None) or shut else 0)
            return min(rx if flat else ry, full)
        rows = []
        for sd in (1, -1):
            off = lambda j: (-un[j][1] * sd * V / 2, un[j][0] * sd * B / 2)
            row = []
            for i in range(n):
                if not shut and i in (0, n - 1):
                    j = 0 if i == 0 else n - 2
                    o = off(j)
                    e = (P[i][0] + o[0], P[i][1] + o[1])
                    row.append([e, e])
                    continue
                j, k = ((i - 1) % len(seg), i % len(seg))
                a, b = (off(j), off(k))
                c = (P[i][0] + a[0] + b[0], P[i][1] + a[1] + b[1])
                if sharp(i):
                    row.append([c, c])
                    continue
                u, v = (un[j], un[k])
                z = u[0] * v[1] - u[1] * v[0]
                inn = sd * z > 0
                ra, rb = (room(j, i, (i - 1) % n), room(k, i, (i + 1) % n))
                th = lambda e: V if e[0] else B
                if inn:
                    ra, rb = (max(4, ra - th(u)), max(4, rb - th(v)))
                row.append([(c[0] - u[0] * ra, c[1] - u[1] * ra), (c[0] - u[0] * ra * (1 - KK), c[1] - u[1] * ra * (1 - KK)), (c[0] + v[0] * rb * (1 - KK), c[1] + v[1] * rb * (1 - KK)), (c[0] + v[0] * rb, c[1] + v[1] * rb)])
            rows.append(row)
        A, Z = rows
        if hook[0] is not None:
            a, b = across(A[1][::-1], Z[1][::-1], hook[0])
            A[1], Z[1] = (a[::-1], b[::-1])
            A[0] = [a[3]] * 2
            Z[0] = [b[3]] * 2
        if hook[1] is not None:
            a, b = across(A[-2], Z[-2], hook[1])
            A[-2], Z[-2] = (a, b)
            A[-1] = [a[3]] * 2
            Z[-1] = [b[3]] * 2

        def ring(row):
            r = []
            for i, c in enumerate(row):
                if len(c) == 4:
                    r.append(c)
                r.append([c[-1], row[(i + 1) % len(row)][0]])
            return r
        if shut:
            size = lambda r: abs(sum((a[0][0] * b[0][1] - b[0][0] * a[0][1] for a, b in zip(r, r[1:] + r[:1]))))
            o, i = sorted(rows, key=size)[::-1]
            s.put(ring(o))
            s.put(ring(i), True)
        else:
            s.put(ring(A + [c[::-1] for c in Z[::-1]]))

    def of(cs):

        def keep(fn):
            for c in cs:
                G[c] = lambda s, q, c=c: fn(s, q, c)
            return fn
        return keep

    def edges(s, L, R, lo, hi, f=1):
        V, B = (s.V * f, s.B * f)
        return (L + V / 2, R - V / 2, lo + B / 2, hi - B / 2)
    z = lambda a, b, q: a + (b - a) * q

    def mirror(s):
        s.P[:] = [[tuple(((600 - x, y) for x, y in k))[::-1] for k in p][::-1] for p in s.P]

    @of('%')
    def pct(s, q, c):
        V, B = (s.V, s.B)
        f = 1
        w = math.hypot(V, B * TAN)
        tall = 288 * (X + 2 * O) / 488
        for L, lo in ((14, C + O - tall), (298, -O)):
            l, r, b, t = edges(s, L, L + 288, lo, lo + tall, f)
            track(s, [(l, b), (l, t), (r, t), (r, b)], True, f=f, k=.6)
        s.poly([(300 - w / 2 - 355 * TAN, 0), (300 + w / 2 - 355 * TAN, 0), (300 + w / 2 + 355 * TAN, C), (300 - w / 2 + 355 * TAN, C)])


    G['.'] = lambda s, q: square(s, 300, 0)
    G[':'] = lambda s, q: (square(s, 300, 0), square(s, 300, X - (s.V * s.more if s.plain else s.dot)))
    G |= strokes(track)
    return (G, track)
SWISS, track = _swiss()

def draw(c, w, plain=False, own=None, italic=False, straight=False, small=False):
    c = SAME.get(c, c)
    s = Pen(w, plain, own)
    s.take({**SHORT, **LONG}.get(c, c))
    V, B = (s.V, s.B)
    m = 300
    v = V / 2
    q = s.q
    run, poly, p = (s.run, s.poly, s.path)
    st = lambda x, a, z: s.box(x - v, a, x + v, z)
    ba = lambda y, a, z: s.box(a, y - B / 2, z, y + B / 2)
    dl = V * 0.5 + 36
    dia = lambda x, y: s.gem(x, y, dl)
    line = lambda x0, y0, x1, y1, cut=(0, 0), f=1: run([(x0, y0, math.degrees(math.atan2(y1 - y0, x1 - x0))), (x1, y1, math.degrees(math.atan2(y1 - y0, x1 - x0)))], cut, f)

    class Oval:

        def __init__(o, L, R, lo, hi, e=1.45, f=1):
            o.f = f
            o.a, o.b, o.d, o.u = (L + v * f, R - v * f, lo + B * f / 2, hi - B * f / 2)
            o.m = (o.a + o.b) / 2
            o.rx = (o.b - o.a) / 2
            o.ry = min(o.rx * e, (o.u - o.d) / 2 - 2)

        def ring(o):
            run([(o.m, o.u, 0), (o.b, o.u - o.ry, -90), (o.b, o.d + o.ry, -90), (o.m, o.d, 180), (o.a, o.d + o.ry, 90), (o.a, o.u - o.ry, 90)], shut=True, f=o.f)

        def end(o, top, right, out):
            return (o.b if right else o.a, o.u - o.ry if top else o.d + o.ry, 90)
    cT, cL, xT, xL, sT, sL, xs, xz, M = (508, 202, 378, 150, 532, 178, 396, 134, 366)

    def wide(x0, y0, x1, y1, f=1):
        return s.thick((x0, y0), (x1, y1), f) * math.hypot(x1 - x0, y1 - y0) / abs(y1 - y0)
    n0, n1 = (92 - 6 * q + v, 514 + 6 * q - v)
    o = lambda: Oval(48, 552, -O, X + O)
    e = {}

    def swiss(c):
        keep, s.P = ((s.V, s.B, s.P), [])
        SWISS[c](s, q)
        s.V, s.B, s.P = (keep[0], keep[1], keep[2] + s.P)
    e |= {c: lambda c=c: swiss(c) for c in SWISS}
    drawn = draw
    if italic:
        z = lambda a, b: a + (b - a) * q
        e |= {k: lambda f=f: f(s, z) for k, f in FORMS.items()}
        drawn = lambda *a, **how: draw(*a, italic=True, straight=True, **how)
    e |= more(SimpleNamespace(**locals()), w, drawn, track)
    e |= {a: e[b] for a, b in {**SHORT, **LONG}.items()}
    e[c]()
    if not plain and not small and c in LEVEL: s.P = level(c, s, V, B, lambda: draw('e', w, own=own))
    return leaned(s.P, V, B) if italic and not straight and leans({**SHORT, **LONG}.get(c, c)) else s.P
