from itertools import permutations
from math import atan2, cos, hypot, radians, sin
import numpy as np

SMOOTH, NEAR = radians(24), .35
BLEND = np.array([((1 - t) ** 2, 2 * t * (1 - t), t * t) for t in np.linspace(0, 1, 17)])
KNOWN = {}


def angle(u, v): return atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
def way(a, b): return b[0] - a[0], b[1] - a[1]


def gap(p, a, b):
    d = way(a, b); f = min(1, max(0, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2 or 1))); return hypot(p[0] - a[0] - d[0] * f, p[1] - a[1] - d[1] * f)


def tidy(ring, least):
    p = []; again = True
    for q in ring:
        if not p or hypot(*way(p[-1], q)) > .6: p.append(q)
    if len(p) > 3 and hypot(*way(p[-1], p[0])) <= .6: p.pop()
    while again and len(p) > 3:
        again = False
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]; u, v = way(a, b), way(b, c)
            if abs(u[0] * v[1] - u[1] * v[0]) <= least * hypot(*way(a, c)) and u[0] * v[0] + u[1] * v[1] > 0: del p[i]; again = True; break
    return p


def events(ring, bent):
    p = tidy(ring, .004 if bent else .3); n = len(p); e = [way(p[i], p[(i + 1) % n]) for i in range(n)]; far = [hypot(*q) for q in e]; t = [angle(e[i - 1], e[i]) for i in range(n)]
    if not bent: return [(t[i], [p[i]], (e[i - 1], e[i])) for i in range(n)]
    def tied(i):
        k = (i + 1) % n
        return min(map(abs, e[i])) > 1e-5 and abs(t[i]) < SMOOTH and abs(t[k]) < SMOOTH and t[i] * t[k] > 0 and far[i] < 2.6 * max(far[i - 1] if abs(t[i - 1]) < SMOOTH and t[i - 1] * t[i] > 0 else 0, far[k] if abs(t[(k + 1) % n]) < SMOOTH and t[(k + 1) % n] * t[k] > 0 else 0)
    def axis(i):
        a, b = e[i - 1], e[i]
        for d in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            u, v = angle(a, d), angle(d, b)
            if abs(u) > .004 and abs(v) > .004 and u * v > 0 and abs(u) + abs(v) < SMOOTH: return d
    tie = [tied(i) for i in range(n)]; over = [axis(i) if tie[i] and tie[i - 1] else None for i in range(n)]; start = next((i for i in range(n) if not tie[i - 1]), None); round_ = start is None
    if round_: start = next(i for i in range(n) if over[i])
    out, run, first = [], [], over[start] if round_ else e[start - 1]
    def close(last): out.append((sum(angle(a, b) for a, b in zip([first, *(e[j] for j in run[:-1])], [*(e[j] for j in run[:-1]), last])), [p[j] for j in run], (first, last)))
    for k in range(n):
        i = (start + k) % n; run.append(i)
        if over[i] and len(run) > 1: close(over[i]); run, first = [i], over[i]
        if not tie[i]: close(e[i]); run, first = [], e[i]
    if round_: run.append(start); close(over[start])
    return [q for i, q in enumerate(out) if len(q[1]) > 1 or abs(q[0]) > .021 or gap(q[1][0], out[i - 1][1][-1], out[(i + 1) % len(out)][1][0]) > .35]


def matched(rings, bent):
    looks = [events(r, bent) for r in rings]; lead = max(range(len(looks)), key=lambda m: len(looks[m])); base = looks[lead]; n = len(base); sets = []
    def spots(look):
        xs, ys = [q[0] for _, r, _ in look for q in r], [q[1] for _, r, _ in look for q in r]; a, b, w, h = min(xs), min(ys), max(max(xs) - min(xs), 1), max(max(ys) - min(ys), 1)
        return [((r[0][0] + r[-1][0]) / 2 - a, (r[0][1] + r[-1][1]) / 2 - b) for _, r, _ in look], w, h
    home, bw, bh = spots(base)
    for m, look in enumerate(looks):
        if m == lead: sets.append(list(range(n))); continue
        spot, w, h = spots(look); k = len(look)
        def cost(i, j): (x, y), (u, v) = home[i], spot[j]; return 2 * abs(base[i][0] - look[j][0]) + 3 * hypot(x / bw - u / w, y / bh - v / h)
        best = None
        for turn in range(n if k == n else n):
            if cost(turn, 0) > 5: continue
            INF = 1e9; row = [[INF] * (k + 1) for _ in range(n + 1)]; row[0][0] = 0; back = {}
            for i in range(1, n + 1):
                for j in range(max(0, k - n + i), min(i, k) + 1):
                    a = row[i - 1][j - 1] + cost((turn + i - 1) % n, j - 1) if j else INF; b = row[i - 1][j] + .5 + abs(base[(turn + i - 1) % n][0]) if j < i or i > k else INF
                    row[i][j], back[i, j] = min((a, 1), (b, 0))
            if row[n][k] < (best[0] if best else INF):
                own, i, j = [None] * n, n, k
                while i:
                    if back[i, j]: j -= 1; own[(turn + i - 1) % n] = j
                    i -= 1
                best = row[n][k], own
        if best is None: return None
        sets.append(best[1])
    out = []
    for look, own in zip(looks, sets):
        full = [look[j] if j is not None else None for j in own]
        for i in range(n):
            if full[i]: continue
            a = next(k for k in range(1, n) if full[i - k]); b = next(k for k in range(1, n) if full[(i + k) % n]); p, q = full[i - a][1][-1], full[(i + b) % n][1][0]
            (x, y), (u, v), (s, t) = home[i - a], home[i], home[(i + b) % n]; d = (s - x) ** 2 + (t - y) ** 2; f = min(1, max(0, ((u - x) * (s - x) + (v - y) * (t - y)) / d)) if d else 0
            full[i] = 0, [(p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)], (way(p, q), way(p, q))
        out.append(full)
    return out


def meet(p, d, q, e):
    z = d[0] * e[1] - d[1] * e[0]
    if abs(z) < 1e-6 * hypot(*d) * hypot(*e): return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    f = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / z; return p[0] + d[0] * f, p[1] + d[1] * f


def tangents(run, ends):
    d = [ends[0], *(way(a, b) for a, b in zip(run, run[1:])), ends[1]]; unit = [(x / (hypot(x, y) or 1), y / (hypot(x, y) or 1)) for x, y in d]; far = [0, *(hypot(*way(a, b)) for a, b in zip(run, run[1:])), 0]; out = []
    for i in range(len(run)):
        a, b = unit[i], unit[i + 1]; u, v = (far[i + 1], far[i]) if far[i] and far[i + 1] else (1, 0) if not far[i] and i else (0, 1)
        if i in (0, len(run) - 1) and len(run) > 2:
            j = 1 if i == 0 else len(run) - 2; near, step = (unit[1], angle(unit[1], unit[2])) if i == 0 else (unit[-2], angle(unit[-3], unit[-2])); lean = (-.5 if i == 0 else .5) * step; out.append((near[0] * cos(lean) - near[1] * sin(lean), near[0] * sin(lean) + near[1] * cos(lean))); continue
        x, y = a[0] * u + b[0] * v, a[1] * u + b[1] * v; out.append((x, y))
    return out


def square(run, ends):
    way_ = tangents(run, ends)
    for i, old in ((0, ends[0]), (-1, ends[1])):
        for axis in (0, 1):
            if abs(way_[i][axis]) < .05 * hypot(*way_[i]): way_[i] = tuple(0 if k == axis else (1 if way_[i][k] > 0 else -1) for k in (0, 1))
    return way_


def curve(run, dirs, cuts):
    turn = [0]
    for a, b in zip(dirs, dirs[1:]): turn.append(turn[-1] + angle(a, b))
    full = turn[-1]; at = [0]
    for f in cuts: at.append(max(at[-1] + 1, min(range(len(run)), key=lambda i: abs(turn[i] - f * full))))
    at.append(len(run) - 1)
    if any(b <= a for a, b in zip(at, at[1:])): return None
    pieces, off = [], 0
    for a, b in zip(at, at[1:]):
        p, q = run[a], run[b]; c = meet(p, dirs[a], q, dirs[b]); pieces.append((c, q))
        if b > a + 1: line = BLEND @ np.array((p, c, q)); d = line[1:] - line[:-1]; w = np.array(run[a + 1:b])[:, None] - line[:-1]; f = np.clip((w * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1); off = max(off, float(np.sqrt(((w - d * f[..., None]) ** 2).sum(2)).min(1).max()))
    return pieces, off


def bends(runs):
    unit = lambda d: tuple(round(v / (hypot(*d) or 1), 4) for v in d); key = tuple((tuple((round(x - r[0][0], 2), round(y - r[0][1], 2)) for x, y in r), tuple(map(unit, ends))) for _, r, ends in runs)
    if key not in KNOWN: KNOWN[key] = fitted([(0, r, ends) for r, ends in key])
    return [[((x + r[0][0], y + r[0][1]), on) for (x, y), on in own] for own, (_, r, _) in zip(KNOWN[key], runs)]


def fitted(runs):
    live = [i for i, (_, r, _) in enumerate(runs) if len(r) > 2]
    if not live: return [[(r[0], 1)] if len(r) == 1 else [(r[0], 1), (r[-1], 1)] for _, r, _ in runs] if len({len(r) for _, r, _ in runs}) == 1 else [[(r[0], 1), (r[-1], 1)] for _, r, _ in runs]
    dirs = {i: square(runs[i][1], runs[i][2]) for i in live}; best = None
    def tried(cuts):
        made = {i: curve(runs[i][1], dirs[i], cuts) for i in live}; return None if None in made.values() else (max(o for _, o in made.values()), made, len(cuts) + 1)
    for n in range(1, 7):
        cuts = [k / n for k in range(1, n)]; now = tried(cuts)
        if now is None: continue
        step = .5 / n
        while step > .03 and now[0] >= NEAR and n > 1:
            found = min(((t[0], c, t) for k in range(n - 1) for by in (-step, step) for c in [[*cuts[:k], cuts[k] + by, *cuts[k + 1:]]] if all(a < b for a, b in zip([0, *c], [*c, 1])) and (t := tried(c))), key=lambda f: f[0], default=None)
            if found and found[0] < now[0] - .01: cuts, now = found[1:]
            else: step /= 2
        if best is None or now[0] < best[0]: best = now
        if best[0] < NEAR: break
    out = []
    for i, (_, r, _) in enumerate(runs):
        if i in live: out.append([(r[0], 1), *(q for c, e in best[1][i][0] for q in ((c, 0), (e, 1)))])
        elif len(r) == 1: out.append([(r[0], 1), *[(r[0], 0), (r[0], 1)] * best[2]])
        else: a, b = r[0], r[-1]; out.append([(a, 1), *[q for k in range(best[2]) for q in ((tuple(a[z] + (b[z] - a[z]) * (k + .5) / best[2] for z in (0, 1)), 0), (tuple(a[z] + (b[z] - a[z]) * (k + 1) / best[2] for z in (0, 1)), 1))]])
    return out


def outlines(rings, bent):
    looks = matched(rings, bent)
    if looks is None: return None
    out = [[] for _ in rings]
    for runs in zip(*looks):
        for own, piece in zip(out, bends(runs)): own += piece
    return out


def lean(ring): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def paired(groups):
    base = groups[0]; out = [[r] for r in base]
    def spot(all_):
        xs, ys = [p[0] for r in all_ for p in r], [p[1] for r in all_ for p in r]; a, b, w, h = min(xs), min(ys), max(max(xs) - min(xs), 1), max(max(ys) - min(ys), 1)
        return [((min(p[0] for p in r) + max(p[0] for p in r) - 2 * a) / 2 / w, (min(p[1] for p in r) + max(p[1] for p in r) - 2 * b) / 2 / h, lean(r) > 0) for r in all_]
    home = spot(base)
    for group in groups[1:]:
        if len(group) != len(base): return None
        there = spot(group); order = min(permutations(range(len(base))), key=lambda o: sum(hypot(home[i][0] - there[j][0], home[i][1] - there[j][1]) + 9 * (home[i][2] != there[j][2]) for i, j in enumerate(o))) if len(base) < 8 else None
        if order is None: return None
        for i, j in enumerate(order): out[i].append(group[j])
    return out


def traced(shapes, bent):
    groups = [[list(r.coords)[:-1] for g in getattr(s, 'geoms', [s]) if not g.is_empty for r in (g.exterior, *g.interiors)] for s in shapes]
    groups = [[r if (lean(r) < 0) == (k == 0) else r[::-1] for r, k in zip(g, kinds)] for g, kinds in zip(groups, [[k > 0 for p in getattr(s, 'geoms', [s]) if not p.is_empty for k in range(1 + len(p.interiors))] for s in shapes])]
    pairs = paired(groups)
    if pairs is None: return None
    out = [[] for _ in shapes]
    for rings in pairs:
        made = outlines(rings, bent)
        if made is None: return None
        for own, r in zip(out, made): own.append(r)
    return out


def thinned(looks):
    out = [[] for _ in looks]
    for rings in zip(*looks):
        rows = [[((round(x), round(y)), on) for (x, y), on in r] for r in rings]; n = len(rows[0]); keep = []; k = 0
        for i in range(n):
            if keep and all(r[i] == r[keep[-1]] for r in rows): continue
            if rows[0][i][1] and keep and rows[0][keep[-1]][1] and all(max(abs(r[i][0][z] - r[keep[-1]][0][z]) for z in (0, 1)) <= 1 for r in rows): continue
            keep.append(i)
        while len(keep) > 3 and all(r[keep[0]] == r[keep[-1]] for r in rows): keep.pop()
        on = [bool(rows[0][i][1]) for i in keep]; m = len(keep); spare = {k for k in range(m) if m > 3 and on[k] and not on[k - 1] and not on[(k + 1) % m] and all(max(abs((r[keep[k - 1]][0][z] + r[keep[(k + 1) % m]][0][z]) / 2 - r[keep[k]][0][z]) for z in (0, 1)) <= .5 for r in rows)}
        for own, r in zip(out, rows): own.append([r[i] for k, i in enumerate(keep) if k not in spare])
    return out
