from math import hypot, radians, tan
import numpy as np
from .flow import cubic

STEP = tan(radians(11))
FLOOR = 265
T = np.linspace(0, 1, 33)

def circle(ring):
    if len(ring) != 4 or any(len(e) != 4 for e in ring): return None
    x, y = ([p[i] for e in ring for p in e] for i in (0, 1)); return (min(y) + max(y)) / 2 if abs(max(x) - min(x) - max(y) + min(y)) < .5 and max(x) - min(x) < 200 else None

def leaned(P, V, B, by=STEP, floor=FLOOR, wide=1):
    spot = lambda p: complex(p[0] * wide + (p[1] - floor) * by, p[1]); out = []
    def push(d):
        d = d / abs(d); n = 1j * complex((d.real - by * d.imag) / wide, d.imag); n /= abs(n); m = 1j * d
        return hypot(V * n.real, B * n.imag) / 2 * (1 - 1 / abs(complex(n.real / wide, n.imag - by * n.real / wide))) * m
    for ring in P:
        if (y := circle(ring)) is not None: x = sum(e[0][0] for e in ring) / 4; dx = x * (wide - 1) + (y - floor) * by; out.append([[(a + dx, b) for a, b in e] for e in ring]); continue
        still = [max(hypot(q[0] - e[0][0], q[1] - e[0][1]) for q in e) < .01 for e in ring]; live = [e for e, s in zip(ring, still) if not s]; n = len(live); S = [[spot(p) for p in e] for e in live]
        first = [next(q - e[0] for q in e[1:] if abs(q - e[0]) > .01) for e in S]; last = [next(e[-1] - q for q in e[-2::-1] if abs(e[-1] - q) > .01) for e in S]; at = []
        for i in range(n):
            a, b = last[i - 1], first[i]; a, b = a / abs(a), b / abs(b); u, v = push(a), push(b); z = (a.conjugate() * b).imag
            if abs(z) < .09: at.append(S[i][0] + (u + v) / 2); continue
            c, d = (u * (1j * a).conjugate()).real, (v * (1j * b).conjugate()).real; at.append(S[i][0] + (c * b - d * a) / z)
        made = []
        for i, e in enumerate(S):
            p, q = at[i], at[(i + 1) % n]
            if len(e) == 2: made.append([(p.real, p.imag), (q.real, q.imag)]); continue
            a, b, c, d = e; line = (1 - T) ** 3 * a + 3 * T * (1 - T) ** 2 * b + 3 * T * T * (1 - T) * c + T ** 3 * d; go = 3 * ((1 - T) ** 2 * (b - a) + 2 * T * (1 - T) * (c - b) + T * T * (d - c)); go[0], go[-1] = first[i], last[i]
            line = line + np.array([push(g) for g in go]); line = line + (1 - T) * (p - line[0]) + T * (q - line[-1]); made.append(cubic(line, first[i] / abs(first[i]), last[i] / abs(last[i])))
        k, full = 0, []
        for s in still:
            if s: p = at[k % n]; full.append([(p.real, p.imag)] * 2)
            else: full.append(made[k]); k += 1
        out.append(full)
    return out
