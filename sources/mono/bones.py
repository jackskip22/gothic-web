import sys
from math import hypot
from pathlib import Path
from skeleton import Wiki, bend

SPAN = 150, 156

class Bone(list): part = ()
def bone(kind, part): out = Bone(kind); out.part = part; return out

class Parts(Wiki):
    def whole(self, name, path=()):
        out = []
        for row in self.data.get(name.split('@')[0], '').split('$'):
            f = row.split(':')
            if f[0] == '99' and f[7] == 'do-not-use': continue
            if f[0] == '99' and len(path) < 9:
                inner = self.whole(f[7], (*path, f[7])); points = [p for *_, s, _ in inner for p in s]; sx, sy = float(f[1]), float(f[2]); px, py = (float(f[k] or 0) if len(f) > k else 0 for k in (9, 10))
                if points and (sx or sy):
                    if sx > 100: sx -= 200
                    else: px = py = 0
                    low, high = ([g(p[k] for p in points) for k in (0, 1)] for g in (min, max)); inner = [(a, b, c, [(bend(sx, px, p[0], low[0], high[0]), bend(sy, py, p[1], low[1], high[1])) for p in s], w) for a, b, c, s, w in inner]
                x, y, u, v = map(float, f[3:7]); out += [(a, b, c, [(x + p[0] * (u - x) / 200, y + p[1] * (v - y) / 200) for p in s], w) for a, b, c, s, w in inner]
            elif f[0].isdigit() and int(f[0]) % 100 in (1, 2, 3, 4, 6, 7) and len(f) > 6:
                v = list(map(float, f[3:3 + 2 * {1: 2, 2: 3, 3: 3, 4: 3, 6: 4, 7: 4}[int(f[0]) % 100]])); out.append((int(f[0]) % 100, int(f[1]) % 100, int(f[2]) % 100, list(zip(v[::2], v[1::2])), path))
        return out

def plain(kind, start, end, p, path):
    a, b = p[0], p[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; far = hypot(dx, dy)
    if kind == 1:
        if end == 4 and abs(dx) < .4 * abs(dy): return ['h', a[0], a[1], b[1]]
        if abs(dy) < .17 * abs(dx): return ['b', a[0], b[0], (a[1] + b[1]) / 2]
        if abs(dx) < .17 * abs(dy): return ['p', (a[0] + b[0]) / 2, a[1], b[1]]
    if end == 4 and dy > 40: return ['h', a[0] if start == 22 else (a[0] + p[1][0] * 2 + b[0]) / 4 + 4, a[1], b[1]]
    if kind in (2, 6) and end == 5 and dx > 10 and dy > 40: return ['s', *a, *b]
    if kind in (3, 4) and dx > 10 and p[1][1] - a[1] > 20: return ['f', a[0] if start in (12, 22, 32) else (a[0] + p[1][0]) / 2, a[1], max(b[1], p[1][1]), b[0]]
    if abs(dy) < .17 * abs(dx): return ['b', a[0], b[0], b[1] if kind == 6 else (a[1] + b[1]) / 2]
    if kind == 6 and abs(dy) < .5 * abs(dx): return ['b', a[0], b[0], b[1]]
    if kind == 7: return ['l', a[0], a[1], b[0], b[1], max(0, (p[1][1] - a[1]) / max(dy, 1))]
    if kind in (2, 6) and far > 74 and dy > 40 and dx < -6 and abs(p[1][0] - a[0]) < .3 * abs(p[1][1] - a[1]): return ['l', *a, *b, 0]
    if abs(dx) < .1 * abs(dy): return ['p', (a[0] + b[0]) / 2, a[1], b[1]]
    return ['d', *a, *b]

ENDS = {'b': ((1, 3), (2, 3)), 'p': ((1, 2), (1, 3)), 'h': ((1, 2), (1, 3)), 'd': ((1, 2), (3, 4)), 'l': ((1, 2), (3, 4)), 'f': ((1, 2), (4, 3)), 'o': (), 's': ((1, 2), (3, 4)), 'k': (), 'c': (), 'r': ()}

def off(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1))); return hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)

def near(p, stroke): line = stroke[3]; return min(off(p, a, b) for a, b in zip(line, line[1:]))

def across(m, y):
    x0, y0, x1, y1 = m[1:5]
    if m[0] == 'd': return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    y0 += (y1 - y0) * m[5]; c = max(y0, y1 - 1.155 * abs(x1 - x0)); low, high = 0, 1
    if y <= y0: return x0
    for _ in range(30):
        t = (low + high) / 2
        if (1 - t) ** 2 * y0 + 2 * t * (1 - t) * c + t * t * y1 < y: low = t
        else: high = t
    return x0 + (x1 - x0) * t * t

def tidy(strokes):
    out = []
    for s in strokes:
        if out and s[0] == 2 and out[-1][:3] == (2, 7, 8) and s[3][-1][1] < s[3][0][1] - 20 and s[3][-1][0] > s[3][0][0] and near(s[3][0], out[-1]) < 12: last = out.pop(); s = (2, 0, 7, [last[3][-1], *s[3][1:]], s[4])
        if out and s[1] == 7 and out[-1][1] == 0 and out[-1][2] == 7 and hypot(s[3][0][0] - out[-1][3][0][0], s[3][0][1] - out[-1][3][0][1]) < 9: s = (*s[:3], [out[-1][3][0], *s[3][1:]], s[4])
        out.append(s)
    return out

def lone(s, strokes):
    if s[:3] != (2, 7, 8) or hypot(s[3][0][0] - s[3][-1][0], s[3][0][1] - s[3][-1][1]) > 62: return None
    rest = [t for t in strokes if t is not s]; bars = [t for t in rest if t[0] == 1 and abs(t[3][0][1] - t[3][1][1]) < 8]; x, y = s[3][-1]; mid = (s[3][0][0] + x) / 2
    under = [t for t in bars if 0 < t[3][0][1] - y < 26 and t[3][0][0] < mid - 9 and t[3][1][0] > mid + 9]
    if any(t[:3] == (2, 7, 8) and t[4] == s[4] for t in rest) or any(t[0] == 2 and t[4] == s[4] and abs(t[3][0][1] - s[3][0][1]) < 16 and hypot(t[3][0][0] - t[3][-1][0], t[3][0][1] - t[3][-1][1]) < 80 for t in rest): return None
    if under and not any(min(p[1] for p in t[3]) < s[3][0][1] + 12 and abs(t[3][0][0] - mid) < 60 for t in rest): bar = min(under, key=lambda t: t[3][0][1]); m = (bar[3][0][0] + bar[3][1][0]) / 2; return ['p', m if abs(m - mid) < 16 else mid, s[3][0][1], bar[3][0][1]]
    if all(near(p, t) > 9 for t in rest for p in s[3]) and not any(w.startswith('u4e0d') for w in s[4]): return ['o', mid, (s[3][0][1] + y) / 2]

def joined(strokes, name=''):
    strokes = tidy(strokes); deep = next((k for k in range(9) if len({s[4][k:k + 1] for s in strokes}) > 1), 0); new = [bone(lone(s, strokes) or plain(*s), s[4][deep:deep + 1]) for s in strokes]
    for s, n in zip(strokes, new): n.src = ' '.join((name, *s[4]))
    for i, (s, n) in enumerate(zip(strokes, new)):
        for (kx, ky), (x, y), code in zip(ENDS[n[0]], (s[3][0], s[3][-1]), s[1:3]):
            loose = 16 if code in (13, 23) else 7
            for j, (t, m) in enumerate(zip(strokes, new)):
                if i == j: continue
                (a, b), (c, d) = t[3][0], t[3][-1]
                if m[0] == 'b' and n[0] != 'b' and min(a, c) - 7 < x < max(a, c) + 7 and abs(y - (b + (d - b) * (x - a) / ((c - a) or 1))) < loose: n[ky] = m[3]
                if m[0] in 'ph' and n[0] not in 'ph' and min(b, d) - 7 < y < max(b, d) + loose and abs(x - (a + (c - a) * (y - b) / ((d - b) or 1))) < 7: n[kx] = m[1]
    for s, n in zip(strokes, new):
        for t, m in zip(strokes, new):
            if m[0] not in 'dl' or n[0] not in 'phb' or m[4] - m[2] < .8 * abs(m[1] - m[3]): continue
            if n[0] in 'ph' and near(s[3][0], t) < 8 and s[3][0][1] > m[2] + 8 and m[3] - 4 < n[1] < m[1] + 4: n[2] = min((m[2] + (m[4] - m[2]) * k / 60 for k in range(61)), key=lambda y: abs(across(m, y) - n[1])) + 6
            if n[0] == 'b' and m[2] + 6 < n[3] < m[4] - 4 and n[2] - n[1] > 24:
                for k, p in ((1, s[3][0]), (2, s[3][-1])):
                    if near(p, t) < 8: n[k] = across(m, n[3]) + (3 if k == 1 else -3)
    for i, (s, n) in enumerate(zip(strokes, new)):
        if s[1] == 7 and s[2] == 4 and i and strokes[i - 1][2] == 7:
            a, b = s[3][0], s[3][-1]; x, y = strokes[i - 1][3][0][0], a[1] + (b[1] - a[1]) * .4
            if hypot(strokes[i - 1][3][-1][0] - a[0], strokes[i - 1][3][-1][1] - a[1]) > 4: x, y = s[3][1][0] - 6, s[3][1][1] + 8
            else: new[i - 1][3:] = a[0], a[1]
            n[:] = ['h', x, y, b[1]]; new.append(bone(['d', a[0], a[1], x, y], n.part)); strokes.append((1, 32, 32, [a, (x, y)], s[4]))
    for m in new:
        if m[0] != 'b': continue
        ends = [[n for s, n in zip(strokes, new) if n[0] in 'dlo' and s[0] == 2 and hypot(s[3][0][0] - x, s[3][0][1] - m[3]) < 20 and 4 < s[3][-1][1] - m[3] < 52 and abs(s[3][-1][0] - x) < 34] for x in m[1:3]]
        if all(ends) and m[2] - m[1] > 60:
            low = max(max(n[2], n[-1]) for e in ends for n in e)
            for e, x in zip(ends, m[1:3]): e[0][:] = ['p', x, m[3], m[3] + min(20, low - m[3])]
    for s, n in zip(strokes, new):
        if n[0] == 'd' and s[1] == 22 and n[3] < n[1] and n[4] > n[2]:
            for m in new:
                if m[0] == 'b' and abs(m[2] - n[1]) < 7 and abs(m[3] - n[2]) < 7: n[:] = ['k', m[1], m[2], m[3], n[3], n[4]]; m[0] = ''; break
    for n in new:
        if n[0] == 'k':
            for m in new:
                if m[0] in ('p', 'h') and abs(m[1] - n[4]) < 9 and abs(m[2] - n[5]) < 12: n[4], n[5] = m[1], m[2]; n[0] = 'c'; break
    for i, (s, n) in enumerate(zip(strokes, new)):
        side = 'bko' if n[0] == 'b' else 'o'; free = [not any(j != i and m[0] and m[0] not in side and near(p, t) < 9 for j, (t, m) in enumerate(zip(strokes, new))) for p in (s[3][0], s[3][-1])]
        if n[0] == 'b' and s[0] == 1 and n[2] - n[1] > 24: n[1] += 5 * free[0]; n[2] -= 5 * free[1]
        if n[0] == 'p' and s[0] == 1 and n[3] - n[2] > 24: n[2] += 5 * free[0]; n[3] -= 5 * free[1]
        if n[0] in 'hlf' and free[0]: n[2] += 4
        if n[0] == 'f' and free[1]: n[4] -= 4
        if n[0] != 'd': continue
        dx, dy = n[3] - n[1], n[4] - n[2]; far = hypot(dx, dy) or 1; ends = []
        for p in (s[3][0], s[3][-1]):
            touch = [m[0] for j, (t, m) in enumerate(zip(strokes, new)) if j != i and m[0] and near(p, t) < 8]; ends.append(0 if any(k in 'bkc' for k in touch) else 6 if touch else 5)
        n.free = [not any(near(p, t) < 9 for t in strokes if t is not s and t[4][:deep + 1] == s[4][:deep + 1]) for e, p in zip(ends, (s[3][0], s[3][-1]))]; a, b = (min(e, far / 6) for e in ends); n[1] += dx / far * a; n[2] += dy / far * a; n[3] -= dx / far * b; n[4] -= dy / far * b
    return mirrored([n for n in new if n[0]])

def mirrored(new):
    legs = [n for n in new if n[0] in 'dl' and n[4] > n[2]]
    for c, end in [(n[1], n[3]) for n in new if n[0] in 'ph']:
        for a in legs:
            for b in legs:
                if a[3] < a[1] and b[3] > b[1] and abs(a[1] + b[1] - 2 * c) < 13 and abs(a[3] + b[3] - 2 * c) < 27 and abs(a[2] - b[2]) < 13 and abs(a[4] - b[4]) < 19:
                    top, foot, near_, far = (a[2] + b[2]) / 2, max(a[4], b[4]), (b[1] - a[1]) / 2, (b[3] - a[3]) / 2
                    if near_ < 9 and end > foot - 14: far = min(far, near_ + (foot - top) * .866)
                    for m in new:
                        if m[0] == 'b' and top + 12 < m[3] < foot + 7 and abs(m[1] + m[2] - 2 * c) < 9 and (m[2] - m[1]) / 2 < far + 6 and near_ < 9 and end > foot - 14 and 26 < far - near_ and not any(p[0] in 'ph' and p[2] - 4 < m[3] < p[3] + 4 and min(abs(p[1] - m[1]), abs(p[1] - m[2])) < 5 for p in new): half = near_ + (far - near_) * (min(m[3], foot) - top) / (foot - top) - 17; m[1:3] = (c - half, c + half) if half > 11 and m[3] < foot - 14 else m[1:3]
                    a[:] = ['d', c - near_, top, c - far, foot]; b[:] = ['d', c + near_, top, c + far, foot]
    for a in legs:
        for b in legs:
            if a[0] and b[0] and a[3] < a[1] and b[3] > b[1] and abs(a[1] - b[1]) < (14 if min((a[4] - a[2]) / (a[1] - a[3]), (b[4] - b[2]) / (b[3] - b[1])) > .5 else 9) and abs(a[2] - b[2]) < 9 and abs(a[4] - b[4]) < 36 and min(a[1] - a[3], b[3] - b[1]) > 24 and not any(near((a[1], a[2]), (0, 0, 0, line(m))) < 6 and (m[0] in 'bkc' or m[2] < a[2] - 4) for m in new if m[0] and m[0] in 'phbkc'): a[:] = ['r', a[3], (a[1] + b[1]) / 2, b[3], a[4], min(a[2], b[2]), b[4]]; b[0] = ''; break
    return [n for n in new if n[0]]

def line(m): return [(m[1], m[3]), (m[2], m[3])] if m[0] in 'bkc' else [(m[1], m[2]), (m[1], m[3])]

SPOTS = {'q': ((1, 2), (3, 4)), 'b': ((1, 2), (3,)), 'p': ((1,), (2, 3)), 'h': ((1,), (2, 3)), 'd': ((1, 3), (2, 4)), 'l': ((1, 3), (2, 4)), 'f': ((1, 4), (2, 3)), 'o': ((1,), (2,)), 's': ((1, 3), (2, 4)), 'k': ((1, 2, 4), (3, 5)), 'c': ((1, 2, 4), (3, 5)), 'r': ((1, 2, 3), (4, 5, 6))}

TWINS = {'一': (100, 156), '二': (100, 126), '工': (100, 120), '口': (134, 126)}

def spread(new, spans):
    for n in new:
        if n[0] == 'd' and hypot(n[3] - n[1], n[4] - n[2]) < 44 and abs(n[3] - n[1]) > 4: n.slope = abs(n[4] - n[2]) / abs(n[3] - n[1])
    for axis, span in enumerate(spans):
        all_ = [n[k] for n in new for k in SPOTS[n[0]][axis]]; low, high = min(all_), max(all_); wide = max(span, high - low); middle = (low + high) / 2 if high - low > span * .5 or not axis else 100
        for n in new:
            for k in SPOTS[n[0]][axis]: n[k] = 50 + (n[k] - middle) / wide * 100
    return calm(ticked(tucked(fenced(crossing(boxed(loose(drops(clear(roofed(stood(even(even(apart(level(airy(airy(new, 1), 0))), 1), 0))))))))))))

ROOM = 11, 10.5

def airy(new, axis):
    lie = [(n[3], n[1], n[2]) for n in new if n[0] in 'bkc'] if axis else [(n[1], n[2], n[3]) for n in new if n[0] in 'ph']
    spots = [n[k] for n in new for k in SPOTS[n[0]][axis]]; marks = [min(spots)]
    for v in sorted([l[0] for l in lie] + [max(spots)]):
        if v - marks[-1] > 2: marks.append(v)
    if len(marks) < 3: return new
    find = lambda v: min(range(len(marks)), key=lambda i: abs(marks[i] - v)); pairs = set()
    for v, a, b in lie:
        over = [w for w, c, d in lie if w - v > 2 and min(b, d) - max(a, c) > 6]
        if over: pairs.add((find(v), find(min(over))))
    wide = [b - a for a, b in zip(marks, marks[1:])]; full = sum(wide); least = [0] * len(wide)
    for _ in range(40):
        for i, j in pairs:
            lack = ROOM[axis] - sum(wide[i:j])
            if lack > 0:
                for k in range(i, j): wide[k] += lack / (j - i); least[k] = max(least[k], min(wide[k], ROOM[axis] / (j - i)))
        over = sum(wide) - full
        if over < .05: break
        loose = [max(0, w - max(l, 3)) for w, l in zip(wide, least)]; all_ = sum(loose)
        if all_ < over: wide = [w * full / sum(wide) for w in wide]; break
        wide = [w - over * l / all_ for w, l in zip(wide, loose)]
    to = [marks[0]]
    for w in wide: to.append(to[-1] + w)
    def warp(v):
        i = max(0, min(len(wide) - 1, sum(m <= v for m in marks) - 1)); return to[i] + (v - marks[i]) / (marks[i + 1] - marks[i]) * wide[i]
    for n in new:
        for k in SPOTS[n[0]][axis]: n[k] = warp(n[k])
    return new

def crossed(n, m):
    xs, ys = ([m[k] for k in SPOTS[m[0]][axis]] for axis in (0, 1)); return max(ys) > 93 and min(xs) - 18 * (m[0] == 'h') < n[4] + 4 and max(xs) > n[1] - 4

def level(new):
    for axis, kinds, at in ((1, 'bkc', 3), (0, 'phf', 1)):
        for y in {n[at] for n in new if n[0] in kinds}:
            to = 100 if 97 < y < 100 else 0 if 0 < y < 3 else y
            for n in new:
                for k in SPOTS[n[0]][axis]: n[k] = to if abs(n[k] - y) < .6 else n[k]
    bars = [n[3] for n in new if n[0] in 'bkc']
    for n in new:
        for kinds, top, low in (('ph', 2, 3), ('ldr', 2, 4), ('f', 2, 3)):
            if n[0] not in kinds: continue
            if n[0] == 'r': n[4] = 100 if 91 < n[4] < 100 else n[4]; n[6] = 100 if 91 < n[6] < 100 else n[6]; continue
            if low < len(n) and (86 if n[0] == 'f' and not any(crossed(n, m) for m in new if m is not n) else 91) < n[low] < 100 and all(abs(n[low] - y) > .5 for y in bars): n[low] = 100
            if 0 < n[top] < 5 and n[low] > n[top] and all(abs(n[top] - y) > .5 for y in bars): n[top] = 0
    return new

def even(new, axis):
    for n in new:
        if axis and n[0] == 'd' and abs(n[4] - n[2]) < .1 * abs(n[3] - n[1]): y = min((m[3] for m in new if m[0] == 'b'), key=lambda y: abs(y - n[4]), default=n[4]); n[:] = ['b', *sorted((n[1], n[3])), y if abs(y - n[4]) < 4 else n[4]]
    lie = [(n, (3,), n[1], n[2]) for n in new if n[0] in 'bkc'] if axis else [(n, (1,), n[2], n[3]) for n in new if n[0] in 'phf']
    for _ in range(3):
        for a, (i,), al, ah in lie:
            for b, (j,), bl, bh in lie:
                gap = abs(a[i] - b[j])
                if a is not b and 0 < gap < 2.6 and min(ah, bh) - max(al, bl) > -20:
                    old, a[i] = (a[i], b[j]), (a[i] + b[j]) / 2; b[j] = a[i]
                    for n in new:
                        for k in SPOTS[n[0]][axis]:
                            if n[k] in old: n[k] = a[i]
    for n in new:
        for m in new:
            if axis and n[0] in 'ph' and m[0] in 'bkc' and m[1] - 3 < n[1] < m[2] + 3:
                for k in (2, 3): n[k] = m[3] if 0 < abs(n[k] - m[3]) < 2.6 else n[k]
            if axis and n[0] in 'dl' and m[0] in 'bkc':
                for x, k in ((1, 2), (3, 4)): n[k] = m[3] if m[1] - 14 < n[x] < m[2] + 14 and abs(n[k] - m[3]) < 2.6 else n[k]
            if not axis and n[0] in 'bkc' and m[0] in 'ph' and m[2] - 10 < n[3] < m[3] + 10:
                for k in (1, 2): n[k] = m[1] if 0 < abs(n[k] - m[1]) < 2.6 else n[k]
    return new

FEET = {'d': (3, 4), 'l': (3, 4), 'p': (1, 3), 'h': (1, 3), 'f': (4, 3), 's': (3, 4)}
HEADS = {k: (1, 2) for k in FEET}

def stood(new):
    for ends, pick in ((FEET, max), (HEADS, min)):
        for a in new:
            for b in new:
                if a is b or a[0] not in ends or b[0] not in ends: continue
                (x, i), (u, j) = ends[a[0]], ends[b[0]]
                if 0 < abs(a[i] - b[j]) < 2.6 and abs(a[x] - b[u]) < 22 and all(abs(n[k] - m[3]) > .3 for n, k in ((a, i), (b, j)) for m in new if m[0] in 'bkc'): a[i] = b[j] = pick(a[i], b[j])
    return new

def boxed(new):
    same = lambda a, b: abs(a - b) < 1.3; posts, bars = [n for n in new if n[0] == 'p'], [n for n in new if n[0] == 'b']
    for t in bars:
        for u in bars:
            for l in posts:
                for r in posts:
                    if all(n[0] for n in (t, u, l, r)) and t[3] < u[3] - 5 and l[1] < r[1] - 5 and all(same(t[k], u[k]) and same(t[k], p[1]) for k, p in ((1, l), (2, r))) and all(same(p[2], t[3]) and same(p[3], u[3]) for p in (l, r)): t[:] = ['q', l[1], r[1], t[3], u[3]]; u[0] = l[0] = r[0] = ''
    for n in new:
        if n[0] == 'h': left = max((m[1] for m in new if m is not n and m[0] in 'ph' and m[1] < n[1] - 5 and m[2] < n[3] and m[3] > n[3] - 9), default=-99); n[4:] = [left + 10] if left > n[1] - 27 else []
    return [n for n in new if n[0]]

def apart(new):
    posts = [n[1] for n in new if n[0] in 'phf']; free = lambda x: all(abs(x - p) > 2 for p in posts)
    for a in new:
        for b in new:
            if a[0] == b[0] == 'b' and a is not b and .3 < abs(a[3] - b[3]) < 11 and a[1] < b[1] < a[2] + 11 and a[2] < b[2] and free(a[2]) and free(b[1]): cut = min(14, (a[2] + 11 - b[1]) / 2); a[2] -= cut; b[1] += cut
    return new

GAP = 13

def held(x, y, m, near):
    if m[0] in 'bk' and abs(m[3] - y) < near and m[1] - near < x < m[2] + near: return True
    if m[0] in 'phfq' and any(abs(v - x) < near for v in (m[1:3] if m[0] == 'q' else m[1:2])) and (m[3] if m[0] == 'q' else m[2]) - near < y < (m[4] if m[0] == 'q' else m[3]) + near: return True
    return m[0] in 'dlsr' and near_line(x, y, m) < near

def near_line(x, y, m): return min(off((x, y), a, b) for a, b in ((((m[2], m[5]), (m[1], m[4])), ((m[2], m[5]), (m[3], m[6]))) if m[0] == 'r' else (((m[1], m[2]), (m[3], m[4])),)))

def edge(m, y, side):
    if m[0] in 'bk' and abs(m[3] - y) < 8: return m[1] if side > 0 else m[2]
    if m[0] == 'q' and m[3] - 8 < y < m[4] + 8: return m[1] if side > 0 else m[2]
    if m[0] in 'phf' and m[2] - 8 < y < m[3] + 8: return m[1]
    if m[0] in 'dls' and min(m[2], m[4]) - 8 < y < max(m[2], m[4]) + 8: t = max(0, min(1, (y - m[2]) / ((m[4] - m[2]) or 1))); return m[1] + (m[3] - m[1]) * t

def clear(new):
    parts = {}
    for n in new: parts.setdefault(getattr(n, 'part', ()), []).append(n)
    size = {k: [f(n[i] for n in v for i in SPOTS[n[0]][axis]) for axis in (0, 1) for f in (min, max)] for k, v in parts.items()}
    for one, (a, b, c, d) in size.items():
        for two, (e, f, g, h) in size.items():
            if one == two or not a + 12 < e or not b + 12 < f or b - e > 16 or min(d, h) - max(c, g) < 30: continue
            for mine, other, side in ((parts[one], parts[two], 1), (parts[two], parts[one], -1)):
                for n in mine:
                    ends = {'b': ((1, 3), (2, 3)), 'd': ((1, 2), (3, 4)), 'l': ((1, 2), (3, 4)), 'f': ((4, 3),), 's': ((3, 4),), 'r': ((1, 4), (3, 6))}.get(n[0], ()); x, y = max(ends, key=lambda q: n[q[0]] * side, default=(0, 0))
                    if not x or any(held(n[x], n[y], m, 1.5) for m in mine if m is not n): continue
                    lack = max((GAP - (at - n[x]) * side for m in other if (at := edge(m, n[y], side)) is not None), default=0)
                    if lack > 0: n[x] -= side * min(lack * (1 if side < 0 else .6), 9, abs(max((n[q] for q, _ in ends), default=0) - min((n[q] for q, _ in ends), default=0)) * .4 if len(ends) > 1 else 6)
    return new

def roofed(new):
    for r in new:
        if r[0] != 'r': continue
        for b in new:
            if b[0] != 'b' or not r[5] + 6 < b[3] < max(r[4], r[6]) + 4 or b[1] < r[1] - 9 or b[2] > r[3] + 9 or any(m[0] in 'phq' and any(held(e, b[3], m, 2) for e in b[1:3]) for m in new): continue
            left, right = (r[2] - (r[2] - r[1]) * min(1, (b[3] - r[5]) / (r[4] - r[5])), r[2] + (r[3] - r[2]) * min(1, (b[3] - r[5]) / (r[6] - r[5]))); wide = min(r[2] - left, right - r[2]); room = min(24, .5 * wide); wide -= room
            if wide > 9 and (b[1] < left + room or b[2] > right - room): b[1:3] = r[2] - wide, r[2] + wide
    return new

def drops(new):
    for n in new:
        if n[0] != 'd' or not hasattr(n, 'slope') or any(held(n[i], n[j], m, 4) for i, j in ((1, 2), (3, 4)) for m in new if m is not n): continue
        y, far, tall = (n[2] + n[4]) / 2, abs(n[4] - n[2]) / 2, abs(n[3] - n[1]) / 2 * n.slope
        if n.slope < 1.3 and n[2] < n[4] and n[1] < n[3]: tall = min(tall, abs(n[3] - n[1]) * .55)
        if .9 * far < tall < 1.6 * far or max(n[2], n[4]) > 92: continue
        y = max(y, tall) if y - far > 2 else tall; n[2], n[4] = (y - tall, y + tall) if n[4] > n[2] else (y + tall, y - tall)
    return new

def loose(new):
    for n in new:
        if n[0] != 'd' or n[2] < n[4] + 40 or not getattr(n, 'free', (0, 0))[1]: continue
        x, y, u, v = 3, 4, 1, 2
        for m in new:
            if m is n or m[0] != 'd' or max(m[2], m[4]) > n[4]: continue
            gap = lambda t: near_line(n[x] + (n[u] - n[x]) * t, n[y] + (n[v] - n[y]) * t, m)
            if 6 < gap(0) < 22: t = next((k / 40 for k in range(15) if gap(k / 40) >= 22), .12); n[x], n[y] = n[x] + (n[u] - n[x]) * t, n[y] + (n[v] - n[y]) * t
    return new

def tucked(new):
    at = next((i for i, n in enumerate(new) if n[0] == 'f' and 'u9b3c' in getattr(n, 'src', '')), None)
    if at is None or len(small := new[at + 1:at + 4]) != 3 or any('u9b3c' not in getattr(n, 'src', '') or n[0] not in 'db' for n in small): return new
    foot, leg = new[at], new[at - 1]; head = next(n for n in new[at - 1::-1] if n[0] == 'q'); wide = head[2] - head[1]
    foot[1] = head[1] + .33 * wide; leg[1] = min(leg[1], head[1] + .16 * wide)
    if foot[3] - head[4] < 30:
        old, down, up = head[4], head[4] - 5, head[3] - 3
        for n in new:
            if n is not head and n not in small and head[1] - 2 < n[1] < head[2] + 2:
                for k in SPOTS[n[0]][1]: n[k] = down if abs(n[k] - old) < 1 else up if abs(n[k] - head[3]) < 1 else (up + down) / 2 if n[0] == 'b' and head[3] + 3 < n[k] < old - 3 else n[k]
        head[3:5] = up, down
    beside = min((min(n[k] for k in SPOTS[n[0]][0]) for n in new if 'u9b3c' not in getattr(n, 'src', 'u9b3c') and max(n[k] for k in SPOTS[n[0]][1]) > foot[3] - 22 and min(n[k] for k in SPOTS[n[0]][0]) > foot[1] + 9), default=200)
    left, right, low, top = foot[1] + 10.5, min(foot[4], beside - 10, max(head[2] + 4, foot[1] + 38)), foot[3] - 11.5, head[4] + 9.5; wide = right - left; lean = min(.4 * wide, .8 * (low - top))
    small[0][:] = ['d', left + 1 + lean, top, left + 1, low]; small[1][:] = ['b', left + 1, right, low]; small[2][:] = ['d', right - .55 * lean, top + .45 * (low - top), right, low]; return new

def bowed(n, y): mid = n[2] + (n[4] - n[2]) * n[5]; t = max(0, (y - mid) / (n[4] - mid)); return n[1] + (n[3] - n[1]) * t ** 2.3

def crossing(new):
    for n in new:
        if n[0] != 'l' or n[4] < 97 or n[1] - n[3] < 20: continue
        for m in new:
            if m[0] != 'd' or m[4] < 97 or m[3] < n[1] + 12 or m[2] < 30 or not n[3] < m[1] < n[1] - .17 * (m[3] - n[3]): continue
            over = [b for b in new if b[0] == 'q' and b[1] < n[1] < b[2] and abs(b[4] - m[2]) < 9]
            if not over: continue
            box = over[0]; top, old = box[3], box[4]; low = old - 7
            for b in new:
                if b is not n and b is not m and b is not box and box[1] - 1 < min(b[k] for k in SPOTS[b[0]][0]) and max(b[k] for k in SPOTS[b[0]][0]) < box[2] + 1:
                    for k in SPOTS[b[0]][1]: b[k] = top + (b[k] - top) * (low - top) / (old - top) if top < b[k] <= old + 1 else b[k]
            box[4] = low; m[2] = low + 2; n[5:] = max(.02, 1 - 1.337 * (n[1] - n[3]) / (n[4] - n[2])), 6
            for _ in range(40):
                meet = next((y for y in (m[2] + (m[4] - m[2]) * k / 200 for k in range(201)) if m[1] + (m[3] - m[1]) * (y - m[2]) / (m[4] - m[2]) >= bowed(n, y)), m[2])
                if bowed(n, meet) - m[1] > .25 * (m[3] - n[3]) or m[1] < box[1] + 9: break
                m[1] -= .5
    return new

def fenced(new):
    wall = next((n for n in new if n[0] == 'q' and n[2] - n[1] > 80 and n[4] - n[3] > 80), None)
    for n in new if wall else ():
        for axis, low, high in ((0, wall[1], wall[2]), (1, wall[3], wall[4])):
            for k in SPOTS[n[0]][axis]: n[k] = min(high, max(low, n[k]))
        if n[0] == 'l' and n[4] > wall[4] - 1: n[4] = wall[4] - 4
    return new

def ticked(new):
    long = max((n for n in new if n[0] == 'd' and 'u7676' in getattr(n, 'src', '') and n[3] > n[1]), key=lambda n: n[3] - n[1], default=None)
    for n in new if long else ():
        if n is long or n[0] != 'd' or 'u7676' not in getattr(n, 'src', '') or n[3] > n[1] or n[1] < long[1]: continue
        a, b = (long[4] - long[2]) / (long[3] - long[1]), (n[4] - n[2]) / (n[3] - n[1]); x = (n[2] - long[2] + a * long[1] - b * n[1]) / (a - b); n[3], n[4] = x, long[2] + a * (x - long[1])
    return new

def calm(new):
    silk = [n for n in new if 'u7cf8' in getattr(n, 'src', '') and n.src.count(' ') and n[0]]
    if len(silk) > 5 and silk[3][0] == 'd' and abs(silk[3][4] - silk[3][2]) < .4 * abs(silk[3][3] - silk[3][1]):
        n = silk[3]; y = (n[2] + n[4]) / 2; n[:] = ['b', *sorted((n[1], n[3])), y]
        for m, k in ((silk[2], 4), (silk[4], 4), (silk[5], 2)): m[k] = y if abs(m[k] - y) < 9 else m[k]
    return new

def bones(wiki, ch):
    name = 'u%04x' % ord(ch); name = name + '-j' if name + '-j' in wiki.data else name; return spread(joined(wiki.whole(name), name), TWINS.get(ch, SPAN))

if __name__ == '__main__':
    wiki = Parts(sys.argv[1]); show = lambda v: v if isinstance(v, str) else f'{v:.1f}'.removesuffix('.0')
    rows = [ch + ' ' + ';'.join(n[0] + ','.join(map(show, n[1:])) for n in bones(wiki, ch)) for ch in sorted(set(Path(sys.argv[2]).read_text(encoding='utf-8').strip()))]
    Path(sys.argv[3]).write_text('\n'.join(rows) + '\n', encoding='utf-8'); print(len(rows), 'kanji')
