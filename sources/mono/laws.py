from math import cos, hypot, radians
from shapely.geometry import Polygon
from shapely.ops import unary_union
from .letters import MORE, Pen, draw, stroke

CAP, LOW, TALL, STROKE = 710, 530, 737, 77
PLAIN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789&?!,/\\|()[]<>=+-*#%@$§†'
LEVEL = {0: 'ABDEFHIKLMNPRTXZabdfhiklmnruxz1247', LOW: 'bdghijkmnpqruvwxyz', CAP: 'BDEFHIJKLMNPRTUVWXYZ1457', TALL: 'bdfhklt'}

def dots(c, n=24): return [c[0]] if len(c) == 2 else [tuple(sum(w * p[i] for w, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), c)) for i in (0, 1)) for t in (k / n for k in range(n))]
def ring(k): return [p for c in k for p in dots(c)]
def shape(P):
    whole = unary_union([Polygon(ring(k)).buffer(0) for k in P if Polygon(ring(k)).exterior.is_ccw is False]); holes = [Polygon(ring(k)).buffer(0) for k in P if Polygon(ring(k)).exterior.is_ccw]
    return whole.difference(unary_union(holes)) if holes else whole
def flipped(s, wide=600): from shapely.affinity import scale; return scale(s, -1, 1, origin=(wide / 2, 0))
def turned(s, x, y): from shapely.affinity import rotate; return rotate(s, 180, origin=(x, y))
def arches(c): from shapely.geometry import box; return shape(draw(c, 600)[1:]).intersection(box(0, 360, 600, 999))
def apart(a, b): return a.symmetric_difference(b).area / a.area

def thin(P, V, B):
    from shapely.affinity import scale
    s = scale(shape(P), 1, V / B, origin=(0, 0)); r = V / 2 - V * .03; left = s.difference(s.buffer(-r, join_style=2, mitre_limit=12).buffer(r + .6, join_style=2, mitre_limit=12)); return max((g.area for g in getattr(left, 'geoms', [left])), default=0) * B / V

def broken():
    out = []; look = {c: shape(draw(c, 400)) for c in PLAIN + '.:;…'}
    for w in (300, 400, 500, 600):
        for c in PLAIN:
            pen = Pen(w).take(c); k = cos(radians(22)) if c == ',' else 1; worst = thin(draw(c, w), pen.V * k, pen.B * k)
            if worst > pen.V * 5.5: out.append(f'{c} at {w}: a stroke thinner than its pen, {worst:.0f} units of it')
    for line, letters in LEVEL.items():
        for c in letters:
            near = sorted({round(abs(p[1] - line), 1) for k in draw(c, 400) for e in k for p in (e[0], e[-1]) if .5 < abs(p[1] - line) < 9})
            if near: out.append(f'{c}: misses the line {line} by {near[0]}')
    for a, b, name in ((look['9'], turned(look['6'], 300, CAP / 2), '6 is not the 9 turned'), (look['n'], turned(look['u'], 300, LOW / 2), 'u is not the n turned'), (look['b'], flipped(look['d']), 'd is not the b in a mirror'), (look['p'], flipped(look['q']), 'q is not the p in a mirror'), (look['('], flipped(look[')']), 'the brackets differ'), (arches('n'), flipped(arches('n')), 'the arch of n is not symmetric'), (arches('m'), flipped(arches('m')), 'the arches of m are not symmetric')):
        if apart(a, b) > .004: out.append(name)
    a, s = draw('a', 400), draw('s', 400); left = lambda P, sign: sorted(ring(P[0]), key=lambda p: p[1])[-1]
    pa, ps = ring(a[0]), ring(s[0]); gap = 587; near = [min(hypot(gap - x - u, y - v) for u, v in pa) for x, y in ps if y > 330]
    if max(near) > 7: out.append(f"the a's curl is not the s's in a mirror, {max(near):.1f} apart")
    for c in 'ft†':
        P = draw(c, 400); wide = [k for k in P if len(k) == 4 and all(len(e) == 2 for e in k)]; arm = TALL - LOW + STROKE / 2
        k = [k for k in wide if abs(max(p[0] for e in k for p in e) - min(p[0] for e in k for p in e) - 2 * arm) < 1]; top = max(p[1] for r in P for e in r for p in e)
        if len(k) != 1 or abs(max(p[1] for e in k[0] for p in e) - LOW) > .1 or abs(top - TALL) > .1 or abs((TALL - arm) / arm - 2) > .01: out.append(f'{c} is no Latin cross on the line of the small letters')
    size = lambda k: (max(p[0] for e in k for p in e) - min(p[0] for e in k for p in e), max(p[1] for e in k for p in e) - min(p[1] for e in k for p in e))
    for w in (300, 400, 600):
        V = stroke((w - 400) / 300)[0]; dots = {round(v, 1) for c in 'ij?!·÷ïäż' for k in draw(c, w) if len(k) == 4 and all(len(e) == 2 for e in k) and size(k)[0] < 1.3 * V and abs(size(k)[0] - size(k)[1]) < .1 for v in size(k)}
        if len(dots) != 1: out.append(f'the square dot has {len(dots)} sizes at {w}: {dots}')
        if max(p[1] for k in draw('i', w) for e in k for p in e) != TALL: out.append(f'the dot of i is not level with h at {w}')
        for c, n in (('.', 1), (':', 2), ('…', 3)):
            if len(draw(c, w)) != n or any(abs(v - V) > .6 for k in draw(c, w) for v in size(k)): out.append(f'{c} is not as wide as the stroke at {w}')
        round_ = [size(k)[0] for c in '.:?!' for k in draw(c, w, True) if len(k) == 4 and all(len(e) == 4 for e in k)]
        if not round_ or max(abs(v - V * MORE) for v in round_) > 1: out.append(f'a round dot of the sans is not {MORE} of the stroke at {w}')
        k = draw(',', w)[0]; e = [tuple(b - a for a, b in zip(c[0], c[-1])) for c in k]
        if hypot(e[0][0] + e[2][0], e[0][1] + e[2][1]) > .01 or hypot(e[1][0] + e[3][0], e[1][1] + e[3][1]) > .01: out.append(f'the comma tapers at {w}')
    return out
