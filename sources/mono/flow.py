from math import atan2, cos, hypot, pi, sin
import numpy as np

T = np.linspace(0, 1, 33)
wrap = lambda a: (a + pi) % (2 * pi) - pi

def bend(a, b, first, last):
    way, far = atan2(b[1] - a[1], b[0] - a[0]), hypot(b[0] - a[0], b[1] - a[1]); u, v = wrap(way - first), wrap(last - way); turn, twist = u + v, 6 * (u - v)
    def lay(q):
        s = T - .5; f = turn * s + q * (s * s) / 2; g = np.exp(1j * f); step = (g[1:-1:2] * 4).sum() + (g[2:-1:2] * 2).sum() + g[0] + g[-1]; step /= 96
        return f, step
    for _ in range(12):
        def miss(q): f, z = lay(q); return np.angle(z) - f[0] - u
        e = miss(twist); d = (miss(twist + 1e-4) - e) / 1e-4; twist -= e / d
        if abs(e) < 1e-10: break
    f, z = lay(twist); long = far / abs(z); return dict(a=a, first=first, turn=turn, twist=twist, long=long, start=(turn - twist / 2) / long, end=(turn + twist / 2) / long)

def solve(nodes):
    at = [[k, j] for k, n in enumerate(nodes) for j in range(3) if n[j] is None]; now = [list(n) for n in nodes]; known = lambda k, j: nodes[k][j] is not None
    for k, n in enumerate(now):
        for j in (0, 1):
            if n[j] is None: near = [nodes[i][j] for i in (k - 1, k + 1) if 0 <= i < len(nodes) and nodes[i][j] is not None]; n[j] = sum(near) / len(near)
    for k, n in enumerate(now):
        if n[2] is None: a, b = now[max(k - 1, 0)], now[min(k + 1, len(now) - 1)]; n[2] = atan2(b[1] - a[1], b[0] - a[0])
    def parts(): return [bend(a[:2], b[:2], a[2], b[2]) for a, b in zip(now, now[1:])]
    def miss():
        p = parts(); out = []
        for k, j in at:
            if k == 0: out.append(p[0]['twist'] / p[0]['long'] * 1e2)
            elif k == len(now) - 1: out.append(p[-1]['twist'] / p[-1]['long'] * 1e2)
            else: out.append((p[k - 1]['end'] - p[k]['start']) * 1e4)
        return np.array(out)
    for _ in range(60):
        e = miss()
        if abs(e).max(initial=0) < 1e-6: break
        J = np.zeros((len(at), len(at)))
        for i, (k, j) in enumerate(at): h = 1e-5 if j == 2 else 1e-2; now[k][j] += h; J[:, i] = (miss() - e) / h; now[k][j] -= h
        d = np.linalg.lstsq(J, -e, rcond=None)[0]; size = min(1, *(((.3 if j == 2 else 30) / max(abs(v), 1e-9)) for v, (k, j) in zip(d, at)))
        for v, (k, j) in zip(d, at): now[k][j] += v * size
    return parts()

def places(p, many=65):
    t = np.linspace(0, 1, many); s = t - .5; f = p['turn'] * s + p['twist'] * s * s / 2; f = f - f[0] + p['first']; g = np.exp(1j * f); h = p['long'] / (many - 1)
    z = np.concatenate([[0], np.cumsum((g[1:] + g[:-1]) / 2 * h)]); z += complex(*p['a']); return z, f

def cubic(q, u, v):
    a, b = q[0], q[-1]; w = np.abs(np.diff(q)); t = np.concatenate([[0], np.cumsum(w)]); t /= t[-1]; size = abs(b - a); h, k = size / 3, size / 3
    for _ in range(4):
        A, B, C, D = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3; rest = q - (A + B) * a - (C + D) * b
        M = np.array([np.concatenate([(B * u).real, (B * u).imag]), np.concatenate([(-C * v).real, (-C * v).imag])]).T; h, k = np.linalg.lstsq(M, np.concatenate([rest.real, rest.imag]), rcond=None)[0]
        c = A * a + B * (a + u * h) + C * (b - v * k) + D * b; d = 3 * ((1 - t) ** 2 * u * h + 2 * t * (1 - t) * (b - v * k - a - u * h) + t * t * v * k); t = np.clip(t + ((q - c) * np.conj(d)).real / np.abs(d) ** 2, 0, 1); t[0], t[-1] = 0, 1
    xy = lambda z: (float(z.real), float(z.imag)); return [xy(a), xy(a + u * h), xy(b - v * k), xy(b)]

def even(q, u, y):
    if (y - q[-1].imag) / u.imag >= 0: return np.append(q[:-1], q[-1] + u * (y - q[-1].imag) / u.imag)
    k = len(q) - 1
    while (y - q[k].imag) / u.imag < 0: k -= 1
    t = (y - q[k].imag) / (q[k + 1].imag - q[k].imag); r = np.append(q[:k + 1], q[k] + t * (q[k + 1] - q[k])); far = np.append(0, np.cumsum(np.abs(np.diff(r)))); at = np.linspace(0, far[-1], len(q))
    return np.interp(at, far, r.real) + 1j * np.interp(at, far, r.imag)

def flow(s, nodes, level=(0, 0), f=1, cuts=1):
    rad = lambda n: (n[0], n[1], None if n[2] is None else n[2] * pi / 180); whole = solve([rad(n) for n in nodes]); ends = []
    for sign in (1, -1):
        lines = []
        for i, p in enumerate(whole):
            z, a = places(p); u = np.exp(1j * a); w = np.hypot(s.V * u.imag, s.B * u.real) * f / 2; q = z + 1j * u * w * sign
            if i == 0 and level[0]: q = even(q[::-1], -u[0], z[0].imag)[::-1]
            if i == len(whole) - 1 and level[1]: q = even(q, u[-1], z[-1].imag)
            go = np.gradient(q); go /= np.abs(go)
            for k in (0, -1):
                if s.V == s.B or abs(np.sin(2 * a[k])) < 1e-6: go[k] = u[k]
            lines.append((q, go))
        for (_, a), (_, b) in zip(lines, lines[1:]): m = a[-1] + b[0]; a[-1] = b[0] = m / abs(m)
        ends.append([cubic(q[lo:hi + 1], go[lo], go[hi]) for q, go in lines for n in [(len(q) - 1) // cuts] for c in range(cuts) for lo, hi in [(c * n, (c + 1) * n if c < cuts - 1 else len(q) - 1)]])
    left, right = ends; back = [c[::-1] for c in right[::-1]]; s.put(left + [[left[-1][-1], back[0][0]]] + back + [[back[-1][-1], left[0][0]]])
    return whole
