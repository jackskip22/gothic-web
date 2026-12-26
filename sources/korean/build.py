from multiprocessing import Pool
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from shapely import from_wkb, set_precision
from shapely.affinity import affine_transform
from shapely.ops import unary_union
from . import parts as kim
from .looks import FAMILIES
from .trace import thinned, traced

SYLLABLES = [chr(0xac00 + i) for i in range(11172)]
LETTERS = [chr(c) for c in range(0x3131, 0x3164)]


def letter(ch, look):
    a, b, top, foot = look.left, look.right, look.top, look.foot; m, w, h = (a + b) / 2, b - a, top - foot
    if ch not in kim.VOWEL: return [kim.part(ch, m - w * .36, foot + h * .14, m + w * .36, top - h * .12, look.v, look.h, look)]
    reach = max(look.arm, look.v * .95) if ch in 'ㅏㅑㅓㅕㅔㅖ' else 0
    if ch in kim.LIE: return [kim.lying(ch, a + w * .03, b - w * .03, foot + h * .30, foot + h * .66, look.v, look.h, look)]
    if ch in kim.MIX: return kim.syllable(chr(0xac00 + 11 * 588 + kim.VOWEL.index(ch) * 28), look)[1:]
    upright = lambda right: kim.stand(ch, right, foot, top, look.v, look.h, look, reach)[0]; x, _, u, _ = upright(0).bounds; return [upright(m - (x + u) / 2)]


def pieces(ch, look): return kim.syllable(ch, look) if ch >= '가' else letter(ch, look)


def closed(shapes): return unary_union([s.buffer(.6, join_style=2) for s in shapes]).buffer(-.6, join_style=2)


def anchor(shapes):
    out = []
    for axis in (0, 1): near = {side: max(abs(s.bounds[axis + side] - round(s.bounds[axis + side])) for s in shapes) for side in (0, 2)}; side = 0 if near[0] <= near[2] else 2; out.append([s.bounds[axis + side] for s in shapes])
    return list(zip(*out))


def placed(job):
    ch, looks = job; rows = [pieces(ch, l) for l in looks]; n = len(rows[0]); own = list(range(n))
    if {len(r) for r in rows} != {n}: raise SystemExit('other parts in another weight: ' + ch)
    for i in range(n):
        for k in range(i):
            if any(r[i].distance(r[k]) < 1.3 for r in rows): a, b = own[i], own[k]; own = [b if o == a else o for o in own]
    whole = [spotted([closed([r[i] for i in range(n) if own[i] == g]) for r in rows], looks[0].slant) for g in dict.fromkeys(own)]
    return ch, whole, [spotted([closed([r[i]]) for r in rows], looks[0].slant) for i in range(n)] if len(whole) < n else whole


def spotted(shapes, lean):
    spots = anchor(shapes)
    return tuple(set_precision(affine_transform(s, [1, 0, 0, 1, -x, -y]), .01).normalize().wkb for s, (x, y) in zip(shapes, spots)), [(x + lean * (y - 350), y) for x, y in spots]


def drawn(job):
    wkbs, lean, bent = job; made = traced([from_wkb(w) for w in wkbs], bent)
    return made and thinned([[[((x + lean * y, y), on) for (x, y), on in r] for r in look] for look in made])


def glyph(rings, overlap=False):
    g = Glyph(); g.numberOfContours = len(rings); points = [p for r in rings for p in r]
    g.coordinates = GlyphCoordinates([p for p, _ in points]); g.flags = bytearray(on for _, on in points)
    if overlap: g.flags[0] |= flagOverlapSimple
    g.endPtsOfContours = [sum(map(len, rings[:i + 1])) - 1 for i in range(len(rings))]; g.program = Program(); g.program.fromBytecode(b''); return g


def pointed(row):
    g = Glyph(); g.numberOfContours = -1; g.components = []
    for name, (x, y) in row: c = GlyphComponent(); c.glyphName, c.x, c.y, c.flags = name, x, y, 0x4; g.components.append(c)
    return g


def whole(family):
    looks = [l for _, l in FAMILIES[family]['looks']]; bent = looks[0].curve; made = {}
    with Pool(4) as pool:
        rows = {c: (one, apart) for c, one, apart in pool.imap(placed, [(c, looks) for c in SYLLABLES + LETTERS], 64)}
        def draw(kind): keys = sorted({k for r in rows.values() for k, _ in r[kind]} - set(made)); made.update(zip(keys, pool.map(drawn, [(k, looks[0].slant, bent) for k in keys], 16)))
        draw(0); torn = {c for c, r in rows.items() if any(made[k] is None for k, _ in r[0])}; rows = {c: r if c in torn else (r[0], []) for c, r in rows.items()}; draw(1)
    names, shapes, out = {}, {}, {}
    for c, r in rows.items():
        row = []
        for k, spots in r[c in torn]:
            if made[k] is None: raise SystemExit(f'{family}: {c} has other rings in another weight')
            key = repr(made[k]); name = names.setdefault(key, f'k{len(names)}'); shapes[name] = made[k]; row.append((name, [(round(x), round(y)) for x, y in spots]))
        out[c] = row
    return shapes, out, torn
