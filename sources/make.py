from math import hypot, pi, tan
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union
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

def glyph(shape):
    g = Glyph(); rings = []
    for part in parts(shape):
        if part.area < 60: continue
        part = orient(part, -1)
        for ring in (part.exterior, *part.interiors):
            points, last = [], None
            for x, y, on in bend(ring.simplify(.4)):
                p = round(x), round(y)
                if p != last: points.append((p, on)); last = p
            if len(points) > 1 and points[0][0] == points[-1][0]: points.pop()
            if len(points) > 2: rings.append(points)
    g.numberOfContours = len(rings)
    if not rings: return g
    g.coordinates = GlyphCoordinates([p for r in rings for p, _ in r]); g.flags = bytearray(on for r in rings for _, on in r)
    g.endPtsOfContours = [sum(map(len, rings[:i + 1])) - 1 for i in range(len(rings))]; g.program = Program(); g.program.fromBytecode(b'')
    return g

SLICES = {'symbols': lambda c: chr(c) in SYMBOLS, 'latin': lambda c: c < 0x3000, 'kana': lambda c: 0x3000 <= c < 0x4e00 or c >= 0xff00, 'kanji-1': lambda c: chr(c) in COMMON, 'kanji-2': lambda c: chr(c) in MIDDLE, 'kanji-3': lambda c: chr(c) in UPPER, 'kanji-4': lambda c: 0x4e00 <= c < 0xff00}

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
    plain = family.replace(' ', '')
    fb.setupNameTable(dict(copyright='Copyright 2026 The Gothic Web Project Authors (https://github.com/jackskip22/gothic-web)', familyName=family, styleName=look, uniqueFontIdentifier=f'{plain}-{look} {number}', fullName=family if look == 'Regular' else f'{family} {look}', version='Version ' + number, psName=f'{plain}-{look}', designer='Jack Skipworth', vendorURL='https://rapier.website', licenseDescription='This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org', licenseInfoURL='https://openfontlicense.org'))

def sliced(path, out, file, family, weight, slices=SLICES):
    css, done = [], set()
    for name, wanted in slices.items():
        piece = TTFont(path); codes = [c for c in piece.getBestCmap() if wanted(c) and c not in done]; done |= set(codes)
        options = subset.Options(); options.layout_features = ['*']; options.name_IDs = ['*']; options.notdef_outline = True
        worker = subset.Subsetter(options); worker.populate(unicodes=codes); worker.subset(piece); piece.flavor = 'woff2'; piece.save(out / 'fonts/webfonts' / f'{file}-{name}.woff2')
        css.append(f"@font-face{{font-family:'{family}';font-weight:{weight};font-display:swap;src:url(fonts/webfonts/{file}-{name}.woff2) format('woff2');unicode-range:{spans(codes)}}}")
    return css
