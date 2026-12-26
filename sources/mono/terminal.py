from math import hypot, radians, tan

LOW, HIGH, LEAN, ROUND = -340, 960, tan(radians(22)), .5523

DOTS = (0, 3), (0, 2), (0, 1), (1, 3), (1, 2), (1, 1), (0, 0), (1, 0)
BRAILLE, PROMPT = range(0x2801, 0x2900), (0xe0a0, 0xe0a1, 0xe0a2, *range(0xe0b0, 0xe0c0))

def poly(*p): return [[a, b] for a, b in zip(p, p[1:] + p[:1])]
def slab(x, y, wide, tall, lean=0): d = tall / 2 * lean; return poly((x - wide / 2 - d, y - tall / 2), (x - wide / 2 + d, y + tall / 2), (x + wide / 2 + d, y + tall / 2), (x + wide / 2 - d, y - tall / 2))
def bar(a, b, thick): w = thick * hypot(b[0] - a[0], b[1] - a[1]) / abs(b[1] - a[1]) / 2; return poly((a[0] - w, a[1]), (b[0] - w, b[1]), (b[0] + w, b[1]), (a[0] + w, a[1]))
def mirrored(path): return [[(600 - x, y) for x, y in piece] for piece in path]

def braille(code, q):
    on = {DOTS[i] for i in range(8) if code >> i & 1}; wide, tall = 108 + 36 * q, 195 + 16 * q; out = []
    for column, x in enumerate((150, 450)):
        row = 0
        while row < 4:
            if (column, row) not in on: row += 1; continue
            last = row
            while (column, last + 1) in on: last += 1
            y, z = (LOW + 162.5 + 325 * r for r in (row, last)); out.append(slab(x, (y + z) / 2, wide, z - y + tall, LEAN if last == row else LEAN * .42)); row = last + 1
    return out

def spots(code, side): return [slab((150, 450)[c], LOW + 162.5 + 325 * r, side, side) for c, r in (DOTS[i] for i in range(8) if code >> i & 1)]
def loose(code): return f'dots.{code:04X}'

def half(l, r):
    m, h, w = (LOW + HIGH) / 2, (HIGH - LOW) / 2, (r - l) * ROUND
    return [[(l, LOW), (l, HIGH)], [(l, HIGH), (l + w, HIGH), (r, m + h * ROUND), (r, m)], [(r, m), (r, m - h * ROUND), (l + w, LOW), (l, LOW)]]

def rim(t):
    m, h, n = (LOW + HIGH) / 2, (HIGH - LOW) / 2, 600 - t; k = h - t
    return [[(0, LOW), (600 * ROUND, LOW), (600, m - h * ROUND), (600, m)], [(600, m), (600, m + h * ROUND), (600 * ROUND, HIGH), (0, HIGH)], [(0, HIGH), (0, HIGH - t)], [(0, HIGH - t), (n * ROUND, HIGH - t), (n, m + k * ROUND), (n, m)], [(n, m), (n, m - k * ROUND), (n * ROUND, LOW + t), (0, LOW + t)], [(0, LOW + t), (0, LOW)]]

def branch(V):
    x, y = 176, 430; return [slab(x, 310, V, 820), slab(x, -60, V * 1.9, V * 1.9), slab(x, 690, V * 1.9, V * 1.9), slab(y, 560, V * 1.9, V * 1.9), poly((y - V / 2, 560), (y + V / 2, 560), (y + V / 2, 330), (x + V / 2, 160), (x + V / 2, 160 + V * 1.25), (y - V / 2, 330 + V * .35))]

def numbers(V):
    return [slab(150, 520, V * .9, 400), slab(210, 320 + V * .4, V * .9 + 120, V * .8), slab(330, 120, V * .9, 400), slab(520, 120, V * .9, 400), poly((330 - V * .45, 320), (330 + V * .45, 320), (520 + V * .45, -80), (520 - V * .45, -80))]

def lock(V):
    o, i, y = 170, 170 - V, 500; a, b = o * 1.15, i * 1.05; k = ROUND
    arch = [[(300 - o, 320), (300 - o, y)], [(300 - o, y), (300 - o, y + a * k), (300 - o * k, y + a), (300, y + a)], [(300, y + a), (300 + o * k, y + a), (300 + o, y + a * k), (300 + o, y)], [(300 + o, y), (300 + o, 320)], [(300 + o, 320), (300 + i, 320)], [(300 + i, 320), (300 + i, y)],
        [(300 + i, y), (300 + i, y + b * k), (300 + i * k, y + b), (300, y + b)], [(300, y + b), (300 - i * k, y + b), (300 - i, y + b * k), (300 - i, y)], [(300 - i, y), (300 - i, 320)], [(300 - i, 320), (300 - o, 320)]]
    return [slab(300, 130, 440, 380), arch]

def prompt(code, q):
    t, V, m = 73 + 34 * q, 86 + 38 * q, (LOW + HIGH) / 2; u, up, down = t * 1.3, ((t / 2, LOW), (600 - t / 2, HIGH)), ((600 - t / 2, LOW), (t / 2, HIGH))
    point, thin = poly((-4, LOW), (-4, HIGH), (600, m)), poly((0, HIGH), (u, HIGH), (600, m), (u, LOW), (0, LOW), (600 - u, m))
    return {0xe0a0: lambda: branch(V), 0xe0a1: lambda: numbers(V), 0xe0a2: lambda: lock(V), 0xe0b0: lambda: [point], 0xe0b1: lambda: [thin], 0xe0b2: lambda: [mirrored(point)], 0xe0b3: lambda: [mirrored(thin)],
        0xe0b4: lambda: [half(-4, 600)], 0xe0b5: lambda: [rim(t)], 0xe0b6: lambda: [mirrored(half(-4, 600))], 0xe0b7: lambda: [mirrored(rim(t))], 0xe0b8: lambda: [poly((-4, LOW), (-4, HIGH), (604, LOW))], 0xe0b9: lambda: [bar(*down, t * .9)],
        0xe0ba: lambda: [poly((604, LOW), (604, HIGH), (-4, LOW))], 0xe0bb: lambda: [bar(*up, t * .9)], 0xe0bc: lambda: [poly((-4, HIGH), (604, HIGH), (-4, LOW))], 0xe0bd: lambda: [bar(*up, t * .9)], 0xe0be: lambda: [poly((-4, HIGH), (604, HIGH), (604, LOW))], 0xe0bf: lambda: [bar(*down, t * .9)]}[code]()

def terminal(put, q, side): return {loose(c): lambda c=c: [put(p) for p in spots(c, side)] for c in BRAILLE} | {chr(c): lambda c=c: [put(p) for p in braille(c, q)] for c in BRAILLE} | {chr(c): lambda c=c: [put(p) for p in prompt(c, q)] for c in PROMPT}
