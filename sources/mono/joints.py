from math import dist, hypot
from shapely.geometry import Polygon

NEAR, FAR, SLIP = .75, 2.2, 14

def way(a, b): n = dist(a, b) or 1; return (b[0] - a[0]) / n, (b[1] - a[1]) / n
def leave(c): return way(c[-2], c[-1]) if dist(c[-2], c[-1]) > .01 else way(c[0], c[-1])
def enter(c): return way(c[0], c[1]) if dist(c[0], c[1]) > .01 else way(c[0], c[-1])
def middle(a, b): return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
def spot(c, t): return tuple(c[0][i] + (c[1][i] - c[0][i]) * t for i in (0, 1)) if len(c) == 2 else tuple(sum(k * p[i] for k, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), c)) for i in (0, 1))
def meet(p, u, q, v):
    z = u[0] * v[1] - u[1] * v[0]
    if abs(z) < .06: return None
    t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / z; return p[0] + u[0] * t, p[1] + u[1] * t

class Stroke:
    def __init__(s, ring, pen, told=None, held=False):
        s.ring, s.ends, s.line, s.held, s.frame, s.plain = ring, [], [], held, False, False; n = len(ring); found = told or []
        for i, c in enumerate(ring):
            if len(c) != 2 or told is not None: continue
            u, v = leave(ring[i - 1]), enter(ring[(i + 1) % n]); wide = abs((c[1][0] - c[0][0]) * u[1] - (c[1][1] - c[0][1]) * u[0])
            if u[0] * v[0] + u[1] * v[1] < -.999 and .5 * pen < wide < 1.25 * pen and min(dist(ring[i - 1][0], ring[i - 1][-1]), dist(ring[(i + 1) % n][0], ring[(i + 1) % n][-1])) > .4 * pen: found.append(i)
        if len(found) != 2: return
        i, j = found; left, right = ring[i + 1:j], [c[::-1] for c in (ring[j + 1:] + ring[:i])[::-1]]
        if len(left) != len(right): return
        s.ends = found; s.line = [middle(spot(a, t), spot(b, t)) for a, b in zip(left, right) for t in ((0, 1) if len(a) == 2 else (0, .125, .25, .375, .5, .625, .75, .875, 1))]
        s.plain = len(ring) == 4 and all(len(c) == 2 for c in ring) and all(min(abs(c[0][0] - c[1][0]), abs(c[0][1] - c[1][1])) < .01 for c in ring)
        s.half = dist(*ring[i]) / 2

    def end(s, e):
        i = s.ends[e]; c = s.ring[i]; return c[0], c[1], leave(s.ring[i - 1]), middle(*c)
    def cut(s, e, p, q):
        i = s.ends[e]; n = len(s.ring); c = s.ring[i]; before, after = s.ring[i - 1], s.ring[(i + 1) % n]; before[-1] = p; after[0] = q; s.ring[i] = [p, q]

def nearest(line, m):
    best = 9e9, 0, 0
    for k, (a, b) in enumerate(zip(line, line[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]; far = dx * dx + dy * dy
        if far < 1: continue
        t = max(0, min(1, ((m[0] - a[0]) * dx + (m[1] - a[1]) * dy) / far)); best = min(best, (hypot(m[0] - a[0] - t * dx, m[1] - a[1] - t * dy), k, t))
    return best

def tee(a, e, b, k):
    p, q, u, m = a.end(e); v = way(b.line[k], b.line[k + 1]); x, y = meet(p, u, b.line[k], v), meet(q, u, b.line[k], v); return (x, y) if x and y else None

def corner(a, e, b, f, sharp):
    p, q, u, _ = a.end(e); r, t, v, _ = b.end(f); x, y = (meet(p, u, r, way(r, t)), meet(q, u, r, way(r, t))) if sharp else (meet(p, u, t, v), meet(q, u, r, v)); return (x, y) if x and y else None

def framed(ring, V, B):
    xs, ys = [p[0] for c in ring for p in c], [p[1] for c in ring for p in c]; v, h = V / 2, B / 2; l, r, b, t = min(xs) + v, max(xs) - v, min(ys) + h, max(ys) - h; out = []
    for line in ([(l, b - h), (l, t + h)], [(r, b - h), (r, t + h)], [(l - v, b), (r + v, b)], [(l - v, t), (r + v, t)]): s = Stroke.__new__(Stroke); s.ring, s.ends, s.line, s.plain, s.half, s.held, s.frame = ring, [], line, True, v if line[0][0] == line[1][0] else h, False, True; out.append(s)
    return out

def node(s, e, half): m, u = s.end(e)[3], s.end(e)[2]; return min(s.nodes, key=lambda n: dist(n, m)) if s.nodes else tuple(m[i] - u[i] * half / max(abs(u[0]), abs(u[1])) for i in (0, 1))
def level(p, q): return 0 if abs(p[0] - q[0]) < .01 else 1 if abs(p[1] - q[1]) < .01 else None

def joined(P, pen, flat, held=(), nodes={}, plan=None):
    strokes, i = [], 0; told = iter(plan[0] if plan else ())
    span = lambda ring, k: (min(p[k] for c in ring for p in c), max(p[k] for c in ring for p in c)); box = lambda ring: len(ring) == 4 and all(len(c) == 2 and level(*c) is not None for c in ring)
    while i < len(P):
        if i + 1 < len(P) and box(P[i]) and box(P[i + 1]) and all(a < c and b > d for k in (0, 1) for (a, b), (c, d) in [(span(P[i], k), span(P[i + 1], k))]): strokes += framed(P[i], pen, flat); i += 2; continue
        strokes.append(Stroke(P[i], pen, next(told) if plan else None, i in held)); strokes[-1].nodes = nodes.get(i); i += 1
    links, done, found = [], set(), [list(s.ends) for s in strokes if not s.frame]

    def solid(s): return Polygon([spot(c, t) for c in s.ring for t in ((0,) if len(c) == 2 else (0, .25, .5, .75))]).buffer(0)

    def choices():
        best = []; solids = [solid(s) for s in strokes]
        for x, a in enumerate(strokes):
            for e in range(len(a.ends)):
                _, _, u, m = a.end(e)
                if a.held and m[1] > a.end(1 - e)[3][1]: continue
                for y, b in enumerate(strokes):
                    if y == x or not b.line or a.plain and b.plain: continue
                    off, k, _ = nearest(b.line, node(a, e, pen / 2) if a.nodes else m)
                    if solids[x].distance(solids[y]) > SLIP: continue
                    if off > (.9 if a.nodes else NEAR) * pen: continue
                    ends = [(dist(b.end(f)[3], m), f) for f in range(len(b.ends)) if not (b.held and b.end(f)[3][1] > b.end(1 - f)[3][1])]; f = min(ends)[1] if ends and min(ends)[0] < 1.3 * pen else None
                    if any(abs(v[3][1] - m[1]) < 2 and u[1] * v[2][1] > 0 and u[0] * v[2][0] + u[1] * v[2][1] > 0 and dist(v[3], m) < 1.5 * pen for v in map(b.end, range(len(b.ends)))): continue
                    best.append((max(0, off / pen - .53) + 1.1, x, e, y, k, None, False))
                    if f is None or dist(node(a, e, pen / 2), node(b, f, pen / 2)) > (.55 if a.nodes else 1) * pen or solids[x].distance(solids[y]) > 6: continue
                    v = b.end(f)[2]; turn = u[0] * v[0] + u[1] * v[1]; 
                    best.append((max(0, off / pen - .53) + (1.3 if turn > .62 else (1 + turn) * .68), x, e, y, k, f, turn > .62))
        at = lambda x, e: strokes[x].end(e)[3]; tees = [b for b in best if b[5] is None]
        def second(b): return b[5] is None and strokes[b[1]].end(b[2])[2][1] > 0 and any(strokes[c[1]].end(c[2])[2][1] > 0 and c[1] == b[3] and c[3] == b[1] and dist(at(c[1], c[2]), at(b[1], b[2])) < 1.5 * pen and at(c[1], c[2])[1] < at(b[1], b[2])[1] for c in tees)
        return [b[1:] for b in sorted(best, key=lambda g: g[0]) if not second(b)]
    for x, e, y, k, f, sharp in choices() if plan is None else plan[1]:
        a, b = strokes[x], strokes[y]
        if (x, e) in done or f is not None and not sharp and (y, f) in done: continue
        new = tee(a, e, b, k) if f is None else corner(a, e, b, f, sharp); m = a.end(e)[3]
        if not new: continue
        if plan is None:
            if max(dist(m, new[0]), dist(m, new[1])) > (FAR if len(a.line) == 2 else .8 if a.nodes else 1.5) * pen: continue
            if f is None and max(nearest(b.line, p)[0] for p in new) > pen * (1.2 if len(b.line) == 2 and len(b.ends) == 2 else .5): continue
            links.append((x, e, y, k, f, sharp))
        a.cut(e, *new); done.add((x, e))
        if f is None and len(b.line) == 2 and len(b.ends) == 2:
            for g in (0, 1):
                c, d, v, w = b.end(g); k = level(c, d)
                if k is None or (y, g) in done or any(z is not a and z is not b and z.line and nearest(z.line, w)[0] < .6 * pen for z in strokes): continue
                at = (max if v[k] > 0 else min)(p[k] for p in new)
                if 0 < (at - w[k]) * v[k] < 1.3 * pen and abs(v[k]) > .5: b.cut(g, *(tuple(at if i == k else p[i] + v[i] / v[k] * (at - p[k]) for i in (0, 1)) for p in (c, d)))
        if f is not None and not sharp: b.cut(f, new[1], new[0]); done.add((y, f))
    for x, a in enumerate(strokes):
        for e in range(len(a.ends)):
            p, q, u, m = a.end(e); k = level(p, q)
            if (x, e) in done or a.plain or k is None or a.held and m[1] > a.end(1 - e)[3][1]: continue
            low, high = sorted((p[1 - k], q[1 - k])); near = []
            for y, b in enumerate(strokes):
                if y == x or not b.ring: continue
                rows = [(b.line[0][k] + side * b.half, *sorted((b.line[0][1 - k], b.line[1][1 - k]))) for side in (1, -1)] if b.plain and abs(b.line[0][k] - b.line[1][k]) < .01 else []
                rows += [(c[0][k], *sorted((c[0][1 - k], c[1][1 - k]))) for f, c in enumerate(b.ring) if len(c) == 2 and level(*c) == k and dist(*c) > 20 and (b.plain or y < x or f not in b.ends)]
                rows = [(abs(at - m[k]), at) for at, c, d in rows if .01 < abs(at - m[k]) < SLIP and high > c - 3 and low < d + 3]
                if rows and solid(a).distance(solid(b)) < 3: near += rows
            if near: at = min(near)[1]; a.cut(e, *(tuple(at if i == k else v[i] + u[i] / u[k] * (at - v[k]) for i in (0, 1)) for v in (p, q)))
    return (found, links) if plan is None else plan
