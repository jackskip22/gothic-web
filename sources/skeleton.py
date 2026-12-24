import sys
from math import hypot
from pathlib import Path

LAYOUT = {1: 2, 2: 3, 3: 3, 4: 3, 6: 4, 7: 4}

class Wiki:
    def __init__(self, path):
        self.data = {}
        with open(path, encoding='utf-8') as file:
            for row in file:
                part = row.split('|')
                if len(part) == 3: self.data[part[0].strip()] = part[2].strip()
    def strokes(self, name, depth=0):
        out = []
        for row in self.data.get(name.split('@')[0], '').split('$'):
            f = row.split(':')
            if f[0] == '99' and f[7] == 'do-not-use': continue
            if f[0] == '99' and depth < 9:
                inner = self.strokes(f[7], depth + 1); points = [p for _, _, s in inner for p in s]
                sx, sy = float(f[1]), float(f[2]); px, py = (float(f[k] or 0) if len(f) > k else 0 for k in (9, 10))
                if points and (sx or sy):
                    if sx > 100: sx -= 200
                    else: px = py = 0
                    low = [min(p[k] for p in points) for k in (0, 1)]; high = [max(p[k] for p in points) for k in (0, 1)]
                    inner = [(kind, tail, [(bend(sx, px, p[0], low[0], high[0]), bend(sy, py, p[1], low[1], high[1])) for p in s]) for kind, tail, s in inner]
                x, y, u, v = map(float, f[3:7])
                out += [(kind, tail, [(x + p[0] * (u - x) / 200, y + p[1] * (v - y) / 200) for p in s]) for kind, tail, s in inner]
            elif f[0].isdigit() and int(f[0]) % 100 in LAYOUT and len(f) >= 7:
                kind = int(f[0]) % 100; v = list(map(float, f[3:3 + 2 * LAYOUT[kind]]))
                out.append((kind, int(f[2]) % 100, list(zip(v[::2], v[1::2]))))
        return out
    def letter(self, ch):
        name = 'u%04x' % ord(ch)
        return self.strokes(name + '-j') or self.strokes(name)

def bend(to, at, p, low, high):
    a, b, c, d = (low, at + 100, low, to + 100) if p < at + 100 else (at + 100, high, to + 100, high)
    return (p - a) / (b - a) * (d - c) + c if b != a else p

def off(p, a, b): return abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / (hypot(b[0] - a[0], b[1] - a[1]) or 1)

def plain(kind, points):
    if kind in (3, 4): return points
    if kind == 7: points = [points[0], points[1], points[3]] if hypot(points[0][0] - points[1][0], points[0][1] - points[1][1]) > 8 else [points[0], points[3]]
    if kind == 6: points = [points[0], ((points[1][0] + points[2][0]) / 2, (points[1][1] + points[2][1]) / 2), points[3]]
    if len(points) == 3 and off(points[1], points[0], points[2]) < .3 * hypot(points[0][0] - points[2][0], points[0][1] - points[2][1]): return [points[0], points[2]]
    return points

def level(s): return len(s) == 2 and abs(s[0][1] - s[1][1]) < 4
def upright(s): return len(s) == 2 and abs(s[0][0] - s[1][0]) < 4

def square(out):
    bars = [s for s in out if level(s) and abs(s[0][0] - s[1][0]) > 24]
    for i, s in enumerate(out):
        if len(s) != 2 or level(s) or upright(s) or hypot(s[0][0] - s[1][0], s[0][1] - s[1][1]) > 54: continue
        for bar in bars:
            left, right = sorted(bar)
            if hypot(s[0][0] - right[0], s[0][1] - right[1]) < 5 and s[1][0] < s[0][0] and s[1][1] > s[0][1]: out[i] = [right, (right[0], s[1][1] + 2)]
            if abs(s[0][0] - left[0]) < 8 and abs(s[0][1] - left[1]) < 22 and s[1][0] < s[0][0] and s[0][1] < left[1] + 3 and s[1][1] > left[1] + 8 and any(abs(o[-1][1] - bar[0][1]) < 5 and upright(o) and left[0] + 10 < o[0][0] < right[0] - 10 for o in out): out[i] = [left, (left[0], s[1][1])]
    return out

def bones(strokes):
    out = [plain(kind, points) for kind, tail, points in strokes]
    for i, (kind, tail, points) in enumerate(strokes):
        if tail == 4 and kind in (1, 2, 3) and abs(points[-1][0] - points[-2][0]) < abs(points[-1][1] - points[-2][1]): out[i] = out[i] + [(out[i][-1][0] - 26, out[i][-1][1])]
    out = square(out)
    for i, (kind, tail, points) in enumerate(strokes):
        s = out[i]
        if len(s) > 1 and s[-1][1] > 140 and s[-1][0] - s[-2][0] > 80 and 0 < abs(s[-1][1] - s[-2][1]) < .34 * (s[-1][0] - s[-2][0]): out[i] = s[:-2] + [(s[-2][0], max(s[-2][1], s[-1][1]) - 4), (s[-1][0], max(s[-2][1], s[-1][1]) - 4)] if len(s) == 2 else s[:-1] + [(s[-2][0] + 18, s[-1][1] - 4), (s[-1][0], s[-1][1] - 4)]
    return out

def lines(strokes):
    out = bones(strokes); low = [min(p[k] for s in out for p in s) for k in (0, 1)]; high = [max(p[k] for s in out for p in s) for k in (0, 1)]
    span = [max(1, high[k] - low[k]) for k in (0, 1)]
    if span[0] < 60 or span[1] < 60: low, span = [12, 10], [176, 180]
    return [[tuple(round((p[k] - low[k]) / span[k] * 100, 1) for k in (0, 1)) for p in s] for s in out]

if __name__ == '__main__':
    wiki, wanted = Wiki(sys.argv[1]), Path(sys.argv[2]).read_text(encoding='utf-8')
    show = lambda v: f'{v:g}'
    rows = [ch + ' ' + '; '.join(' '.join(show(x) + ',' + show(y) for x, y in s) for s in lines(wiki.letter(ch))) for ch in sorted(set(wanted)) if ch.strip() and wiki.letter(ch)]
    Path(sys.argv[3]).write_text('\n'.join(rows) + '\n', encoding='utf-8'); print(len(rows), 'letters')
