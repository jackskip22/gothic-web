from pathlib import Path
from shapely.geometry import Polygon
from shapely.ops import unary_union
from .brush import *
from . import kana, kanji
from .joints import joined
from .letters import draw as latin

def size(ring):
    dots = [q for c in ring for q in ([c[0]] if len(c) == 2 else [tuple(sum(k * p[i] for k, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), c)) for i in (0, 1)) for t in (0, .25, .5, .75)])]
    return sum(a * d - b * c for (a, b), (c, d) in zip(dots, dots[1:] + dots[:1])) / 2

VOICED = dict(zip('がぎぐげござじずぜぞだぢづでどばびぶべぼガギグゲゴザジズゼゾダヂヅデドバビブベボゔヴヷヸヹヺゞヾ', 'かきくけこさしすせそたちつてとはひふへほカキクケコサシスセソタチツテトハヒフヘホうウワヰヱヲゝヽ'))
RINGED = dict(zip('ぱぴぷぺぽパピプペポ', 'はひふへほハヒフヘホ'))
SMALLER = dict(zip('ぁぃぅぇぉっゃゅょゎゕゖァィゥェォッャュョヮヵヶ', 'あいうえおつやゆよわかけアイウエオツヤユヨワカケ'))
HALVES = dict(zip('｡｢｣､･ｦｧｨｩｪｫｬｭｮｯｰｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝﾞﾟ', '。「」、・ヲァィゥェォャュョッーアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン゛゜'))
WIDE = {chr(c + 0xfee0): chr(c) for c in range(0x21, 0x7f)} | {'￥': '¥', '￠': '¢', '￡': '£', '￢': '¬', '￣': '¯', '￤': '¦'}
LITTLE, CLEAR, TOP, SIDE = .76, 54, 894, 1164

def shape(ring): return Polygon([q for c in ring for q in ([c[0]] if len(c) == 2 else [tuple(sum(k * p[i] for k, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), c)) for i in (0, 1)) for t in (0, .2, .4, .6, .8)])]).buffer(0)

BONES = dict(row.split(' ', 1) for row in (Path(__file__).parent / 'kanji.txt').read_text(encoding='utf-8').splitlines()) | kanji.HAND
LONG, ROOM, PLANS = {}, {}, {}
def brush(sign, weight, thin, big, *look, plan=None):
    half = sign in HALVES; name = HALVES.get(sign, sign); small = name in SMALLER; name = SMALLER.get(name, name); base = VOICED.get(name, RINGED.get(name, name))
    w, lo, hi = BODY; big = 1 if base >= '\u4e00' else big; m, t = (lo + hi) / 2, (hi - lo) / 2 * big; lo, hi = m - t, m + t; wide = HALF * .84 if half else w * big; at = HALF / 2 if half else CELL / 2
    if small: hi = lo + (hi - lo) * LITTLE; wide *= LITTLE
    up, aside = (0, 0) if half else (TOP - hi, SIDE - at - wide / 2) if not small else (64, 64)
    def paint(tight):
        less = wide * (1 - tight[0]); s = Brush(weight, less, lo, hi - (hi - lo) * tight[1], thin, at - (wide - less) / 2, *look); s.plan = plan; SIGNS[base](s, base) if base in SIGNS else boned(s, BONES[base]); s.P[:] = [[list(c) for c in r if len(c) > 2 or hypot(c[1][0] - c[0][0], c[1][1] - c[0][1]) > .01] for r in s.P]; s.kept.append(joined(s.P, s.V, s.B, s.held, s.nodes, plan and plan[len(s.kept)])); return s
    if base == name: return paint((0, 0))
    def marks(): s = Brush(weight, wide, lo + up, hi + up, thin * .9, at + aside, *look); kana.mark(s, s.z((72, 68))) if name in VOICED else kana.bead(s, s.r - 76, s.hi - 100, 100, .94); return s
    top = marks()
    if (sign, look) not in ROOM: ROOM[sign, look] = fit(sign, *look)
    s = paint(ROOM[sign, look]); s.split = len(s.P); s.P += top.P; return s

def fit(sign, *look):
    for x, y in sorted(((x, y) for x in range(0, 33, 3) for y in range(0, 27, 3)), key=lambda q: q[0] + q[1] + .8 * abs(q[0] - q[1])):
        ROOM[sign, look] = x / 100, y / 100; near = []
        for weight in (400, 600): s = brush(sign, weight, (1, .9)[weight > 400], KANA, *look); near.append(unary_union([shape(r) for r in s.P[:s.split]]).distance(unary_union([shape(r) for r in s.P[s.split:]])))
        if near[0] >= CLEAR and near[1] >= CLEAR * .8: break
    return ROOM[sign, look]

def thin(sign, weight, big, *look):
    if (sign, big, look) not in LONG: s = brush(sign, 400, 1, big, *look); LONG[sign, big, look] = abs(sum(map(size, s.P))) / s.V / 1000 * (2 if sign in HALVES else 1 / LITTLE if sign in SMALLER else 1)
    long = LONG[sign, big, look]; kanji = '\u4e00' <= sign < '\uff00' or sign > '\uffff'; (light, heavy), power = DENSE if kanji else FREE; fine = light * 77 / 60
    body = 1 if kanji else (LITTLE ** 2 if HALVES[sign] in SMALLER else 1) if sign in HALVES else big / .92 * (LITTLE if sign in SMALLER else 1 - max(ROOM.get((sign, look), (0, 0))) / 2)
    fine, light, heavy = min(1, (fine / long) ** power), min(1, (light / long) ** power), min(1, (heavy * body ** 2 / long) ** power); heavy = max(heavy, light * .85); return light + ((heavy - light) * (weight - 400) / 300 if weight > 400 else (fine - light) * (400 - weight) / 100)

def signs(): return [*SIGNS, *VOICED, *RINGED, *SMALLER, *HALVES, *WIDE, *BONES]
KNOWN = set(signs())
def known(sign): return sign in KNOWN
def width(sign): return HALF if sign in HALVES else CELL
def draw(sign, weight, big=KANA, *look):
    if sign in WIDE: return [[[(x + (CELL - HALF) / 2, y) for x, y in c] for c in r] for r in latin(WIDE[sign], weight)]
    look = look or (ROUND, 0); done = lambda w, plan=None: brush(sign, w, thin(sign, w, big, *look), big, *look, plan=plan)
    if weight == 400: return done(400).P
    if (sign, big, look) not in PLANS: PLANS[sign, big, look] = done(400).kept
    return done(weight, PLANS[sign, big, look]).P
