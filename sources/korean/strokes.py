from math import hypot
from multiprocessing import Pool
from shapely.affinity import affine_transform
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.validation import make_valid
from styles import Letter, parts
from . import parts as kim
from .build import LETTERS, SYLLABLES, anchor, closed, letter
from .trace import thinned, traced

LEAN = .166
TOP, TALL = 776, 826
NIGHT = kim.Look(even=.8, v=214, h=80, cut=0, join=False, least=(.6, .34), slit=40, left=70, right=1016, top=776, foot=-50)


def box(x0, y0, x1, y1): return [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]


def ring(x0, y0, x1, y1, v, h):
    v, h = min(v, (x1 - x0) * .34), min(h, (y1 - y0) * .34); kim.PENS.append(v); c = min(v * .62, (y1 - y0) * .34); left = [(x0 + c, y0), (x0, y0 + c), (x0, y1 - c), (x0 + c, y1), (x0 + v, y1), (x0 + v, y0)]
    return [('p', left), ('p', [(x0 + x1 - x, y) for x, y in left[::-1]]), ('b', box(x0 + c, y1 - h, x1 - c, y1)), ('b', box(x0 + c, y0, x1 - c, y0 + h))]


def part(j, x0, y0, x1, y1, v, h, look, side=False, place='initial'):
    W, H = x1 - x0, y1 - y0
    if j in kim.PAIR:
        a, b = kim.PAIR[j]; g = max(.30 * v, W * .055, 44); w = min(v, W * .165); m = (W - g) / 2; return part(a, x0, y0, x0 + m, y1, w, h, look, side, 'half') + part(b, x0 + m + g, y0, x1, y1, w, h, look, side, 'half')
    v = min(v, W * (.31 if j in 'ㅁㅂ' else .38)); j in 'ㅁㅂㄹㄷㅌㄴㅋㄱ' and kim.PENS.append(v); post = lambda x, a=y0, b=y1: ('p', box(x, a, x + v, b)); bar = lambda y, a=x0, b=x1: ('b', box(a, y, b, y + h))
    if j in 'ㄱㅋ':
        m = y0 + (H - h) * .5 - h * .1; more = [bar(m, x0, x1 - v * .6)] if j == 'ㅋ' else []
        if not side: return [bar(y1 - h), post(x1 - v), *more]
        rise = H * .55; foot = max(x0, x1 - v - rise * 1.4); run = x1 - v - foot; t = min(v * .95 * hypot(run, rise) / rise, run + v * .8); bend = [(x1 - v, y0 + rise), (x1, y0 + (run + v - t) * rise / run)]; return [bar(y1 - h), ('p', [bend[0], (x1 - v, y1), (x1, y1), bend[1]]), ('p', [(foot, y0), *bend, (foot + t, y0)]), *more]
    if j == 'ㄴ': return [post(x0), bar(y0)]
    if j in 'ㄷㅌ': return [post(x0), bar(y1 - h), bar(y0), *([bar((y0 + y1 - h) / 2, x0, x1 - W * .13)] if j == 'ㅌ' else [])]
    if j == 'ㄹ': m = (y0 + y1) / 2; return [bar(y1 - h), bar(m - h / 2), bar(y0), post(x1 - v, m - h / 2, y1), post(x0, y0, m + h / 2)]
    if j == 'ㅁ': return [post(x0), post(x1 - v), ('m', bar(y1 - h)[1]), ('m', bar(y0)[1])]
    if j == 'ㅂ': return [post(x0), post(x1 - v), ('m', bar(y0 + h + (H - h) * .54 - h / 2)[1]), bar(y0)]
    if j == 'ㅍ': w = min(v, W * .24); kim.PENS.append(w); return [bar(y1 - h), bar(y0), *(('p', box(x, y0, x + w, y1)) for x in (x0 + W * .17, x1 - W * .17 - w))]
    if j == 'ㅇ': return ring(x0, y0, x1, y1, v, h)
    if j == 'ㅎ': t = min(h * .78, H * .13); b = y1 - t; g = max(h * .34, (H - t - h) * .09, 24); return [('p', box((x0 + x1 - v) / 2, b - h, (x0 + x1 + v) / 2, y1)), bar(b - h), *ring(x0 + W * .07, y0, x1 - W * .07, b - h - g, v, h)]
    t = min(h * 1.1, H * .20) if j == 'ㅊ' else 0; b = y1 - t; m = (x0 + x1) / 2; w = min(v, W * .3); out = [('p', box(m - w / 2, b, m + w / 2, y1))] if t else []
    if j != 'ㅅ': out.append(('r', bar(b - h)[1]))
    if t: b -= 30
    tall = b - y0; v = min(v, W * .30, max(W / 2 - 4 - tall * (.09 if place == 'half' else .16), W * (.22 if place == 'half' else .16))); kim.PENS.append(v); wide = 0
    for _ in range(6): run = hypot(W / 2 - 4 - wide, tall); wide = min((h + (v - h) * tall / run if v > h else v) * run / tall * .98, W * .40)
    left = [(x0, y0), (m - 4 - wide, b), (m - 4, b), (x0 + wide, y0)]; return [*out, ('p', left), ('p', [(x0 + x1 - x, y) for x, y in left[::-1]])]


def stand(k, x1, y0, y1, v, h, look, reach, at=None):
    kim.PENS.append(v); H = y1 - y0; d = min(max(h, H * .15, min(96, H * .24)), H * .25); m = y0 + H * .52; ys = [at] if at is not None else [m + d, m - d] if k in 'ㅑㅒㅕㅖ' else [m]; twin = k in 'ㅐㅒㅔㅖ'; bar = lambda a, b, y: ('b', box(a, y - h / 2, b, y + h / 2)); post = lambda a, w: ('p', box(a, y0, a + w, y1))
    if k in 'ㅏㅑ': a = x1 - reach - v; return [post(a, v), *(bar(a + v * .5, x1, y) for y in ys)], a
    if twin:
        g = max(v * .78, 74) if k in 'ㅔㅖ' else max(v * .95, 128); w = v * .92; a = x1 - w; c = a - g - w; out = [post(a, w), post(c, w)]
        return (out + [bar(c - reach, c + w * .5, y) for y in ys], c - reach) if k in 'ㅔㅖ' else (out + [('m', bar(c + w * .5, a + w * .5, y)[1]) for y in ys], c)
    a = x1 - v; return ([post(a, v), *(bar(a - reach, a + v * .5, y) for y in ys)], a - reach) if k in 'ㅓㅕ' else ([post(a, v)], a)


def lying(k, x0, x1, y0, y1, v, h, look, over=0):
    W = x1 - x0; m = (x0 + x1) / 2; s = W * .19; v = min(v, W * .24); up = k in 'ㅗㅛ'
    return [('b', box(x0, y0, x1, y0 + h) if up or k == 'ㅡ' else box(x0, y1 - h, x1, y1)), *(('p', box(x - v / 2, y0, x + v / 2, y1)) for x in ([m - s, m + s] if k in 'ㅛㅠ' else [m]) if k != 'ㅡ')]


def shaped(quads): return unary_union([make_valid(Polygon(q)) for _, q in quads])


def sketched(ch, look):
    held = {}; real = kim.part, kim.stand, kim.lying
    def keep(quads): s = shaped(quads); held[s.wkb] = quads; return s
    kim.part = lambda *a, **k: keep(part(*a, **k)); kim.lying = lambda *a, **k: keep(lying(*a, **k))
    def upright(*a, **k): quads, edge = stand(*a, **k); return keep(quads), edge
    kim.stand = upright
    try: return [held[s.wkb] for s in (kim.syllable(ch, look) if ch >= '가' else letter(ch, look))]
    finally: kim.part, kim.stand, kim.lying = real


def open_(a, b, taken):
    out = []
    for x, _, u, _ in sorted(taken): out.append((a, x)); a = max(a, u)
    return [(x, u) for x, u in [*out, (a, b)] if u > x]


def blocks(quads, others=Polygon()):
    posts = [q for q in quads if q[0] == 'p']; bars = [(kind, Polygon(q).bounds) for kind, q in quads if kind != 'p']; out = list(posts)
    if not posts: return quads
    roofs = [b for kind, b in bars if kind == 'r']
    if roofs:
        x0, y0, _, y1 = roofs[0]; under = Polygon(box(-999, -999, 1999, y0 - 28)); above = [q for q in posts if Polygon(q[1]).bounds[1] > y0]
        return [('p', list(Polygon(q).intersection(under).exterior.coords)[:-1]) for kind, q in posts if (kind, q) not in above] + [('p', box(*b)) for b in roofs] + [('p', [(x, max(y, y1 + 12)) for x, y in q]) for _, q in above]
    near = shaped(posts).buffer(26, join_style='mitre').union(others.buffer(16, join_style='mitre')); fat = max(b[2] - b[0] for b in (Polygon(q).bounds for _, q in posts)); _, low, _, high = shaped(quads).bounds; grow = .45 if len(bars) < 3 else .15
    for kind, (x0, y0, x1, y1) in bars:
        old = y0, y1; more = (y1 - y0) * grow; middle = y0 > low + 2 and y1 < high - 2; y0, y1 = y0 - (more / 2 if middle else more if y1 >= high - 2 else 0), y1 + (more / 2 if middle else more if y1 < high - 2 else 0)
        above, below = [b[1] for _, b in bars if b[1] > old[1]], [b[3] for _, b in bars if b[3] < old[0]]; y1, y0 = min([y1, *((old[1] + a) / 2 - 13 for a in above)]), max([y0, *((old[0] + a) / 2 + 13 for a in below)]); w = max((y1 - y0) * 1.1, fat * .72)
        for a, b in open_(x0, x1, [p.bounds for p in parts(Polygon(box(x0, y0, x1, y1)).intersection(near))]):
            left, right = a - x0 < 1, x1 - b < 1
            if b - a < 34: continue
            if not left and not right:
                if kind == 'm': out.append(('p', box((a + b - min(b - a, w)) / 2, y0, (a + b + min(b - a, w)) / 2, y1)))
                continue
            if left: out.append(('p', box(a, y0, min(b, a + w), y1)))
            if right and not (left and b - a <= w * 1.3): out.append(('p', box(max(a, b - w), y0, b, y1)))
    return out


def dressed(quads, style):
    lean = lambda q: [(x + LEAN * (y - 350), y) for x, y in q]
    shape = closed([getattr(Letter([('p' if t == 'p' else 'b', lean(q)) for t, q in quads], [], TOP, TALL), style.lower())()])
    if style != 'Neon': return unary_union([p for p in parts(shape) if p.area > 1500])
    fat = lambda q: Polygon(q).area / max(hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(q, q[1:] + q[:1])); slim = unary_union([Polygon(lean(q)).buffer(-8) for t, q in quads if t == 'p' and fat(q) < 112])
    return unary_union([p for p in parts(shape) if not slim.covers(p) and Polygon(p.exterior).buffer(-9).area > 60])


def fused(shape):
    def ring(r):
        p = list(r.coords)[:-1]; out = []
        for i, q in enumerate(p):
            a, b = p[i - 1], p[(i + 1) % len(p)]
            if hypot(q[0] - b[0], q[1] - b[1]) < 1.6: out.append(((q[0] + b[0]) / 2, (q[1] + b[1]) / 2))
            elif hypot(q[0] - a[0], q[1] - a[1]) >= 1.6: out.append(q)
        return out
    return unary_union([Polygon(ring(p.exterior), [ring(r) for r in p.interiors]).buffer(0) for p in parts(shape)])


def laid(ch, style):
    made = sketched(ch, NIGHT)
    if style != 'Shadow': return made
    for i in reversed(range(len(made))): made[i] = blocks(made[i], shaped([q for k, part in enumerate(made) for q in part if k != i and (k > i or q[0] == 'p')]))
    return made


def night(job):
    ch, style = job; out = []
    for quads in laid(ch, style):
        shape = dressed(quads, style); x, y = (z[0] for z in zip(*anchor([shape]))); out.append((thinned(traced([fused(affine_transform(shape, [1, 0, 0, 1, -x, -y]))], True))[0], (round(x), round(y))))
    return ch, out


def whole(style):
    names, shapes, rows = {}, {}, {}
    with Pool(4) as pool:
        for ch, row in pool.imap(night, [(c, style) for c in SYLLABLES + LETTERS], 64):
            rows[ch] = []
            for rings, spot in row: name = names.setdefault(repr(rings), f'k{len(names)}'); shapes[name] = [rings]; rows[ch].append((name, [spot]))
    return shapes, rows, set()
