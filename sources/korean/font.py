from copy import deepcopy
from io import BytesIO
from multiprocessing import Pool
from pathlib import Path
from fontTools import subset
from fontTools.misc.roundTools import otRound
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel, normalizeValue, piecewiseLinearMap
from pathops import Path as Shape
from make import light, spans
from .build import LETTERS, SYLLABLES, glyph, pointed
from .looks import FAMILIES

COMMON = (Path(__file__).parent / 'common.txt').read_text(encoding='utf-8').strip()
FIRST, SECOND, REST = 235, 423, 1471
ZERO = [(0, 0)] * 4
NIGHT = dict(wide=1086, looks=[(400, None)])


def slices():
    out = [COMMON[:FIRST], COMMON[FIRST:2 * FIRST], *(COMMON[i:i + SECOND] for i in range(2 * FIRST, len(COMMON), SECOND))]; late = sorted(set(SYLLABLES) - set(COMMON)); out[-1] += ''.join(LETTERS)
    return {f'korean-{n}': s for n, s in enumerate([*out, *(''.join(late[i:i + REST]) for i in range(0, len(late), REST))], 1)}


def known(family): return dict(wide=1000, looks=[]) if family == 'GothicWeb' else FAMILIES.get(family, NIGHT)
def named(ch): return f'uni{ord(ch):04X}'


class Model:
    def __init__(self, family, axis=None, segments=None):
        weights = [w for w, _ in known(family)['looks']]; self.place = lambda w: piecewiseLinearMap(normalizeValue(w, axis), segments) if axis else 0
        self.model = VariationModel([{'wght': v} if (v := self.place(w)) else {} for w in weights]); self.supports = self.model.supports

    def deltas(self, looks): return [self.model.getDeltas([look[i][k] for look in looks], round=otRound) for i in range(len(looks[0])) for k in (0, 1)]
    def split(self, looks): flat = self.deltas(looks); return [[(flat[2 * i][s], flat[2 * i + 1][s]) for i in range(len(looks[0]))] for s in range(len(self.supports))]

    def tuples(self, sets, ends, composite=False):
        out = []
        for support, moved in zip(self.supports[1:], sets[1:]):
            if any(any(d) for d in moved): t = TupleVariation(support, moved + ZERO); t.optimize(sets[0] + ZERO, ends, tolerance=.5, isComposite=composite); out.append(t)
        return out

    def at(self, sets, weight):
        rate = self.model.getScalars({'wght': self.place(weight)}); return [tuple(otRound(sum(r * s[i][k] for r, s in zip(rate, sets) if r)) for k in (0, 1)) for i in range(len(sets[0]))]


def joined(points, table):
    spots, ends, flags = points.getCoordinates(table); rings = [[(spots[i], flags[i] & 1) for i in range(a, b + 1)] for a, b in zip([0, *(e + 1 for e in ends)], ends)]
    path = Shape(); glyph(rings).draw(path.getPen(), table); path.simplify(fix_winding=True, clockwise=True); pen = TTGlyphPen(None); path.draw(pen); return pen.glyph()


def extended(font, family, made, weight=None, axis=None, segments=None):
    font.ensureDecompiled(); shapes, rows, torn = made; big = font['head'].unitsPerEm // 1000; wide = known(family)['wide'] * big; larger = lambda sets: [[(x * big, y * big) for x, y in s] for s in sets]; model = Model(family, axis, segments); glyf, hmtx, varied = font['glyf'], font['hmtx'], 'fvar' in font; order = list(font.getGlyphOrder()); new, moves = {}, {}
    for name, looks in shapes.items():
        sets = larger(model.split([[p for r in look for p, _ in r] for look in looks])); ons = [[on for _, on in r] for r in looks[0]]; spots = iter(sets[0] if varied else model.at(sets, weight)); new[name] = glyph([[(next(spots), on) for on in r] for r in ons])
        if varied: moves[name] = model.tuples(sets, new[name].endPtsOfContours)
    for ch, row in rows.items():
        sets = larger(model.split([[spots[m] for _, spots in row] for m in range(len(row[0][1]))])); g = pointed(list(zip([n for n, _ in row], sets[0] if varied else model.at(sets, weight)))); new[named(ch)] = g
        if varied: moves[named(ch)] = model.tuples(sets, list(range(len(row))), True)
        elif ch in torn: new[named(ch)] = (g,)
    font.setGlyphOrder(order + list(new)); glyf.setGlyphOrder(font.getGlyphOrder())
    for name, g in new.items():
        if not isinstance(g, tuple): glyf.glyphs[name] = g
    for name, g in new.items():
        if isinstance(g, tuple): glyf.glyphs[name] = joined(g[0], glyf)
    for ch in torn:
        if varied: glyf.glyphs[named(ch)].components[0].flags |= 0x400
    for name in new: g = glyf.glyphs[name]; g.recalcBounds(glyf); hmtx[name] = (wide if name.startswith('uni') else 0), g.xMin
    for table in font['cmap'].tables:
        if table.isUnicode(): table.cmap = table.cmap | {ord(c): named(c) for c in rows}
    font['OS/2'].ulCodePageRange1 |= 1 << 19; font['OS/2'].ulUnicodeRange2 |= 1 << 20 | 1 << 24
    if varied:
        font['gvar'].variations.update(moves)
        if 'HVAR' in font: data = font['HVAR'].table.VarStore.VarData[0]; data.Item += [[0] * len(data.VarRegionIndex) for _ in new]; data.ItemCount = len(data.Item)
    return font


def small(font, codes):
    options = light(font); options.layout_features = ['rvrn']
    tool = subset.Subsetter(options); tool.populate(unicodes=codes); tool.subset(font); return font


def cut(job):
    data, codes, to = job; font = small(TTFont(BytesIO(data), recalcTimestamp=False), codes); font.flavor = 'woff2'; font.save(to); return to.stat().st_size
