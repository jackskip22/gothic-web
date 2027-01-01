from math import hypot
from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from pathops import Path as Shape
from make import light

def between(looks, stops, at):
    if at in stops: return looks[stops.index(at)]
    i = next(i for i, s in enumerate(stops) if s > at) - 1; t = (at - stops[i]) / (stops[i + 1] - stops[i])
    return [[[tuple(p + (q - p) * t for p, q in zip(a, b)) for a, b in zip(c, d)] for c, d in zip(e, f)] for e, f in zip(looks[i], looks[i + 1])]

def plain(points, near):
    k = 0
    while k < len(points) and len(points) > 3:
        for run in (1, 2):
            n = len(points); (a, b, i), *mid, (c, d, l) = (points[(k + m) % n] for m in range(-1, run + 1)); u, v = c - a, d - b; far = hypot(u, v)
            if n > run + 2 and i and l and far and all(j and abs((x - a) * v - (y - b) * u) <= near * far and 0 <= (x - a) * u + (y - b) * v <= far * far for x, y, j in mid):
                gone = {(k + m) % n for m in range(run)}; points[:] = [p for m, p in enumerate(points) if m not in gone]; k = max(0, k - 2); break
        else: k += 1
    return points
def alike(a, b, c, d): u, v = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1]); return u[0] * v[0] + u[1] * v[1] > .97 * hypot(*u) * hypot(*v)
def closed(points, least=2.9):
    k = 0
    while k < len(points) and len(points) > 4:
        n = len(points); a, b, c, d = (points[(k + m) % n] for m in range(-1, 3))
        if b[2] and c[2] and 0 < hypot(c[0] - b[0], c[1] - b[1]) < least and alike(a, b, c, d) and not alike(a, b, b, c):
            bend = lambda p: ((p[0] - a[0]) * (d[0] - p[0]) + (p[1] - a[1]) * (d[1] - p[1])) / max(1e-9, hypot(p[0] - a[0], p[1] - a[1]) * hypot(d[0] - p[0], d[1] - p[1])); points[k] = max(b, c, key=bend); points.pop((k + 1) % n); k = max(0, k - 2)
        else: k += 1
    return points
def straight(font, names, near=1.05):
    for name in names:
        g = font['glyf'][name]
        if g.numberOfContours < 1: continue
        spots, flags, ends, start = [], [], [], 0
        for end in g.endPtsOfContours: ring = plain(closed([(*p, f & 1) for p, f in zip(g.coordinates[start:end + 1], g.flags[start:end + 1])]), near); start = end + 1; spots += [p[:2] for p in ring]; flags += [p[2] for p in ring]; ends.append(len(spots) - 1)
        g.coordinates, g.flags, g.endPtsOfContours = GlyphCoordinates(spots), bytearray(flags), ends; g.recalcBounds(font['glyf']); font['hmtx'][name] = font['hmtx'][name][0], g.xMin
def drawn(path, pen, near=.3):
    for ring in path.contours:
        parts = [(what, points) for what, points in ring.segments if what != 'closePath']; on = [(*points[-1], what != 'curveTo', what, points) for what, points in parts]
        if len(on) > 1 and on[0][:2] == on[-1][:2]: on.pop(0)
        k = 0
        while k < len(on) and len(on) > 3:
            (a, b, *_), (x, y, line, *_), (c, d, next_, *_) = on[k - 1], on[k], on[(k + 1) % len(on)]; u, v = c - a, d - b; far = hypot(u, v)
            if line and next_ and far and abs((x - a) * v - (y - b) * u) <= near * far and 0 <= (x - a) * u + (y - b) * v <= far * far: on.pop(k); k = max(0, k - 2)
            else: k += 1
        for k in range(len(on) - 1, -1, -1):
            n = len(on); before, start, end, after = on[k - 2], on[k - 1], on[k % n], on[(k + 1) % n]
            if n < 5 or not end[2] or hypot(end[0] - start[0], end[1] - start[1]) > 1.5: continue
            into, out = before if start[2] else start[4][-2], after if after[2] else after[4][0]
            if alike(into, start, end, out) and (start[2] or after[2]): on.pop(k - 1 if start[2] else k)
        pen.moveTo(on[-1][:2])
        for x, y, _, what, points in on: pen.curveTo(*points) if what == 'curveTo' else pen.lineTo((x, y))
        pen.closePath()
def outline(rings, size, slack=.6):
    edge = sum(hypot(c[-1][0] - c[0][0], c[-1][1] - c[0][1]) for r in rings for c in r)
    for step, off in (*((n, 0) for n in (0, 1, 2, 4, 8)), (0, .01), (0, .03)):
        path = Shape(); pen = path.getPen()
        for n, ring in enumerate(rings):
            near = (lambda p, d=n * off: (p[0] + d, p[1] + d)) if not step else lambda p: (round(p[0] * step) / step, round(p[1] * step) / step); pen.moveTo(near(ring[0][0]))
            for piece in ring: pen.lineTo(near(piece[1])) if len(piece) == 2 else pen.curveTo(*map(near, piece[1:]))
            pen.closePath()
        path.simplify(fix_winding=True, keep_starting_points=False, clockwise=False)
        if abs(abs(path.area) - size) < 120 + edge * slack: return path

def eastern(ch): return len(ch) == 1 and ch >= '\u2e80'
def otf(ttf, looks, stops, at, to, k=1):
    font = TTFont(ttf, recalcTimestamp=False); names = font.getBestCmap(); made = {}; shapes = font.getGlyphSet()
    for name in font.getGlyphOrder():
        pen = T2CharStringPen(font['hmtx'][name][0], None); ch = name if name in looks else next((chr(c) for c, n in names.items() if n == name and chr(c) in looks), None)
        if ch:
            flat = Shape(); shapes[name].draw(flat.getPen(glyphSet=shapes)); path = outline(between(looks[ch], stops, at), abs(flat.area), .6 * k if eastern(ch) else .6 if k == 1 else .9)
            if path is None: raise ValueError(f'{ttf}: {ch}, {abs(flat.area):.0f} in the TTF')
            drawn(path, pen) if not eastern(ch) else path.draw(pen)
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
    options = light(font); options.flavor = 'woff2'; options.layout_features = list(features)
    if signs is None: font.flavor = 'woff2'; font.save(to); return
    'GDEF' in font and features == ('kern',) and setattr(font['GDEF'].table, 'GlyphClassDef', None); tool = subset.Subsetter(options); tool.populate(unicodes=signs); tool.subset(font); font.flavor = 'woff2'; font.save(to)

def ranges(signs):
    out = []; signs = sorted(signs)
    for c in signs:
        if out and c == out[-1][1] + 1: out[-1][1] = c
        else: out.append([c, c])
    return ','.join(f'U+{a:X}' if a == b else f'U+{a:X}-{b:X}' for a, b in out)
