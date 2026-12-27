from shapely import difference, make_valid, set_precision, union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from level import STEP
from rounds import dense, flowing

QUARTER = 4

def parts(shape): return [g for g in getattr(shape, 'geoms', [shape]) if g.geom_type == 'Polygon' and not g.is_empty]

def ringwise(shape, by, **how):
    side = lambda ring, by: make_valid(Polygon(ring).buffer(by, **how))
    return union_all([difference(side(p.exterior, by), union_all([side(r, -by) for r in p.interiors])) for p in parts(shape)])

def swollen(shape, by, **how):
    out = shape.buffer(by, **how)
    if not parts(shape): return out
    sure = ringwise(shape, by, **how); return out if abs(out.area - sure.area) <= .002 * sure.area + 20 else sure

def grow(shape, by): return swollen(shape, by, quad_segs=QUARTER)

def square(shape, by): return swollen(shape, by, join_style='mitre', mitre_limit=8)

def soft(shape, by):
    if by <= 0: return shape
    small, plain = square(shape, -by), grow(shape, -by)
    if not small.is_valid or any(p.area > .5 * by * by + 20 for p in parts(plain.difference(small))): small = plain
    return grow(small, by)

def chained(quads):
    runs = []
    for quad in quads:
        ends = {(round(x), round(y)) for x, y in quad}; same = [r for r in runs if any(len(ends & e) > 1 for _, e in r)]
        for r in same: runs.remove(r)
        runs.append([(quad, ends), *[one for r in same for one in r]])
    return [[q for q, _ in r] for r in runs]

def filled(pieces, least=400): return unary_union([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > least]) for p in parts(unary_union(pieces))])

def thick(quad): sides = [LineString([quad[i], quad[(i + 1) % len(quad)]]).length for i in range(len(quad))]; return min(*(sides if len(quad) == 4 else [9999]), Polygon(quad).buffer(0).area / max(sides))

def rounded(shape, slack):
    ring = lambda r: dense(made) if (made := flowing(list(r.coords)[:-1], 4, slack)) else r
    return unary_union([Polygon(ring(p.exterior), [ring(r) for r in p.interiors]).buffer(0) for p in parts(shape)])

def whole(quads, picture=False):
    plain = unary_union([Polygon(q).buffer(0) for _, q in quads])
    if picture: plain = set_precision(swollen(swollen(unary_union(parts(set_precision(plain, .5))), 1), -1), .5); return plain if picture is True else rounded(plain, picture)
    shut = square(square(plain, 1), -1)
    return shut if shut.is_valid and plain.difference(shut).area < 40 else plain

class Letter:
    def __init__(self, fat, thin, top, tall):
        self.fat, self.thin, self.top, self.tall, self.keep, self.picture = fat, thin, top, tall, False, False
        self.posts = [q for t, q in fat if t == 'p']; self.bars = [q for t, q in fat if t == 'b']

    def line(self, bar, t):
        ys = [y for _, y in bar]; a, b = max(ys), min(ys); high, low = self.top, self.top - self.tall
        over = [(max(y for _, y in q), min(y for _, y in q)) for q in self.posts if max(x for x, _ in q) > min(x for x, _ in bar) - 4 and min(x for x, _ in q) < max(x for x, _ in bar) + 4]
        top, foot = any(abs(p - a) < 3 for p, _ in over), any(abs(q - b) < 3 for _, q in over)
        y = a - t / 2 if a > high - .06 * self.tall or top and not foot else b + t / 2 if b < low + .06 * self.tall or foot and not top else (a + b) / 2
        x, _, u, _ = Polygon(bar).buffer(0).intersection(box(-9999, y - .1, 9999, y + .1)).bounds
        return LineString([(x + t / 2, y), (u - t / 2, y)]) if u - x > t + 1 else Point((x + u) / 2, y)

    def round_posts(self):
        if self.picture:
            full = whole([('p', q) for q in self.posts], self.picture); out = soft(full, .024 * self.tall)
            lost = [soft(p, .008 * self.tall) for p in parts(full) if p.area > 150 and not p.intersects(out)]; return unary_union([out, *lost]) if lost else out
        shape = unary_union([soft(square(square(unary_union([Polygon(q).buffer(0) for q in run]), .5), -.5) if len(run) > 1 else Polygon(run[0]).buffer(0), min(.046 * self.tall, .4 * min(map(thick, run)))) for run in chained(self.posts)])
        return grow(grow(shape, .008 * self.tall), -.008 * self.tall)

    def retro(self):
        up, k = self.round_posts(), self.tall; t, gap = min(.05 * k, *(max(y for _, y in b) - min(y for _, y in b) for b in self.bars)) if self.bars else 0, .024 * k; out = [up]
        wall = grow(up, gap)
        for bar in self.bars:
            for piece in parts(grow(self.line(bar, t), t / 2).difference(up)):
                x, y, u, v = piece.bounds; free = [p for p in parts(piece.difference(wall)) if p.bounds[2] - p.bounds[0] >= t]
                if free: out += [soft(p, .012 * k) for p in free]
                elif u - x >= gap + .4 * t and all(up.intersects(box(e - 3, y, e + 3, v)) for e in (x, u)):
                    out.append(piece.difference(grow(up.intersection(box((x + u) / 2, y - gap, u + 2 * gap, v + gap)), gap)))
        return unary_union(out)

    def shadow(self): return self.round_posts() if self.posts and not self.keep else self.retro()

    def blade(self): return soft(grow(grow(square(whole(self.thin, self.picture), 1), .012 * self.tall), -.012 * self.tall), .012 * self.tall)

    def ended(self, half):
        posts = [list(q) for q in self.posts]
        for bar in self.bars:
            left, right = min(x for x, _ in bar) - 4, max(x for x, _ in bar) + 4; y = self.line(bar, 2 * half).centroid.y
            for q in posts:
                ys = [p[1] for p in q]; high, low = max(ys), min(ys)
                if len(q) != 4 or max(x for x, _ in q) < left or min(x for x, _ in q) > right: continue
                for end, to in ((high, y + half), (low, y - half)):
                    if abs(end - to) < .2 or not -2 * half < (end - to) * (1 if end == high else -1) < STEP or high - low < 60: continue
                    for k in ks if len(ks := [k for k in range(4) if abs(ys[k] - end) < .1]) == 2 else ():
                        other = next((q[i] for i in ((k + 1) % 4, k - 1) if abs(ys[i] - end) > 20), None)
                        if other: q[k] = other[0] + (q[k][0] - other[0]) * (to - other[1]) / (q[k][1] - other[1]), to
        return posts

    def edge(self): half = .015 * self.tall; posts = self.posts if self.picture else self.ended(half); return filled([whole([('p', q) for q in posts], self.picture) if posts else Polygon(), *[self.line(b, 2 * half).buffer(half, cap_style='square') for b in self.bars]])

    def neon(self):
        k = self.tall; full = whole(self.fat, self.picture); a = soft(full, (.018 if self.picture else .028) * k); tube = a.difference(grow(a, -.021 * k)); inside = grow(a, -.05 * k); out = [tube]
        if self.picture:
            core = grow(a, -.054 * k); core = grow(grow(core, -.012 * k), .012 * k); core = unary_union([p for p in parts(core) if max(p.bounds[2] - p.bounds[0], p.bounds[3] - p.bounds[1]) > .1 * k])
            return unary_union([tube, core.difference(grow(core, -.0095 * k)), *[p for p in parts(full.difference(grow(a, 2))) if p.area > 150]])
        for q in self.posts:
            core = grow(soft(Polygon(q).buffer(0), min(.03 * k, .4 * thick(q))), -min(.068 * k, .3 * thick(q))).intersection(inside)
            if not core.is_empty: out.append(core.difference(grow(core, -.0095 * k)))
        return unary_union(out)
