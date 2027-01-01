from math import cos, hypot, pi, sin

SQUARE, SLANTS = set('↓↑→←'), {'↗': (1, 1), '↖': (-1, 1), '↘': (1, -1), '↙': (-1, -1)}
SHORT, LONG = {'\U0001F873': '↓', '\U0001F871': '↑'}, {'arrowdown.case': '↓', 'arrowup.case': '↑'}
STUB = .785
def arrowed(c): return c in SQUARE or c in SLANTS or c in SHORT or c in LONG

def area(p): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
def straight(*p): return [(a, b) for a, b in zip(p, p[1:] + p[:1])]
def laid(P): return [g if area([e[0] for e in g]) < 0 else [e[::-1] for e in g[::-1]] for g in P]
def ends(P): xs = [p[0] for g in P for e in g for p in e]; ys = [p[1] for g in P for e in g for p in e]; return min(xs), max(xs), min(ys), max(ys)
def moved(P, dx, dy=0): return [[[(x + dx, y + dy) for x, y in e] for e in g] for g in P]
def barred(P):
    l, r, *_ = ends(P); m, met = (l + r) / 2, []
    for g in P:
        way = []
        for e in g: way += [e[0]] if len(e) == 2 else [tuple((1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d for a, b, c, d in zip(*e)) for t in (i / 32 for i in range(32))]
        met += [(y0 + (y1 - y0) * (m - x0) / (x1 - x0), 1 if x1 > x0 else -1) for (x0, y0), (x1, y1) in zip(way, way[1:] + way[:1]) if (x0 <= m) != (x1 <= m)]
    out, turns, low = [], 0, 0
    for y, k in sorted(met): low = low if turns else y; turns += k; turns or out.append((low, y))
    assert len(out) == 3, out; return out[1][1]
def pointed(high, head, v, shut):
    wide = 2 * head - 2 ** .5 * v * (1 - shut); L = wide / 2 ** .5; end = L - v * shut; mid = v + (L / 2 - v) * shut; at = lambda p, q: ((p - q) / 2 ** .5, (p + q) / 2 ** .5)
    return [straight(*(at(*p) for p in ((0, 0), (L, 0), (end, v), (mid, mid), (v, end), (0, L)))), straight((-v / 2, .62 * v), (v / 2, .62 * v), (v / 2, high), (-v / 2, high))]
def arrow(c, x, v, head, shut=0, long=None):
    if c in SHORT or c in LONG:
        high = STUB * x if c in SHORT else 710; P = pointed(high, head, v, shut); way = (lambda a, b: (a, b)) if {**SHORT, **LONG}[c] == '↓' else (lambda a, b: (a, high - b))
    elif c in SQUARE:
        long = long or x; P = pointed(long, x / 2 + v * (1 - shut) / 2 ** .5, v, shut) if c in '→←' else pointed(x, head, v, shut)
        way = {'↓': lambda a, b: (a, b), '↑': lambda a, b: (a, x - b), '→': lambda a, b: (long - b, x / 2 + a), '←': lambda a, b: (b, x / 2 + a)}[c]
    else:
        end, mid, h = x - v * shut, v + (x / 2 - v) * shut, v / 2 ** .5; i, j = SLANTS[c]; way = lambda a, b: (a * i, b if j > 0 else x - b)
        P = [straight((x, x), (0, x), (x - end, x - v), (x - mid, x - mid), (x - v, x - end), (x, 0)), straight((0, h), (h, 0), (x - .3 * v, x - .3 * v - h), (x - .3 * v - h, x - .3 * v))]
    return laid([[tuple(way(*p) for p in e) for e in g] for g in P])

BOXES, SIDE, OPEN = set('☐☑☒'), 556, 90
def boxed(c, side, foot, t):
    u, h = (side - t) / 18, t / 2; at = lambda x, y: (h + (x - 3) * u, foot + side - h - (y - 3) * u); d = h / 2 ** .5
    def round_(m, a):
        k = 4 / 3 * (2 ** .5 - 1) * h; out = []
        for i in (0, 1):
            p, q = a + pi / 2 * i, a + pi / 2 * (i + 1); A, B = (m[0] + h * cos(p), m[1] + h * sin(p)), (m[0] + h * cos(q), m[1] + h * sin(q))
            out.append((A, (A[0] - k * sin(p), A[1] + k * cos(p)), (B[0] + k * sin(q), B[1] - k * cos(q)), B))
        return out
    def closed_(*parts):
        out = [e for p in parts for e in p]; return [e for i, one in enumerate(out) for e in ([one, (one[-1], out[(i + 1) % len(out)][0])] if hypot(one[-1][0] - out[(i + 1) % len(out)][0][0], one[-1][1] - out[(i + 1) % len(out)][0][1]) > .01 else [one])]
    far, low, top = side, foot, foot + side; dot = lambda *p: [(p[0], p[0])]
    if c == '☑':
        (rx, ry), (tx, ty) = at(21, 12), at(16, 3); A, B, C = at(9, 11), at(12, 14), at(22, 4)
        frame = [*round_((rx, ry), 0), ((far - t, ry), (far - t, low + t)), ((far - t, low + t), (t, low + t)), ((t, low + t), (t, top - t)), ((t, top - t), (tx, top - t)), *round_((tx, ty), -pi / 2), ((tx, top), (0, top)), ((0, top), (0, low)), ((0, low), (far, low)), ((far, low), (far, ry))]
        turn = 4 / 3 * (2 ** .5 - 1) * d; foot_ = ((B[0] - d, B[1] - d), (B[0] - d + turn, B[1] - d - turn), (B[0] + d - turn, B[1] - d - turn), (B[0] + d, B[1] - d))
        tick = [foot_, ((B[0] + d, B[1] - d), (C[0] + d, C[1] - d)), *round_(C, -pi / 4), ((C[0] - d, C[1] + d), (B[0], B[1] + 2 * d)), ((B[0], B[1] + 2 * d), (A[0] + d, A[1] + d)), *round_(A, pi / 4), ((A[0] - d, A[1] - d), (B[0] - d, B[1] - d))]
        return laid([frame, tick])
    ring = laid([straight((0, low), (far, low), (far, top), (0, top))]); hole = [[e[::-1] for e in g[::-1]] for g in laid([straight((t, low + t), (far - t, low + t), (far - t, top - t), (t, top - t))])]
    if c == '☐': return ring + hole
    def bar(p, q, a): return [*round_(p, a), (round_(p, a)[-1][-1], round_(q, a + pi)[0][0]), *round_(q, a + pi), (round_(q, a + pi)[-1][-1], round_(p, a)[0][0])]
    return ring + hole + laid([bar(at(9, 9), at(15, 15), pi / 4), bar(at(15, 9), at(9, 15), -pi / 4)])

LEVEL = SQUARE | {*SLANTS} | {*SHORT} | {*LONG} | BOXES | set('+⇧⇪')
def level(c, s, V, B, small_e):
    x, thick = 530, 80 + 38 * s.q
    if arrowed(c): P = arrow(c, x, thick, barred(small_e())); l, r, *_ = ends(P); return moved(P, 300 - (l + r) / 2)
    if c == '+': return [straight((300 - x / 2, (x - B) / 2), (300 - x / 2, (x + B) / 2), (300 + x / 2, (x + B) / 2), (300 + x / 2, (x - B) / 2)), straight((300 - V / 2, 0), (300 - V / 2, x), (300 + V / 2, x), (300 + V / 2, 0))]
    if c in BOXES: return moved(boxed(c, SIDE, 0, min(.96 * thick, OPEN)), 8, 0)
    from .pictures import shift
    P = shift(.8 * thick, 2.4 * thick, 690, bar=c == '⇪'); l, r, *_ = ends(P); k = 588 / (r - l); return [[tuple((300 + p * k, 355 + (q - 355) * k) for p, q in e) for e in g] for g in P]

def one_head(shapes, cmap, k, near=1.5):
    from fontTools.pens.basePen import BasePen
    class Lines(BasePen):
        def __init__(s): BasePen.__init__(s, shapes); s.P = []
        def _moveTo(s, p): s.P.append([]); s.at = s.first = p
        def _lineTo(s, p): s.P[-1].append((s.at, p)); s.at = p
        def _curveToOne(s, a, b, p): s.P[-1].append((s.at, a, b, p)); s.at = p
        def _closePath(s): s.at != s.first and s._lineTo(s.first)
    def lines(name): pen = Lines(); shapes[name].draw(pen); return [[[(x / k, y / k) for x, y in e] for e in g] for g in pen.P]
    bar, x, tall = barred(lines(cmap[101])), ends(lines(cmap[120]))[3], ends(lines(cmap[76]))[3]; out = []
    for name, way, high in ((cmap[0x2193], '↓', x), (cmap[0x2191], '↑', x), *((cmap[ord(c)], way, STUB * x) for c, way in SHORT.items()), *((c, way, tall) for c, way in LONG.items())):
        P = lines(name); l, r, low, top = ends(P); spots = [((a - (l + r) / 2), b - low if way == '↓' else top - b) for g in P for e in g for a, b in e]
        stalk = max(abs(a) for a, b in spots if b > top - low - 1); head = max(b for a, b in spots if abs(a) > stalk + 3)
        if abs(low) > 1.5 or abs(top - high) > 1.5: out.append(f'{name} runs from {low:.1f} to {top:.1f}, not from 0 to {high:.1f}')
        if abs(head - bar) > near: out.append(f'the head of {name} is {head:.1f} high, the bar of e ends at {bar:.1f}')
    return out
