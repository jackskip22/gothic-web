from math import hypot
from shapely.geometry import Polygon
from shapely.ops import unary_union

STEP, FAR, ARM, DUST = 15, 24, 36, 3.6

def nicks(shape, axis, arm=ARM):
    for piece in getattr(shape, 'geoms', [shape]):
        if piece.geom_type != 'Polygon': continue
        for ring in (piece.exterior, *piece.interiors):
            p = []
            for q in ring.coords[:-1]:
                if len(p) > 1 and abs((p[-1][0] - p[-2][0]) * (q[1] - p[-1][1]) - (p[-1][1] - p[-2][1]) * (q[0] - p[-1][0])) < .02 * hypot(q[0] - p[-2][0], q[1] - p[-2][1]): p[-1] = q
                elif not p or hypot(q[0] - p[-1][0], q[1] - p[-1][1]) > .02: p.append(q)
            for i in range(len(p)):
                a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]; one, two = b[1 - axis] - a[1 - axis], d[1 - axis] - c[1 - axis]
                if abs(b[axis] - a[axis]) < .05 and abs(d[axis] - c[axis]) < .05 and one * two > 0 and min(abs(one), abs(two)) > arm and .3 < abs(c[axis] - b[axis]) < STEP and abs(c[1 - axis] - b[1 - axis]) < STEP: yield b, c

def sides(quad, axis): return [(k, (k + 1) % 4) for k in range(4) if abs(quad[k][axis] - quad[(k + 1) % 4][axis]) < .05 and abs(quad[k][1 - axis] - quad[(k + 1) % 4][1 - axis]) > 1]

def clean(ring):
    ring = [p for i, p in enumerate(ring) if p != ring[i - 1]]; i = 0
    while i < len(ring) and len(ring) > 5:
        a, b, c, d = (ring[(i + k) % len(ring)] for k in range(-1, 3)); u, v, w = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]), (d[0] - c[0], d[1] - c[1]); far, end = hypot(*u), hypot(*w)
        if min(far, end) > ARM and hypot(*v) < STEP and u[0] * w[0] + u[1] * w[1] > .99 * far * end and abs(u[0] * v[1] - u[1] * v[0]) < DUST * far and 0 not in (*u, *w): ring = [p for p in ring if p is not b and p is not c]; i = 0
        else: i += 1
    return ring

def cross(a, b, c, d):
    z = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
    return None if abs(z) < 1e-6 else (a[0] + (b[0] - a[0]) * (k := ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / z), a[1] + (b[1] - a[1]) * k)

def slips(shape, arm=ARM):
    for piece in getattr(shape, 'geoms', [shape]):
        if piece.geom_type != 'Polygon': continue
        for ring in (piece.exterior, *piece.interiors):
            p = [q for i, q in enumerate(ring.coords[:-1]) if hypot(q[0] - ring.coords[i - 1][0], q[1] - ring.coords[i - 1][1]) > .02 or not i]
            for i in range(len(p)):
                a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]; u, v, w = ((n[0] - m[0], n[1] - m[1]) for m, n in ((a, b), (b, c), (c, d))); far, end = hypot(*u), hypot(*w)
                if min(far, end) > arm and hypot(*v) < STEP and u[0] * w[0] + u[1] * w[1] > .985 * far * end and abs(u[0] * v[1] - u[1] * v[0]) > .4 * far: yield (a, b), (c, d)

def straight(looks, mixed):
    count = range(len(looks[0])); refused = set()
    along = lambda q, k, a, b: (abs(cross_(q[k], q[(k + 1) % 4], a)) < .1 and abs(cross_(q[k], q[(k + 1) % 4], b)) < .1)
    cross_ = lambda a, b, p: ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / max(hypot(b[0] - a[0], b[1] - a[1]), 1)
    size = lambda s: sum(hypot(look[s[0]][s[1]][0] - look[s[0]][(s[1] + 1) % 4][0], look[s[0]][s[1]][1] - look[s[0]][(s[1] + 1) % 4][1]) for look in looks)
    level = lambda s: any(abs(looks[0][s[0]][s[1]][a] - looks[0][s[0]][(s[1] + 1) % 4][a]) < .05 for a in (0, 1))
    for _ in range(16):
        found = None
        for look in mixed(looks):
            for one, two in slips(unary_union([Polygon(q).buffer(0) for q in look])):
                pair = [max(((i, k) for i in count for k in range(4) if hypot(look[i][k][0] - look[i][(k + 1) % 4][0], look[i][k][1] - look[i][(k + 1) % 4][1]) > 5 and along(look[i], k, *e)), key=size, default=None) for e in (one, two)]
                if None in pair or pair[0] == pair[1] or tuple(pair) in refused: continue
                keep, move = sorted(pair, key=lambda s: (level(s), size(s)), reverse=True); refused.add(tuple(pair))
                if level(move): continue
                new = []
                for l in looks:
                    (i, k), (j, n) = move, keep; q = l[i]; to = l[j][n], l[j][(n + 1) % 4]; ends = {}
                    for at, by in ((k, k - 1), ((k + 1) % 4, (k + 2) % 4)):
                        spot = cross(q[by], q[at], *to)
                        if spot and hypot(spot[0] - q[at][0], spot[1] - q[at][1]) < FAR: ends[round(q[at][0], 1), round(q[at][1], 1)] = spot
                    if len(ends) < 2: break
                    new.append([[ends.get((round(p[0], 1), round(p[1], 1)), p) for p in r] for r in l])
                if len(new) == len(looks): found = new; break
            if found: break
        if not found: return looks
        looks = found
    return looks

def even(looks, lean, mixes=()):
    flat = [[[(x - lean * y, y) for x, y in q] for q in look] for look in looks]; count = range(len(flat[0])); mixed = lambda looks: looks + [[[tuple(a + (b - a) * t for a, b in zip(p, r)) for p, r in zip(u, v)] for u, v in zip(looks[i], looks[k])] for i, k, t in mixes]
    for axis in (1, 0):
        first, links, refused = flat, [], set(); size = lambda s: sum(abs(look[s[0]][s[1]][1 - axis] - look[s[0]][s[2]][1 - axis]) for look in first)
        level = lambda s: all(abs(look[s[0]][s[1]][axis] - look[s[0]][s[2]][axis]) < .05 for look in first)
        for _ in range(12):
            new = []
            for look in mixed(flat):
                shape = unary_union([Polygon(q).buffer(0) for q in look]); holds = lambda p: [(i, *s) for i in count for s in sides(look[i], axis) if abs(look[i][s[0]][axis] - p[axis]) < .06 and min(look[i][s[0]][1 - axis], look[i][s[1]][1 - axis]) - .06 <= p[1 - axis] <= max(look[i][s[0]][1 - axis], look[i][s[1]][1 - axis]) + .06]
                for b, c in nicks(shape, axis):
                    pair = [next(iter(sorted(filter(level, holds(p)), key=size, reverse=True)), None) for p in (b, c)]
                    if None in pair or pair[0] == pair[1] or tuple(pair) in refused or pair in links or pair in new: continue
                    if max(abs(l[pair[0][0]][pair[0][1]][axis] - l[pair[1][0]][pair[1][1]][axis]) for l in first) > FAR: refused.add(tuple(pair)); continue
                    new.append(pair)
            if not new: break
            links += new; groups = []
            for pair in links:
                same = [g for g in groups if set(pair) & g]; groups = [g for g in groups if g not in same] + [set(pair).union(*same)]
            goal = {s: max(sorted(g), key=size) for g in groups for s in g}; flat = []
            for look in first:
                moves, spot = {}, lambda p: (round(p[0], 1), round(p[1], 1)); walls = [(i, *s) for i in count for s in sides(look[i], axis)]
                todo = [(s, look[to[0]][to[1]][axis] - look[s[0]][s[1]][axis]) for s, to in goal.items()]
                low, high = min(p[axis] for q in look for p in q), max(p[axis] for q in look for p in q)
                for s, by in list(todo):
                    todo += [((s[0], *o), by) for o in sides(look[s[0]], axis) if o != s[1:] and (s[0], *o) not in goal and low - .1 <= look[s[0]][o[0]][axis] + by <= high + .1]
                done = set(goal)
                while todo:
                    s, by = todo.pop(0); done.add(s); ends = {spot(look[s[0]][k]) for k in s[1:]}
                    for e in ends: moves.setdefault(e, (by,))
                    for o in walls:
                        if o not in done and {spot(look[o[0]][k]) for k in o[1:]} & ends: done.add(o); todo.append((o, by))
                flat.append([[(p[0] + m[0] * (axis == 0), p[1] + m[0] * (axis == 1)) if (m := moves.get(spot(p))) else p for p in q] for q in look])
    flat = straight(flat, mixed)
    return [[[(x + lean * y, y) for x, y in q] for q in look] for look in flat]
