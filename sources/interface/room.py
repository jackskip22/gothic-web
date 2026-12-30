from math import hypot
import numpy as np
from shapely import set_precision, union_all
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.ops import unary_union
from .pen import draw
from .rules import DARK, EYELET, FEWEST, FINER, FIRM, GIVES, GRID, NARROW, NEARLY, PEN, SHARE_OUT, SLIVER, STEEP, STEP

def cross(a, b, c, d):
    r, s = b - a, d - c; w = r[:, None, 0] * s[None, :, 1] - r[:, None, 1] * s[None, :, 0]; q = c[None] - a[:, None]
    with np.errstate(all='ignore'): t = (q[..., 0] * s[None, :, 1] - q[..., 1] * s[None, :, 0]) / w; u = (q[..., 0] * r[:, None, 1] - q[..., 1] * r[:, None, 0]) / w
    return [(t[i, j], u[i, j]) for i, j in zip(*np.where((abs(w) > 1e-9) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)))]

def closest(a, b, c, d):
    best = None
    for p, q, r, flip in ((a, c, d, 0), (b, c, d, 0), (c, a, b, 1), (d, a, b, 1)):
        g = r - q; s = min(1, max(0, (p - q) @ g / max(g @ g, 1e-9))); far = hypot(*(p - q - s * g)); e = 0. if p is a or p is c else 1.
        if best is None or far < best[0] - 1e-6: best = far, *((s, e) if flip else (e, s))
    return best

class Sign:
    alike, sliver, stiff = 0, 26, .9

    def __init__(self, lines, pens, box, room, thinly, still=()):
        self.thinly, self.lines, self.box, self.pens, (self.gap, self.eye, self.least, _, self.short) = thinly, lines, box, pens, room; P, S, spots = [], [], []
        for k, line in enumerate(lines):
            ids = []
            for p in line:
                if len(ids) > 1 and p == line[0] and len(ids) == len(line) - 1: ids.append(ids[0]); continue
                P.append(p); ids.append(len(P) - 1)
            spots.append(ids); S += [(k, a, b) for a, b in zip(ids, ids[1:]) if hypot(P[a][0] - P[b][0], P[a][1] - P[b][1]) > 1e-6]
        self.P, self.S, self.spots = P, S, spots = np.array(P, float), S, spots; n, m = len(P), len(S); up = list(range(2 * n)); self.links = []
        fixed = [i for k in still for i in spots[k]]
        def top(i):
            while up[i] != i: i = up[i]
            return i
        def tie(i, j): up[top(i)] = top(j)
        ways = [P[b] - P[a] for _, a, b in S]; self.kind = ['H' if abs(g[1]) < 3.1 else 'V' if abs(g[0]) < 3.1 else 'D' for g in ways]
        for (_, a, b), kind in zip(S, self.kind):
            if kind != 'D': tie(2 * a + (kind == 'H'), 2 * b + (kind == 'H'))
        touch = np.eye(m, dtype=bool); cuts = [[] for _ in S]; rides = []; ends = {}
        for i, (_, a, b) in enumerate(S): ends.setdefault(a, []).append((i, 0)); ends.setdefault(b, []).append((i, 1))
        self.free = free = {l[0] for l in ends.values() if len(l) == 1}
        for i in range(m):
            for j in range(m):
                if i == j: continue
                if set(S[i][1:]) & set(S[j][1:]): touch[i, j] = True; continue
                if i < j:
                    for t, u in cross(P[[S[i][1]]], P[[S[i][2]]], P[[S[j][1]]], P[[S[j][2]]]): touch[i, j] = touch[j, i] = True; cuts[i].append((t, j, u)); cuts[j].append((u, i, t))
                for e in (0, 1):
                    p = S[i][1 + e]; a, b = S[j][1:]; g = P[b] - P[a]; s = min(1, max(0, (P[p] - P[a]) @ g / (g @ g)))
                    if hypot(*(P[p] - P[a] - s * g)) > 16: continue
                    touch[i, j] = touch[j, i] = True; rides.append((p, a, b, s, g / hypot(*g)))
                    if self.kind[j] != 'D': tie(2 * p + (self.kind[j] == 'H'), 2 * a + (self.kind[j] == 'H'))
        roots = sorted({top(i) for i in range(2 * n)}); col = {r: i for i, r in enumerate(roots)}; self.own = own = np.array([col[top(i)] for i in range(2 * n)]); self.N = N = len(roots)
        A = [np.eye(N)[i] * .2 for i in range(N)] + [np.eye(N)[own[2 * i + e]] * 300 for i in fixed for e in (0, 1)]; row = self.row
        self.keep, self.sort = [], []
        for (k, a, b), g, kind in zip(S, ways, self.kind):
            L = hypot(*g); g = g / L; A.append(row([a, b], [-1, 1], g) * .35)
            if kind == 'D': A.append(row([a, b], [-1, 1], (-g[1], g[0])) * self.stiff * min(1.6, (300 / max(L, 60)) ** .5))
            self.keep.append((a, b, g, (.93 if len(lines[k]) == 2 and L < 200 else self.short) * L, 2.))
            if kind == 'D' and abs(g[1]) * L > 40: self.keep.append((a, b, np.array([0, 1. if g[1] > 0 else -1.]), .78 * abs(g[1]) * L, 2.))
            if kind == 'D': post = abs(g[1]) >= STEEP * abs(g[0]); sx, sy = np.sign(g); self.keep.append((a, b, np.array([-.72 * sx, sy] if post else [.68 * sx, -sy]), 1., 30.))
        for l in ends.values():
            for x in range(len(l)):
                for y in range(x + 1, len(l)):
                    (i, e), (j, f) = l[x], l[y]; p = S[i][1 + e]; hi, hj = S[i][2 - e], S[j][2 - f]; a, b = P[hi] - P[p], P[hj] - P[p]; la, lb = hypot(*a), hypot(*b)
                    if a @ b / (la * lb) < -.985: nr = np.array([-b[1], b[0]]) / lb; A.append((row([hj, p], [1 / lb, -1 / lb], nr) + row([hi, p], [1 / la, -1 / la], nr)) * 260)
        for p, a, b, s, g in rides:
            for e in ((1, 0), (0, 1)): A.append(row([p, a, b], [1, s - 1, -s], e) * .7)
            A.append(row([p, a, b], [1, s - 1, -s], (-g[1], g[0])) * 25)
            if not 0 < s < 1: A.append(row([p, a, b], [1, s - 1, -s], g) * 25)
        self.past = []
        for i in range(m):
            for t, j, u in cuts[i]:
                if i < j:
                    for e in ((1, 0), (0, 1)): A.append(row([*S[i][1:], *S[j][1:]], [1 - t, t, u - 1, -u], e) * 1.1)
                for e in (0, 1):
                    at = P[S[i][1]] + t * (P[S[i][2]] - P[S[i][1]]); g = P[S[i][1 + e]] - at; L = hypot(*g)
                    if L > 18: self.past.append((S[i][1 + e], j, u, g / L, .5 * L, L if (i, e) in free and not any((v < t - .01) if e == 0 else (v > t + .01) for v, _, _ in cuts[i]) else 0))
        axes = []
        for k, ids in enumerate(spots):
            x = P[ids, 0]; near = [kind for s, kind in zip(S, self.kind) if s[0] == k]
            if near == ['V']: axes.append((x[0], [(ids[0], 1.)]))
            elif near == ['H'] or ids[0] == ids[-1]: lo, hi = ids[x.argmin()], ids[x.argmax()]; axes.append(((P[lo][0] + P[hi][0]) / 2, [(lo, .5), (hi, .5)]))
        for a, one in enumerate(spots):
            for b, two in enumerate(spots):
                if a == b or len(one) != len(two) or P[one, 0].min() + P[one, 0].max() >= P[two, 0].min() + P[two, 0].max(): continue
                c = (P[one, 0].min() + P[two, 0].max()) / 2; off, order = min(((np.abs(np.stack([2 * c - P[o, 0] - P[one, 0], P[o, 1] - P[one, 1]])).max(), o) for o in (two, two[::-1])), key=lambda v: v[0])
                if off > 50: continue
                for i, j in zip(one, order): A.append(row([i, j], [1, -1], (0, 1)) * .9); axes.append((c, [(i, .5), (j, .5)]))
        for i, (x, f) in enumerate(axes):
            for y, g in axes[i + 1:]:
                if abs(x - y) < 14: A.append(row([v for v, _ in f + g], [*(w for _, w in f), *(-w for _, w in g)], (1, 0)) * .6)
        self.face, self.side, self.white = [], [], []; web = MultiLineString([(P[a], P[b]) for _, a, b in S]).buffer(10); eyes = [LineString(h) for p in getattr(web, 'geoms', [web]) for h in p.interiors]; reach = 1.25 * (2 * max(pens) + self.gap) + 60
        for i in range(m):
            for j in range(i):
                if touch[i, j] or (S[i][0] in still and S[j][0] in still): continue
                far, t, u = closest(*P[[*S[i][1:]]], *P[[*S[j][1:]]])
                if far < 9 or far > reach: continue
                level = abs(ways[i] @ ways[j]) > .94 * hypot(*ways[i]) * hypot(*ways[j]); thin = PEN[300][0] + (0 if level else NEARLY)
                g = (P[S[i][1]] + t * ways[i] - P[S[j][1]] - u * ways[j]) / far; clear = thinly[i].distance(thinly[j]) if S[i][0] not in still and S[j][0] not in still else 99
                self.white.append((i, j, clear))
                if clear < 3:
                    by = far * pens[0] / PEN[300][0]; rows = row([*S[i][1:], *S[j][1:]], [1 - t, t, u - 1, -u], (1, 0)), row([*S[i][1:], *S[j][1:]], [1 - t, t, u - 1, -u], (0, 1)); A += [r * .5 for r in rows]
                    self.side.append((i, j, t, u, g, by)); self.side.append((i, j, t, u, -g, -1.04 * by)); continue
                if far < thin: self.face.append((i, j, g, max(self.sliver, clear), .7)); self.side.append((i, j, t, u, g, .55 * far)); continue
                facing = []
                for one, two, flip in ((i, j, 0), (j, i, 1)):
                    a, b = P[S[one][1]], P[S[one][2]]; c, d = P[S[two][1]], P[S[two][2]]; g = d - c
                    for v in np.linspace(0, 1, 9):
                        p = a + v * (b - a); w = min(1, max(0, (p - c) @ g / (g @ g))); q = c + w * g; l = hypot(*(p - q))
                        if l > far * 1.12 + 5 or any(z not in (i, j) and cross((p + (q - p) * .08)[None], (p + (q - p) * .92)[None], P[[S[z][1]]], P[[S[z][2]]]) for z in range(m)): continue
                        facing.append((w, v) if flip else (v, w))
                if not facing: continue
                g = (P[S[i][1]] + t * ways[i] - P[S[j][1]] - u * ways[j]) / far; between = LineString([P[S[i][1]] + t * ways[i], P[S[j][1]] + u * ways[j]]); hole = any(e.convex_hull.contains(between.centroid) for e in eyes); self.face.append((i, j, g, max(30, min(self.eye if hole else self.gap, far - PEN[300][0])), 1.)); self.side.append((i, j, t, u, g, .55 * far))

        A = np.array(A); self.G = A.T @ A; self.mouth, self.peak = [], []
        for i, e in free:
            p = P[S[i][1 + e]]
            for j in range(m):
                if j == i or not touch[i, j] or (S[i][0] in still and S[j][0] in still): continue
                a, g = P[S[j][1]], ways[j]; s = min(1, max(0, (p - a) @ g / (g @ g))); v = p - a - s * g; far = hypot(*v)
                if 16 < far < reach and abs(ways[i] @ g) / hypot(*ways[i]) / hypot(*g) > .5 and abs(v @ g) < .8 * far * hypot(*g): self.mouth.append((i, e, j, v / far))

        for i in range(m):
            for j in range(i):
                if self.least >= .9 or not touch[i, j]: continue
                far, t, u = closest(*P[[*S[i][1:]]], *P[[*S[j][1:]]]) if not (got := [(t, u) for t, k, u in cuts[i] if k == j]) else (0, *got[0]); peak = P[S[i][1]] + t * ways[i]
                for k in range(m):
                    if k in (i, j) or not (touch[i, k] and touch[j, k]): continue
                    a, g = P[S[k][1]], ways[k]; s = (peak - a) @ g / (g @ g); v = peak - a - min(1, max(0, s)) * g; far = hypot(*v)
                    if .03 < s < .97 and 60 < far < reach: self.peak.append((i, j, t, k, v / far, min(far - PEN[300][0], EYELET)))

    def row(self, ids, by, way):
        r = np.zeros(self.N)
        for i, a in zip(ids, by): r[self.own[2 * i]] += a * way[0]; r[self.own[2 * i + 1]] += a * way[1]
        return r

    def half(self, i, t, way, k, P):
        a, b = P[self.S[i][1]], P[self.S[i][2]]; x, y = (b - a) / max(hypot(*(b - a)), 1e-9); pen = self.pens[self.S[i][0]] * k / 2; tip = 0 if t < .02 else 1 if t > .98 else None
        if tip is None: return pen
        if (i, tip) not in self.free: return pen * min(1.35, abs(x * way[1] - y * way[0]) + abs(x * way[0] + y * way[1]))
        out = 1 if tip else -1; x, y = x * out, y * out
        if abs(y) >= STEEP * abs(x): ahead, side = (pen * x / abs(y), pen * np.sign(y)), (pen / abs(y), 0)
        else: reach = 0 if abs(y) > .24 else pen; ahead, side = (reach * np.sign(x), reach * y / abs(x)), (0, pen / abs(x))
        return max(pen * abs(x * way[1] - y * way[0]), ahead[0] * way[0] + ahead[1] * way[1] + abs(side[0] * way[0] + side[1] * way[1]))

    def settled(self, k, rounds=16):
        base, S, row, own = self.P, self.S, self.row, self.own; z = np.zeros(self.N); low, high = self.box[:2], self.box[2:]
        for step in range(rounds):
            P = base + z[own].reshape(-1, 2); C, need, much = [], [], []
            def ask(r, n, w): C.append(r); need.append(n); much.append(w)
            for i, j, g0, gap, firm in self.face:
                a, b, c, d = P[S[i][1]], P[S[i][2]], P[S[j][1]], P[S[j][2]]
                for t, u in {closest(a, b, c, d)[1:], *((e, min(1, max(0, ((a + e * (b - a)) - c) @ (d - c) / ((d - c) @ (d - c))))) for e in (0., 1.)), *((min(1, max(0, ((c + e * (d - c)) - a) @ (b - a) / ((b - a) @ (b - a)))), e) for e in (0., 1.))}:
                    v = a + t * (b - a) - c - u * (d - c); l = hypot(*v); near = closest(a, b, c, d)[0]
                    if l > near * 1.12 + 5 and l > 9: continue
                    g = v / l if l > 8 and v @ g0 > .35 * l else g0
                    ask(row([*S[i][1:], *S[j][1:]], [1 - t, t, u - 1, -u], g), self.half(i, t, -g, k, P) + self.half(j, u, g, k, P) + gap - v @ g, firm)
            for i, j, g0, *_ in self.face if self.alike else ():
                a, b, c, d = P[S[i][1]], P[S[i][2]], P[S[j][1]], P[S[j][2]]
                if abs((b - a) @ (d - c)) < .97 * hypot(*(b - a)) * hypot(*(d - c)): continue
                _, t, u = closest(a, b, c, d); v = a + t * (b - a) - c - u * (d - c); ask(row([*S[i][1:], *S[j][1:]], [1 - t, t, u - 1, -u], g0), self.half(i, .5, -g0, k, P) + self.half(j, .5, g0, k, P) + self.alike - v @ g0, .3)
            for i, e, j, g0 in self.mouth:
                p, a, g = P[S[i][1 + e]], P[S[j][1]], P[S[j][2]] - P[S[j][1]]; s = min(1, max(0, (p - a) @ g / (g @ g))); v = p - a - s * g; l = hypot(*v); w = v / l if l > 8 and v @ g0 > .35 * l else g0
                ask(row([S[i][1 + e], *S[j][1:]], [1, s - 1, -s], w), (self.pens[S[i][0]] + self.pens[S[j][0]]) * k / 2 + self.gap * .5 - v @ w, .6)
            for i, j, t, floor, g0, white in self.peak:
                at = P[S[i][1]] * (1 - t) + P[S[i][2]] * t; a = P[S[floor][1]]; g = P[S[floor][2]] - a; s = min(1, max(0, (at - a) @ g / (g @ g))); v = at - a - s * g; l = hypot(*v); w = v / l if l > 8 and v @ g0 > .35 * l else g0
                ask(row([*S[i][1:], *S[floor][1:]], [1 - t, t, s - 1, -s], w), self.pens[S[i][0]] * k / 2 * 1.3 + self.pens[S[floor][0]] * k / 2 + white - v @ w, .7)
            for i, j, t, u, g, l in self.side: ask(row([*S[i][1:], *S[j][1:]], [1 - t, t, u - 1, -u], g), l - (P[S[i][1]] * (1 - t) + P[S[i][2]] * t - P[S[j][1]] * (1 - u) - P[S[j][2]] * u) @ g, 1.01)
            for p, j, u, g, l, whole in self.past:
                r = row([p, *S[j][1:]], [1, u - 1, -u], g); at = (P[p] - P[S[j][1]] * (1 - u) - P[S[j][2]] * u) @ g; ask(r, l - at, 1.01)
                if whole and whole < 150: ask(r, self.pens[S[j][0]] * k / 2 + min(34, whole * .5) - at, .5)
            for a, b, g, l, w in self.keep: ask(row([b, a], [1, -1], g), l - (P[b] - P[a]) @ g, w)
            for ids, pen in zip(self.spots, self.pens):
                for n, i in enumerate(ids):
                    g = P[ids[n - 1 if n else 1]] - P[i]; far = hypot(*g); slant = far / abs(g[1]) if abs(g[1]) >= STEEP * abs(g[0]) else 1
                    for e in (0, 1): r = row([i], [1], np.eye(2)[e]); h = pen * k / 2 * (1 if slant <= 1.18 or e else slant + abs(g[0] / g[1]) if self.alike else slant * .85); out = slant > 1.18 and e == 0; ask(r, (low[e] + h if out else min(low[e] + h, base[i][e])) - P[i][e], 3.); ask(-r, P[i][e] - (high[e] - h if out else max(high[e] - h, base[i][e])), 3.)
            C = np.array(C); need = np.array(need) + C @ z; much = np.array(much) * FIRM; y = z.copy()
            for n in range(14):
                on = need - C @ y > 0; Cw = C[on] * much[on, None]; new = np.linalg.solve(self.G + C[on].T @ Cw + 1e-6 * np.eye(self.N), Cw.T @ need[on]); done = abs(new - y).max() < .05
                y = new if done else y + (new - y) * (1 if n < 6 else .5)
                if done: break
            go = abs(y - z).max(); z = z + (y - z) * (.7 if go > .6 and step > 2 else 1)
            if go < .6: break
        P = base + z[own].reshape(-1, 2); return P, max([0, *(need - C @ z)[much == FIRM]])

    def grown(self, ink):
        steps = [1 - .02 * n for n in range(round((1 - self.least) / .02) + 1)]; low, high, done = 0, len(steps) - 1, {}; spots = lambda P: [[tuple(P[i]) for i in ids] for ids in self.spots]
        while True:
            n = 0 if not done else (low + high) // 2; done[n] = self.settled(steps[n])
            if done[n][1] <= self.gap * .3: high = n
            else: low = min(n + 1, high)
            if low >= high and high in done: break
        def holes(made, least): whole = unary_union(made); return sum(Polygon(h).area > least for p in getattr(whole, 'geoms', [whole]) for h in p.interiors)
        before = holes(self.thinly, 900)
        def closed(n):
            drawn = ink(spots(done[n][0]), [p * steps[n] for p in self.pens]); return max(0, before - holes(drawn, 250)) + sum(drawn[i].distance(drawn[j]) < min(NARROW, .8 * clear) for i, j, clear in self.white if clear > 3)
        best = high
        if self.least < .9 and (least := closed(high)):
            for n in range(high + 2, len(steps), 2):
                if steps[n] < FINER * steps[high] or not least: break
                done[n] = self.settled(steps[n])
                if (now := closed(n)) < least: best, least = n, now
        return spots(done[best][0]), [p * steps[best] for p in self.pens], done[best][1]

class Black(Sign): alike, sliver, stiff = SHARE_OUT, SLIVER, 3

def parts(shape): return list(getattr(shape, 'geoms', [shape]))

FINE = .01

def faults(thin, ink):
    swell = lambda s, *by: [s := set_precision(s.buffer(b, join_style='mitre').buffer(0), FINE) for b in by][-1]; whole = lambda quads: swell(union_all(quads, grid_size=FINE), .6, -.6)
    thin, fat = whole(thin), whole(ink); holes = lambda s, least: sum(Polygon(r).area > least for p in parts(s) for r in p.interiors); left = lambda a, b, least: sum(g.area for g in parts(a.difference(b, grid_size=FINE)) if g.area > least)
    hairs = lambda s: left(swell(s, 7, -7), s, 260); hair = max(0, hairs(fat) - 1.2 * hairs(thin) - 200); splinter = left(fat, swell(fat, -9, 9.2), 60)
    return max(0, holes(thin, 900) - holes(fat, 250)) + abs(len(parts(thin)) - len(parts(fat))) + min(3, hair / 500) + min(2, splinter / 60)

def black(lines, box, cut, marks=(), least=None, seven=None):
    size = lambda w: (box[2] - box[0] - w, box[3] - box[1] - w); thinly = [Polygon(q).buffer(0) for q in draw(lines, cut, 300)]; first, last, best = PEN[900][0], min(least or FEWEST, PEN[900][0]), None
    for w in [*np.arange(first, last, -3.), last]:
        pens = [w] * len(lines) + [w * share for _, share in marks]; spots = [[(box[0] + p / 2 + x / GRID * size(p)[0], p / 2 + y / GRID * size(p)[1]) for x, y in l] for l, p in zip([*lines, *(l for l, _ in marks)], pens)]
        sign = Black(spots, pens, (box[0], 0, box[2], box[3] - box[1]), (w / 3, w / (2.6 if least else 2.2), .5 if least else 1, 1, .8 if least else .55), thinly, range(len(lines), len(pens))); P, lack = sign.settled(1)
        made = [[((P[i][0] - box[0] - w / 2) / size(w)[0] * GRID, (P[i][1] - w / 2) / size(w)[1] * GRID) for i in ids] for ids in sign.spots][:len(lines)]; own = [(w, w)] * len(lines)
        ink = [Polygon(q).buffer(0) for q in draw(made, box, 900, own, lines, cut)]; fits = lack <= w / 3 * (.2 if least else .12) + 2 and (not least or unary_union(ink).area <= DARK * 1e6)
        shut = sum(ink[i].distance(ink[j]) < min(SLIVER * .6, .9 * clear) for i, j, clear in sign.white if clear > 3 and max(i, j) < len(ink)); lost = shut + faults(thinly, ink) if least and fits else shut
        worth = (0, lost + (first - w) / GIVES) if fits else (1, w)
        if best is None or worth < best[0]: best = worth, made, own
        if fits and (not lost or not least) or best[0][0] == 0 and (first - w) / GIVES > best[0][1]: break
    if seven and best[0] > (0, 1 + (first - best[2][0][0]) / GIVES):
        shape = lambda lines, w: [Polygon(q).buffer(0) for q in draw(lines, box, 900, [(w, w)] * len(lines), thin, cut)]; thin = lines; was = faults(thinly, shape(best[1], best[2][0][0])) + (first - best[2][0][0]) / GIVES
        for w in np.arange(least, least * STEP, -2.):
            if (now := faults(thinly, shape(seven, w)) + (first - w) / GIVES) < was: was, best = now, (best[0], seven, [(w, w)] * len(lines))
    return best[1:]

def heavy(lines, box, pen, room, still=()):
    size = (box[2] - box[0]) * (box[3] - box[1]); web = lambda w: MultiLineString([[(p[0] / GRID * (box[2] - box[0] - w), p[1] / GRID * (box[3] - box[1] - w)) for p in l] for l in lines]).buffer(w / 2, cap_style='square', join_style='mitre').area / size
    full = pen; pen = next(w for w in np.arange(full, 0, -1.) if web(w) <= room[3]); room = *room[:2], min(1, room[2] * full / pen), *room[3:]
    thinly = [Polygon(q).buffer(0) for q in draw(lines, box, 300)]
    down = lambda p, w: (box[0] + w / 2 + p[0] / GRID * (box[2] - box[0] - w), w / 2 + p[1] / GRID * (box[3] - box[1] - w))
    back = lambda p, w: ((p[0] - box[0] - w / 2) / (box[2] - box[0] - w) * GRID, (p[1] - w / 2) / (box[3] - box[1] - w) * GRID)
    pens = [pen] * len(lines) + [w for _, w in still]; every = [*lines, *(l for l, _ in still)]
    ink = lambda made, pens: [Polygon(q).buffer(0) for q in draw([[back(p, w) for p in l] for l, w in zip(made, pens)][:len(lines)], box, 900, [(w, w) for w in pens], lines)]
    made, pens, _ = Sign([[down(p, w) for p in l] for l, w in zip(every, pens)], pens, (box[0], 0, box[2], box[3] - box[1]), room, thinly, range(len(lines), len(every))).grown(ink)
    return [[back(p, w) for p in l] for l, w in zip(made, pens)][:len(lines)], [(w, w) for w in pens[:len(lines)]]
