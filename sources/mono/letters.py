import math
from types import SimpleNamespace
from .more import more

X, C, A, D, O = (530, 710, 722, -164, 12)
Q = 0.62
TILT = 22.5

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

RISE, SLIM, FULL = 1 / 3, 2 / 3, 1.14

class Pen:

    def __init__(s, w):
        q = (w - 400) / 300
        mix = lambda a, b: a + (b - a) * q
        s.V, s.B = (mix(86, 136), mix(80, 114))
        s.h = 0
        s.P = []
        s.up = RISE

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

    def gem(s, x, y, h, w=None):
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
            for row, sd in ((L, 1), (Rr, -1)):
                e = 0.001
                o0, o1, g0, g1 = (at(0, sd), at(1, sd), at(e, sd), at(1 - e, sd))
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
                        q = at(t, sd)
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
        d = s.V * 0.5 + 36
        s.gem(x, y, d)

    @on('r')
    def r(s, q):
        z, V, B, v, T, b = tools(s, q)
        x0, x1 = (z(228, 200), z(312, 336))
        t, u = (z(74, 108), z(456, 424))
        a, e = (z(90, 72), z(480, 499))
        nx, ny = (z(304, 310), z(427, 418))
        g = z(540, 558)
        h = z(454, 422)
        s.put([[(a, 0), (a, t)], [(a, t), (x0, t)], [(x0, t), (x0, u)], [(x0, u), (a, u)], [(a, u), (a, X)], [(a, X), (z(298, 300), X)], [(z(298, 300), X), (nx, ny)], [(nx, ny), (nx + 15, ny + 58), (z(360, 368), X), (z(431, 438), X)], [(z(431, 438), X), (g, X)], [(g, X), (g, h)], [(g, h), (z(432, 446), h)], [(z(432, 446), h), (z(354, 376), h), (x1, z(398, 374)), (x1, z(320, 308))], [(x1, z(320, 308)), (x1, t)], [(x1, t), (e, t)], [(e, t), (e, 0)], [(e, 0), (a, 0)]])

    @on('a')
    def a(s, q):
        z, V, B, v, T, b = tools(s, q)
        n = z(484, 506) - v
        y = z(116, 128)
        r = z(22, 14)
        x = z(520, 530)
        e = z(552, 558)
        s.run([(z(106, 118), LY, 90), (z(282, 281), T, 0), (n, z(330, 322), -90), (n, y, -90)], cut=(('r', LH), 0))
        s.put([[(n - v, y + 30), (n - v, y)], [(n - v, y), (n - v, y * 0.45), (x - (x - n + v) * 0.55, 0), (x, 0)], [(x, 0), (e, 0)], [(e, 0), (e, B)], [(e, B), (n + v + r, B)], [(n + v + r, B), (n + v + r * 0.45, B), (n + v, B + r * 0.45), (n + v, B + r)], [(n + v, B + r), (n + v, y + 30)], [(n + v, y + 30), (n - v, y + 30)]])
        s.run([(n, z(300, 296), 191.4), (z(234, 236), z(259, 254), 191.4), (z(54, 46) + v, z(136, 143), -90), (z(234, 240), b, 0), (n, z(214, 214), 90)])

    @on('M')
    def M_(s, q):
        z, V, B, v, T, b = tools(s, q)
        L = z(50, 42)
        w = z(84, 128)
        o, y = (z(130, 164), z(209, 322))
        a, h = (z(38, 44), z(80, 98))
        s.poly([(L, 0), (L, C), (L + o, C), (m, y), (600 - L - o, C), (600 - L, C), (600 - L, 0), (600 - L - w, 0), (600 - L - w, z(600, 456)), (m + a, h), (m - a, h), (L + w, z(600, 456)), (L + w, 0)])

    @on('Ww')
    def W_(s, q, c=None):
        raise KeyError

    def dub(H, top, out, inn, foot, cut, mid):

        def f(s, q):
            z = lambda p: p[0] + (p[1] - p[0]) * q
            t = z(top)
            L, I = (z(out), z(inn))
            f0, f1 = (z(foot[0]), z(foot[1]))
            cx, cy = (z(cut[0]), z(cut[1]))
            my, mw, lo = (z(mid[0]), z(mid[1]), z(mid[2]))
            h = [(L, H), (I, H), (cx, cy), (m - mw, my)]
            k = [(f0, 0), (f1, 0), (m, lo)]
            s.poly(h + [(600 - x, y) for x, y in h[::-1]] + [(600 - f0, 0), (600 - f1, 0), (m, lo), (f1, 0), (f0, 0)])
        return f
    G['w'] = dub(X, (0, 0), (20, 12), (112, 147), ((125, 112), (230, 243)), ((181, 198), (88, 186)), ((456, 458), (41, 46), (334, 264)))
    G['W'] = dub(C, (0, 0), (30, 22), (120, 156), ((108, 96), (238, 250)), ((182, 197), (66, 170)), ((630, 630), (46, 46), (520, 420)))

    @on('f')
    def f(s, q):
        z, V, B, v, T, b = tools(s, q)
        x = z(254, 266)
        s.run([(x, 0, 90), (x, z(560, 548), 90), (z(364, 376), C - B / 2, 0), (z(530, 538), C - B / 2, 0)])
        bar(s, z(70, 62), z(520, 532), X - B / 2)

    @on('t')
    def t(s, q):
        z, V, B, v, T, b = tools(s, q)
        x = z(267, 264)
        s.run([(x, 658, -90), (x, z(148, 172), -90), (z(380, 392), B / 2, 0), (z(520, 532), B / 2, 0)])
        bar(s, z(50, 42), z(520, 532), X - B / 2)

    def mirror(s):
        s.P[:] = [[tuple(((600 - x, y) for x, y in k))[::-1] for k in p][::-1] for p in s.P]

    @on('&')
    def amp(s, q):
        z, V, B, v, T, b = tools(s, q)
        s.run([(z(530, 514), 0, 129.3), (z(212, 214), z(385, 372), 129.3), (z(133, 140), z(564, 556), 90), (z(262, 268), C + O - B / 2, 0), (z(383, 384), z(571, 562), -90), (z(247, 250), z(404, 398), -147), (z(20, 16) + v, z(176, 184), -90), (z(246, 250), b, 0), (z(520, 512), z(314, 312), 86)], cut=(('y', 0), 0), f=z(1, 0.93))

    @on('@')
    def at(s, q):
        z = lambda a, b: a + (b - a) * q
        f = 0.82 - 0.1 * q
        h = s.B * f / 2
        w = s.V * f / 2
        k = (383 + w * 0.2, 0)
        s.run([(298, 501 - h, 180), (144 + w, 254, -90), (262, 80 + h, 0), (376, 300, 83)], shut=True, f=f)
        s.run([(415, -42, 206), (276, -110 + h, 180), (20 + w, 246, 90), (328, C - h, 0), (580 - w, 380, -90), (446, 76 + h, 180), (384, 232, 88), (408, 500, 84)], f=f)

    @on(',')
    def comma(s, q):
        d = s.V * 0.5 + 36
        h = d * FULL
        y, w = (d + h * s.up, h * SLIM)
        s.poly([(m - w, y), (m, d + h), (m + w, y), (m - d * 0.12, -d * 1.5), (m - d * 0.96, -d * 1.5), (m - w * 0.2, d - h + h * (1 + s.up) * 0.2)])

    @on(';')
    def semi(s, q):
        comma(s, q)
        dot(s, m, X - (s.V * 0.5 + 36))

    def straight(c, *shapes):

        def f(s, q):
            for sh in shapes:
                s.poly([(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q) for x0, x1, y0, y1 in sh])
        G[c] = f
    lr = lambda half: half + [(600 - a, 600 - b, c, d) for a, b, c, d in half[::-1]]
    straight('A', lr([(26, 19, 0, 0), (242, 213, C, C)])[:4] + [(482, 440, 0, 0), (300, 300, 632, 538), (118, 160, 0, 0)], [(150, 170, 202, 151), (170, 196, 286, 275), (430, 404, 286, 275), (450, 430, 202, 151)])
    straight('N', [(70, 64, 0, 0), (70, 64, C, C), (192, 203, C, C), (444, 402, 98, 246), (444, 402, C, C), (530, 536, C, C), (530, 536, 0, 0), (408, 397, 0, 0), (156, 198, 612, 464), (156, 198, 0, 0)])
    straight('Y', lr([(258, 232, 0, 0), (258, 232, 290, 296), (40, 28, C, C), (138, 176, C, C)])[:4] + [(300, 300, 378, 440), (462, 424, C, C), (560, 572, C, C), (342, 368, 290, 296), (342, 368, 0, 0)])
    straight('X', [(50, 34, 0, 0), (246, 206, 357, 358), (54, 37, C, C), (154, 190, C, C), (300, 300, 425, 458), (446, 410, C, C), (546, 563, C, C), (354, 394, 357, 358), (550, 566, 0, 0), (450, 413, 0, 0), (300, 300, 289, 258), (150, 187, 0, 0)])
    straight('x', [(54, 34, 0, 0), (249, 224, 272, 274), (64, 42, X, X), (162, 186, X, X), (300, 300, 330, 364), (438, 414, X, X), (536, 557, X, X), (351, 376, 272, 274), (546, 566, 0, 0), (448, 416, 0, 0), (300, 300, 214, 186), (152, 184, 0, 0)])
    straight('k', [(90, 64, 0, 0), (90, 64, C, C), (174, 196, C, C), (174, 196, 245, 302), (434, 404, X, X), (544, 561, X, X), (335, 357, 305, 307), (554, 570, 0, 0), (452, 418, 0, 0), (278, 268, 248, 219), (174, 196, 138, 140), (174, 196, 0, 0)])
    straight('K', [(60, 50, 0, 0), (60, 50, C, C), (146, 186, C, C), (146, 186, 0, 0)], [(136, 176, 226, 191), (136, 176, 342, 406), (444, 394, C, C), (550, 562, C, C)], [(454, 412, 0, 0), (206, 226, 360, 330), (266, 322, 422, 421), (560, 566, 0, 0)])

    @on('y')
    def y_(s, q):
        z, V, B, v, T, b = tools(s, q)
        g = -109.8 - 1.2 * q
        k = 1 / math.tan(math.radians(g))
        x = z(502, 495)
        s.poly([(z(52, 33), X), (z(144, 170), X), (z(305, 306), z(88, 168)), (z(282, 270), 10), (z(249, 224), 10)])
        s.run([(x, X, g), (x + (z(-34, -20) - X) * k, z(-34, -20), g), (z(200, 196), -150 + B / 2, 180), (z(136, 114), -150 + B / 2, 180)], cut=(('y', X), 0), f=0.98)

    @on('l')
    def l_(s, q):
        z, V, B, v, T, b = tools(s, q)
        x = z(315, 316)
        bar(s, z(60, 50), z(540, 552), B / 2)
        s.run([(z(80, 68), C - B / 2, 0), (z(206, 200), C - B / 2, 0), (x, z(564, 540), -90), (x, 4, -90)])

    @on('i')
    def i_(s, q):
        z, V, B, v, T, b = tools(s, q)
        x = z(335, 336)
        bar(s, z(80, 68), z(560, 570), B / 2)
        bar(s, z(90, 78), x + v, X - B / 2)
        s.box(x - v, 0, x + v, X)
        dot(s, x, X + z(60, 40) + s.V * 0.5 + 36)

    @on('j')
    def j_(s, q):
        z, V, B, v, T, b = tools(s, q)
        x = z(398, 401)
        bar(s, z(120, 103), x + v, X - B / 2)
        s.run([(x, X, -90), (x, z(4, 40), -90), (z(284, 260), -150 + B / 2, 180), (z(110, 98), -150 + B / 2, 180)])
        dot(s, x, X + z(60, 40) + s.V * 0.5 + 36)

    @on('L')
    def L_(s, q):
        z, V, B, v, T, b = tools(s, q)
        L = z(100, 94)
        s.box(L, 0, L + V, C)
        bar(s, L, z(540, 546), B / 2)
    K = 0.58
    R, U = (250, 16)
    NUM = {'1': [(False, [(284, 0, 252, 0), [(284, 526, 252, 466)], [(98, 526, 78, 466)], [(98, 600, 78, 584)], [(194, 600, 156, 584)], [(232, 600, 196, 584), (279, 622, 247, 609), (300, 670, 270, 664), (300, 710, 270, 710)], [(370, 710, 394, 710)], [(370, 0, 394, 0)]]), (False, [(60, 0, 48, 0), [(60, 84, 48, 128)], [(540, 84, 552, 128)], [(540, 0, 552, 0)]])], '4': [(False, [(388, 0, 345, 0), [(388, 154, 345, 142)], [(40, 154, 28, 142)], [(40, 232, 28, 259)], [(382, 710, 326, 710)], [(474, 710, 488, 710)], [(474, 238, 488, 266)], [(560, 238, 572, 266)], [(560, 154, 572, 142)], [(474, 154, 488, 142)], [(474, 0, 488, 0)]]), (True, [(128, 238, 162, 266), [(388, 238, 345, 266)], [(388, 590, 345, 531)]])], '5': [(False, [(298, -16, 299, -16), ('i', (60, 183, 48, 190)), [(150, 189, 194, 198)], ('o', (298, 68, 299, 110)), [(367, 68, 348, 110), (450, 153, 406, 172), (450, 228, 406, 233)], [(450, 278, 406, 273), (414, 351, 379, 329), (347, 390, 332, 358), (300, 390, 300, 358)], [(258, 390, 267, 358), (181, 349, 215, 323), (164, 311, 205, 300)], [(72, 311, 58, 300)], [(119, 710, 100, 710)], [(497, 710, 519, 710)], [(497, 626, 519, 582)], [(198, 626, 217, 582)], [(166, 364, 192, 369)], [(150, 380, 162, 384)], [(166, 411, 179, 412), (218, 451, 228, 452), (281, 472, 289, 473), (312, 472, 324, 473)], [(380, 472, 394, 473), (483, 409, 497, 411), (540, 299, 552, 302), (540, 228, 552, 232)], [(540, 157, 552, 159), (478, 46, 489, 47), (369, -16, 376, -16), (298, -16, 299, -16)]])]}

    def number_(f):

        def g(s, q):
            s.V = 90 + 52 * q
            s.B = 84 + 41 * q
            f(s, q, s.V, s.B)
        return g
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

    def hook(E, T, F, S, q):
        w = 1 if T[1] > C / 2 else -1
        side = 1 if T[0] > E[0] else -1
        Y = C / 2 + w * (NY - C / 2)
        far = lambda P, X: [P, (P[0] + (X - P[0]) * K, P[1]), (X, Y + (P[1] - Y) * K), (X, Y)]
        return across(far(E, T[0] + side * 4), far(F, S[0] + side * 4), C / 2 + w * (NH - C / 2))

    def geist(c):

        def f(s, q):
            at = lambda p: (p[0] + (p[2] - p[0]) * q, p[1] + (p[3] - p[1]) * q)
            Q2 = 2 / 3
            for hole, ring in NUM[c]:
                cur = at(ring[0])
                r = []
                wait = None
                for j, g in enumerate(ring[1:], 1):
                    if isinstance(g, tuple) and g[0] == 'i':
                        wait = (cur, at(g[1]))
                        continue
                    if isinstance(g, tuple):
                        x, y = hook(*wait, at(g[1]), at(ring[j - 1][0]), q)
                        y = y[::-1]
                        r += [x, [x[3], y[0]], y]
                        cur = y[3]
                        wait = None
                        continue
                    if wait:
                        continue
                    pts = [at(p) for p in g]
                    if len(pts) == 1:
                        r.append([cur, pts[0]])
                        cur = pts[0]
                        continue
                    for i, c0 in enumerate(pts[:-1]):
                        e = pts[-1] if i == len(pts) - 2 else ((c0[0] + pts[i + 1][0]) / 2, (c0[1] + pts[i + 1][1]) / 2)
                        r.append([cur, mix(cur, c0, Q2), mix(e, c0, Q2), e])
                        cur = e
                if math.hypot(cur[0] - r[0][0][0], cur[1] - r[0][0][1]) > 0.01:
                    r.append([cur, r[0][0]])
                s.put(r, hole)
        return f
    for c in NUM:
        G[c] = geist(c)

    @on('()')
    def paren(s, q):
        pass

    def par(d):

        def f(s, q):
            z = lambda a, b: a + (b - a) * q
            x = lambda a: a if d > 0 else 600 - a
            g = lambda a: a if d > 0 else 180 - a
            s.run([(x(z(388, 378)), z(721, 704), g(-137)), (x(z(204, 210)), 320, g(-90), 0.62), (x(z(388, 378)), z(-81, -64), g(-43))], cut=(0, 0))
        return f
    G['('] = par(1)
    G[')'] = par(-1)

    def bracket(d):

        def f(s, q):
            z = lambda a, b: a + (b - a) * q
            k = lambda a, b: (a, b) if d > 0 else (600 - b, 600 - a)
            a, b = k(z(140, 116), z(140, 116) + s.V * 0.98)
            s.box(a, -110, b, 750)
            a, b = k(z(140, 116), z(460, 484))
            s.box(a, 750 - s.B * 0.92, b, 750)
            s.box(a, -110, b, -110 + s.B * 0.92)
        return f
    G['['] = bracket(1)
    G[']'] = bracket(-1)

    def brace(d):

        def f(s, q):
            z = lambda a, b: a + (b - a) * q
            x = lambda a: a if d > 0 else 600 - a
            g = lambda a: a if d > 0 else 180 - a
            h = s.B / 2 * 0.98
            for u in (1, -1):
                y = lambda a: 315 + (a - 315) * u
                k = lambda a: g(a) * u
                s.run([(x(490), y(750 - h), k(180)), (x(z(404, 412)), y(750 - h), k(180)), (x(z(280, 284)), y(z(584, 564)), k(-90)), (x(z(280, 284)), y(z(462, 452)), k(-90)), (x(z(150, 144)), y(315), k(180)), (x(z(110, 104)), y(315), k(180))], f=0.96)
        return f
    G['{'] = brace(1)
    G['}'] = brace(-1)

    def angle(d):

        def f(s, q):
            z = lambda a, b: a + (b - a) * q
            x = lambda a: a if d > 0 else 600 - a
            h = z(53, 72)
            w = z(86, 122)
            s.poly([(x(528), 289 - 256), (x(72), 289 - h), (x(72), 289 + h), (x(528), 289 + 256), (x(528), 289 + 256 - w), (x(72) + d * z(62, 66), 289), (x(528), 289 - 256 + w)])
        return f
    G['<'] = angle(1)
    G['>'] = angle(-1)
    G['_'] = lambda s, q: s.box(70, -s.B, 530, 0)

    @on('*')
    def star(s, q):
        h = s.B * (0.46 - 0.05 * q)
        s.box(80, 497 - h, 520, 497 + h)
        for d in (1, -1):
            c, e = (math.cos(math.radians(55.5)), math.sin(math.radians(55.5)) * d)
            s.run([(m - c * 230, 497 - e * 230, 55.5 * d), (m + c * 230, 497 + e * 230, 55.5 * d)], f=0.9 - 0.1 * q)
    G["'"] = lambda s, q: s.box(m - s.V / 2, 372, m + s.V / 2, C)
    G['"'] = lambda s, q: (s.box(212 - s.V * 0.5, 372, 212 + s.V * 0.5, C), s.box(388 - s.V * 0.5, 372, 388 + s.V * 0.5, C))

    @on('`')
    def grave(s, q):
        w = s.V * 1.3
        s.poly([(200, 728), (200 + w, 728), (400, 512), (400 - w * 0.84, 512)])

    @on('~')
    def tilde(s, q):
        s.run([(118, 246, 90), (211, 391 - s.B * 0.05, 0), (300, 333, -42), (389, 275 + s.B * 0.05, 0), (482, 420, 90)])

    @on('^')
    def hat(s, q):
        z = lambda a, b: a + (b - a) * q
        a, w = (z(53, 70), z(94, 115))
        s.poly([(z(110, 92), 373), (m - a, C), (m + a, C), (600 - z(110, 92), 373), (600 - z(110, 92) - w, 373), (m, z(660, 640)), (z(110, 92) + w, 373)])
    G['='] = lambda s, q: (bar(s, 80, 520, 403 + q * 7), bar(s, 80, 520, 196 - q * 20))
    G['-'] = lambda s, q: bar(s, 120, 480, 291)
    G['+'] = lambda s, q: (bar(s, 61, 539, 295), s.box(m - s.B / 2, 56, m + s.B / 2, 534))

    @on('#')
    def hash_(s, q):
        w = s.V * (0.84 - 0.1 * q)
        h = s.B * (0.45 - 0.04 * q)
        for x in (100 + w / 2, 297 + w / 2):
            s.poly([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2 + 132, C), (x - w / 2 + 132, C)])
        for y, a, b in ((232, 54, 506), (475, 94, 546)):
            s.box(a, y - h, b, y + h)

    @on('!')
    def bang(s, q):
        s.box(m - s.V / 2, 232 + q * 14, m + s.V / 2, C)
        dot(s, m, s.V * 0.5 + 36)
    RX = RY = 250
    U = 14
    TAN = math.tan(math.radians(22.5))
    NH, LH = (562, 393)
    m = 300

    def track(s, pts, shut=False, hook=(None, None), f=1, rx=None, ry=None, k=None):
        KK = k or 0.62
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

    @of('OQ0')
    def O_(s, q, c):
        if c == '0':
            s.V, s.B = (90 + 52 * q, 84 + 41 * q)
        l, r, b, t = edges(s, *((50, 550) if c == '0' else (42, 558)), -U, C + U)
        track(s, [(l, b), (l, t), (r, t), (r, b)], True)
        if c == '0':
            h = 122
            w = h * TAN
            s.gem(m, 355, h, w)
        if c == 'Q':
            w = s.V * 1.04
            y0, y1 = (226, -112)
            x = m + 36
            d = (y0 - y1) * TAN
            s.poly([(x - w / 2, y0), (x + w / 2, y0), (x + w / 2 + d, y1), (x - w / 2 + d, y1)])

    @of('C')
    def C_(s, q, c):
        l, r, b, t = edges(s, 42, 548, -U, C + U)
        track(s, [(r, 460), (r, t), (l, t), (l, b), (r, b), (r, 250)], hook=(NH, C - NH))

    @of('G')
    def G_(s, q, c):
        l, r, b, t = edges(s, 42, 552, -U, C + U)
        y = 330
        track(s, [(r, 460), (r, t), (l, t), (l, b), (r, b), (r, y, 0), (m, y)], hook=(NH, None))

    @of('D')
    def D_(s, q, c):
        l, r, b, t = edges(s, z(84, 70, q), 560, 0, C)
        track(s, [(l, b, 0), (l, t, 0), (r, t), (r, b)], True)

    @of('U')
    def U_(s, q, c):
        l, r, b, t = edges(s, 54, 546, -U, C)
        track(s, [(l, C), (l, b), (r, b), (r, C)])

    @of('J')
    def J_(s, q, c):
        l, r, b, t = edges(s, 46, 516, -U, C)
        track(s, [(r, C), (r, b), (l, b), (l, 250)], hook=(None, C - NH))

    @of('o')
    def o_(s, q, c):
        l, r, b, t = edges(s, 56, 544, -O, X + O)
        track(s, [(l, b), (l, t), (r, t), (r, b)], True)

    @of('c')
    def c_(s, q, c):
        l, r, b, t = edges(s, 62, 540, -O, X + O)
        track(s, [(r, 300), (r, t), (l, t), (l, b), (r, b), (r, 230)], hook=(LH, X - LH))

    @of('e')
    def e_(s, q, c):
        l, r, b, t = edges(s, 58, 542, -O, X + O)
        y = 268
        track(s, [(l, y), (r, y, 0), (r, t), (l, t), (l, b), (r, b), (r, 230)], hook=(None, X - LH))

    def mirror(s):
        s.P[:] = [[tuple(((600 - x, y) for x, y in k))[::-1] for k in p][::-1] for p in s.P]

    @of('g')
    def g_(s, q, c):
        R = z(534, 546, q)
        L = z(58, 46, q)
        l, r, b, t = edges(s, L, R, 24, X + O)
        track(s, [(l, b), (l, t), (r, t), (r, b)], True)
        track(s, [(r, X), (r, -164 + s.B / 2), (l + 14, -164 + s.B / 2), (l + 14, 120)], hook=(None, -26), ry=230)

    @of('$')
    def dollar(s, q, c):
        s.V *= 0.95
        s.B *= 0.95
        B = s.B
        S_(s, q, 'S')
        s.P[:] = [[tuple(((x, 355 + (y - 355) * 0.93) for x, y in k)) for k in p] for p in s.P]
        s.box(m - B * 0.46, -90, m + B * 0.46, 800)

    @of('%')
    def pct(s, q, c):
        V, B = (s.V, s.B)
        f = z(0.84, 0.72, q)
        w = V * z(0.86, 0.74, q)
        for L, lo in ((14, C - 334 + 12), (298, -12)):
            l, r, b, t = edges(s, L, L + 288, lo, lo + 334, f)
            track(s, [(l, b), (l, t), (r, t), (r, b)], True, f=f)
        s.poly([(300 - w / 2 - 355 * TAN * 1.35, 0), (300 + w / 2 - 355 * TAN * 1.35, 0), (300 + w / 2 + 355 * TAN * 1.35, C), (300 - w / 2 + 355 * TAN * 1.35, C)])

    def num(s, q):
        s.V, s.B = (90 + 52 * q, 84 + 41 * q)

    @of('69')
    def nine(s, q, c):
        num(s, q)
        l, r, b, t = edges(s, 50, 550, -16, C + 16)
        y = 266 + s.B / 2
        track(s, [(l, y), (l, t), (r, t), (r, y)], True)
        track(s, [(r, C - 200), (r, b), (l, b), (l, 250)], hook=(None, C - NH))
        if c == '6':
            s.P[:] = [[tuple(((600 - x, C - y) for x, y in k)) for k in p] for p in s.P]

    @of('8')
    def eight(s, q, c):
        num(s, q)
        l, r, b, t = edges(s, 50, 550, -16, C + 16)
        i = z(30, 16, q)
        y = 378
        track(s, [(l + i, y), (l + i, t), (r - i, t), (r - i, y)], True)
        track(s, [(l, b), (l, y), (r, y), (r, b)], True)

    @of('3')
    def three(s, q, c):
        num(s, q)
        l, r, b, t = edges(s, 50, 550, -16, C + 16)
        i = z(26, 14, q)
        y = 378
        track(s, [(l + i - 8, 500), (l + i - 8, t), (r - i, t), (r - i, y), (240, y)], hook=(NH, None))
        track(s, [(240, y), (r, y), (r, b), (l - 4, b), (l - 4, 250)], hook=(None, C - NH))

    @of('7')
    def seven(s, q, c):
        num(s, q)
        V, B = (s.V, s.B)
        w = V / math.cos(math.radians(22.5))
        h = C - B
        x1 = 546
        x0 = x1 - w
        d = C * TAN
        s.poly([(54, C), (x1, C), (x1, C - B * 0.55), (x1 - (C - B * 0.55) * TAN, 0), (x1 - (C - B * 0.55) * TAN - w, 0), (x1 - w - B * 0.45 * TAN, h), (54, h)])

    @of('S')
    def S_(s, q, c):
        l, r, b, t = edges(s, 50, 550, -U, C + U)
        i = z(14, 8, q)
        s.run([(r - i - 10, NH - 86, 90), (m, t, 180), (l + i, z(530, 524, q), -90), (m, z(361, 361, q), -18), (r, z(180, 188, q), -90), (m, b, 180), (l, C - NH + 86, 90)], cut=(('r', NH), ('r', C - NH)))

    @of('s')
    def s_(s, q, c):
        l, r, b, t = edges(s, 70, 530, -O, X + O)
        i = z(12, 8, q)
        s.run([(r - i - 10, LH - 72, 90), (m, t, 180), (l + i, z(392, 386, q), -90), (m, z(268, 268, q), -12), (r, z(140, 150, q), -90), (m, b, 180), (l, X - LH + 72, 90)], cut=(('r', LH), ('r', X - LH)))

    @of('?')
    def query(s, q, c):
        l, r, b, t = edges(s, 62, 542, 0, C + U)
        s.run([(l, 476, 90), (m, t, 0), (r, C + U - RY * 0.8, -90), (z(384, 376, q), z(362, 370, q), 214), (m, z(226, 240, q), -90), (m, z(200, 222, q), -90)], cut=(('r', NH), 0))
        d = s.V * 0.5 + 36
        s.gem(m, d, d)

    @of('PRB')
    def P_(s, q, c):
        L = z(84, 70, q)
        l, r, b, t = edges(s, L, 556, 0, C)
        s.box(L, 0, L + s.V, C)
        a = l
        if c == 'P':
            track(s, [(a, t), (r, t), (r, z(312, 306, q)), (a, z(312, 306, q))])
        if c == 'R':
            y = z(320, 314, q)
            track(s, [(a, t), (r - 10, t), (r - 10, y), (a, y)])
            w = s.V * 1.06
            x = min(r - 10 - y * TAN + 6, 560 - w / 2 - y * TAN)
            s.poly([(x - w / 2, y), (x + w / 2, y), (x + w / 2 + y * TAN, 0), (x - w / 2 + y * TAN, 0)])
        if c == 'B':
            y = 370
            track(s, [(a, t), (r - 22, t), (r - 22, y), (a, y)])
            track(s, [(a, y), (r, y), (r, b), (a, b)])

    @of('2')
    def two(s, q, c=None):
        num(s, q)
        l, r, b, t = edges(s, 50, 550, 0, C + 16)
        i = z(18, 10, q)
        V, B = (s.V, s.B)
        s.run([(l, 476, 90), (m, t, 0), (r - i, C + 16 - RY * 0.82, -90), (z(330, 328, q), z(322, 322, q), -145), (l, B + 2, -90), (l, 0, -90)], cut=(('r', NH), 0))
        s.box(50, 0, 546, B)

    def stemmed(s, q, L, H, low=0):
        V, B = (s.V, s.B)
        s.box(L, low, L + V, H)
        l, r, b, t = edges(s, L, 558, -O, X + O)
        track(s, [(l, b), (l, t), (r, t), (r, b)], True)
    G['b'] = lambda s, q: stemmed(s, q, z(84, 66, q), C)
    G['p'] = lambda s, q: stemmed(s, q, z(84, 66, q), X, D + 14)
    G['d'] = lambda s, q: (G['b'](s, q), mirror(s))
    G['q'] = lambda s, q: (G['p'](s, q), mirror(s))

    def arch(s, x0, R, T, low, rb, w, k):
        l = x0 + s.V / 2
        r = R - s.V / 2
        t = T - s.B / 2
        track(s, [(l, X * 0.35), (l, t), (r, t), (r, low)], ry=rb, rx=w, k=k)

    @of('hnu')
    def n_(s, q, c):
        L = z(98, 74, q) if c == 'h' else z(84, 64, q)
        R = z(520, 540, q) if c == 'h' else 600 - L
        s.box(L, 0, L + s.V, C if c == 'h' else X)
        arch(s, L, R, X + O, 0, RY * 0.92, RX, 0.62)
        if c == 'u':
            s.P[:] = [[tuple(((600 - x, X - y) for x, y in k)) for k in p] for p in s.P]

    @of('m')
    def m_(s, q, c):
        V, B = (s.V, s.B)
        s.V = V * z(0.95, 0.8, q)
        s.B = B * z(1, 0.92, q)
        L = z(36, 24, q)
        W = 600 - 2 * L
        g = (W - s.V) / 2
        s.box(L, 0, L + s.V, X)
        for j in (0, 1):
            arch(s, L + g * j, L + g * (j + 1) + s.V, X + O, 0, 232, RX, 0.555)
        s.V, s.B = (V, B)

    def corners(c, *rings):
        G[c] = lambda s, q: [s.poly([(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q) for x0, x1, y0, y1 in r]) for r in rings]
    corners('/', [(108, 86, -110, -110), (412, 386, 750, 750), (492, 514, 750, 750), (188, 214, -110, -110)])
    corners('\\', [(492, 514, -110, -110), (412, 386, -110, -110), (108, 86, 750, 750), (188, 214, 750, 750)])
    corners('|', [(260, 236, -110, -110), (260, 236, 750, 750), (340, 364, 750, 750), (340, 364, -110, -110)])
    corners('E', [(90, 84, 0, 0), (90, 84, 710, 710), (522, 528, 710, 710), (522, 528, 626, 582), (176, 226, 626, 582), (176, 226, 397, 419), (510, 516, 397, 419), (510, 516, 315, 293), (176, 226, 315, 293), (176, 226, 84, 128), (530, 536, 84, 128), (530, 536, 0, 0)])
    corners('F', [(100, 94, 0, 0), (100, 94, 710, 710), (540, 546, 710, 710), (540, 546, 628, 582), (146, 179, 628, 582), (186, 236, 669, 640), (186, 236, 388, 410), (522, 528, 388, 410), (522, 528, 306, 285), (186, 236, 306, 285), (186, 236, 0, 0)])
    corners('I', [(80, 74, 0, 0), (80, 74, 84, 128), (257, 229, 84, 128), (257, 229, 626, 582), (80, 74, 626, 582), (80, 74, 710, 710), (520, 526, 710, 710), (520, 526, 626, 582), (343, 371, 626, 582), (343, 371, 84, 128), (520, 526, 84, 128), (520, 526, 0, 0)])
    corners('T', [(257, 229, 0, 0), (257, 229, 626, 582), (40, 40, 626, 582), (40, 40, 710, 710), (560, 560, 710, 710), (560, 560, 626, 582), (343, 371, 626, 582), (343, 371, 0, 0)])
    corners('Z', [(50, 44, 0, 0), (50, 44, 86, 128), (446, 381, 626, 582), (68, 62, 626, 582), (68, 62, 710, 710), (542, 548, 710, 710), (542, 548, 624, 582), (146, 214, 84, 128), (550, 556, 84, 128), (550, 556, 0, 0)])
    corners('z', [(82, 69, 0, 0), (82, 69, 84, 116), (418, 365, 456, 428), (92, 79, 456, 428), (92, 79, 530, 536), (510, 522, 530, 536), (510, 522, 446, 420), (174, 226, 74, 108), (518, 531, 74, 108), (518, 531, 0, 0)])
    G['.'] = lambda s, q: dot(s, 300, s.V * 0.5 + 36)
    G[':'] = lambda s, q: (dot(s, 300, s.V * 0.5 + 36), dot(s, 300, X - (s.V * 0.5 + 36)))
    G['H'] = lambda s, q: (s.box(z(60, 48, q), 0, z(146, 190, q), C), s.box(z(454, 410, q), 0, z(540, 552, q), C), s.box(100, z(315, 293, q), 500, z(399, 421, q)))
    corners('V', [(244, 227, 0, 0), (30, 20, C, C), (122, 171, C, C), (300, 300, 97, 228), (478, 429, C, C), (570, 580, C, C), (356, 373, 0, 0)])
    corners('v', [(247, 218, 0, 0), (50, 36, X, X), (142, 179, X, X), (300, 300, 86, 148), (458, 421, X, X), (550, 564, X, X), (353, 382, 0, 0)])
    G.pop('W_', None)
    return (G, track)
SWISS, track = _swiss()

def draw(c, w):
    s = Pen(w)
    V, B = (s.V, s.B)
    m = 300
    v = V / 2
    q = (w - 400) / 300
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
    e |= more(SimpleNamespace(**locals()), w, draw, track)
    e[c]()
    return s.P
