from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union
from shapely.affinity import affine_transform
from math import hypot, cos, sin, tan, pi, radians

STEP = tan(radians(44.4))

INITIAL = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
VOWEL = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
FINAL = ['', *'ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ']
PAIR = {'ㄲ': 'ㄱㄱ', 'ㄸ': 'ㄷㄷ', 'ㅃ': 'ㅂㅂ', 'ㅆ': 'ㅅㅅ', 'ㅉ': 'ㅈㅈ', 'ㄳ': 'ㄱㅅ', 'ㄵ': 'ㄴㅈ', 'ㄶ': 'ㄴㅎ', 'ㄺ': 'ㄹㄱ', 'ㄻ': 'ㄹㅁ', 'ㄼ': 'ㄹㅂ', 'ㄽ': 'ㄹㅅ', 'ㄾ': 'ㄹㅌ', 'ㄿ': 'ㄹㅍ', 'ㅀ': 'ㄹㅎ', 'ㅄ': 'ㅂㅅ'}
MIX = {'ㅘ': 'ㅗㅏ', 'ㅙ': 'ㅗㅐ', 'ㅚ': 'ㅗㅣ', 'ㅝ': 'ㅜㅓ', 'ㅞ': 'ㅜㅔ', 'ㅟ': 'ㅜㅣ', 'ㅢ': 'ㅡㅣ'}
LIE = 'ㅗㅛㅜㅠㅡ'
TALL = {'ㄱ': (1, 1.25), 'ㄴ': (1, 1.25), 'ㄷ': (2, 1.15), 'ㄹ': (3, 2), 'ㅁ': (2, 1.15), 'ㅂ': (2, 1.7), 'ㅅ': (.6, 1.75), 'ㅇ': (2, 1.35), 'ㅈ': (1.5, 1.5), 'ㅊ': (1.7, 2.0), 'ㅋ': (2, 1.8), 'ㅌ': (3, 2), 'ㅍ': (2, 1.25), 'ㅎ': (3, 2.15)}
LAY = {'ㅗ': (1, .95), 'ㅛ': (1, .95), 'ㅜ': (1, 1.05), 'ㅠ': (1, 1.05), 'ㅡ': (1, .0)}


class Look:
    v, h = 104, 92
    cut = .5
    ring = 'cut'
    full = 2.25
    slant = 0
    dots = False
    join = True
    left, right, top, foot = 62, 938, 790, -84
    least = .66, .70
    post = False
    point = False
    facet = False
    curve = False
    soft = 0
    more = 0
    round = False
    star = 0
    arm = 0
    lighten = 0
    slit = 0
    twig = 0
    clear = 0
    even = 0
    cross = 0
    def __init__(self, **k): self.__dict__.update(k)


SKY = {'ㅊ': (1.4, 2.5), 'ㅎ': (2.7, 2.75), 'ㅗ': (1, 1.55), 'ㅛ': (1, 1.55), 'ㅜ': (1, 1.35), 'ㅠ': (1, 1.35), 'ㅂ': (1, 1.75), 'ㅌ': (2, 1.7), 'ㅋ': (1, 1.8)}


def tall(j, look): return max((SKY.get(c, TALL[c]) if look.star and (not look.curve or look.point and c in 'ㅎㅊ') else TALL[c] for c in PAIR.get(j, j)), key=lambda t: t[0] + t[1])


def share(size, bars, whites, thick, least=.66):
    g = (size - bars * thick) / max(whites, .01)
    if g < least * thick: thick = size / (bars + least * whites); g = least * thick
    return thick, g


def sweep(x0, y0, x1, y1, v, h, sag=.62, flat=.42, rise=.30):
    W, H = x1 - x0, y0 - y1; a, b, c, d = (x0, y0), (x0, y0 - H * sag), (x1 - W * flat, y1 + abs(W) * flat * rise), (x1 + W * .06, y1 - abs(W) * .06 * rise); L, R = [], []
    for i in range(41):
        t = i / 40; u = 1 - t; p = [u ** 3 * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t ** 3 * d[k] for k in (0, 1)]; q = [3 * u * u * (b[k] - a[k]) + 6 * u * t * (c[k] - b[k]) + 3 * t * t * (d[k] - c[k]) for k in (0, 1)]; n = hypot(*q) or 1; w = (h + (v - h) * abs(q[1] / n)) / 2
        L.append((p[0] - q[1] / n * w, p[1] + q[0] / n * w)); R.append((p[0] + q[1] / n * w, p[1] - q[0] / n * w))
    return Polygon(L + R[::-1]).buffer(0).intersection(rect(min(x0 - v, x1), y1 - H, max(x0 + v, x1), y0))


def facets(x0, y0, x1, y1, v, h, first=0):
    W, H = abs(x1 - x0), y0 - y1; s = 1 if x1 > x0 else -1; p = W * .56; a, b = p * tan(radians(55.5)), (W - p) * tan(radians(22.2)); k = min(1, (H - first) * .80 / (a + b)); a, b = a * k, b * k; t = (v + h) / 2; far = v
    line = LineString([(x0, y0 + v), (x0, y1 + a + b), (x0 + s * p, y1 + b), (x1 + s * far, y1 - far * b / (W - p))]).buffer(t / 2, cap_style='flat', join_style='mitre', mitre_limit=8)
    return line.intersection(rect(min(x0 - v, x1), y1 - v * 2, max(x0 + v, x1), y0))


def soften(shape, corners, look, v, h, room):
    for x, y, sx, sy in corners:
        q = min(look.soft or (v + h) * .75 + look.more, room * .5); i = max(0, q - (v + h) / 2)
        def quarter(x, y, q): return rect(*sorted((x, x + sx * q))[:1], *sorted((y, y + sy * q))[:1], *sorted((x, x + sx * q))[1:], *sorted((y, y + sy * q))[1:]).difference(Point(x + sx * q, y + sy * q).buffer(q, quad_segs=24))
        shape = shape.difference(quarter(x, y, q))
        if i > 3: shape = shape.union(quarter(x + sx * v, y + sy * h, i))
    return shape


def turn(x, y, sx, sy, v, h, look, room, big=1):
    c = look.cut * big * min(room, 300)
    if c < 8: return None, None
    i = max(0, c - .30 * (v + h)); a = x + sx * v; b = y + sy * h
    return Polygon([(x, y), (x + sx * c, y), (x, y + sy * c)]), (Polygon([(a, b), (a + sx * i, b), (a, b + sy * i)]) if i > 4 else None)


def cut(shape, corners, look, v, h, room, big=1):
    if look.curve and not look.facet: return soften(shape, corners, look, v, h, room)
    for x, y, sx, sy in corners:
        off, on = turn(x, y, sx, sy, v, h, look, room, big)
        if off is not None:
            shape = shape.difference(off)
            if on is not None: shape = shape.union(on)
    return shape


SUNS = []


def ring(x0, y0, x1, y1, v, h, look):
    if look.ring == 'sun':
        w, t = x1 - x0, y1 - y0; n = max(1, round(w / t)) if w > t else 1; q = min(t, w / n) / 2; gap = (w - 2 * q * n) / n
        for i in range(n): SUNS.append((x0 + w * (i + .5) / n, (y0 + y1) / 2 if w >= t else y1 - q, q))
        if n == 1 and t > w * 1.25: return rect(x0, y0, x1, y1 - 2 * q - look.slit)
        return Polygon()
    if look.ring == 'round': v = min(v, (x1 - x0) * .36); h = min(h, (y1 - y0) * .38); PENS.append(v)
    if look.ring == 'round':
        def oval(a, b, c, d):
            cx, cy, rx, ry = (a + c) / 2, (b + d) / 2, (c - a) / 2, (d - b) / 2; r = min(rx, ry); p = []
            for q, (ux, uy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
                for k in range(17):
                    t = pi / 2 * (q + k / 16); e = 2 / look.full; co, si = cos(t), sin(t)
                    p.append((cx + ux * (rx - r) + r * abs(co) ** e * (1 if co > 0 else -1), cy + uy * (ry - r) + r * abs(si) ** e * (1 if si > 0 else -1)))
            return Polygon(p).buffer(0)
        return oval(x0, y0, x1, y1).difference(oval(x0 + v, y0 + h, x1 - v, y1 - h))
    if look.ring == 'six':
        w, t = x1 - x0, y1 - y0; lying_ = w > t * 1.3
        if not lying_: m = (x0 + x1) / 2; w = min(w, t * .84); x0, x1 = m - w / 2, m + w / 2
        k = min(t / 2 / STEP, w * .32) if lying_ else min(w / 2 * STEP, t * .33)
        out = Polygon([(x0 + k, y0), (x1 - k, y0), (x1, (y0 + y1) / 2), (x1 - k, y1), (x0 + k, y1), (x0, (y0 + y1) / 2)] if lying_ else [(x0, y0 + k), ((x0 + x1) / 2, y0), (x1, y0 + k), (x1, y1 - k), ((x0 + x1) / 2, y1), (x0, y1 - k)])
        return out.difference(out.buffer(-(v + h) / 2, join_style=2, mitre_limit=9))
    v = min(v, (x1 - x0) * .30); h = min(h, (y1 - y0) * .34); PENS.append(v); c = min(x1 - x0, y1 - y0) * .34; i = min(max(0, c - .29 * (v + h)), min(x1 - x0 - 2 * v, y1 - y0 - 2 * h) * .48)
    def eight(a, b, c_, d, k): return Polygon([(a + k, b), (c_ - k, b), (c_, b + k), (c_, d - k), (c_ - k, d), (a + k, d), (a, d - k), (a, b + k)])
    return eight(x0, y0, x1, y1, c).difference(eight(x0 + v, y0 + h, x1 - v, y1 - h, i))


def legs(x0, y0, x1, y1, v, look, stem=.3):
    PENS.append(v); cx = (x0 + x1) / 2; H = y1 - y0; w = (x1 - x0) / 2; top = v / 2; s = y0 + min(max((w - top) * STEP, H * .5), H * (1 - stem))
    run = hypot(w - top, s - y0); t = (look.h + (v - look.h) * (s - y0) / run if v > look.h else v) * .98 * run / max(s - y0, 1); t = min(t, w * .82)
    y_in = y0 + (s - y0) * (1 - 0) - (t - top) * (s - y0) / max(w - top, 1)
    left = Polygon([(cx - top, s), (cx - top, y1), (cx, y1), (cx, y_in), (x0 + t, y0), (x0, y0)])
    right = Polygon([(cx + top, s), (cx + top, y1), (cx, y1), (cx, y_in), (x1 - t, y0), (x1, y0)])
    return left.buffer(0).union(right.buffer(0))


def post(x0, y0, x1, y1, v, h, look, over=0):
    W, H = x1 - x0, y1 - y0; a, b = x0, x1 - over; v = min(v, W * .38); s = min(max(W - v * 2.15, W * .22), H * .42, W * .46); t = v * hypot(s, H) / H * .98
    q = Polygon([(a, y0), (a + s, y1), (b, y1), (b, y0), (b - v, y0), (b - v, y1 - h), (min(a + s + t - s * h / H, b - v), y1 - h), (a + t, y0)]).buffer(0)
    if not over: return cut(q, [(b, y1, -1, -1)], look, v, h, min(W, H), .5)
    return q.union(rect(x0, y1 - h, x1, y1))


def part(j, x0, y0, x1, y1, v, h, look, side=False, place='initial'):
    if j in PAIR:
        a, b = PAIR[j]; W = x1 - x0; n = 4 if j != 'ㅆ' else 3
        ga = max(.30 * v, W * .055); w = min(v, W * .165); m = (W - ga) / 2; k = 0
        if j in 'ㄳㄵㄶㄺㄻㄼㄽㄾㄿㅀㅄ': k = 0
        return part(a, x0, y0, x0 + m + k, y1, w, h, look, side, 'half').union(part(b, x0 + m + k + ga, y0, x1, y1, w, h, look, side, 'half'))
    r = rect; W, H = x1 - x0, y1 - y0; room = min(W, H)
    if j in 'ㅁㅂㄹㄷㅌㄴㅋㄱ': v = min(v, W * (.31 if j in 'ㅁㅂ' else .38)); PENS.append(v)
    if j == 'ㄱ' or j == 'ㅋ':
        if side and look.curve:
            out = r(x0, y1 - h, x1, y1).union(facets(x1 - (v + h) / 4, y1 - h * .5, x0, y0 + h * .55, v, h, H * .2) if look.facet else sweep(x1 - v / 2, y1 - h * .5, x0, y0 + h * .55, v, h, .80, .56, .20))
            if j == 'ㅋ': m = y1 - h - (H - h) * .30; out = out.union(r(x0 + W * .04, m - h / 2, x1 - v * .85, m + h / 2))
            return out
        if side:
            k = y0 + min(max(W * .82 * tan(radians(55.5)), H * .46), H * .60); d = k - y0; a = max(x0, x1 - v - d * 1.5); L = x1 - a
            f = v * hypot(L - v, d) / d; f = v * hypot(L - f, d) / d; out = Polygon([(x0, y1), (x1, y1), (x1, k), (a + f, y0), (a, y0), (x1 - v, y0 + (L - v) * d / (L - f)), (x1 - v, y1 - h), (x0, y1 - h)]).buffer(0)
            out = cut(out, [(x1, y1, -1, -1)], look, v, h, room, .62)
            if j == 'ㅋ' and look.star and not look.curve: m = (y1 - h + k) / 2 + H * .03; return unary_union([out, r(x0 + look.star * .8, m - h / 2, x1 - v / 2, m + h / 2), star(x0 + look.star * .8, m, look.star)])
            if j == 'ㅋ':
                m = (y1 - h + k) / 2 + h * .2; out = out.union(r(x0, m - h, x1 - v / 2, m))
            return out
        out = cut(r(x0, y1 - h, x1, y1).union(r(x1 - v, y0, x1, y1)), [(x1, y1, -1, -1)], look, v, h, room, .62)
        if j == 'ㅋ' and look.star and not look.curve: m = (y0 + y1 - h) / 2 + h * .2; return unary_union([out, r(x0 + look.star * .8, m - h / 2, x1 - v / 2, m + h / 2), star(x0 + look.star * .8, m, look.star)])
        if j == 'ㅋ': m = (y0 + y1 - h) / 2 + h * .32; out = out.union(r(x0, m - h / 2, x1 - v / 2, m + h / 2))
        return out
    if j == 'ㄴ': return cut(r(x0, y0, x1, y0 + h).union(r(x0, y0, x0 + v, y1)), [(x0, y0, 1, 1)], look, v, h, room, .62)
    if j in 'ㄷㅌ':
        out = cut(unary_union([r(x0, y0, x1, y0 + h), r(x0, y0, x0 + v, y1), r(x0, y1 - h, x1, y1)]), [(x0, y0, 1, 1)], look, v, h, room, .55)
        if j == 'ㅌ' and look.star and not look.curve: m = (y0 + y1) / 2; e = x1 - look.star * .8; return unary_union([out, r(x0 + v / 2, m - h / 2, e, m + h / 2), star(e, m, look.star)])
        return out.union(r(x0, (y0 + y1 - h) / 2, x1 - W * .13, (y0 + y1 + h) / 2)) if j == 'ㅌ' else out
    if j == 'ㄹ':
        m = (y0 + y1) / 2; out = unary_union([r(x0, y1 - h, x1, y1), r(x1 - v, m - h / 2, x1, y1), r(x0, m - h / 2, x1, m + h / 2), r(x0, y0, x0 + v, m + h / 2), r(x0, y0, x1, y0 + h)])
        return cut(out, [(x1, y1, -1, -1), (x0, y0, 1, 1)], look, v, h, min(room, H * .5), .75)
    if j == 'ㅁ': return r(x0, y0, x1, y1).difference(r(x0 + v, y0 + h, x1 - v, y1 - h))
    if j == 'ㅂ':
        if look.star and not look.curve: return unary_union([r(x0, y0, x0 + v, y1), r(x1 - v, y0, x1, y1), r(x0, y0, x1, y0 + h), star((x0 + x1) / 2, y0 + h + (H - h) * .52, look.star)])
        m = y0 + h + (H - h) * .54; return unary_union([r(x0, y0, x0 + v, y1), r(x1 - v, y0, x1, y1), r(x0, y0, x1, y0 + h), r(x0, m - h / 2, x1, m + h / 2)])
    if j == 'ㅍ':
        w = min(v, W * .2); PENS.append(w); d = min(W * .20, max(W * .12, (W - 2 * w - 72) / 2)); a = x0 + d; b = x1 - d; out = unary_union([r(x0, y0, x1, y0 + h), r(x0, y1 - h, x1, y1), r(a, y0, a + w, y1), r(b - w, y0, b, y1)])
        return out.union(star((x0 + x1) / 2, (y0 + y1) / 2, min(look.star, W * .15))) if look.star and not look.curve else out
    if side == 'post' and j == 'ㅅ': return post(x0, y0, x1, y1, v, h, look)
    if side == 'post' and j in 'ㅈㅊ':
        t = 0 if j == 'ㅈ' else min(h, H * .15); b = y1 - t; out = post(x0, y0, x1, b, v, h, look, W * .07)
        return out.union(r((x0 + x1 - v) / 2, b - h / 2, (x0 + x1 + v) / 2, y1)) if t else out
    if look.curve and j in 'ㅅㅈㅊ':
        t = 0 if j != 'ㅊ' else H * .22 if look.point else min(h * 1.05, H * .16); b = y1 - t; m = (x0 + x1) / 2; q = min(v, W * (.28 if place == 'half' else .24)); PENS.append(q); top = b - h * .5 if j != 'ㅅ' else y1; rise = .20 if H > W * .5 else .10; w = x0 if j == 'ㅅ' else x0 + W * .01; z = x1 if j == 'ㅅ' else x1 - W * .01
        k = h if j == 'ㅅ' else min(h, (b - h - y0) * .56)
        out = [facets(m, top, w, y0 + k * .55, q, k), facets(m, top, z, y0 + k * .55, q, k)] if look.facet else [sweep(m, top, w, y0 + k * .55, q, k, .74, .60, rise), sweep(m, top, z, y0 + k * .55, q, k, .74, .60, rise)]
        if j != 'ㅅ': out.append(r(x0 + W * .03, b - h, x1 - W * .03, b))
        if t and look.point: out.append(star(m, y1 - t * .30, min(look.star * 1.12, t * .50)))
        elif t: out.append(r(m - q / 2, b - h / 2, m + q / 2, y1))
        return unary_union(out)
    if j == 'ㅅ': return legs(x0, y0, x1, y1, min(v, W * (.30 if place == 'half' else .24)), look, .34 if H > W * .55 else .22)
    if j == 'ㅇ': return ring(x0, y0, x1, y1, v, h, look)
    if j in 'ㅈㅊ':
        t = 0 if j == 'ㅈ' else H * .20 if look.star else min(h * 1.0, H * .17); b = y1 - t; q = min(v, W * (.30 if place == 'half' else .24)); out = r(x0, b - h, x1, b).union(legs(x0, y0, x1, b - h * .5, q, look, .16))
        if t and look.star and not look.curve: return out.union(star((x0 + x1) / 2, y1 - look.star * .35, look.star))
        return out.union(r((x0 + x1 - v) / 2, b - h / 2, (x0 + x1 + v) / 2, y1)) if t else out
    if j == 'ㅎ':
        t = min(h * .78, H * .13); b = y1 - t; g = max(h * .34, (H - t - h) * .09); i = W * .07
        if look.star and (look.point or not look.curve): t = H * (.21 if look.point else .19); b = y1 - t; g = H * .075; return unary_union([star((x0 + x1) / 2, y1 - (t * .30 if look.point else look.star * .35), min(look.star * 1.12, t * .50) if look.point else look.star), r(x0, b - h, x1, b), ring(x0 + i, y0, x1 - i, b - h - g, v, h, look)])
        return unary_union([r((x0 + x1 - v) / 2, b - h / 2, (x0 + x1 + v) / 2, y1), r(x0, b - h, x1, b), ring(x0 + i, y0, x1 - i, b - h - g, v, h, look)])


def gem(x, y, a, b): return Polygon([(x - a, y), (x, y + b), (x + a, y), (x, y - b)])


SHINE = []


def star(x, y, s): SHINE.append(Polygon([(x - s * .78, y + s * .10), (x, y + s), (x + s * .78, y + s * .10), (x, y - s)])); return SHINE[-1]


def apart(H, h): return min(max(h * 1.02, H * .13, min(90, H * .21)), H * .22)


def branches(k, y0, y1, h):
    H = y1 - y0; m = y0 + H * .52; d = apart(H, h); return [m + d, m - d] if k in 'ㅑㅒㅕㅖ' else [m]


def stand(k, x1, y0, y1, v, h, look, reach, at=None):
    PENS.append(v); r = rect; H = y1 - y0; m = y0 + H * .52; h = max(h, look.twig); d = apart(H, h); two = k in 'ㅑㅒㅕㅖ'; ys = [m + d, m - d] if two else [m if at is None else at]; twin = k in 'ㅐㅒㅔㅖ'; right = k in 'ㅏㅑ'; left = k in 'ㅓㅕㅔㅖ'
    b = reach; out = []
    def branch(xa, xb, y):
        if look.point:
            p = h * .56; return Polygon([(xa, y - h / 2), (xb - p, y - h / 2), (xb, y), (xb - p, y + h / 2), (xa, y + h / 2)] if right else [(xb, y - h / 2), (xa + p, y - h / 2), (xa, y), (xa + p, y + h / 2), (xb, y + h / 2)])
        if look.star:
            e = xb if right else xa; return unary_union([r(xa - (v + look.cross if right else 0), y - h / 2, xb + (0 if right else v * .5 + look.cross), y + h / 2), star(e, y, look.star)])
        if look.dots and (right or left) :
            s = min(h * .92, abs(xb - xa) * .55); return gem((xa + xb) / 2 + (s * .2 if right else -s * .2), y, s, s * 1.15)
        return r(xa, y - h / 2, xb, y + h / 2)
    if right:
        a = x1 - b - v; out += [r(a, y0, a + v, y1)] + [branch(a + v * .5 if not look.dots else a + v, x1, y) for y in ys]; edge = a
    elif twin:
        g = max(v * .78, 74) if left else max(v * .85, 100); w = v * .92; a = x1 - w; c = a - g - w; out += [r(a, y0, x1, y1), r(c, y0 + (0 if H > 640 else 0), c + w, y1)]; edge = c
        if left: out += [branch(c - b, c + w * .5 if not look.dots else c, y) for y in ys]; edge = c - b
        else: out += [r(c, y - h / 2, x1, y + h / 2) for y in ys]
    else:
        a = x1 - v; out += [r(a, y0, x1, y1)]; edge = a
        if left: out += [branch(a - b, a + v * .5 if not look.dots else a, y) for y in ys]; edge = a - b
    return unary_union(out), edge


def lying(k, x0, x1, y0, y1, v, h, look, over=0):
    r = rect; W = x1 - x0; m = (x0 + x1) / 2; s = W * .19; xs = [m - s, m + s] if k in 'ㅛㅠ' else [m]
    if k == 'ㅡ': return r(x0, y0, x1, y0 + h)
    up = k in 'ㅗㅛ'; bar = r(x0, y0, x1, y0 + h) if up else r(x0, y1 - h, x1, y1); out = [bar]
    for x in xs:
        a, b = (y0 + h * .5, y1 + over) if up else (y0, y1 - h * .5)
        if look.point:
            p = min(v * .56, (b - a) * .30); e = b if up else a; q = e - p if up else e + p; o = y0 if up else y1; out.append(Polygon([(x - v / 2, o), (x - v / 2, q), (x, e), (x + v / 2, q), (x + v / 2, o)]))
        elif look.star:
            s_ = look.star; e = min(b, y1) - s_ * .8 if up else a + s_ * .8; out += [r(x - v / 2, e, x + v / 2, b if not up else y0 + h)] if not up else [r(x - v / 2, y0, x + v / 2, e)]; out.append(star(x, e, s_))
        elif look.dots:
            t = min(h * .92, (y1 - y0 - h) * .5); c = (y0 + h + y1) / 2 if up else (y0 + y1 - h) / 2; out.append(gem(x, c, t, t * 1.15))
        else: out.append(r(x - v / 2, a, x + v / 2, b))
    return unary_union(out)


PENS = []


SHUT = 'ㅁㅂㅇㅃ'
def syllable(ch, look):
    if not look.even: return drawn(ch, look)
    for k in (1, .93, .86, .79, .73, .67, .61, .56, .51, .46, .42, .38):
        out = drawn(ch, Look(**{**look.__dict__, 'v': look.v * k, **({'h': look.h * k} if look.curve else {})}))
        if min(PENS) >= look.even * max(PENS): break
    return out


def drawn(ch, look):
    SHINE.clear(); SUNS.clear(); PENS.clear(); n = ord(ch) - 0xac00; I, V, F = INITIAL[n // 588], VOWEL[n % 588 // 28], FINAL[n % 28]; L, R, T, B = look.left, look.right, look.top, look.foot; v, h = look.v, look.h; H = T - B; out = []
    mixed = V in MIX; low, up = (MIX[V] if mixed else (V, '') if V in LIE else ('', V)); it = tall(I, look); ft = tall(F, look) if F else (0, 0); lt = (SKY.get(low, LAY[low]) if look.star and not look.curve else LAY[low]) if low else (0, 0); gap = .62
    hook = low and up and low in 'ㅜㅠ' and up in 'ㅓㅔ'
    if hook: lt = (lt[0] + 1, lt[1] + .25)
    circuit = (look.join or look.star) and F == 'ㄴ' and up
    bars, whites = it[0] + lt[0] + ft[0], it[1] + lt[1] + ft[1] + (gap if F else 0) + (gap * (.55 if low in 'ㅗㅛ' else 1) if low else 0)
    if up and not low: bars, whites = max(it[0], 1.2) + ft[0], max(it[1], 1.7) + ft[1] + (gap if F else 0)
    if look.lighten:
        many = sum({'ㄱ': 2, 'ㄴ': 2, 'ㄷ': 3, 'ㄹ': 5, 'ㅁ': 4, 'ㅂ': 4, 'ㅅ': 2, 'ㅇ': 3, 'ㅈ': 3, 'ㅊ': 3.5, 'ㅋ': 3, 'ㅌ': 4, 'ㅍ': 4, 'ㅎ': 4.5}[q] for q in PAIR.get(I, I) + (PAIR.get(F, F) if F else '')) + (2 if V not in 'ㅡㅣ' else 1) + (1.5 if mixed or V in 'ㅐㅑㅒㅔㅕㅖㅛㅠ' else 0)
        thin = max(.80, 1 - look.lighten * max(0, many - 5)); v *= thin; h *= thin; look = Look(**{**look.__dict__, 'v': v, 'h': h})
    h, g = share(H, bars, whites, h, look.least[0])
    if look.star:
        small = min(1, max(.62, g / (look.star * 1.9))); look = Look(**{**look.__dict__, 'star': look.star * small})
    f1 = B + ft[0] * h + ft[1] * g if F else B; y0 = f1 + (max(gap * g, look.slit) if F else 0)
    pair = I in PAIR; need = 0
    grip = False; at = None
    if up:
        ups = 1 + (up in 'ㅐㅒㅔㅖ'); v = min(v, (R - L) * ((.150 if pair else .178) if ups == 2 else .205 if pair else .245)); reach = .82 * v if up in 'ㅏㅑㅓㅕㅔㅖ' else 0; wide = R - L
        legs_ = I == 'ㅍ' and up in 'ㅓㅕㅔㅖ' and not look.curve
        t, w = share(wide, 2 + ups + (2 if pair else 0) + .7 * legs_, 3.0 + (up in 'ㅐㅒㅔㅖ') * .8 + (up in 'ㅏㅑ') * .7 + (up in 'ㅓㅕㅔㅖ') * .85 + (1.2 if pair else 0) - (.3 if mixed else 0), v, look.least[1]); v = t; reach = max({**dict.fromkeys('ㅏㅑ', .85 * v), **dict.fromkeys('ㅓㅕㅔㅖ', (.75 if legs_ else .95) * v)}.get(up, 0), look.arm if up in 'ㅏㅑㅓㅕㅔㅖ' else 0)
        air = max(0, 1 - v / 210) if look.curve and not pair else 0
        if look.curve and up in 'ㅓㅕ': reach += 128 * air * (.6 if mixed else 1)
        if look.curve and up in 'ㅔㅖ': reach += 60 * air * (0 if mixed else 1)
        x1 = R + (0 if up not in 'ㅏㅑ' else 34)
        if look.star and not look.point and up in 'ㅏㅑ': x1 = R + 46 - look.star * .78
        foot = B if circuit or not F else y0

        if hook: at = y0 + h * .5 + lt[1] * g * .3
        shape, edge = stand(up, x1, foot, T, v, h, look, reach, at)
        lane = max(.42 * v, 34) if up not in 'ㅓㅕㅔㅖ' else max(.30 * v, 26)
        if look.curve: lane = max(lane, (54 + 150 * air if up in 'ㅏㅑㅣ' and not mixed else 54 + 70 * air) if up in 'ㅏㅑㅣㅐㅒ' else (44 if look.point else 36) + 20 * air)
        if look.star and not look.curve: lane = look.cross + 40 if up in 'ㅏㅑ' else look.star * .78 + 34 if up in 'ㅓㅕㅔㅖ' and at is None else 44
        if legs_: lane = look.slit
        lane = max(lane, look.clear)
        ix = edge - lane
        if look.join and not look.clear and I in SHUT and up in 'ㅓㅕㅔㅖ' and not look.dots: ix = edge + reach * .25; lane = 0; grip = True
        if at is not None: ix = edge + reach - max(.42 * v, 34, look.clear)
    else:
        ix = R; ups = 2 + (2 if pair else 0) + (1 if F in PAIR else 0); v = share(R - L, ups, 1.9 + (1.2 if pair else 0), v, look.least[1])[0]
    if low:
        base = y0; bar = lt[0] * h + lt[1] * g; iy = base + bar + max(gap * g * (.55 if low in 'ㅗㅛ' else 1), look.slit); lx1 = R if not up else ix if at is None else edge + reach - max(.42 * v, 34, look.clear)
        a, b = L, (R if not up else ix)
        if not up: inset = {'ㅇ': .08, 'ㅅ': .04, 'ㅎ': .05, 'ㅁ': .06, 'ㅂ': .06}.get(I, .05) * (b - a); a += inset; b -= inset
        out.append(part(I, a, iy, b, T, v, h, look))
        if at is not None: b = min(b, lx1)
        out.append(lying(low, L, lx1 if up else R, base, base + bar, v, h, look, over=(max(gap * g * .55, look.slit) + h * .4) if low in 'ㅗㅛ' and I in 'ㅁㅇㅂㄴㄷㄹㅌㅍㅎ' and look.join else 0))
    else:
        side = 'post' if look.post and I in 'ㅅㅆㅈㅉㅊ' else I in 'ㄱㅋㄲ'; drop = 0
        if not F: drop = {'ㅇ': .17, 'ㅁ': .17, 'ㅂ': .12, 'ㅃ': .12, 'ㄴ': .13, 'ㄷ': .13, 'ㄸ': .13, 'ㄹ': .09, 'ㅌ': .1, 'ㅍ': .13, 'ㅎ': .07, 'ㅅ': .08, 'ㅆ': .08, 'ㅈ': .08, 'ㅉ': .08, 'ㅊ': .06}.get(I, .02) * H
        lift = {'ㅇ': .04, 'ㅁ': .04}.get(I, 0) * H * (0 if F else 1)
        out.append(part(I, L, y0 + drop, ix, T - lift, v, h, look, side))
    if grip and at is None:
        full = unary_union([Polygon(q.exterior) for q in (out[-1].geoms if hasattr(out[-1], 'geoms') else [out[-1]])]); a, _, b, _ = full.bounds
        shape = shape.union(rect((a + b) / 2 if I == 'ㅇ' else b - v, y0, edge + 4, T).intersection(unary_union([rect(a, y - h / 2, edge + 4, y + h / 2) for y in branches(up, foot, T, h)])).difference(full))
    if up: out.append(shape)
    if F:
        a = L + (R - L) * .03; b = R
        if circuit: out.append(part('ㄴ', a, B, x1 - (reach if up in 'ㅏㅑ' else 0), f1 + .15 * g, look.v if v == look.v else v, h, look))
        else: out.append(part(F, a, B, b, f1, look.v if v > look.v * .85 else v, h, look, False, 'final'))
    return out
