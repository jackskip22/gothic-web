from math import hypot
from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont
from pathops import Path as Shape

def between(looks, stops, at):
    if at in stops: return looks[stops.index(at)]
    i = next(i for i, s in enumerate(stops) if s > at) - 1; t = (at - stops[i]) / (stops[i + 1] - stops[i])
    return [[[tuple(p + (q - p) * t for p, q in zip(a, b)) for a, b in zip(c, d)] for c, d in zip(e, f)] for e, f in zip(looks[i], looks[i + 1])]

def outline(rings, size, slack=.6):
    edge = sum(hypot(c[-1][0] - c[0][0], c[-1][1] - c[0][1]) for r in rings for c in r)
    for step in (0, 1, 2, 4, 8):
        near = (lambda p: p) if not step else lambda p: (round(p[0] * step) / step, round(p[1] * step) / step); path = Shape(); pen = path.getPen()
        for ring in rings:
            pen.moveTo(near(ring[0][0]))
            for piece in ring: pen.lineTo(near(piece[1])) if len(piece) == 2 else pen.curveTo(*map(near, piece[1:]))
            pen.closePath()
        path.simplify(fix_winding=True, keep_starting_points=False, clockwise=False)
        if abs(abs(path.area) - size) < 120 + edge * slack: return path

def otf(ttf, drawn, stops, at, to, k=1):
    font = TTFont(ttf, recalcTimestamp=False); names = font.getBestCmap(); made = {}; shapes = font.getGlyphSet()
    for name in font.getGlyphOrder():
        pen = T2CharStringPen(font['hmtx'][name][0], None); ch = name if name in drawn else next((chr(c) for c, n in names.items() if n == name and chr(c) in drawn), None)
        if ch:
            flat = Shape(); shapes[name].draw(flat.getPen(glyphSet=shapes)); path = outline(between(drawn[ch], stops, at), abs(flat.area), .6 if k == 1 else .9)
            if path is None: raise ValueError(f'{ttf}: {ch}')
            path.draw(pen)
        elif name == '.notdef':
            for r in ([(80, 0), (520, 0), (520, 710), (80, 710)], [(140, 60), (140, 650), (460, 650), (460, 60)]): r = [(x * k, y * k) for x, y in r]; pen.moveTo(r[0]); [pen.lineTo(p) for p in r[1:]]; pen.closePath()
        made[name] = pen.getCharString()
    ps = font['name'].getDebugName(6); fb = FontBuilder(font=font); fb.isTTF = False
    for tag in ('glyf', 'loca', 'gasp', 'fpgm', 'prep', 'cvt '):
        if tag in font: del font[tag]
    fb.setupCFF(ps, {'FullName': font['name'].getDebugName(4), 'FamilyName': font['name'].getDebugName(1), 'version': font['name'].getDebugName(5).removeprefix('Version ')}, made, {}); fb.setupMaxp(); font['post'].formatType = 3; font.sfntVersion = 'OTTO'
    for name in font.getGlyphOrder(): box = made[name].calcBounds(None); font['hmtx'][name] = font['hmtx'][name][0], round(box[0]) if box else 0
    font.save(to)

ACCENTS = 'ccmp', 'mark', 'mkmk'
def cut(font, to, signs=None, features=('kern',)):
    options = subset.Options(); options.flavor = 'woff2'; options.layout_features = list(features); options.notdef_outline = True; options.name_IDs = ['*']; options.recalc_timestamp = False
    if signs is None: font.flavor = 'woff2'; font.save(to); return
    'GDEF' in font and features == ('kern',) and setattr(font['GDEF'].table, 'GlyphClassDef', None); tool = subset.Subsetter(options); tool.populate(unicodes=signs); tool.subset(font); font.flavor = 'woff2'; font.save(to)

def ranges(signs):
    out = []; signs = sorted(signs)
    for c in signs:
        if out and c == out[-1][1] + 1: out[-1][1] = c
        else: out.append([c, c])
    return ','.join(f'U+{a:X}' if a == b else f'U+{a:X}-{b:X}' for a, b in out)
