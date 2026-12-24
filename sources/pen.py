from math import hypot
from rules import LEAN, STEEP

def sort(a, b, box):
    x, y = abs(b[0] - a[0]) * (box[2] - box[0]), abs(b[1] - a[1]) * (box[3] - box[1])
    return 'post' if y >= STEEP * x else 'bar'

def place(box, w, h):
    return lambda p: (box[0] + w / 2 + p[0] / 100 * (box[2] - box[0] - w), box[3] - h / 2 - p[1] / 100 * (box[3] - box[1] - h))

def meet(p, d, q, e):
    c = d[0] * e[1] - d[1] * e[0]
    if abs(c) < 1e-6: return None
    k = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / c
    return p[0] + d[0] * k, p[1] + d[1] * k

def touches(p, a, b, near=1.6):
    dx, dy = b[0] - a[0], b[1] - a[1]; far = hypot(dx, dy); k = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / far / far
    return -.02 <= k <= 1.02 and abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / far < near

def cut(strokes, box, sharp, square):
    out = []
    for s in strokes:
        across = (s['half'], 0) if s['sort'] == 'post' else (0, s['half']); first = s['at'][0]
        one, two = (first[0] - across[0], first[1] - across[1]), (first[0] + across[0], first[1] + across[1]); ends = []
        for tip in (0, 1):
            p, g = s['at'][tip], s['grid'][tip]; way = s['way'] if tip else (-s['way'][0], -s['way'][1])
            chain = next((o for o in strokes if o['line'] == s['line'] and o['k'] == s['k'] + (1 if tip else -1)), None)
            met = [o for o in strokes if o['line'] != s['line'] and o['sort'] != s['sort'] and touches(g, *o['grid'])]
            other = chain or max(met, key=lambda o: min(hypot(g[0] - q[0], g[1] - q[1]) for q in o['grid']), default=None)
            cap, turned = None, False
            if other and other['sort'] != s['sort']:
                push = 1 if way[1] > 0 else -1; edge = (0, push * other['half']) if other['sort'] == 'bar' and other['level'] else (0, 0)
                cap = (other['at'][0][0] + edge[0], other['at'][0][1] + edge[1]), other['way']
            elif other:
                back = other['way'] if other['at'][0] == p else (-other['way'][0], -other['way'][1]); turned = s['sort'] == 'post' and way[1] * back[1] < 0; q = other['at'][0]
                if turned and sharp:
                    ends.append((meet(one, s['way'], (q[0] + other['half'], q[1]), other['way']), meet(two, s['way'], (q[0] - other['half'], q[1]), other['way']))); continue
                if not turned:
                    cap = p, (way[0] - back[0], way[1] - back[1])
                    if chain:
                        shift = (other['half'], 0) if other['sort'] == 'post' else (0, other['half'])
                        joint = [meet(side, s['way'], (q[0] + sign * shift[0], q[1] + sign * shift[1]), other['way']) for side, sign in ((one, -1), (two, 1))]
                        if all(j and hypot(j[0] - p[0], j[1] - p[1]) < 1.6 * max(s['half'], other['half']) for j in joint): ends.append(tuple(joint)); continue
            if cap is None:
                sign = 1 if (way[1] if s['sort'] == 'post' else way[0]) > 0 else -1
                level, pull = ((1, 0) if s['sort'] == 'post' else (0, 1), 0) if s['sort'] == 'bar' or turned or square or len(g) > 2 else ((1, 0), 0)
                reach = (0 if turned else s['h'] / 2 if s['sort'] == 'post' else s['w'] / 2) - pull
                cap = ((p[0], p[1] + sign * reach) if s['sort'] == 'post' else (p[0] + sign * reach, p[1])), level
            ends.append((meet(one, s['way'], *cap), meet(two, s['way'], *cap)))
        (a, b), (c, d) = ends; out.append(('b' if s['level'] else 'p', [a, b, d, c]))
    return out

def corners(strokes):
    for s in strokes:
        if s['sort'] == 'post' or s['level']: continue
        for tip in (0, 1):
            g = s['grid'][tip]; bar = next((o for o in strokes if o['level'] and o['line'] != s['line'] and any(hypot(g[0] - q[0], g[1] - q[1]) < 1.6 for q in o['grid'])), None)
            if not bar: continue
            down = s['grid'][1 - tip][1] > g[1]; y = bar['at'][0][1] + (bar['half'] - s['h'] / 2) * (1 if down else -1)
            (fx, fy), (px, py) = s['at'][1 - tip], s['at'][tip]; rise = abs((py - fy) / (px - fx)) * s['w'] / 2 if px != fx else 0; y += -min(rise, s['h']) if down else min(rise, s['h'])
            at = list(s['at']); at[tip] = at[tip][0], y; s['at'] = tuple(at); dx, dy = at[1][0] - at[0][0], at[1][1] - at[0][1]; run = hypot(dx, dy); s['way'] = dx / run, dy / run

def legs(strokes):
    for s in strokes:
        if s['sort'] == 'post' or s['level'] or s['alone'] is False: continue
        for tip in (0, 1):
            g, far = s['grid'][tip], s['grid'][1 - tip]
            if far[1] - g[1] < 12: continue
            stem = next((o for o in strokes if o['sort'] == 'post' and o['line'] != s['line'] and touches(g, *o['grid'], 4.5) and max(o['grid'][0][1], o['grid'][1][1]) > g[1] + 8), None)
            beam = next((o for o in strokes if o['level'] and o['line'] != s['line'] and touches(g, *o['grid'], 4.5)), None)
            if not stem or not beam: continue
            (x, y), (u, v) = stem['at']; low = beam['at'][0][1] - beam['half']; mid = x + (u - x) * (low - y) / (v - y); side = 1 if far[0] > g[0] else -1
            at = list(s['at']); at[tip] = mid + side * stem['half'] * .8, low - s['h'] / 2; s['at'] = tuple(at)
            dx, dy = at[1][0] - at[0][0], at[1][1] - at[0][1]; run = hypot(dx, dy); s['way'] = dx / run, dy / run

def draw(lines, box, pens, sharp=False, square=False):
    strokes = []
    for n, (line, (w, h)) in enumerate(zip(lines, pens)):
        spot = place(box, w, h)
        for k, (a, b) in enumerate(zip(line, line[1:])):
            kind = sort(a, b, box); start, stop = spot(a), spot(b)
            for q, near in ((k - 1, 0), (k + 1, 1)):
                if kind == 'post' and 0 <= q < len(line) - 1 and sort(line[q], line[q + 1], box) == 'post' and (b[1] - a[1]) * (line[q + 1][1] - line[q][1]) < 0:
                    lift = h / 2 if (b[1] > a[1]) != bool(near) else -h / 2
                    if near: stop = stop[0], stop[1] + lift
                    else: start = start[0], start[1] + lift
            dx, dy = stop[0] - start[0], stop[1] - start[1]; far = hypot(dx, dy)
            half = w * (1 + (.35 if w > 100 else 1) * (far / abs(dy) - 1)) / 2 if kind == 'post' else h / 2 if abs(b[1] - a[1]) > 4 and h > 60 else h * far / abs(dx) / 2
            strokes.append(dict(line=n, k=k, grid=(a, b), at=(start, stop), way=(dx / far, dy / far), sort=kind, half=half, w=w, h=h, level=kind == 'bar' and abs(b[1] - a[1]) <= 4, alone=len(line) == 2))
    corners(strokes); legs(strokes); out = cut(strokes, box, sharp, square)
    middle = (box[1] + box[3]) / 2
    return [(t, [(x + LEAN * (y - middle), y) for x, y in q]) for t, q in out]
