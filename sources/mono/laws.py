from math import atan2, cos, degrees, hypot, radians
from unicodedata import normalize
from pathops import Path
from shapely.geometry import Polygon
from .italic import UPRIGHT
from .lean import FLOOR, STEP
from .heights import BOXES, OPEN
from .letters import MORE, Pen, draw, stroke
from .needs import PARTED, RAISED, SINK, SUNK, pen
from .rules import MASTERS, NEEDS, characters
from .world import SAME, script

CAP, LOW, TALL, STROKE = 710, 530, 737, 77
PLAIN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789&?!,/\\|()[]<>=+-*#%@$§†'
WORLD = ''.join(chr(c) for c in characters() if script(c) in ('cyrillic', 'greek') and chr(c) not in SAME and len(normalize('NFD', chr(c))) == 1 and chr(c) not in '΄΅ђ')
LEVEL = {0: 'ABDEFHIKLMNPRTXZabdfhiklmnruxz1247БГЖИЛЧШЫЬЪЯЋЉЊΛΞΣΩвгжиклмнпртчшыьъяћљњηιλπτα', LOW: 'bdghijkmnpqruvwxyzвгджиклмнптцчшщъыьяљњџγικνπστυχψωαηµ', CAP: 'BDEFHIJKLMNPRTUVWXYZ1457БГДЖИЛУЦЧШЩЪЫЬЯЂЋЉЊЏҚҢҮҺΛΞΣΨ', TALL: 'bdfhkltђβζξλф'}

def dots(c, n=24): return [c[0]] if len(c) == 2 else [tuple(sum(w * p[i] for w, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), c)) for i in (0, 1)) for t in (k / n for k in range(n))]
def ring(k): return [p for c in k for p in dots(c)]
def shape(P):
    path = Path(); pen = path.getPen()
    for k in P: r = ring(k); pen.moveTo(r[0]); [pen.lineTo(p) for p in r[1:]]; pen.closePath()
    path.simplify(fix_winding=True); rings = [Polygon([p for _, points in c.segments for p in points]).buffer(0) for c in path.contours if len(list(c.segments)) > 3]; ink = Polygon()
    for r in sorted(rings, key=lambda r: -r.area): ink = ink.symmetric_difference(r)
    return ink
def flipped(s, wide=600): from shapely.affinity import scale; return scale(s, -1, 1, origin=(wide / 2, 0))
def turned(s, x, y): from shapely.affinity import rotate; return rotate(s, 180, origin=(x, y))
def arches(c): from shapely.geometry import box; return shape(draw(c, 600)[1:]).intersection(box(0, 360, 600, 999))
def apart(a, b): return a.symmetric_difference(b).area / a.area

def thin(P, V, B):
    from shapely.affinity import scale
    s = scale(shape(P), 1, V / B, origin=(0, 0)); r = V / 2 - V * .03; left = s.difference(s.buffer(-r, join_style=2, mitre_limit=12).buffer(r + .6, join_style=2, mitre_limit=12)); return max((g.area for g in getattr(left, 'geoms', [left])), default=0) * B / V

SLIM = {'M': .92, 'N': .94, 'И': .94, 'и': .94, '$': .96}
def broken():
    out = []; look = {c: shape(draw(c, 400)) for c in PLAIN + '.:;…'}
    for w in (300, 400, 500, 600):
        for c in PLAIN + WORLD:
            pen = Pen(w).take(c); k = cos(radians(22)) if c == ',' else 1; worst = thin(draw(c, w), (pen.B if c == 'G' else pen.V) * k * SLIM.get(c, 1), pen.B * k * SLIM.get(c, 1))
            if worst > pen.V * 5.5: out.append(f'{c} at {w}: a stroke thinner than its pen, {worst:.0f} units of it')
    for line, letters in LEVEL.items():
        for c in letters:
            near = sorted({round(abs(p[1] - line), 1) for k in draw(c, 400) for e in k for p in (e[0], e[-1]) if .5 < abs(p[1] - line) < 9})
            if near: out.append(f'{c}: misses the line {line} by {near[0]}')
    for a, b, name in ((look['9'], turned(look['6'], 300, CAP / 2), '6 is not the 9 turned'), (look['n'], turned(look['u'], 300, LOW / 2), 'u is not the n turned'), (look['N'], flipped(shape(draw('И', 400))), 'И is not the N in a mirror'), (shape(draw('з', 400)), flipped(shape(draw('ε', 400))), 'ε is not the з in a mirror'), (look['e'], turned(shape(draw('ә', 400)), 300, LOW / 2), 'ә is not the e turned'), (look['b'], flipped(look['d']), 'd is not the b in a mirror'), (look['p'], flipped(look['q']), 'q is not the p in a mirror'), (look['('], flipped(look[')']), 'the brackets differ'), (arches('n'), flipped(arches('n')), 'the arch of n is not symmetric'), (arches('m'), flipped(arches('m')), 'the arches of m are not symmetric')):
        if apart(a, b) > .004: out.append(name)
    a, s = draw('a', 400), draw('s', 400); left = lambda P, sign: sorted(ring(P[0]), key=lambda p: p[1])[-1]
    pa, ps = ring(a[0]), ring(s[0]); gap = 587; near = [min(hypot(gap - x - u, y - v) for u, v in pa) for x, y in ps if y > 330]
    if max(near) > 13: out.append(f"the a's curl is not the s's in a mirror, {max(near):.1f} apart")
    for c in 'ft†':
        P = draw(c, 400); wide = [k for k in P if len(k) == 4 and all(len(e) == 2 for e in k)]; arm = TALL - LOW + STROKE / 2
        k = [k for k in wide if abs(max(p[0] for e in k for p in e) - min(p[0] for e in k for p in e) - 2 * arm) < 1]; top = max(p[1] for r in P for e in r for p in e)
        if len(k) != 1 or abs(max(p[1] for e in k[0] for p in e) - LOW) > .1 or abs(top - TALL) > .1 or abs((TALL - arm) / arm - 2) > .01: out.append(f'{c} is no Latin cross on the line of the small letters')
    size = lambda k: (max(p[0] for e in k for p in e) - min(p[0] for e in k for p in e), max(p[1] for e in k for p in e) - min(p[1] for e in k for p in e))
    for w in (300, 400, 600):
        V = stroke((w - 400) / 300)[0]; dots = {round(v) for c in 'ij?!·÷ïäż' for k in draw(c, w) if len(k) == 4 and all(len(e) == 4 for e in k) and size(k)[0] < 2.2 * V and abs(size(k)[0] - size(k)[1]) < .1 for v in size(k)}; dot = 1.88 * min(V, 77)
        if len(dots) != 1: out.append(f'the round dot has {len(dots)} sizes at {w}: {dots}')
        if max(p[1] for k in draw('i', w) for e in k for p in e) != TALL: out.append(f'the dot of i is not level with h at {w}')
        for c, n in (('.', 1), (':', 2), ('…', 3)):
            if len(draw(c, w)) != n or any(abs(v - dot) > .6 for k in draw(c, w) for v in size(k)): out.append(f'{c} is not as wide as the dot of i at {w}')
        round_ = [size(k)[0] for c in '.:?!' for k in draw(c, w, True) if len(k) == 4 and all(len(e) == 4 for e in k)]
        if not round_ or max(abs(v - V * MORE) for v in round_) > 1: out.append(f'a round dot of the sans is not {MORE} of the stroke at {w}')
        k = draw(',', w)[0]; e = [tuple(b - a for a, b in zip(c[0], c[-1])) for c in k]
        if hypot(e[0][0] + e[2][0], e[0][1] + e[2][1]) > .01 or hypot(e[1][0] + e[3][0], e[1][1] + e[3][1]) > .01: out.append(f'the comma tapers at {w}')
    for w in (300, 400, 600):
        points = [p for k in draw('1', w) for p in ring(k)]; flag, foot = (min(x for x, y in points if (y > 300) == up) for up in (True, False))
        if abs(flag - foot) > .5: out.append(f'the foot of the 1 at {w} begins at {foot:.0f}, its flag at {flag:.0f}')
    return out + needed()

EVEN = dict.fromkeys('✓✗✕☐⌥⌃␣', 1) | dict.fromkeys('□◇', .9) | {'⌘': .72}
def needed():
    out = []; box = lambda P: shape(P).bounds; kinds = lambda c, w: [tuple(len(e) for e in ring) for ring in draw(c, w)]
    for c in map(chr, characters((NEEDS,))):
        if len({str(kinds(c, w)) for w in MASTERS}) > 1: out.append(f'{c} has other points in another weight')
    for w in (300, 400, 500, 600):
        V, B = stroke((w - 400) / 300); P = pen(V, B)
        for c, k in EVEN.items():
            worst = thin(draw(c, w), *[min(P, OPEN) if c in BOXES else P * k] * 2)
            if worst > V * 5.5: out.append(f'{c} at {w}: a stroke thinner than its pen, {worst:.0f} units of it')
        if abs(P / V - 1) > .08: out.append(f'the box is not as heavy as the text at {w}')
        for low, high in SUNK.items():
            a, b = (ring_ for c in (low, high) for ring_ in [[p for k in draw(c, w) for e in k for p in e]])
            if any(abs(x - u) > .01 or abs(y + SINK - v) > .01 for (x, y), (u, v) in zip(a, b, strict=True)): out.append(f'{low} is not {high} set lower at {w}')
        tops = {round(box(draw(c, w))[3] / 6) for c in RAISED if c.isdigit()}
        if max(tops) - min(tops) > 2: out.append(f'the raised numbers differ in height at {w}')
        for c in PARTED:
            l, b, r, t = box(draw(c, w))
            if l < -20 or r > 620 or b < -8 or t > CAP + 24: out.append(f'{c} leaves its place at {w}, {l:.0f} {b:.0f} {r:.0f} {t:.0f}')
    ways = sorted({round(degrees(atan2(abs(q[0] - p[0]), abs(q[1] - p[1])))) for p, q in draw('✓', 400)[0] if abs(q[1] - p[1]) > 100})
    if ways != [22, 44]: out.append(f'the check leans {ways}, not 22 and 44')
    return out

def leaning():
    from shapely.affinity import affine_transform
    from shapely.geometry import box
    out = []; plain = [c for c in PLAIN if c not in 'ft§']; back = lambda s: affine_transform(s, [1, -STEP, 0, 1, FLOOR * STEP, 0])
    for w in (300, 400, 500, 600):
        dark = {}
        for c in plain + ['f', 't']:
            pen = Pen(w).take(c); P, U = draw(c, w, italic=True), draw(c, w); k = cos(radians(22)) if c == ',' else 1; worst = thin(P, (pen.B if c == 'G' else pen.V) * k * SLIM.get(c, 1), pen.B * k * SLIM.get(c, 1)); dark[c] = shape(P).area / shape(U).area
            if worst > pen.V * 5.5: out.append(f'italic {c} at {w}: a stroke thinner than its pen, {worst:.0f} units of it')
            if (c.isupper() and c != 'Z' or c.isdigit()) and draw(c, w, italic=True, straight=True) != U: out.append(f'italic {c} is another drawing than the upright one at {w}')
        small = [v for c, v in dark.items() if c.islower()]; mean = sum(small) / len(small)
        if abs(mean - 1) > .03: out.append(f'the italic is not as dark as the upright at {w}, {mean:.3f}')
        look = {c: shape(draw(c, w, italic=True, straight=True)) for c in 'adfj'}; pen = Pen(w); below = box(-999, -999, 999, LOW - pen.B - 60)
        stem = lambda c: look[c].intersection(box(-99, 200, 999, 260)).bounds; near = lambda c: affine_transform(look[c], [1, 0, 0, 1, -stem(c)[2], 0]).intersection(box(-pen.V - 130, -999, 1, 100))
        if apart(near('f'), near('j')) > .004: out.append(f'italic: f and j bend differently at {w}')
    for c in '─│┼█→▲●':
        if c not in UPRIGHT or draw(c, 400, italic=True) != draw(c, 400): out.append(f'{c} must not lean')
    return out
