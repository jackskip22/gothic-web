from math import atan2, degrees, hypot, tan, radians
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from . import shared

WEIGHTS = 300, 400, 500, 600
class Flat(BasePen):
    def __init__(self, shapes): super().__init__(shapes); self.rings = []
    def _moveTo(self, p): self.rings.append([p])
    def _lineTo(self, p): self.rings[-1].append(p)
    def _qCurveToOne(self, c, q): p = self.rings[-1][-1]; self.rings[-1] += [tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * c[k] + t * t * q[k] for k in (0, 1)) for t in (n / 16 for n in range(1, 17))]
def turn(r): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))
def looks(path, weight, **more):
    font = TTFont(path); shapes, names = font.getGlyphSet(location={'wght': weight, **more}), font.getBestCmap(); k = 1000 / font['head'].unitsPerEm; back = tan(radians(font['post'].italicAngle))
    def look(c):
        pen = Flat(shapes); shapes[names[ord(c)]].draw(pen); rings = [(Polygon(r).buffer(0), turn(r)) for r in pen.rings if len(r) > 2]
        ink = unary_union([p for p, way in rings if way < 0]).difference(unary_union([p for p, way in rings if way > 0])); return affine_transform(ink, [k, k * back, 0, k, 0, 0])
    return look
def spans(s, y): l, _, r, _ = s.bounds; g = s.intersection(LineString([(l - 9, y), (r + 9, y)])); return [p.length for p in sorted(getattr(g, 'geoms', [g]), key=lambda p: p.bounds[0])]
def rings(s): return [list(r.simplify(.3).coords)[:-1] for g in getattr(s, 'geoms', [s]) for r in (g.exterior, *g.interiors)]
def edges(s): return [(hypot(b[0] - a[0], b[1] - a[1]), degrees(atan2(abs(b[0] - a[0]), abs(b[1] - a[1]))), a, b) for r in rings(s) for a, b in zip(r, r[1:] + r[:1])]
def leaning(s): return max(((far, lean) for far, lean, *_ in edges(s) if 25 < lean < 40), default=(0, 0))[1]
def base(s): l, b, r, t = s.bounds; high, low = (s.intersection(box(l, b + (t - b) * u, r, b + (t - b) * v)).bounds for u, v in ((.56, 1), (0, .44))); left = min(high[0], low[0]); return (low[2] - left) / (high[2] - left)
def cut(s, post): return max((90 - lean for far, lean, a, b in edges(s) if .8 * post < far < 1.25 * post and 12 < 90 - lean < 45 and (a[1] + b[1]) / 2 > 330), default=0)

def values(look):
    H, M = spans(look('H'), 177)[0], look('M'); post = spans(M, 60)[0]; l, _, r, _ = M.bounds
    out = {'the foot of M': (M.intersection(box(l + post + 4, -9, r - post - 4, 400)).bounds[1] / 710, shared.FOOT, .0015), 'the posts of M beside those of H': (post / H, 1, .012), 'the posts of N beside those of H': (spans(look('N'), 60)[0] / H, 1, .012)}
    out |= {f'the leg of {c}': (leaning(look(c)), shared.LEAN, .7) for c in 'QRЯ'} | {'the base of G': (base(look('G')), shared.BASIS, .008), 'the bases of B S R K Z': (sum(map(base, map(look, 'BSRKZ'))) / 5, shared.BASIS, .015)}
    out |= {f'the end of {c}': (cut(look(c), H), shared.CUT, 1.5) for c in 'csS'} | {f'the end of {c}': (cut(look(c), H), shared.OPEN, 1.5) for c in 'CG'}; return out
def held(look): return [f'{name} is {got:.4g}, not {want:.4g}' for name, (got, want, near) in values(look).items() if abs(got - want) > near]

def nicks(s, least=1.5):
    most = 0
    for q in rings(s):
        n = len(q); far = [hypot(q[(i + 1) % n][0] - q[i][0], q[(i + 1) % n][1] - q[i][1]) for i in range(n)]
        for i in range(n if n > 5 else 0):
            k = 1
            while k < 6 and far[(i + k) % n] < 14: k += 1
            if far[i] < 25 or not 2 <= k <= 5: continue
            j = (i + k) % n; at = lambda m: q[(i + m) % n]; u = at(1)[0] - at(0)[0], at(1)[1] - at(0)[1]; w = q[(j + 1) % n][0] - q[j][0], q[(j + 1) % n][1] - q[j][1]
            if far[j] < 25 or max(far[i], far[j]) < 60 or u[0] * w[0] + u[1] * w[1] < .985 * far[i] * far[j]: continue
            if any(abs((at(m + 1)[0] - at(m)[0]) * u[0] + (at(m + 1)[1] - at(m)[1]) * u[1]) < .9 * far[i] * far[(i + m) % n] for m in range(1, k)): most = max(most, *(abs(u[0] * (at(m)[1] - at(1)[1]) - u[1] * (at(m)[0] - at(1)[0])) / far[i] for m in range(2, k + 1)))
    return most if most >= least else 0

def checked(job):
    path, weight, signs = job; look = looks(path, weight); return [f'{path.name} at {weight}: {b}' for b in held(look)] + [f'{path.name} at {weight}: a step of {off:.1f} in {c}' for c in signs if (off := nicks(look(c)))]

def jogged(job):
    path, signs = job; font = TTFont(path); table, names, out = font['glyf'], font.getBestCmap(), []
    for c in signs:
        g, start = table[names[ord(c)]], 0
        for end in g.endPtsOfContours if g.numberOfContours > 0 else ():
            ring = [(*p, f & 1) for p, f in zip(g.coordinates[start:end + 1], g.flags[start:end + 1])]; start = end + 1; n = len(ring)
            for i in range(n):
                a, b, d, e = (ring[(i + k) % n] for k in (-1, 0, 1, 2)); u, m, w = ((q[0] - p[0], q[1] - p[1]) for p, q in ((a, b), (b, d), (d, e)))
                if b[2] and d[2] and 0 < hypot(*m) < 2.9 and u[0] * w[0] + u[1] * w[1] > .97 * hypot(*u) * hypot(*w) and abs(m[0] * u[0] + m[1] * u[1]) < .9 * hypot(*m) * hypot(*u): out.append(f'{path.name}: a jog in {c} at {b[0]}, {b[1]}')
    return out
