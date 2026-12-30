from math import hypot, pi, tan
from statistics import fmean as mean
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from pathops import FillType, Path as Shape
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union
from accents import ABOVE, BELOW, LOOSE
from rounds import flowing, points as curved
from rules import COMMON, MIDDLE, SYMBOLS, UPPER, VERSION
from styles import QUARTER, parts

def bend(ring):
    ring = list(ring.coords)[:-1]; n = len(ring); out = []; step = pi / 2 / QUARTER
    way = [(ring[(i + 1) % n][0] - ring[i][0], ring[(i + 1) % n][1] - ring[i][1]) for i in range(n)]
    turn = []
    for i in range(n):
        (a, b), (c, d) = way[i - 1], way[i]; far = hypot(a, b) * hypot(c, d); turn.append((a * d - b * c) / far if far else 0)
    for i in range(n):
        x, y = ring[i]; out.append((x, y, 1)); s, e = turn[i], turn[(i + 1) % n]; far = hypot(*way[i])
        if s * e > 0 and far < 60 and all(.08 < abs(v) < .46 for v in (s, e)) and max(abs(s), abs(e)) > .3:
            lift = far / 2 * tan(step / 2) / far * (1 if s > 0 else -1); out.append((x + way[i][0] / 2 + way[i][1] * lift, y + way[i][1] / 2 - way[i][0] * lift, 0))
    return out

def glyph(shape, smooth=False):
    g = Glyph(); rings = []
    for part in parts(shape):
        if part.area < 60: continue
        part = orient(part, -1)
        for ring in (part.exterior, *part.interiors):
            points, last = [], None
            for x, y, on in smooth and (made := flowing(list(ring.simplify(.02).coords)[:-1], 1.5)) and curved(made) or bend(ring.simplify(.4)):
                p = round(x), round(y)
                if p != last: points.append((p, on)); last = p
            if len(points) > 1 and points[0][0] == points[-1][0]: points.pop()
            if len(points) > 2: rings.append(points)
    g.numberOfContours = len(rings)
    if not rings: return g
    g.coordinates = GlyphCoordinates([p for r in rings for p, _ in r]); g.flags = bytearray(on for r in rings for _, on in r)
    g.endPtsOfContours = [sum(map(len, rings[:i + 1])) - 1 for i in range(len(rings))]; g.program = Program(); g.program.fromBytecode(b'')
    return g

SLICES = {'accents': lambda c: chr(c) in LOOSE or chr(c).isascii() and chr(c).isalpha() or chr(c) in 'ıĮį', 'symbols': lambda c: chr(c) in SYMBOLS, 'latin': lambda c: c < 0x3000 and chr(c) not in LOOSE, 'kana': lambda c: 0x3000 <= c < 0x4e00 or c >= 0xff00, 'kanji-1': lambda c: chr(c) in COMMON, 'kanji-2': lambda c: chr(c) in MIDDLE, 'kanji-3': lambda c: chr(c) in UPPER, 'kanji-4': lambda c: 0x4e00 <= c < 0xff00}

MARKS = 'ccmp', 'mark', 'mkmk'
PAGES = {'cp1252': 0, 'cp1250': 1, 'cp1251': 2, 'cp1253': 3, 'cp1254': 4, 'cp1255': 5, 'cp1256': 6, 'cp1257': 7, 'cp1258': 8, 'cp874': 16, 'cp869': 48, 'cp866': 49, 'cp865': 50, 'cp864': 51, 'cp863': 52, 'cp862': 53, 'cp861': 54, 'cp860': 55, 'cp857': 56, 'cp855': 57, 'cp852': 58, 'cp775': 59, 'cp737': 60, 'cp850': 62, 'cp437': 63}

def pages(font):
    has = set(font.getBestCmap()); bits = (1 << 17) * (sum(0x3040 <= c < 0xa000 for c in has) >= 500)
    for page, bit in PAGES.items():
        full = {ord(c) for b in range(0x20, 0x100) if (c := bytes([b]).decode(page, 'ignore')) and c.isprintable()}
        if {c for c in full if chr(c).isalpha() and chr(c) not in 'ªµºƒ'} <= has and len(full & has) >= .85 * len(full): bits |= 1 << bit
    font['OS/2'].ulCodePageRange1, font['OS/2'].ulCodePageRange2 = bits & 0xffffffff, bits >> 32

def unhinted(font):
    gasp = font['gasp'] = newTable('gasp'); gasp.version, gasp.gaspRange = 1, {0xffff: 0xf}
    prep = font['prep'] = newTable('prep'); prep.program = Program(); prep.program.fromBytecode(b'\xb8\x01\xff\x85\xb0\x04\x8d')

def stat(font, weights, bold=None, more=()):
    buildStatTable(font, [dict(tag='wght', name='Weight', values=[dict(value=w, name=n, flags=2 * (w == 400), **({'linkedValue': bold} if bold and w == 400 else {})) for w, n in weights.items()]), *more], elidedFallbackName=2, macNames=False)

def crossed(shapes, name):
    areas = []
    for fill in (FillType.WINDING, FillType.EVEN_ODD): path = Shape(fillType=fill); shapes[name].draw(path.getPen(glyphSet=shapes)); path.simplify(); areas.append(abs(path.area))
    return abs(areas[0] - areas[1]) > .005

def overlaps(font):
    looks = [font.getGlyphSet(location={'wght': w}) for w in ({font['fvar'].axes[0].defaultValue, font['fvar'].axes[0].maxValue} if 'fvar' in font else [None])]
    for name in font.getGlyphOrder():
        if not (g := font['glyf'][name]).numberOfContours: continue
        over = any(crossed(shapes, name) for shapes in looks)
        if g.isComposite(): g.components[0].flags = g.components[0].flags & ~0x400 | 0x400 * over
        else: g.flags[0] = g.flags[0] & ~flagOverlapSimple | flagOverlapSimple * over

def based(font):
    names, table, hmtx = font.getBestCmap(), font['glyf'], font['hmtx']; rows = {}
    for tag, a, b in (('hani', 0x4e00, 0xa000), ('hang', 0xac00, 0xd7a4), ('kana', 0x3041, 0x30fb)):
        inked = [names[c] for c in range(a, b) if c in names]; rows[tag] = [round(mean(getattr(table[n], k) for n in inked)) for k in ('yMin', 'yMax', 'xMin', 'xMax')] + [round(mean(hmtx[n][0] for n in inked))]
    foot = round(sum(rows['hani'][:2]) / 2) - font['head'].unitsPerEm // 2; rows |= {'DFLT': rows['hani'], 'latn': rows['hani']}; line = lambda tag: f"{tag} {'romn' if tag == 'latn' else 'ideo'} "
    across = ', '.join(f'{line(t)}{low} {high} {foot} {foot + font['head'].unitsPerEm} 0' for t, (low, high, *_) in sorted(rows.items())); down = ', '.join(f'{line(t)}{left} {right} 0 {wide} {-foot}' for t, (_, _, left, right, wide) in sorted(rows.items())); tags = 'icfb icft ideo idtp romn'
    addOpenTypeFeaturesFromString(font, f'table BASE {{ HorizAxis.BaseTagList {tags}; HorizAxis.BaseScriptList {across}; VertAxis.BaseTagList {tags}; VertAxis.BaseScriptList {down}; }} BASE;', tables=['BASE'])

def anchors(font, kern, boxes=None, tabular=()):
    names, table = font.getBestCmap(), font['glyf']; group = lambda codes: '[' + ' '.join(names[c] for c in codes) + ']'
    box = lambda c: boxes[c] if boxes else (table[names[c]].xMin, table[names[c]].yMin, table[names[c]].xMax, table[names[c]].yMax)
    tops, lows = [ord(c) for c in ABOVE], [ord(c) for c in BELOW]; bases = [c for c in sorted(names) if (0x41 <= c < 0x250 or 0x1e00 <= c < 0x1f00) and chr(c).isalpha() and chr(c) not in 'ªµº']
    middle = lambda c: round((box(c)[0] + box(c)[2]) / 2); spot = lambda c, y: f'<anchor {middle(c)} {round(y)}>'
    fea = ['languagesystem DFLT dflt; languagesystem latn dflt;', f'table GDEF {{ GlyphClassDef {group(bases)}, , {group(tops + lows)}, ; }} GDEF; @TOP = {group(tops)};']
    fea += [f'markClass {names[c]} {spot(c, box(c)[1])} @top;' for c in tops] + [f'markClass {names[c]} {spot(c, box(c)[3])} @low;' for c in lows]
    fea += [f"lookup dotless {{ sub {names[ord('i')]} by {names[ord('ı')]}; sub {names[ord('j')]} by {names[ord('ȷ')]}; }} dotless; lookup clawed {{ sub {names[ord('į')]} by {names[ord('ı')]} {names[0x328]}; }} clawed;"]
    fea += [f"feature ccmp {{ lookupflag UseMarkFilteringSet @TOP; sub {group(map(ord, 'ij'))}' lookup dotless @TOP; sub {names[ord('į')]}' lookup clawed @TOP; }} ccmp;"]
    fea += ['feature mark {', *(f'pos base {names[c]} {spot(c, max(box(c)[3] + 40, 560))} mark @top {spot(c, min(0, box(c)[1] - 18))} mark @low;' for c in bases), '} mark;']
    fea += ['feature mkmk {', *(f'pos mark {names[c]} {spot(c, box(c)[3] + 36)} mark @top;' for c in tops), *(f'pos mark {names[c]} {spot(c, box(c)[1] - 24)} mark @low;' for c in lows), '} mkmk;']
    if tabular: fea.append('feature tnum { ' + ' '.join(f'sub {names[ord(c)]} by {names[ord(c)]}.tnum;' for c in tabular) + ' } tnum;')
    addOpenTypeFeaturesFromString(font, '\n'.join([*fea, f'feature kern {{ {kern} }} kern;']), tables=['GDEF', 'GSUB', 'GPOS'])

def light(font):
    options = subset.Options(); options.name_IDs = ['*'] if 'fvar' in font else list(range(26)); options.notdef_outline = True; options.recalc_timestamp = False; options.drop_tables += ['BASE', 'gasp', 'prep']
    if 'fvar' not in font and 'STAT' in font: del font['STAT']
    font['name'].setName(font['name'].getDebugName(4).removesuffix(' Regular'), 4, 3, 1, 0x409); font['name'].removeNames(nameID=25)
    for name in font.getGlyphOrder() if 'fvar' in font else ():
        if (g := font['glyf'][name]).numberOfContours > 0: g.flags[0] |= flagOverlapSimple
    return options

def spans(codes):
    out = []
    for c in sorted(codes):
        if out and c == out[-1][1] + 1: out[-1][1] = c
        else: out.append([c, c])
    return ','.join(f'U+{a:X}' if a == b else f'U+{a:X}-{b:X}' for a, b in out)

def turns(ring, x, y):
    n = 0
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        if (b <= y) != (d <= y) and (a + (y - b) * (c - a) / (d - b) > x): n += 1 if d > b else -1
    return n

def sound(ring):
    if Polygon(ring).is_valid: return [ring]
    faces = polygonize(unary_union(LineString(ring + ring[:1]))); kept = [f for f in faces if f.area > .5 and turns(ring, *f.representative_point().coords[0])]
    return [list(p.exterior.coords)[:-1] for p in parts(unary_union(kept).buffer(.05, join_style='mitre')) if not p.interiors] or [list(f.exterior.coords)[:-1] for f in kept]

def named(ch): return ('uni%04X' if ord(ch) < 0x10000 else 'u%X') % ord(ch)

def titled(fb, family, look, number=VERSION):
    plain = family.replace(' ', ''); own = look in ('Regular', 'Bold', 'Italic')
    fb.setupNameTable(dict(copyright='Copyright 2026 The Gothic Web Project Authors (https://github.com/jackskip22/gothic-web)', familyName=family if own else f'{family} {look}', styleName=look if own else 'Regular', uniqueFontIdentifier=f'{plain}-{look} {number}', fullName=f'{family} {look}', version='Version ' + number, psName=f'{plain}-{look}', designer='Jack Skipworth', vendorURL='https://rapier.website', licenseDescription='This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org', licenseInfoURL='https://openfontlicense.org'))
    if not own: fb.font['name'].setName(family, 16, 3, 1, 0x409); fb.font['name'].setName(look, 17, 3, 1, 0x409)

def sliced(path, out, file, family, weight, slices=SLICES):
    css, done = [], set()
    for name, wanted in slices.items():
        piece = TTFont(path); codes = [c for c in piece.getBestCmap() if wanted(c) and c not in done]; done |= set(codes) if name != 'accents' else set()
        options = light(piece); options.layout_features = MARKS if name == 'accents' else ['kern', 'tnum', 'rvrn']
        if name != 'accents': piece['GDEF'].table.GlyphClassDef = None
        worker = subset.Subsetter(options); worker.populate(unicodes=codes); worker.subset(piece); piece.flavor = 'woff2'; piece.save(out / 'fonts/webfonts' / f'{file}-{name}.woff2')
        css.append(f"@font-face{{font-family:'{family}';font-weight:{weight};font-display:swap;src:url(fonts/webfonts/{file}-{name}.woff2) format('woff2');unicode-range:{spans(codes)}}}")
    return css
