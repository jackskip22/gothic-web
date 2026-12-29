from math import atan2, cos, degrees, dist, hypot, sin
from shapely.affinity import scale, translate
from . import japanese
from .brush import CIRCLE, STEP
from .joints import Stroke, enter, leave, nearest, spot
from .laws import apart, shape
from .letters import Pen, draw as latin

EVEN = '日田由本木東来中三工土王山口回六文交ロエニ'

def size(ring): xs, ys = ([p[i] for c in ring for p in c] for i in (0, 1)); return max(xs) - min(xs), max(ys) - min(ys)

def drawn(sign, weight):
    big, look = japanese.KANA, (japanese.ROUND, 0); japanese.draw(sign, weight); return japanese.brush(sign, weight, japanese.thin(sign, weight, big, *look), big, *look, plan=None if weight == 400 else japanese.PLANS[sign, big, look])

def sound(sign):
    if sign in japanese.WIDE: return []
    out = []
    for weight in (300, 400, 600):
        brush = drawn(sign, weight); V, B = brush.V, brush.B
        for i, ring in enumerate(brush.P):
            s = Stroke(ring, V)
            if len(s.ends) != 2: continue
            a, b = s.ends; left, right = ring[a + 1:b], [c[::-1] for c in (ring[b + 1:] + ring[:a])[::-1]]; full = Pen(weight).V
            for side in (left, right):
                if any(len(x) + len(y) > 4 and abs((leave(x)[0] * enter(y)[1] - leave(x)[1] * enter(y)[0])) > .1 for x, y in zip(side, side[1:])): out.append(f'{sign} at {weight}: a curve has a corner')
            for x, y in zip(left, right):
                if len(x) != len(y): continue
                u, v = (x[0][0] - x[-1][0], x[0][1] - x[-1][1]), (y[0][0] - y[-1][0], y[0][1] - y[-1][1]); far = dist((0, 0), u) * dist((0, 0), v)
                if len(x) == 2 and far > 900 and abs(u[0] * v[1] - u[1] * v[0]) / far > .012: out.append(f'{sign} at {weight}: a straight stroke tapers')
                if len(x) == 4 and dist(x[0], x[-1]) > V * .7:
                    line = [spot(y, k / 40) for k in range(41)]
                    for k in (.3, .5, .7):
                        (p, q), here = (spot(x, k - .01), spot(x, k + .01)), spot(x, k); off, at, on = nearest(line, here)
                        if 0 < at < 39 and min(dist(here, s.end(e)[3]) for e in (0, 1)) > 1.2 * V and abs(off / hypot(V * sin(way := atan2(q[1] - p[1], q[0] - p[0])), B * cos(way)) - 1) > .09: out.append(f'{sign} at {weight}: a curve tapers'); break
            if weight == 400 and i not in brush.held and len(ring) == 4 and all(len(c) == 2 for c in ring) and not s.plain:
                c = left[0]; dx, dy = abs(c[1][0] - c[0][0]), abs(c[1][1] - c[0][1]); lean = degrees(atan2(dx, dy)) / STEP * 2
                if dist(*c) > 60 and abs(lean - round(lean)) > .02 and round(lean) < 16: out.append(f'{sign}: a slant of {lean * STEP / 2:.1f} degrees')
        points = [p for r in brush.P for c in r for p in c]
        if min(p[0] for p in points) < -40 or max(p[0] for p in points) > japanese.width(sign) + 40: out.append(f'{sign} at {weight}: leaves its cell')
    return out

def arc(ring):
    s = Stroke(ring, 77); a, m, b = s.line[0], s.line[len(s.line) // 2], s.line[-1]; x, y, z = dist(a, m), dist(m, b), dist(a, b); area = abs((m[0] - a[0]) * (b[1] - a[1]) - (m[1] - a[1]) * (b[0] - a[0])) / 2; return x * y * z / 4 / area

def broken():
    out = []; look = {c: shape(japanese.draw(c, 400)) for c in EVEN}
    for c, s in look.items():
        x = sum(s.bounds[::2]) / 2
        if apart(s, translate(scale(s, -1, 1, origin=(0, 0)), 2 * x, 0)) > .03: out.append(f'{c} is not the same in a mirror')
    no = size(japanese.draw('の', 400)[0]); full = (japanese.BODY[0] * japanese.KANA, (japanese.BODY[2] - japanese.BODY[1]) * japanese.KANA)
    if max(abs(a - b) for a, b in zip(no, full)) > 12: out.append(f'の does not fill the box of the kana, {no[0]:.0f} by {no[1]:.0f}')
    for c in 'フワラノメヲ':
        r = arc(japanese.draw(c, 400)[{'フ': 1, 'ワ': 2, 'ラ': 2, 'ノ': 0, 'メ': 0, 'ヲ': 2}[c]])
        if abs(r / arc(latin('7', 400)[1]) - 1) > .04: out.append(f'{c} has not the arc of the 7')
    for w in (300, 400, 600):
        pen = drawn('・', w); a = min((size(r) for r in pen.P if all(len(q) == 2 for q in r)), key=lambda q: q[0] + q[1])
        if max(abs(v / pen.V - 1.6) for v in a) > .02: out.append(f'the dot of ・ is no square of 1.6 strokes at {w}, {a[0]:.0f} by {a[1]:.0f}')
        for c in '犬国道':
            pen = drawn(c, w)
            i, r = min(((i, r) for i, r in enumerate(pen.P) if len(r) == 4 and all(len(q) == 2 for q in r) and not Stroke(r, pen.V).plain and sum(abs(q[1][0] - q[0][0]) < .5 for q in r) == 2), key=lambda q: sum(size(q[1])))
            edges = [(q[1][0] - q[0][0], q[1][1] - q[0][1]) for q in r]; cut, run = [e for e in edges if abs(e[0]) < .5], [e for e in edges if abs(e[0]) >= .5]
            air = shape([r]).distance(shape([q for j, q in enumerate(pen.P) if j != i])) / pen.V; need = .62 if w <= 400 else .4
            if len(cut) != 2 or len(run) != 2 or run[0][0] * run[0][1] >= 0 or abs(degrees(atan2(abs(run[0][0]), abs(run[0][1]))) - 55) > .5: out.append(f'the stroke of {c} has wrong angle or cut at {w}')
            elif not 2.2 <= hypot(*run[0]) / pen.V <= 3.8 or hypot(*run[0]) < 160: out.append(f'the stroke of {c} has length {hypot(*run[0]):.0f} at {w}')
            elif air < need: out.append(f'the stroke of {c} has only {air:.2f} strokes of air at {w}')
        for c in 'アフ一日ロ' if w < 600 else 'アフ一':
            V = drawn(c, w).V
            if abs(V - Pen(w).V) > .1: out.append(f'{c} has a stroke of {V:.0f} at {w}')
    return out
