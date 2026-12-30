from math import hypot
from pathlib import Path
from statistics import median
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely.affinity import affine_transform
from shapely.geometry import Polygon
from shapely.validation import make_valid
from title import build as title
from . import parts as kim
from .build import LETTERS, SYLLABLES, closed, pieces
from .font import known, slices
from .looks import FAMILIES, WEIGHTS
from .strokes import NIGHT, laid, shaped, sketched

ALL = SYLLABLES + LETTERS
CLEAR = {'GothicWebMono': 12, 'GothicWebNeon': 2, 'GothicWebRetro': 4, 'GothicWebShadow': 4}
OVER = {'GothicWebMono': 0}
PARTS, TRUE, WHITE = 24, 2, 14
STANDS = 'ㄴㄷㄹㅁㅂㅇㅌㅍㅎ'


class Flat(BasePen):
    def __init__(self, shapes): super().__init__(shapes); self.rings = []
    def _moveTo(self, p): self.rings.append([p])
    def _lineTo(self, p): self.rings[-1].append(p)
    def _qCurveToOne(self, c, q): p = self.rings[-1][-1]; self.rings[-1] += [tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * c[k] + t * t * q[k] for k in (0, 1)) for t in (.17, .33, .5, .67, .83, 1)]


def shape(font, shapes, names, ch):
    pen = Flat(shapes); shapes[names[ord(ch)]].draw(pen); big = font['head'].unitsPerEm / 1000; pen.rings = [[(x / big, y / big) for x, y in r] for r in pen.rings]; area = lambda r: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))
    rings = [[p for i, p in enumerate(r) if hypot(p[0] - r[i - 1][0], p[1] - r[i - 1][1]) > .01] for r in pen.rings]; rings = [(Polygon(r), area(r)) for r in rings if len(r) > 2]; crossed = [r for r, _ in rings if not r.is_valid and abs(make_valid(r).area - abs(_) / 2) > 12]; ink = Polygon()
    for r, a in sorted(rings, key=lambda r: -abs(r[1])): ink = ink.union(make_valid(r)) if a < 0 else ink.difference(make_valid(r))
    return ink, len(crossed), sum(-a for _, a in rings) / 2


def form(s): polys = [p for p in getattr(s, 'geoms', [s]) if p.area > 60]; return len(polys), sum(Polygon(r).area > 60 for p in polys for r in p.interiors)


def looked(job):
    path, weight, part = job; font = TTFont(path); family = path.stem.split('[')[0].split('-')[0]; shapes = font.getGlyphSet(location={'wght': weight} if weight else None); names = font.getBestCmap(); wide = known(family)['wide']; where = f'{path.name}{f" at {weight}" if weight else ""}'; bad, forms, spread = [], {}, []; look = None if weight or 'Italic' in path.stem else dict(known(family)['looks']).get(WEIGHTS[path.stem.split('-')[1]])
    drawn = family == 'GothicWeb' and not weight
    if drawn: title.setup(WEIGHTS[path.stem.split('-')[1]])
    for ch in ALL[part::PARTS]:
        if ord(ch) not in names: bad.append(f'{where}: missing {ch}'); continue
        ink, crossed, area = shape(font, shapes, names, ch)
        if ink.area < 4000: bad.append(f'{where}: empty {ch}'); continue
        a, b, c, d = ink.bounds; over = OVER.get(family, 60); clear = CLEAR.get(family, 9) / 2; forms[ch] = form(ink)
        if ch in SYLLABLES: spread.append((b, d))
        if font['hmtx'][names[ord(ch)]][0] != wide * font['head'].unitsPerEm / 1000: bad.append(f'{where}: another width {ch}')
        if a < -over or c > wide + over or b < -120 or d > 880: bad.append(f'{where}: out of its cell {ch} {a:.0f} {c - wide:.0f} {b:.0f} {d:.0f}')
        if look or drawn:
            true = title.shaped(ch) if drawn else affine_transform(closed(pieces(ch, look)), [1, look.slant, 0, 1, -look.slant * 350, 0])
            if not true.buffer(TRUE).covers(ink) or not ink.buffer(TRUE).covers(true): bad.append(f'{where}: not as drawn {ch}')
        if crossed: bad.append(f'{where}: a line crosses itself in {ch}')
        if not weight and area - ink.area > 40: bad.append(f'{where}: overlap in {ch} {area - ink.area:.0f}')
        if form(ink.buffer(clear, quad_segs=3).buffer(-clear, quad_segs=3)) != forms[ch]: bad.append(f'{where}: too little white in {ch}')
    return bad, (path, weight), forms, spread


def touching(ch, made, look):
    n = ord(ch) - 0xac00; first, vowel, last = kim.INITIAL[n // 588], kim.VOWEL[n % 588 // 28], kim.FINAL[n % 28]; low = kim.MIX.get(vowel, vowel)[0]
    for i, s in enumerate(made[1:len(made) - bool(last)]):
        lies = low in kim.LIE and i == 0
        for sign, other, least in ((first, made[0], WHITE if lies else max(24, look.clear - 1)), (last, made[-1] if last else None, WHITE)):
            if not sign or s.distance(other) >= least: continue
            stem = lies and other is made[0] and low in 'ㅗㅛ' and first in STANDS and look.join; foot = not lies and other is made[-1] and last == 'ㄴ' and (look.join or look.star)
            if stem and (s.intersection(other).is_empty or s.intersection(other).bounds[3] - s.intersection(other).bounds[1] < look.h * .5) or foot: continue
            return True
    return False


def firm(job):
    family, style, look, part = job; out, near = [], []
    for ch in SYLLABLES[part::PARTS]:
        made = [kim.syllable(ch, look)] if style else [[shaped(q) for q in sketched(ch, look)]]
        if min(kim.PENS) < .79 * max(kim.PENS): out.append(ch)
        if not style: made.append([shaped(q) for q in laid(ch, 'Shadow')])
        if any(touching(ch, m, look) for m in made): near.append(ch)
    return [f'{family} {style}: {what} in {"".join(signs)}' for what, signs in (('a stroke too thin beside the others', out), ('a vowel touches a consonant', near)) if signs]


def twins(path):
    font = TTFont(path); names, table, seen, out = font.getBestCmap(), font['glyf'], {}, []
    for ch in SYLLABLES:
        g = table[names[ord(ch)]]; key = tuple((c.glyphName, c.x, c.y) for c in g.components) if g.isComposite() else tuple(g.coordinates)
        if key in seen: out.append(seen[key] + ch)
        seen[key] = ch
    return [f'{path.name}: drawn alike {" ".join(out[:20])}'] if out else []


def jobs(root):
    web = root / 'fonts'; out = [(p, None) for p in sorted((web / 'ttf').glob('*.ttf'))]
    out += [(web / 'variable' / f'{f}[wght].ttf', w) for f, all_ in (('GothicWeb', (300, 350, 400, 500, 600, 700, 800, 900)), ('GothicWebMono', (300, 350, 400, 450, 500, 550, 600))) for w in all_]
    return [(p, w, k) for p, w in out for k in range(PARTS)]


def drawings(): return [(f, w, l, k) for f, all_ in FAMILIES.items() for w, l in all_['looks'] for k in range(PARTS)] + [('Shadow, Neon, Retro', '', NIGHT, k) for k in range(PARTS)]


def judged(found, root):
    bad, forms, spread = [], {}, {}
    for faults, key, own, rows in found: bad += faults; forms.setdefault(key, {}).update(own); spread.setdefault(key, []).extend(rows)
    for (path, weight), rows in spread.items():
        family = path.stem.split('[')[0].split('-')[0]; middle = median((b + d) / 2 for b, d in rows); want = {'GothicWebMono': 360, 'GothicWeb': 381}.get(family, 365)
        if abs(middle - want) > 9: bad.append(f'{path.name}: the middle of the Korean is {middle:.0f}, of the kanji {want}')
    for family in ('GothicWebMono',):
        looks = [f for (p, w), f in forms.items() if w and p.stem == f'{family}[wght]']; jumps = [c for c in ALL if len({f.get(c) for f in looks}) > 1]
        if jumps: bad.append(f'{family}: parts join or part between weights in {"".join(jumps)}')
    for family in {p.stem.split('[')[0].split('-')[0] for p, _ in forms}:
        seen = []
        for name, signs in slices().items():
            have = set(TTFont(root / f'fonts/webfonts/{family}-{name}.woff2').getBestCmap()); seen += have
            if have != set(map(ord, signs)): bad.append(f'{family}-{name}: holds other letters')
        if sorted(seen) != sorted(map(ord, ALL)): bad.append(f'{family}: the Korean parts overlap or miss letters')
    return bad
