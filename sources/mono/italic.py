from math import hypot
from .shared import DRAWN_IN
from .strokes import CAP, DEEP, ELBOW, LOW, PARTS as part, TALL

UPRIGHT = set(map(chr, range(0x2190, 0x2200))) | set(map(chr, (*range(0x2500, 0x2600), *range(0x2300, 0x2430), *range(0x2600, 0x27c0), *range(0x2800, 0x2900), *range(0xe0a0, 0xe0c0)))) | set('∀∃∅∈∉∋∘∝∠∥∧∨∩∪∴∵⊂⊃⊆⊇⊥')
def leans(c): return c not in UPRIGHT

def f_(s, z):
    x, e, h = 296, z(*ELBOW), TALL - s.B / 2; y = DEEP + 12 + s.B / 2
    s.run([(z(96, 86), y, 0), (x - e, y, 0), (x, y + e, 90), (x, h - e, 90), (x + e, h, 0), (z(520, 528), h, 0)]); part['cross'](s, x)
def i_(s, z): x = z(300, 302); s.box(z(70, 60), 0, z(530, 540), s.B); s.box(x - s.V / 2 - z(137, 126), LOW - s.B, x + s.V / 2, LOW); s.box(x - s.V / 2, 0, x + s.V / 2, LOW); s.square(x, TALL - s.dot / 2, s.dot)
def r_(s, z):
    x, m, arm = z(150, 132), 0, z(540, 552); m = x + s.V + z(172, 166); y = LOW - s.B - z(196, 180); s.box(x, 0, x + s.V, LOW); s.box(x - 64, LOW - s.B, x + 1, LOW); q = part['quarter']; back = lambda c: c[::-1]
    s.put([[(x, y), (x, y + 1)], q((x, y + 1), (m, LOW), s.round), [(m, LOW), (arm, LOW)], [(arm, LOW), (arm, LOW - s.B)], [(arm, LOW - s.B), (m, LOW - s.B)], back(q((x + s.V, y), (m, LOW - s.B), s.round)), [(x + s.V, y), (x, y)]])
def z_(s, z, c='z'):
    top, l, r = (LOW, z(80, 66), z(520, 534)) if c == 'z' else (CAP, z(56, 48), z(544, 552)); w, B = s.V, s.B
    a, b = DRAWN_IN if c == 'Z' else (0, 0); u, v = l + a, r - b
    for _ in range(8): dx = v - l - w; w = s.thick((0, 0), (dx, top - 2 * B)) * hypot(dx, top - 2 * B) / (top - 2 * B)
    s.poly([(l, 0), (l, B), (v - w, top - B), (u, top - B), (u, top), (v, top), (v, top - B), (l + w, B), (r, B), (r, 0)])
FORMS = dict(f=f_, i=i_, r=r_, z=z_, Z=lambda s, z: z_(s, z, 'Z'))
