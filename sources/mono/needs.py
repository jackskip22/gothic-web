from math import atan2, cos, degrees, hypot, radians, sin
from .strokes import turn

LETTERS = {'ᵃ': 'a', 'ᵈ': 'd', 'ᵉ': 'e', 'ʰ': 'h', 'ⁱ': 'i', 'ᵏ': 'k', 'ᵐ': 'm', 'ⁿ': 'n', 'ᵒ': 'o', 'ʳ': 'r', 'ˢ': 's', 'ᵗ': 't', 'ˣ': 'x'}
RAISED = dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾', '0123456789+−=()')) | LETTERS
SUNK = dict(zip('₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ᵢₖₘₙₓ', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁱᵏᵐⁿˣ'))
PARTED = {'⅓': '1/3', '⅔': '2/3', '⅕': '1/5', '⅖': '2/5', '⅗': '3/5', '⅘': '4/5', '⅙': '1/6', '⅚': '5/6', '⅐': '1/7', '⅛': '1/8', '⅜': '3/8', '⅝': '5/8', '⅞': '7/8', '⅑': '1/9', '⅒': '1/10', '⅟': '1/', '↉': '0/3'}
SINK = 443

def pen(V, B): mid = V * .7 + B * .3; return min(mid, 124 + max(0, mid - 124) * .3)

def needs(t):
    s, m, C, X, V, B, mix = t.s, 300, 710, 530, t.V, t.B, t.mix
    box, path, run, poly, old, out, penned, moved, mirrored, turned, little, flat = t.box, t.path, t.run, t.poly, t.old, t.out, t.penned, t.moved, t.mirrored, t.turned, t.little, t.flat
    P = pen(V, B); light = min(1, 105 / B)
    def bar(y, a, b, f=1): box(a, y - s.B * f / 2, b, y + s.B * f / 2)
    def post(x, a, b, f=1): box(x - s.V * f / 2, a, x + s.V * f / 2, b)
    def even(f, k=1): return lambda: penned(f, P * k)
    def bold(f, most=176): return lambda: penned(f, min(P * 1.55, most))
    def level(slope): return s.thick((0, 0), (slope, 1)) * hypot(slope, 1)
    def arcs(x, y, r, *spots, shut=False): run([(x + r * cos(radians(a)), y + r * sin(radians(a)), a + 90, .5523) for a in spots], shut=shut)
    def ring(x, y, r): arcs(x, y, r, 0, 90, 180, 270, shut=True)
    def dot(x, y): s.square(x, y, None if s.plain else s.dot)
    def frame(x, y, a, b=None): b = b or a; path([(x - a, y - b), (x - a, y + b), (x + a, y + b), (x + a, y - b)], True)
    def head(x, y, r, d=1): k = s.V * .7072; path([(x - d * (r + k), y + r), (x - d * k, y), (x - d * (r + k), y - r)])

    def tick(x, y, high):
        long, short = turn(2), turn(4); a, b = level(long), level(short); d = (a + b) / (long + short); low = max(high * .4, d + high * .16); c = b / (1 + short * short) ** .5; u = sin(radians(44)), cos(radians(44))
        left = x - low * short, y + low; poly([(x, y), left, (left[0] + c * u[1], left[1] + c * u[0]), (x - d * short + b, y + d), (x + high * long - a, y + high), (x + high * long, y + high)])
    def cross(x, y, high, slope): d, w = high * slope / 2, level(slope); [poly([(x - e - w / 2, y - high / 2), (x - e + w / 2, y - high / 2), (x + e + w / 2, y + high / 2), (x + e - w / 2, y + high / 2)]) for e in (d, -d)]
    def task(inside=None): return lambda: (even(lambda: frame(m, 318, 280 - s.V / 2))(), inside and penned(inside, min(P * .78, size * .2)))
    size = 560 - 2 * P

    def square(half, y=355): return lambda: box(m - half, y - half, m + half, y + half)
    def hollow(half, y=355, k=.9): return even(lambda: frame(m, y, half - s.V / 2), k)
    def gem(half): return lambda: poly([(m - half, 355), (m, 355 + half), (m + half, 355), (m, 355 - half)])
    def pale(half): return even(lambda: path([(m - half + s.V * .7072, 355), (m, 355 + half - s.V * .7072), (m + half - s.V * .7072, 355), (m, 355 - half + s.V * .7072)], True), .9)

    def hung(half, x=0, y=0): return [(m + x - half, 385 + y), (m + x, 385 + y + half), (m + x + half, 385 + y), (m + x, 385 + y - half)]
    def four(): [poly(hung(125, *p)) for p in ((0, 167), (167, 0), (0, -167), (-167, 0))]

    def command():
        r, g = 82, 92 + s.V * .1
        for f in (1, -1):
            for h in (1, -1): run([(m + f * x, 355 + h * y, atan(h * b, f * a), .5523) for x, y, a, b in ((g, 0, 0, 1), (g, g + r, 0, 1), (g + r, g + 2 * r, 1, 0), (g + 2 * r, g + r, 0, -1), (g + r, g, -1, 0), (0, g, -1, 0))])
    atan = lambda y, x: degrees(atan2(y, x))
    def option(): d = (560 - s.B) * turn(2); a = 218; path([(24, 610 - s.B / 2), (a, 610 - s.B / 2), (a + d, 50 + s.B / 2), (576, 50 + s.B / 2)]); bar(610 - s.B / 2, 372, 576)
    def control(): head_up(m, 610, 230)
    def head_up(x, y, r): k = s.V * .7072; path([(x - r, y - r - k), (x, y - k), (x + r, y - r - k)])
    def enter(): g = s.V / 2; path([(g * 2.4, 246), (250, 430), (250, 332), (392, 332), (392, C - g), (580 - g, C - g), (580 - g, 160), (250, 160), (250, 62)], True)
    def erase(): g = s.V / 2; path([(18 + g * 1.7, 355), (176, 605 - g), (588 - g, 605 - g), (588 - g, 105 + g), (176, 105 + g)], True); penned(lambda: cross(370, 355, 212, 1), min(s.V * .86, 62))
    def escape(): arcs(340, 300, 250 - s.V / 2, 168, 270, 360, 450, 462); g = s.V / 2; a, b = 24 + g, 672 - g; run([(a, b, -45), (340, 300 + (b - 300) - (340 - a), -45)]); path([(a + 200, b), (a, b), (a, b - 200)])
    def space(): path([(24 + s.V / 2, 90), (24 + s.V / 2, -100 + s.B / 2), (576 - s.V / 2, -100 + s.B / 2), (576 - s.V / 2, 90)])
    def lock(): g = s.V / 2; moved(lambda: path([(196, 186 + g), (196, 380), (24 + g * 2.4, 380), (300, C - g * 1.42), (576 - g * 2.4, 380), (404, 380), (404, 186 + g)], True)); box(196 - g, 0, 404 + g, s.B * 1.2)

    def lira():
        x, r = 200, 126; run([(x, C, -90), (x, B / 2 + r, -90), (x + r, B / 2, 0), (340, B / 2, 0), (552 - V / 2, 306, 90)])
        for y in (232, 384): run([(44, y, 22), (424, y + 380 * turn(2), 22)], cut=(('x', 44), ('x', 424)), f=.8)
    def crossed(ch, *lines, f=.9): return lambda: penned(lambda: (old[ch](), [line() for line in lines]), V * f, B * f)
    def through(y, a=8, b=592, f=.8): return lambda: bar(y, a, b, f)
    def bitcoin(): moved(old['B'], 0); [box(x - V * .42, a, x + V * .42, b) for x in (232, 366) for a, b in ((-92, 4), (C - 4, C + 92))]
    def tenge(): bar(C - B / 2, 56, 544); bar(C - B / 2 - B - 78, 56, 544); post(m, 0, C - B - 78)
    def lean(x, low, high, f): d = (high - low) * turn(1); s.slant(x - d, low, x + d, high, f)
    def estimated(): r = 272 - V / 2; arcs(m, 266, r, 0, 90, 180, 270, 318); bar(266 + B * .45, m - r, m + r, .9)

    def cup(shut=X + 30, low=-6): t.lane([(64 + V / 2, shut), (64 + V / 2, low + B / 2), (536 - V / 2, low + B / 2), (536 - V / 2, shut)])
    def open_(dy=0, k=1): t.lane([(530, 300 + dy + 250 * k - B / 2), (56 + V / 2, 300 + dy + 250 * k - B / 2), (56 + V / 2, 300 + dy - 250 * k + B / 2), (530, 300 + dy - 250 * k + B / 2)], ry=250 * k)
    def within(): open_(); bar(300, 100, 512, light)
    def outside(): within(); d = 760 * turn(2) / 2; s.slant(m + 10 - d, -80, m + 10 + d, 680, .8)
    def subset(): open_(70, .8); bar(B / 2 - 10, 56, 530)
    def nothing(): ring(m, 318, 262 - s.V / 2); d = 700 * turn(3) / 2; s.slant(m - d, -32, m + d, 668)
    def every(): turned(old['A'], C)
    def some(): mirrored(old['E'])
    def two(right=True, left=False):
        y, g, far = 312, 78, s.V * .7072
        if right: head(596, y, 205)
        if left: head(4, y, 205, -1)
        for e in (g, -g): bar(y + e, 4 + far + g if left else 24, 596 - far - g if right else 576)
    def fish(): run([(556, 452, 180), (360, 300, -135), (184, 150 + s.B * 0, 180), (44 + V / 2, 300, 90), (184, 450, 0), (360, 300, -45), (556, 148, 0)], f=.94)
    def corner(): h, k, w = 470, turn(4), level(turn(4)); a = 30; poly([(a, 0), (a + h * k, h), (a + h * k + w, h), (a + w + B * k, B), (a + h * k + w, B), (a + h * k + w, 0)])
    def wedge(up): k = turn(3); w = level(k); d = 540 * k; a, b = (0, 540) if up else (540, 0); s.slant(m - d + w * .04, a, m, b); s.slant(m + d - w * .04, a, m, b)
    def congruent(): moved(old['~'], 0, 176); bar(210, 86, 514); bar(38, 86, 514)
    def pie(): e = t.ELBOW[0]; bar(X - B / 2, 34, 566); post(186, 0, X); run([(396, X, -90), (396, B / 2 + e, -90), (396 + e, B / 2, 0), (560, B / 2, 0)])

    thin = .7
    def board(f): return lambda: penned(f, V * thin, B * thin)
    def stem_(x, g): post(x, 0, C); post(x + g, 0, C); bar(C - s.B / 2, x, x + g); bar(s.B / 2, x, x + g)
    G = 118
    def N(): w = s.V; stem_(40 + w / 2, G); a, b = 40 + G + w, 568 - w; post(568 - w / 2, 0, C); s.slant(a, C, b, 0)
    def R():
        w = s.V; x = 44 + w / 2; stem_(x, G); r, h = 552 - w / 2, 318; run([(x + G, C - s.B / 2, 0), (r - 196, C - s.B / 2, 0), (r, (C - s.B / 2 + h) / 2, -90, .62), (r - 196, h, 180), (x + G, h, 180)]); s.slant(r - 190, h, r + 8, 0)
    def Z():
        a, w = 40, s.V; g = s.V + 74
        for _ in range(8): d = 520 - w - g; w = level(d / C)
        bar(C - s.B / 2, a + 26, 560); bar(s.B / 2, a, 560); s.slant(a + w / 2, 0, a + w / 2 + d, C); s.slant(560 - w / 2 - d, 0, 560 - w / 2, C)
    def round_(shut):
        l, r, b, u = 34 + s.V / 2, 566 - s.V / 2, -8 + s.B / 2, C + 8 - s.B / 2; y, c = 355, m
        if shut: run([(c, u, 0), (r, y, -90), (c, b, 180), (l, y, 90)], shut=True)
        else: run([(r - 14, 540, 118), (c + 14, u, 180), (l, y, -90), (c + 14, b, 0), (r - 14, 170, 62)])
        x = l + G; post(x, 74, C - 74)
    def Q(): round_(True); d = 210 * turn(2); s.slant(m + 60, 180, m + 60 + d * 1.2, -72)

    tall = lambda ch, y=323: lambda: little(ch, 132, y, .56, 540, 850)
    def parted(a, b):
        if b == '10': return lambda: (little(a, -24, 384, .46, 600, 860), flat(56, 0, 420, C, mix(.62, .64)), little('1', 238, 0, .31, 740, 960, .42), little('0', 398, 0, .34, 740, 960, .42))
        return lambda: (little(a, -6, 384, .46, 600, 860), b and little(b, 330, 0, .46, 600, 860), flat(92, 0, 508, C, mix(.62, .64)))

    made = {c: tall(a) for c, a in RAISED.items() if c not in out} | {c: tall(RAISED[a], 323 - SINK) for c, a in SUNK.items()} | {c: parted(*v.split('/')) for c, v in PARTED.items()}
    return made | {
    '✓': even(lambda: tick(m + 4, 40, 580)), '✔': bold(lambda: tick(m + 4, 30, 600)), '✗': even(lambda: cross(m, 330, 540, turn(4))), '✘': bold(lambda: cross(m, 330, 520, turn(4))), '✕': even(lambda: cross(m, 300, 360, turn(4))), '✖': bold(lambda: cross(m, 300, 350, turn(4)), 136),
    '☐': task(), '☑': task(lambda: tick(m + 4, 318 - size * .37, size * .74)), '☒': task(lambda: cross(m, 318, size * .66, turn(4))),
    '■': square(250), '□': hollow(250), '▪': square(124, 310), '▫': hollow(124, 310, .8), '◆': gem(292), '◇': pale(292), '❖': four, '⬥': lambda: poly(hung(206)), '⬦': even(lambda: path(hung(224 - s.V * .7072), True), .9), '◦': even(lambda: ring(m, 310, 128 + max(0, P - 88) * .5 - s.V / 2), .8),
    '⌘': even(command, .72), '⌥': even(option), '⌃': even(control), '⏎': even(enter, .8), '⌫': even(erase, .8), '⌦': lambda: mirrored(even(erase, .8)), '⎋': even(escape, .86), '␣': even(space), '⇪': even(lock, .72),
    '₺': lira, '₩': crossed('W', through(452, f=.72), through(306, f=.72), f=.86), '₿': bitcoin, '₸': tenge, '₦': crossed('N', through(432), through(278)), '₵': lambda: (old['C'](), post(322, -84, C + 84, .72)), '₡': lambda: (old['C'](), lean(242, -84, C + 84, .66), lean(394, -84, C + 84, .66)), '₲': lambda: (old['G'](), post(300, -84, C + 84, .72)), '₭': crossed('K', through(328, 4, 596)), '₮': lambda: (old['T'](), *[run([(130, y, 22), (470, y + 340 * turn(2), 22)], cut=(('x', 130), ('x', 470)), f=.78) for y in (196, 336)]), '℮': estimated,
    '∈': within, '∉': outside, '∋': lambda: mirrored(within), '⊂': open_, '⊃': lambda: mirrored(open_), '⊆': subset, '⊇': lambda: mirrored(subset), '∪': cup, '∩': lambda: turned(cup, 554), '∅': even(nothing), '∀': every, '∃': some,
    '⇒': even(two, .82), '⇐': lambda: mirrored(even(two, .82)), '⇔': even(lambda: two(True, True), .82), '≡': lambda: [bar(y, 86, 514) for y in (124, 300, 476)], '≅': congruent, '∝': fish, '∓': lambda: turned(out['±'], 546), '∠': corner, '⊥': lambda: (post(m, 0, 590), bar(B / 2, 46, 554)), '∥': lambda: (post(238 - V / 2, 0, C), post(362 + V / 2, 0, C)), '∧': lambda: wedge(True), '∨': lambda: wedge(False), '∴': lambda: (dot(m, 520), dot(108, 130), dot(492, 130)), '∵': lambda: (dot(m, 130), dot(108, 520), dot(492, 520)), '∘': even(lambda: ring(m, 300, 112 + max(0, P - 88) * .5 - s.V / 2), .8),
    'ℕ': board(N), 'ℤ': board(Z), 'ℚ': board(Q), 'ℝ': board(R), 'ℂ': board(lambda: round_(False)),
    }
