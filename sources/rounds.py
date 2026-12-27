from math import atan2, cos, degrees, dist, pi, sin
import numpy as np
from fontTools.cu2qu import curve_to_quadratic

TURN, LONG, SMALL, TIGHT = 30, 1.8, 16, 14

def bend(a, b, c): return (degrees(atan2(c[1] - b[1], c[0] - b[0]) - atan2(b[1] - a[1], b[0] - a[0])) + 180) % 360 - 180

def jog(a, b, c, d): one, two = bend(a, b, c), bend(b, c, d); return .01 if abs(one + two) > 120 and min(dist(a, b), dist(c, d)) > 20 else 2 if one * two < 0 or max(abs(one), abs(two)) > TURN else 1

def near(ring, least):
    p = list(ring)
    while len(p) > 4 and (hair := next((i for i in range(len(p)) if abs(bend(p[i - 1], p[i], p[(i + 1) % len(p)])) > 170 and min(dist(p[i - 1], p[i]), dist(p[i], p[(i + 1) % len(p)])) < 9), None)) is not None: del p[hair]
    while len(p) > 4:
        far, i = min((dist(p[i - 1], p[i]) / jog(p[i - 2], p[i - 1], p[i], p[(i + 1) % len(p)]), i) for i in range(len(p)))
        if far >= least: break
        (a, b), (c, d), (e, f), (g, h) = p[i - 2], p[i - 1], p[i], p[(i + 1) % len(p)]; one, two = (c - a, d - b), (g - e, h - f); turn = one[0] * two[1] - one[1] * two[0]; before, after = dist((a, b), (c, d)), dist((e, f), (g, h)); spot = (c, d) if before > 2.5 * after else (e, f) if after > 2.5 * before else ((c + e) / 2, (d + f) / 2)
        if abs(turn) > .03 * before * after:
            k = ((e - a) * two[1] - (f - b) * two[0]) / turn; at = a + one[0] * k, b + one[1] * k
            if dist(at, ((c + e) / 2, (d + f) / 2)) < least: spot = at
        p[i] = spot; del p[i - 1]
    return p

def kinds(p, turn, far):
    n, out = len(p), []
    for i in range(n):
        ends = [(abs(t) < TURN and t, far[k % n]) for t, k in ((turn[i], i - 1), (turn[(i + 1) % n], i + 1))]; soft = [(t, l) for t, l in ends if t]
        if not soft or len(soft) == 2 and soft[0][0] * soft[1][0] < 0 or far[i] > LONG * max(l for _, l in soft): out.append(0); continue
        out.append((2 if far[i] < SMALL and max(abs(t) for t, _ in soft) > TIGHT else 1) * (1 if soft[0][0] > 0 else -1))
    return out

def tangent(run):
    a, b = (atan2(q[1] - p[1], q[0] - p[0]) for p, q in zip(run, run[1:3])); t = a - ((b - a + pi) % (2 * pi) - pi) / 2; return cos(t), sin(t)

def fitted(run, one=None, two=None):
    if len(run) < 9: one, two = one or tangent(run), two or tangent(run[::-1])
    q = np.array(run, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t /= t[-1]; a, d = q[0], q[-1]
    for _ in range(30):
        A, B = 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t); rest = q - np.outer((1 - t) ** 3 + (A if one else 0), a) - np.outer(t ** 3 + (B if two else 0), d); base = []
        base += [np.outer(A, one)] if one else [np.outer(A, e) for e in np.eye(2)]; base += [np.outer(B, two)] if two else [np.outer(B, e) for e in np.eye(2)]
        k = list(np.linalg.lstsq(np.stack([b.ravel() for b in base], 1), rest.ravel(), rcond=None)[0])
        least = dist(a, d) * .05; b = a + np.array(one) * max(least, k.pop(0)) if one else np.array([k.pop(0), k.pop(0)]); c = d + np.array(two) * max(least, k.pop(0)) if two else np.array(k)
        s = np.linspace(0, 1, 401); line = np.outer((1 - s) ** 3, a) + np.outer(3 * s * (1 - s) ** 2, b) + np.outer(3 * s * s * (1 - s), c) + np.outer(s ** 3, d)
        off = ((q[:, None] - line[None]) ** 2).sum(2); t = s[off.argmin(1)]; t[0], t[-1] = 0, 1
    return [tuple(map(float, e)) for e in (a, b, c, d)], float(off.min(1).max() ** .5)

def peaks(run, shut):
    n = len(run); out = []
    for i in range(0 if shut else 2, n if shut else n - 2):
        a, b, c = run[i - 1], run[i], run[(i + 1) % n]
        for k in (0, 1):
            u, v = b[k] - a[k], b[k] - c[k]
            if u * v < 0 or u == 0: continue
            e = 1 - k; x = np.array([a[e], c[e]]) - b[e]; m = np.linalg.solve(np.stack([x ** 2, x], 1), [-u, -v]) if x[0] * x[1] < 0 else None
            if m is None: continue
            at = -m[1] / 2 / m[0]; spot = [0, 0]; spot[e], spot[k] = b[e] + at, b[k] - m[1] ** 2 / 4 / m[0]; out.append((i, tuple(spot), k))
    return out

def along(run, shut=False):
    m = len(run) - 1; bent = sum(abs(bend(*q)) for q in zip(run, run[1:], run[2:])); tops = peaks(run[:-1] if shut else run, shut) if shut or bent > 100 else []
    if shut and len(tops) < 2: return [], 99
    stops = [*tops, (tops[0][0] + m, *tops[0][1:])] if shut else [(0, run[0], None), *tops, (m, run[-1], None)]
    stops = [stops[0], *(b for a, b in zip(stops, stops[1:]) if b[0] - a[0] > 1 or m < 2)]; sign = lambda k, f, t: k if k is None else tuple(0 if e == k else 1 if t[e] > f[e] else -1 for e in (0, 1))
    made = [fitted([a, *(run[x % m] for x in range(i + 1, j)), b], sign(k, a, b), sign(l, b, a)) for (i, a, k), (j, b, l) in zip(stops, stops[1:])]
    return [c for c, _ in made], max(off for _, off in made)

def flowing(ring, least=4, slack=1.6):
    p = near(ring, least); n = len(p); turn = [bend(p[i - 1], p[i], p[(i + 1) % n]) for i in range(n)]
    p = [q for i, q in enumerate(p) if not (abs(turn[i]) < 8 and any(abs(turn[(i + a) % n]) > TURN and 1 < abs(turn[(i - a) % n]) < 12 and turn[i] * turn[(i - a) % n] < 0 for a in (-1, 1)))]; n = len(p)
    if n < 5: return None
    turn = [bend(p[i - 1], p[i], p[(i + 1) % n]) for i in range(n)]; far = [dist(p[i], p[(i + 1) % n]) for i in range(n)]; kind = kinds(p, turn, far)
    long = [i for i in range(n) if (beside := [far[k % n] for t, a in ((turn[i], -1), (turn[(i + 1) % n], 1)) if abs(t) < TURN for k in (i + a, i + 2 * a, i + 3 * a)]) and far[i] > 2.2 * max(beside)]
    edges = sorted({i for i in range(n) if abs(turn[i]) >= TURN} | {k % n for i in long for k in (i, i + 1)})
    if not edges and n > 7 and (full := along([*p, p[0]], True))[1] < slack: return full[0]
    out, i = [], edges[0] if edges else 0; last = i + n
    for k in [*edges[1:], last]:
        run = [p[j % n] for j in range(i, k + 1)]
        own = [abs(turn[j % n]) for j in range(i + 1, k)]
        if own and max(own) < (20 if k - i > 3 else 10) and (k - i > 3 or max(far[j % n] for j in range(i, k)) < 90) and sum(own) > 4 and (full := along(run))[1] < slack: out += full[0]; i = k; continue
        while i < k:
            j = i + 1
            while j < k and kind[j % n] == kind[i % n]: j += 1
            run = [p[x % n] for x in range(i, j + 1)]; out += along(run)[0] if kind[i % n] and len(run) > 3 else zip(run, run[1:]); i = j
    return out

def dense(pieces, step=6):
    out = []
    for a, *rest in pieces:
        n = max(2, round(dist(a, rest[-1]) / step)) if len(rest) > 1 else 1; out.append(a)
        for t in (k / n for k in range(1, n)): out.append(tuple((1 - t) ** 3 * p + 3 * t * (1 - t) ** 2 * q + 3 * t * t * (1 - t) * r + t ** 3 * s for p, q, r, s in zip(a, *rest)))
    return out

def points(pieces): return [q for k in pieces for q in ((*k[0], 1), *((*c, 0) for c in (curve_to_quadratic(k, .5)[1:-1] if len(k) > 2 else ())))]
