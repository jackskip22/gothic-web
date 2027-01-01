from math import acos, atan2, cos, degrees, hypot, pi, radians, sin, sqrt
from .heights import laid, straight

def bow(m, r, a, b):
    n = max(1, round(abs(b - a) / 90 + .49)); t = radians(b - a) / n; k = 4 / 3 * (1 - cos(t / 2)) / sin(t / 2) if t else 0; out = []
    for i in range(n): p, q = radians(a) + t * i, radians(a) + t * (i + 1); A, B = (m[0] + r * cos(p), m[1] + r * sin(p)), (m[0] + r * cos(q), m[1] + r * sin(q)); out.append((A, (A[0] - k * r * sin(p), A[1] + k * r * cos(p)), (B[0] + k * r * sin(q), B[1] - k * r * cos(q)), B))
    return out
def chained(parts):
    out = []
    for e in parts:
        if out and hypot(out[-1][-1][0] - e[0][0], out[-1][-1][1] - e[0][1]) > .01: out.append((out[-1][-1], e[0]))
        out.append(e)
    if hypot(out[-1][-1][0] - out[0][0][0], out[-1][-1][1] - out[0][0][1]) > .01: out.append((out[-1][-1], out[0][0]))
    return out
def heart(s, full, high=710, over=10):
    h, turn, t = s / 2, 30, radians(30)
    def shape(r): d, K = .8 * r, 6 * r; c = d - (K - r) * cos(t), (K - r) * sin(t); return d, K, c, c[1] - sqrt(K * K - c[0] ** 2)
    def tall(r): d, K, c, tip = shape(r); return r + h - tip + h / ((c[1] - tip) / K)
    low, up = 10, 600
    for _ in range(60): r = (low + up) / 2; low, up = (low, r) if tall(r) > high + over else (r, up)
    d, K, c, tip = shape(r); y = high + over - h - r; R, C = (d, y), (c[0], c[1] + y); end = degrees(atan2(tip - c[1], -c[0])); flip = lambda g: [tuple((-a, b) for a, b in e[::-1]) for e in g[::-1]]
    cleft = 180 - degrees(acos(d / (r + h))); a = chained([*bow(R, r + h, cleft, -turn), *bow(C, K + h, -turn, end), *([(((K + h) * cos(radians(end)) + C[0], (K + h) * sin(radians(end)) + C[1]), (0, tip + y - h / ((c[1] - tip) / K)))])])
    ring = lambda half: laid([chained([*half, *flip(half)])])
    if full: return ring(a)
    notch = 180 - degrees(acos(d / r)); peak = sqrt(r * r - d * d); inner = bow(R, r - h, notch, -turn); stop = degrees(atan2(-sqrt((K - h) ** 2 - C[0] ** 2), -C[0]))
    b = [((0, y + peak - h * r / peak), inner[0][0]), *inner, *bow(C, K - h, -turn, stop)]
    return ring(a) + [[e[::-1] for e in g[::-1]] for g in ring(b)]
def shift(s, stem, head, high=710, bar=False, gap=0):
    o, w, k, low = head / 2, stem / 2, s * 2 ** .5, s + max(.72 * s, gap) if bar else 0; y = high - o; half = [(0, high), (o, y), (w, y), (w, low)]; q = high - k - (y + s); inside = [(0, high - k), (q, y + s), (w - s, y + s), (w - s, low + s)]
    both = lambda p: straight(*p, *((-a, b) for a, b in p[:0:-1])); P = laid([both(half)]) + [[e[::-1] for e in g[::-1]] for g in laid([both(inside)])]
    return P + (laid([straight((-w, 0), (w, 0), (w, s), (-w, s))]) if bar else [])
KEYS = (100, 22, 142, 640), (300, 61, 200, 668), (400, 74, 222, 680), (620, 98, 274, 770), (800, 108, 300, 800), (1000, 118, 326, 830)
def keyed(w):
    for (a, *p), (b, *q) in zip(KEYS, KEYS[1:]):
        if w <= b: t = max(0, (w - a) / (b - a)); return [x + (y - x) * t for x, y in zip(p, q)]
    return KEYS[-1][1:]
