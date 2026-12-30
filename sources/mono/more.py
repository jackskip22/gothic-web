from math import asin, atan, cos, hypot, pi, radians, sin, tan
from types import SimpleNamespace
from unicodedata import name, normalize
from .flow import flow
from .needs import needs
from .rules import EMPTY, characters
from .strokes import ELBOW, STEM, TALL, TILT
from .terminal import terminal
from .world import SAME

RISE, HIGH, HOOK = 180, 562, 393
SPOTS = {'i': 335, 'j': 398, 'J': 468, 'r': 330, 'R': 296, 'h': 142, 'l': 310, 'L': 178, 'D': 284, 'E': 312, 'T': 300, 'd': 300, 'ι': 286}
HOOKS = {'A': 528, 'a': 520, 'E': 474, 'e': 404, 'I': 420, 'i': 486, 'U': 350, 'u': 473}
LEANT = {'i': 306, 'r': 340}, {'i': 462}
ENDS = {'LEFT': 0, 'RIGHT': 1, 'UP': 2, 'DOWN': 3}

def more(t, w, draw, track):
    s, m, q, C, X, D, O, A = t.s, 300, t.q, 710, 530, -176, 14, 718
    V, B, v, dl, run, poly, path, box, st, ba, line, e = t.V, t.B, t.v, t.dl, t.run, t.poly, t.p, s.box, t.st, t.ba, t.line, t.e
    spots, hooks = (SPOTS | LEANT[0], HOOKS | LEANT[1]) if t.italic else (SPOTS, HOOKS); old = dict(e); out = {}; mix = lambda a, b: a + (b - a) * q

    def bent(f, spot, flip=False):
        n = len(s.P); f(); s.P[n:] = [[[spot(*p) for p in c][::-1 if flip else 1] for c in (k[::-1] if flip else k)] for k in s.P[n:]]
    def moved(f, dx=0, dy=0): bent(f, lambda x, y: (x + dx, y + dy))
    def over_end(f, spot): s.up *= -1; bent(f, spot); s.up *= -1
    def turned(f, dy): over_end(f, lambda x, y: (600 - x, dy - y))
    def mirrored(f): bent(f, lambda x, y: (600 - x, y), True)
    def spun(f, angle, x0=300, y0=312): c, d = cos(radians(angle)), sin(radians(angle)); bent(f, lambda x, y: (x0 + (x - x0) * c - (y - y0) * d, y0 + (x - x0) * d + (y - y0) * c))
    def penned(f, a, b=None): keep = s.V, s.B; s.V, s.B = a, b or a; f(); s.V, s.B = keep
    def little(ch, x, y, k, light=540, heavy=760, ky=None): s.P += [[[(x + a * k, y + b * (ky or k)) for a, b in c] for c in p] for p in draw(ch, mix(light, heavy))]
    def gem(x, y, r): s.gem(x, y, r) if s.plain else s.square(x, y, r)
    def both(*fs): return lambda: [f() for f in fs]
    def bar(y, a, b, f=1): box(a, y - B * f / 2, b, y + B * f / 2)
    def post(x, a, b, f=1): box(x - V * f / 2, a, x + V * f / 2, b)
    def upright(a, b, f=1): box(m - B * f / 2, a, m + B * f / 2, b)
    def flat(x0, y0, x1, y1, f=1): line(x0, y0, x1, y1, (('y', y0), ('y', y1)), f)

    top, low, full = 726 + 8 * q, 592, V
    def acute(x, dy=0, f=.9): flat(x - 34, low + dy, x + 46, top + dy, f)
    def grave(x, dy=0): flat(x - 46, top + dy, x + 34, low + dy, .9)
    def roof(x, dy=0, down=False):
        W, z, k = mix(136, 156), mix(94, 134), mix(46, 64); H = top - low; inner = (W - z) * H / (W - k); y = (lambda a: top - a) if down else (lambda a: low + a)
        poly([(x + a, y(b) + dy) for a, b in ((-W, 0), (-W + z, 0), (0, inner), (W - z, 0), (W, 0), (k, H), (-k, H))])
    def wave(x, dy=0): run([(x - 122, 610 + dy, 90), (x - 58, 690 + dy, 0), (x + 58, 632 + dy, 0), (x + 122, 712 + dy, 90)], f=mix(.8, .78))
    def twins(x, dy=0):
        for a in (-1, 1): gem(x + a * mix(92, 108), 660 + dy, mix(62, 86)) if s.plain else s.square(x + a * mix(100, 126), TALL + dy - s.dot / 2, s.dot)
    def dot(x, dy=0): gem(x, 664 + dy, mix(68, 92)) if s.plain else s.square(x, TALL + dy - s.dot / 2, s.dot)
    def level(x, dy=0): bar(658 + dy, x - 130, x + 130, .86)
    def cup(x, dy=0): r = mix(108, 112); run([(x - r, top + dy, -90), (x - r, top - 34 + dy, -90), (x, low + B * .43 + dy, 0), (x + r, top - 34 + dy, 90), (x + r, top + dy, 90)], f=.86)
    def halo(x, dy=0): around(x - mix(94, 106), x + mix(94, 106), 578 + dy, mix(760, 778) + dy, mix(.66, .54))
    def pair(x, dy=0):
        for a in (-1, 1): flat(x + a * mix(72, 84) - 20, low + dy, x + a * mix(72, 84) + 46, top + dy, mix(.84, .88))
    def tail(x, neck=.74): w, f = V * neck / 2, mix(.74, .66); box(x - w, -104, x + w, 8); flow(s, [(x - w, -90, 0), (x + mix(74, 82), None, -90), (None, -206, 180), (x - mix(96, 106), mix(-158, -154), 101)], (0, 1), f=f)
    def hook(x): run([(x, 12, -130), (x - 66, -116, -90), (x - 4, -210 + B * .4, 0), (x + 66, -210 + B * .4, 0)], f=.8)
    def under(x): bent(old[','], lambda a, b: (x + (a - 300) * .72, -76 + (b - full) * .62))
    def over(x): over_end(old[','], lambda a, b: (x - (a - 300) * .72, 604 - (b - full) * .62))
    def side(x, lo): flat(x - 14, lo, x + 24, A, .76)
    MARKS = {'\u0300': grave, '\u0301': acute, '\u0302': roof, '\u0303': wave, '\u0304': level, '\u0306': cup, '\u0307': dot, '\u0308': twins, '\u030a': halo, '\u030b': pair, '\u030c': lambda x, dy=0: roof(x, dy, True)}
    def marked(base, mark):
        base = SAME.get(base, base)
        x = spots.get(base, 300); high = base.isupper() or base in 'hl'; body = old[base] if mark == '\u0328' else {'i': out['ı'], 'j': dotless}.get(base, old[base])
        if mark == '\u030c' and base in 'dlLt':
            moved(body, *{'d': (-34,), 'l': (-24,), 'L': (0,), 't': (-20,)}[base]); side({'d': 556, 'l': 466, 'L': 420, 't': 440}[base], 566 if base != 't' else 620)
        elif mark == '\u0327': body(); tail(300, 1 if base == 'T' else .74) if base in 'CcSsTt' else over(296) if base == 'g' else under(300 if base not in 'l' else 308)
        elif mark == '\u0326': body(); under(300)
        elif mark == '\u0328': body(); hook(hooks[base])
        else: body(); MARKS[mark](x, RISE + (TALL - C) * (base in 'hl') if high else 0)

    def stressed(base, push):
        n = len(s.P); old[base](); s.P[n:] = [[[(x + push * max(0, min(1, (450 - x) / 290)), y) for x, y in c] for c in k] for k in s.P[n:]]; flat(mix(38, 44), 580, mix(92, 98), 726, mix(.9, .84))
    def both_marks(x): [s.square(x + a * mix(146, 172), TALL - s.dot / 2, s.dot) if not s.plain else gem(x + a * mix(146, 172), 660, mix(62, 86)) for a in (-1, 1)]; flat(x - 27, low + 10, x + 27, top + 20, mix(.9, .78))
    def edges(L, R, lo, hi, f=1): return L + s.V * f / 2, R - s.V * f / 2, lo + s.B * f / 2, hi - s.B * f / 2
    def around(L, R, lo, hi, f=1, **how): l, r, b, u = edges(L, R, lo, hi, f); track(s, [(l, b), (l, u), (r, u), (r, b)], True, f=f, **how)
    def lane(points, f=1, hook=(None, None), **how): track(s, points, hook=hook, f=f, **how)

    def opening(x, h, tx, ty, way=90, steep=68):
        rx, far = abs(x - tx), abs(ty - h); rise = lambda ry: ry * (1 - sin(atan(ry / rx / tan(radians(steep))))); lo, hi = far, 3 * far
        for _ in range(40): ry = (lo + hi) / 2; lo, hi = (ry, hi) if rise(ry) < far else (lo, ry)
        return (x, ty + (ry if h > ty else -ry), way), ('r', h)

    dotless = lambda: (old['j'](), s.P.pop())
    out['ȷ'] = dotless
    out['ı'] = lambda: (old['i'](), s.P.pop())

    def eye(L, R, f):
        l, r, b, u = edges(L, R, -O, X + O, f); h = s.B * f / 2; flow(s, [(r, 268 - h, 90), (r, 294, 90), (None, u, 180), (l, 300, -90), (l, 230, -90), (None, b, 0), (r - 2, 130, 79)], (0, 1), f); box(l, 268 - h, r + s.V * f / 2, 268 + h)
    def ash():
        f = mix(.84, .78); g = V * f / 2; l, r, b, u = edges(12, m + g, -O, X + O, f); flow(s, [(l + mix(10, 8), mix(384, 368), 79), (None, u, 0), (m, 360, -90), (m, 130, -90)], (1, 0), f)
        flow(s, [(m, 302, 180), (150, 300, 180), (l, None, -90), (None, b, 0), (m, 160, 90)], f=f); eye(m - g, 590, f)
    def ethel(): f = mix(.84, .78); around(10, m + V * f / 2, -O, X + O, f); eye(m - V * f / 2, 590, f)
    def Ash(): f = mix(.94, .93); x = 330; z = t.wide(14, 0, 290, C, f); poly([(8, 0), (8 + z, 0), (x, C), (x - z, C)]); post(x, 0, C, f); bar(212, 130, x, f); [bar(y, a, b, f) for y, a, b in ((C - B * f / 2, x - z, 586), (t.M, x, 552), (B * f / 2, x, 586))]
    def Ethel(): f = mix(.94, .82); h = .94; x = 336; l, r, b, u = edges(16, x, 0, C, f); lane([(x, u), (l, u), (l, b), (x, b)], f); post(x + V * (h - f) / 2, 0, C, h); [bar(y, x, b, h) for y, b in ((C - B * h / 2, 588), (t.M, 556), (B * h / 2, 588))]
    def sharp():
        l, r, b, u = edges(74, 552, 0, C + 6); lane([(l, 0), (l, u), (r - 56, u), (r - 56, 392), (270, 392)]); lane([(270, 392), (r, 392), (r, b), (252, b)])
    def cap_sharp():
        l, r, b, u = edges(64, 556, 0, C); lane([(l, 0), (l, u), (r - 60, u), (r - 60, 384), (264, 384)]); lane([(264, 384), (r, 384), (r, b), (236, b)])
    def eth(): around(48, 552, -O, 500); run([(552 - v, 250, 90), (404, 566, 128), (206, C - B / 2 + 6, 158)]); line(196, 556, 470, 676, f=.7)
    def eng(ch, x): x -= V / 2; y = D + B / 2; old[ch](); run([(x, 40, -90), (x, y + 120, -90), (x - 120, y, 180), (x - 210, y, 180)])
    def cent(): moved(old['c'], 0, 90); upright(-4, 130); upright(580, 714)
    def pound(): l, r, b, u = edges(146, 552, 0, C + 16); flow(s, [(r - 6, 550, 101), (None, u, 180), (l, 500, -90), (l, 40, -90)], (1, 0)); ba(B / 2, 56, 550); ba(330, 56, 440)
    def coin():
        r = mix(150, 158); around(m - r, m + r, 378 - r, 378 + r, .86)
        for a in (45, 135, 225, 315): c, d = cos(radians(a)), sin(radians(a)); line(m + c * (r - 30), 378 + d * (r - 30), m + c * 316, 378 + d * 316, f=.86)
    def pilcrow():
        x, y, z = 500, C, 306; a = 306; k = .5523; L, M = 62, (y + z) / 2; r = (y - z) / 2; g = L + r
        s.put([[(a, y), (g, y)], [(g, y), (g - (g - L) * k, y), (L, M + r * k), (L, M)], [(L, M), (L, M - r * k), (g - (g - L) * k, z), (g, z)], [(g, z), (a, z)], [(a, z), (a, y)]])
        post(a, 0, C, mix(.8, .76)); post(x, 0, C, mix(.8, .76)); bar(C - B * .4, a, x, .8)
    def sup(ch, x=132): return lambda: little(ch, x, 323, .56, 540, 850)
    def angle(x, a, b, d=1, f=.9): path([(x + d * a, 276 + b), (x, 276), (x + d * a, 276 - b)], f=f)
    def quote(d): n = d * (dl + 12); return n
    def raised(x): d = 237 * TILT / 2; poly([(m + x + d - v, TALL), (m + x + d + v, TALL), (m + x - d + v, TALL - 237), (m + x - d - v, TALL - 237)])
    def lifted(x): mirrored(lambda: raised(-x))
    def sealed(ch):
        w = V * mix(.66, .52); circle = lambda R, hole=False: s.put([[(m + R * a, 355 + R * b), (m + R * (a - .5523 * b), 355 + R * (b + .5523 * a)), (m + R * (.5523 * a - b), 355 + R * (.5523 * b + a)), (m - R * b, 355 + R * a)] for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))], hole)
        circle(278); circle(278 - w, True)
        if ch == 'C':
            r, cut = 139, mix(54, 60); q = lambda R: [(m + (R * R - cut * cut) ** .5, 355 + cut)] + [(m + R * cos(a), 355 + R * sin(a)) for a in [asin(cut / R) + (2 * pi - 2 * asin(cut / R)) * k / 48 for k in range(1, 48)]] + [(m + (R * R - cut * cut) ** .5, 355 - cut)]
            poly(q(r) + q(r - w)[::-1])
        else: little(ch, m - 300 * .39 + (8 if ch == 'P' else -8), 355 - 355 * .39, .39, 690, 900)
    def fraction(a, b): return lambda: (little(a, -6, 384, .46, 600, 860), little(b, 330, 0, .46, 600, 860), flat(92, 0, 508, C, mix(.62, .64)))
    def thousand():
        f = mix(.7, .57); around(6, 204, 392, C + 6, f); around(196, 394, -6, 318, f); around(398, 596, -6, 318, f); flat(70, 0, 386, C, mix(.74, .68))
    def shekel():
        k = mix(.92, .76); a = 24 + V * k / 2; f = lambda: lane([(a, 0), (a, C - B * k / 2), (386, C - B * k / 2), (386, 200)], k); f(); turned(f, C)
    def euro(): moved(old['C'], 34); bar(424, 20, 440, .9); bar(286, 20, 420, .9)
    def peso(): old['P'](); bar(574, 18, 582, .72); bar(436, 18, 582, .72)
    def hryvnia(): mirrored(old['S']); bar(430, 24, 576, .8); bar(278, 24, 576, .8)
    def rupee(): f = mix(1, .8); g = C - B * f / 2; lane([(56, g), (440 - v * .2, g), (440 - v * .2, 346), (56, 346)], f); bar(g, 200, 548, f); bar(mix(528, 522), 56, 548, f); flat(196, 346, 456, 0)
    def ruble(): old['P'](); ba(290, 22, 130); ba(148, 22, 400)
    def number(): little('N', 0, 0, .58, 440, 780, 1); around(366, 592, 302, 640, mix(.72, .7)); bar(196, 370, 588, .8)
    def mark(): f = mix(.72, .74); bar(C - B * f / 2, 8, 256, f); post(132, 360, C, mix(.7, .72)); little('M', 262, 360, .54, 580, 780, .493)

    even = lambda f, k=1: lambda: penned(f, mix(80, 118) * k)
    def head(x, y, d=1, r=212): k = s.V * .7072; path([(x - d * (r + k), y + r), (x - d * k, y), (x - d * (r + k), y - r)])
    def right(): box(22, 312 - s.V / 2, 594 - s.V / 2, 312 + s.V / 2); head(596, 312)
    def two(): box(s.V / 2 + 2, 312 - s.V / 2, 598 - s.V / 2, 312 + s.V / 2); head(600, 312, 1, 160); head(0, 312, -1, 160)
    def tall(): box(s.V / 2 - 96, 312 - s.V / 2, 696 - s.V / 2, 312 + s.V / 2); head(698, 312, 1, 170); head(-98, 312, -1, 170)
    def ripple(): run([(30, 268, 58), (112, 356, 0), (206, 312, -45), (290, 268, 0), (380, 312, 0), (590 - s.V / 2, 312, 0)]); head(592, 312, 1, 150)
    def back(): run([(14 + s.V / 2, 256, 0), (440, 256, 0), (580 - s.V / 2, 400, 90), (440, 544, 180), (260, 544, 180)]); head(12, 256, -1, 146)
    def corner(x, y0, y1): path([(x, y0), (x, y1), (14 + s.V / 2, y1)]); head(12, y1, -1, 170)
    def fall(): path([(14, C - 80), (412, C - 80), (412, 2 + s.V / 2)]); bent(lambda: head(700, 312, 1, 170), lambda x, y: (412 + y - 312, 700 - x))
    def stop(): box(566 - s.V / 2, 122, 566 + s.V / 2, 502); tip = 566 - s.V / 2 - 16; box(30, 312 - s.V / 2, tip - 2 - s.V / 2, 312 + s.V / 2); head(tip, 312, 1, 166)
    def shift(): g = s.V / 2; path([(196, g), (196, 330), (24 + g * 2.4, 330), (300, C - g * 1.42), (576 - g * 2.4, 330), (404, 330), (404, g)], True)
    def delta():
        g = mix(1, 1.12); k, B = V * g * hypot(290, C) / C, t.B * g; slope = C / 290; poly([(10, 0), (m, C), (590, 0)])
        t.s.poly_hole([(10 + k + B / slope, B), (m, C - k * slope), (590 - k - B / slope, B)])
    def total(): path([(536, C - B / 2), (74 + V * .6, C - B / 2), (330, 355), (74 + V * .6, B / 2), (536, B / 2)])
    def root(): f = 1; ba(330 - B / 2, 14, 142); flat(128, 330, 228, -150, f); flat(228, -150, 386, C, f); ba(C - B / 2, 386, 592)
    def partial(): mirrored(old['6'])
    def endless(): f = mix(.92, .83); around(10, m + V * f / 2, 112, 432, f); around(m - V * f / 2, 590, 112, 432, f)
    def integral(): g = B / 2; run([(510, C + 4 - g, 180), (430, C + 4 - g, 180), (m, 580, -90), (m, -20, -90), (170, -146 + g, 180), (90, -146 + g, 180)])
    def swell(y): return lambda: moved(old['~'], 0, y)
    def compare(d):
        x, y, h, g = (lambda a: a if d > 0 else 600 - a), 346, mix(46, 64), mix(84, 122); poly([(x(528), y - 200), (x(72), y - h), (x(72), y + h), (x(528), y + 200), (x(528), y + 200 - g), (x(72 + mix(64, 70)), y), (x(528), y - 200 + g)]); ba(4 + B / 2, 72, 528)
    def disk(f=1):
        x, y, a, b, k = 300, 355, 280, 280, .5523
        s.put([[(x, y + b), (x + a * k, y + b), (x + a, y + b * k), (x + a, y)], [(x + a, y), (x + a, y - b * k), (x + a * k, y - b), (x, y - b)], [(x, y - b), (x - a * k, y - b), (x - a, y - b * k), (x - a, y)], [(x - a, y), (x - a, y + b * k), (x - a * k, y + b), (x, y + b)]])
    def ghost():
        for i in range(12): gem(300 + 262 * cos(radians(30 * i)), 358 + 262 * sin(radians(30 * i)), mix(36, 40))
    def triangle(points): path(points, True)

    out |= {
    '¡': lambda: turned(old['!'], 548), '¿': lambda: turned(old['?'], 548), '¢': cent, '£': pound, '¤': coin, '¥': both(old['Y'], lambda: bar(270, 84, 516, .8), lambda: bar(136, 84, 516, .8)), '¦': lambda: (upright(-110, 250), upright(390, 750)),
    '¨': lambda: twins(m), '©': lambda: sealed('C'), 'ª': lambda: little('a', 118, 384, .62, 480, 760), '«': lambda: (angle(56, 196, 200), angle(300, 196, 200)), '»': lambda: mirrored(out['«']),
    '¬': lambda: (ba(316 - B / 2, 84, 516), box(516 - B, 70, 516, 316)), '®': lambda: sealed('R'), '¯': lambda: level(m), '°': lambda: around(m - 156, m + 156, 414, 726, mix(.84, .89)), '±': lambda: (ba(338, 84, 516), upright(130, 546), ba(B / 2, 84, 516)),
    '²': sup('2'), '³': sup('3'), '¹': sup('1'), '´': lambda: acute(m), 'µ': lambda: (old['u'](), box(mix(*STEM), D, mix(*STEM) + V, 260)), '¶': pilcrow, '·': lambda: s.spark(m, 304), '¸': lambda: tail(m), 'º': lambda: little('o', 114, 384, .62, 480, 760),
    '¼': fraction('1', '4'), '½': fraction('1', '2'), '¾': fraction('3', '4'), 'Æ': Ash, 'æ': ash, 'Œ': Ethel, 'œ': ethel, 'Ð': lambda: (old['D'](), ba(362, 10, 322)), 'ð': eth, '×': lambda: (line(120, 120, 480, 480), line(120, 480, 480, 120)), '÷': lambda: (ba(300, 86, 514), s.spark(m, 488), s.spark(m, 112)),
    'Ø': lambda: (old['O'](), flat(74, -34, 526, C + 34, .7)), 'ø': lambda: (old['o'](), flat(76, -34, 524, X + 34, .7)), 'Þ': lambda: (box(mix(84, 70), 0, mix(84, 70) + V, C), moved(lambda: (old['P'](), s.P.pop(-2)), 0, -141)), 'þ': lambda: (old['p'](), box(mix(72, 60), X - 20, mix(72, 60) + V, C)), 'ß': sharp,
    'đ': lambda: (old['d'](), bar(604, 268, 590, .84)), 'Ħ': lambda: (old['H'](), bar(544, 6, 594, .84)), 'ħ': lambda: (old['h'](), bar(604, 14, 336, .84)), 'Ł': lambda: (old['L'](), line(34, 256, 352, 436, f=.86)), 'ł': lambda: (old['l'](), line(172, 292, 460, 455, f=.86)), 'Ŋ': lambda: eng('N', 600 - mix(64, 52)), 'ŋ': lambda: eng('n', 600 - mix(*STEM)),
    'Ŧ': lambda: (old['T'](), bar(330, 116, 484, .86)), 'ŧ': lambda: (old['t'](), bar(268, 74, 450, .86)), '–': lambda: ba(300, 60, 540), '—': lambda: ba(300, 0, 600), '‘': lambda: lifted(0), '’': lambda: raised(0), '‚': old[','], '“': lambda: (lifted(-dl - 14), lifted(dl + 14)), '”': lambda: (raised(-dl - 14), raised(dl + 14)), '„': lambda: (moved(old[','], -dl - 14), moved(old[','], dl + 14)),
    '†': lambda: (st(m, 0, TALL), ba(X - B / 2, m - TALL + X - B / 2, m + TALL - X + B / 2)), '‡': lambda: (st(m, 0, C), ba(520, 98, 502), ba(190, 98, 502)), '•': lambda: gem(m, 310, mix(132, 168)) if s.plain else s.square(m, 310, mix(203, 243), True), '…': lambda: [s.square(x, v * s.more) if s.plain else s.square(300 + x * 198, s.dot / 2 - 5, s.dot) for x in ((104, 300, 496) if s.plain else (-1, 0, 1))], '‰': thousand, '′': lambda: flat(264, 470, 344, C + 22, mix(1, 1.06)), '″': lambda: (flat(mix(176, 162), 470, mix(246, 232), C + 22), flat(mix(344, 358), 470, mix(414, 428), C + 22)),
    '‹': lambda: angle(188, 214, 200), '›': lambda: mirrored(out['‹']), '⁄': lambda: flat(74, 0, 526, C), '₪': shekel, '€': euro, '₱': peso, '₴': hryvnia, '₹': rupee, '₽': ruble, 'ℇ': lambda: mirrored(old['3']), '№': number, '℗': lambda: sealed('P'), '™': mark,
    '→': even(right), '←': lambda: mirrored(even(right)), '↑': lambda: spun(even(right), 90, 300, 334), '↓': lambda: spun(even(right), -90, 300, 334), '↔': even(two), '↕': lambda: spun(even(tall), 90, 300, 334), '↗': lambda: spun(even(right), 45, 300, 334), '↖': lambda: spun(even(right), 135, 300, 334), '↘': lambda: spun(even(right), -45, 300, 334), '↙': lambda: spun(even(right), -135, 300, 334),
    '↝': even(ripple, mix(1, .84)), '↩': even(back), '↪': lambda: mirrored(even(back)), '↰': even(lambda: corner(530, 0, 420)), '↱': lambda: mirrored(even(lambda: corner(530, 0, 420))), '↳': lambda: mirrored(even(lambda: corner(530, C, 280))), '↵': even(lambda: corner(530, C, 280)), '↴': even(fall), '⇥': even(stop), '⇤': lambda: mirrored(even(stop)), '⇧': lambda: penned(shift, mix(72, 94)),
    '∂': partial, '∆': delta, '∏': lambda: (ba(C - B / 2, 24, 576), st(150, -150, C), st(450, -150, C)), '∑': total, '−': lambda: ba(300, 86, 514), '√': root, '∞': endless, '∫': integral, '∶': lambda: (gem(m, 100 + dl, dl), gem(m, 608 - dl, dl)) if s.plain else (s.square(m, 100 + s.dot / 2, s.dot), s.square(m, 608 - s.dot / 2, s.dot)), '≈': lambda: (swell(100)(), swell(-100)()), '≠': lambda: (old['='](), flat(176, 60, 424, 564, .8)), '≤': lambda: compare(1), '≥': lambda: compare(-1),
    '▲': lambda: poly([(14, 0), (300, 495), (586, 0)]), '▼': lambda: poly([(14, C), (586, C), (300, 215)]), '▶': lambda: poly([(54, 72), (54, 644), (549, 358)]), '◀': lambda: poly([(546, 72), (51, 358), (546, 644)]), '●': disk, '◌': ghost, '○': lambda: penned(lambda: around(15, 585, 79, 635, k=.5523, rx=290, ry=290), mix(64, 82)),
    '△': lambda: penned(lambda: triangle([(63, 130), (300, 540), (537, 130)]), mix(64, 82)), '▽': lambda: penned(lambda: triangle([(63, 588), (537, 588), (300, 178)]), mix(64, 82)), '▷': lambda: penned(lambda: triangle([(80, 121), (80, 595), (490, 358)]), mix(64, 82)), '◁': lambda: penned(lambda: triangle([(520, 121), (110, 358), (520, 595)]), mix(64, 82)), '◊': lambda: triangle([(118 - 8 * q, 322), (300, 592), (482 + 8 * q, 322), (300, 52)]),
    }
    out |= {'ẞ': cap_sharp, 'ˆ': lambda: roof(m), 'ˇ': lambda: roof(m, 0, True), '˘': lambda: cup(m), '˙': lambda: dot(m), '˚': lambda: halo(m), '˛': lambda: hook(m), '˜': lambda: wave(m), '˝': lambda: pair(m)}
    out['Đ'] = out['Ð']; out |= needs(SimpleNamespace(**locals(), ELBOW=ELBOW))
    out |= {a: lambda b=b, d=d: stressed(b, d) for a, b, d in zip('ΆΈΉΊΌΎΏ', 'AEHIOYΩ', (0, 74, 100, 72, 92, 84, 92))} | {'ΐ': lambda: (old['ι'](), both_marks(spots['ι'])), 'ΰ': lambda: (old['υ'](), both_marks(m)), '΅': lambda: both_marks(m)}
    out |= {c: (lambda c=c: cells(c, s, box, run, poly, penned, mix)) for c in map(chr, range(0x2500, 0x25a0))} | terminal(s.put, q, s.dot)
    for code in characters():
        ch = chr(code); parts = normalize('NFD', ch)
        if len(parts) == 2 and ch not in out and code not in EMPTY: out[ch] = lambda a=parts[0], b=parts[1]: marked(a, b)
    out |= {c: (lambda f=f: f(-300)) for c, f in (MARKS | {'\u0326': under, '\u0327': tail, '\u0328': hook, '\u0331': lambda x: level(x, -786)}).items()}
    return out

def cells(ch, s, box, run, poly, penned, mix):
    words = name(ch); x, y, t = 300, 310, mix(80, 114); near, far, foot, head = -5, 605, -345, 965; lo, hi = -340, 960
    code = ord(ch)
    if code >= 0x2580: return blocks(code, box, s.poly_hole, lo, hi)
    words = words.replace('BOX DRAWINGS ', '')
    if 'DASH' in words:
        n = {'DOUBLE': 2, 'TRIPLE': 3, 'QUADRUPLE': 4}[words.split()[1]]; g = t if 'LIGHT' in words else 2 * t; across = 'HORIZONTAL' in words
        a, whole, gap = (0, 600, {2: 150, 3: 66, 4: 38}[n]) if across else (lo, 1300, {2: 400, 3: 234, 4: 175}[n]); step = whole / n
        for i in range(n):
            p, r = a + i * step + gap / 2, a + (i + 1) * step - gap / 2
            box(p, y - g / 2, r, y + g / 2) if across else box(x - g / 2, p, x + g / 2, r)
        return
    if 'ARC' in words:
        r = 250; a, b = (1 if 'RIGHT' in words else -1), (1 if 'UP' in words else -1); end = far if a > 0 else near; tip = head if b > 0 else foot
        return penned(lambda: run([(x, tip, -90 * b), (x, y + b * r, -90 * b), (x + a * r, y, 0 if a > 0 else 180), (end, y, 0 if a > 0 else 180)]), t)
    if 'DIAGONAL' in words:
        k = t * hypot(600, 1300) / 1300 / 2; up = lambda: poly([(-k, lo), (-k, lo), (k, lo), (600 + k, hi), (600 - k, hi)]); down = lambda: poly([(600 - k, lo), (600 - k, lo), (600 + k, lo), (k, hi), (-k, hi)])
        if 'CROSS' in words or 'UPPER RIGHT' in words: up()
        if 'CROSS' in words or 'UPPER LEFT' in words: down()
        return
    arms = [0] * 4; halves = [part.split() for part in words.split(' AND ')]; size = {'LIGHT': 1, 'SINGLE': 1, 'HEAVY': 2, 'DOUBLE': 3}
    given = [next((size[w] for w in part if w in size), 0) for part in halves]
    for part, own in zip(halves, given):
        for w in part:
            for d in {'HORIZONTAL': (0, 1), 'VERTICAL': (2, 3)}.get(w, (ENDS[w],) if w in ENDS else ()): arms[d] = own or max(given)
    for d, own in enumerate(arms):
        if not own: continue
        flat = d < 2; sign = 1 if d in (1, 2) else -1; back = arms[d ^ 1]; plus, minus = (arms[2], arms[3]) if flat else (arms[1], arms[0])
        def bar(offset, start, wide):
            a, b = sorted((sign * start, (far - x if d == 1 else near - x if d == 0 else head - y if d == 2 else foot - y)))
            box(x + a, y + offset - wide / 2, x + b, y + offset + wide / 2) if flat else box(x + offset - wide / 2, y + a, x + offset + wide / 2, y + b)
        if own < 3:
            wide = own * t
            if 3 in (plus, minus): start = -2 if back else (t / 2 if plus and minus else -1.5 * t)
            elif plus or minus: start = -max(plus, minus) * t / 2
            else: start = -2 if back else -wide / 2
            bar(0, start, wide)
        else:
            for side, here, there in ((1, plus, minus), (-1, minus, plus)):
                if here == 3: start = t / 2
                elif here: start = -t / 2
                elif back: start = -2
                elif there == 3: start = -1.5 * t
                elif there: start = -t / 2
                else: start = 0
                bar(side * t, start, t)

def blocks(code, box, hole, lo, hi):
    tall = hi - lo; part = lambda n: lo + tall * n / 8
    if code == 0x2580: box(0, part(4), 600, hi)
    elif code <= 0x2588: box(0, lo, 600, part(code - 0x2580))
    elif code <= 0x258f: box(0, lo, 600 * (0x2590 - code) / 8, hi)
    elif code == 0x2590: box(300, lo, 600, hi)
    elif code <= 0x2593:
        spots, r = {0x2591: (((25, 25),), 20), 0x2592: (((25, 25), (75, 75)), 21), 0x2593: (((50, 50),), 22)}[code]
        if code == 0x2593: box(0, lo, 600, hi)
        for i in range(6):
            for j in range(13):
                for a, b in spots: x, y = i * 100 + a, lo + j * 100 + b; box(x - r, y - r, x + r, y + r) if code < 0x2593 else hole([(x - r, y - r), (x - r, y + r), (x + r, y + r), (x + r, y - r)])
    elif code == 0x2594: box(0, part(7), 600, hi)
    elif code == 0x2595: box(525, lo, 600, hi)
    else:
        for n, (a, b) in enumerate(((0, lo), (300, lo), (0, part(4)), (300, part(4)))):
            if {0x2596: 1, 0x2597: 2, 0x2598: 4, 0x2599: 7, 0x259a: 6, 0x259b: 13, 0x259c: 14, 0x259d: 8, 0x259e: 9, 0x259f: 11}[code] >> n & 1: box(a, b, a + 300, b + 650)
