from math import hypot
from .rules import AIR, BOLD, FACE, FEW, FOOT, GRID, LATIN, LEAN, MARK, PEN, PUNCH, SLANT, STEEP, THIN

def segments(lines): return [(a, b) for line in lines for a, b in zip(line, line[1:]) if a != b]

def kind(a, b, box):
    x, y = abs(b[0] - a[0]) * (box[2] - box[0]), abs(b[1] - a[1]) * (box[3] - box[1])
    return 'post' if y >= STEEP * x else 'bar'

def pen(box, weight): return (LATIN if box[1] == FOOT else PEN)[weight]

def crowd(lines, box, axis):
    spots = {}
    for a, b in segments(lines):
        if abs(b[axis] - a[axis]) > .22 * abs(b[1 - axis] - a[1 - axis]): continue
        spots.setdefault(round((a[axis] + b[axis]) / 2, 2), []).append(sorted((a[1 - axis], b[1 - axis])))
    order = sorted(spots); gaps = []
    for i, p in enumerate(order):
        for q in order[i + 1:]:
            if q - p > 5 and any(min(h, v) - max(l, u) > 4 for l, h in spots[p] for u, v in spots[q]): gaps.append(q - p); break
    return min(gaps) if gaps else None

def nib(lines, box, weight, ease=(1, 1)):
    out = []
    for axis in (0, 1):
        full, gap = pen(box, weight)[axis], crowd(lines, box, axis); least = pen(box, 300)[axis] * .72
        if gap: share = gap / GRID; size = box[axis + 2] - box[axis]; full = min(full, share * size / (AIR[THIN[weight]] + 1 + share))
        out.append(max(full * ease[axis], pen(box, 300)[axis]) if weight == 900 else max(full, least))
    return out

def place(box, w, h):
    def spot(p): return box[0] + w / 2 + p[0] / GRID * (box[2] - box[0] - w), box[3] - h / 2 - p[1] / GRID * (box[3] - box[1] - h)
    return spot

def meet(p, d, q, e):
    c = d[0] * e[1] - d[1] * e[0]
    return None if abs(c) < 1e-6 else (p[0] + d[0] * (k := ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / c), p[1] + d[1] * k)

def touches(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; far = hypot(dx, dy); k = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / far / far
    return -.02 <= k <= 1.02 and abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / far < 1.6

def inside(s, end, strokes):
    p, back = s['at'][end], s['at'][1 - end]
    for o in strokes:
        (x, y), (dx, dy) = o['at'][0], o['way']; off = [(q[0] - x) * dy - (q[1] - y) * dx for q in (p, back)]; along = (p[0] - x) * dx + (p[1] - y) * dy
        if o['line'] != s['line'] and off[0] * off[1] > 0 and abs(off[0]) < min(.9 * o['w'], abs(off[1])) and 0 < along < hypot(o['at'][1][0] - x, o['at'][1][1] - y) and abs(s['way'][0] * dy - s['way'][1] * dx) > .3: return o

def mate(s, end, strokes):
    g, mine = s['grid'][end], s['way'] if end else (-s['way'][0], -s['way'][1])
    for o in strokes:
        for k, q in enumerate(o['grid']):
            if o['line'] != s['line'] and o['sort'] == s['sort'] and hypot(q[0] - g[0], q[1] - g[1]) < .8 and not any(t['line'] == o['line'] and t is not o and q in t['grid'] for t in strokes):
                theirs = (-o['way'][0], -o['way'][1]) if k == 0 else o['way']; back = mine[0] - theirs[0], mine[1] - theirs[1]
                if mine[0] * theirs[0] + mine[1] * theirs[1] > 0: return (-(mine[1] + theirs[1]), mine[0] + theirs[0])
                return back
    for o in strokes if sum(t['line'] == s['line'] for t in strokes) == 1 else ():
        if o['line'] != s['line'] and o['sort'] == s['sort'] and touches(g, *o['grid']) and abs(s['way'][0] * o['way'][1] - s['way'][1] * o['way'][0]) > .3: return o['way']

def draw(lines, box, weight, ease=(1, 1), like=None, cut=None):
    like, cut = like or lines, cut or box; like = [line for line in like if line[0] not in MARK] + [line[1:] for line in like if line[0] in MARK]
    marks = [line[1:] for line in lines if line[0] in MARK]; pens = [(BOLD[weight][line[0]],) * 2 if weight in BOLD and box[1] != FOOT else MARK[line[0]][THIN[weight]] for line in lines if line[0] in MARK]; lines = [line for line in lines if line[0] not in MARK]
    own = ease if isinstance(ease, list) and weight in BOLD else None; few = box == FACE and len(segments(lines)) <= FEW; width, high = (0, 0) if own is not None else nib(lines, box, weight, ease); strokes = []
    for n, line in enumerate(lines + marks):
        w, h = [a * b for a, b in zip(pen(box, weight), pens[n - len(lines)])] if n >= len(lines) else own[n] if own is not None else (width, high)
        spot = place(box, w, h)
        for k, (a, b) in enumerate(zip(line, line[1:])):
            sort = kind(*like[n][k:k + 2], cut); start, end = spot(a), spot(b)
            for q, near in ((k - 1, 'start'), (k + 1, 'end')):
                if sort == 'post' and 0 <= q < len(line) - 1 and kind(*like[n][q:q + 2], cut) == 'post' and (b[1] - a[1]) * (line[q + 1][1] - line[q][1]) < 0:
                    if near == 'start': start = start[0], start[1] + (h / 2 if b[1] > a[1] else -h / 2)
                    else: end = end[0], end[1] + (-h / 2 if b[1] > a[1] else h / 2)
            dx, dy = end[0] - start[0], end[1] - start[1]; far = hypot(dx, dy)
            thick = (w * dy * dy + h * dx * dx) / far / far
            if few and sort == 'post': thick += PUNCH * (w - h) * dx * dx / far / far
            half = min(thick * far / abs(dy), w * (9 if own else 1.3)) / 2 if sort == 'post' else thick * far / abs(dx) / 2
            strokes.append(dict(line=n, k=k, grid=(a, b), at=(start, end), way=(dx / far, dy / far), sort=sort, half=half, w=w, h=h))
    out = []
    for s in strokes:
        across = (s['half'], 0) if s['sort'] == 'post' else (0, s['half'])
        one = s['at'][0][0] - across[0], s['at'][0][1] - across[1]; two = s['at'][0][0] + across[0], s['at'][0][1] + across[1]
        ends = []
        for end in (0, 1):
            p, g = s['at'][end], s['grid'][end]; out_way = s['way'] if end else (-s['way'][0], -s['way'][1])
            chain = next((o for o in strokes if o['line'] == s['line'] and o['k'] == s['k'] + (1 if end else -1)), None)
            met = [o for o in strokes if o['line'] != s['line'] and o['sort'] != s['sort'] and touches(g, *o['grid'])]
            other = chain or max(met, key=lambda o: min(hypot(g[0] - q[0], g[1] - q[1]) for q in o['grid']), default=None)
            level = (1, 0) if s['sort'] == 'post' else (0, 1)
            cap, turned = None, False
            if other and other['sort'] != s['sort']:
                push = 1 if (out_way[1] if other['sort'] == 'bar' else out_way[0]) > 0 else -1
                edge = (0, push * other['half']) if other['sort'] == 'bar' else (push * other['half'], 0)
                cap = (other['at'][0][0] + edge[0], other['at'][0][1] + edge[1]), other['way']
            elif other:
                mine, theirs = out_way, other['way'] if other['at'][0] == p else (-other['way'][0], -other['way'][1])
                turned = s['sort'] == 'post' and mine[1] * theirs[1] < 0
                if not turned:
                    cap = p, (mine[0] - theirs[0], mine[1] - theirs[1])
                    if chain:
                        shift = (other['half'], 0) if other['sort'] == 'post' else (0, other['half']); q = other['at'][0]
                        joint = [meet(side, s['way'], (q[0] + sign * shift[0], q[1] + sign * shift[1]), other['way']) for side, sign in ((one, -1), (two, 1))]
                        if all(j and hypot(j[0] - p[0], j[1] - p[1]) < 1.6 * max(s['half'], other['half']) for j in joint): ends.append(tuple(joint)); continue
            if cap is None and own and s['line'] < len(lines) and (way := mate(s, end, strokes)): cap = p, way
            if cap is None and own and s['line'] < len(lines) and (o := inside(s, end, strokes)):
                if all(hypot(j[0] - p[0], j[1] - p[1]) < 2.4 * s['half'] for j in (meet(one, s['way'], o['at'][0], o['way']), meet(two, s['way'], o['at'][0], o['way']))): cap = o['at'][0], o['way']
            if cap is None:
                reach = 0 if turned else s['h'] / 2 if s['sort'] == 'post' else 0 if abs(s['way'][1]) > .24 and abs(s['grid'][end][1] - 50) > 40 else s['w'] / 2
                sign = 1 if (out_way[1] if s['sort'] == 'post' else out_way[0]) > 0 else -1
                cap = (p[0], p[1] + sign * reach) if s['sort'] == 'post' else (p[0] + sign * reach, p[1]), level
            ends.append((meet(one, s['way'], *cap), meet(two, s['way'], *cap)))
        (a, b), (c, d) = ends; q = [a, b, d, c]
        if sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(q, q[1:] + q[:1])) > 0: q = q[::-1]
        out.append(q)
    lean = SLANT if box[1] == FOOT else LEAN
    return [[(x + lean * (y - (box[1] + box[3]) / 2), y) for x, y in q] for q in out]
