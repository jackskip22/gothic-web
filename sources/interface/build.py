from concurrent.futures import ProcessPoolExecutor
from math import hypot
from pathlib import Path
from fontTools import subset
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib import build as merge, instancer
from fontTools.varLib.featureVars import addFeatureVariations
from shapely.geometry import Polygon
from fontTools.varLib.models import normalizeValue
from shapely.ops import unary_union
from accents import SECOND_KIT, extra
from kern import kerned, written
from level import clean, even
from make import MARKS, SLICES, anchors, glyph as traced, named, overlaps, pages, sliced, sound, stat, titled, unhinted
from rules import PICTURES, ROUND, SHAPES, VERSION
from styles import rounded, swollen
from title import build as title
from .pen import draw, kind
from .room import black, heavy
from .rules import BOLD, CAPITAL, CLEAR, CLIMB, CROWDED, CLOSE, DOWN, HANG, EM, ENGLISH, EVEN, FACE, FAMILY, FAT, FOOT, GRID, INSTANCES, LEAN, LITTLE, LITTLE_PEN, MARGIN, MARK, NEAR, ONE, PEN, SHARE, SIDE, SLANT, SMALL, SPEECH, THIN, TWO, UP, WEIGHTS, WIDER, WORD, between

HERE = Path(__file__).parent
PLAIN = FAMILY.replace(' ', '')

VOICED = dict(zip('がぎぐげござじずぜぞだぢづでどばびぶべぼガギグゲゴザジズゼゾダヂヅデドバビブベボヴゞヾゔ', 'かきくけこさしすせそたちつてとはひふへほカキクケコサシスセソタチツテトハヒフヘホウゝヽう'))
RINGED = dict(zip('ぱぴぷぺぽパピプペポ', 'はひふへほハヒフヘホ'))
SMALLER = dict(zip('ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶゕゖ', 'あいうえおつやゆよわアイウエオツヤユヨワカケかけ'))
TICKS = {300: [['!', (92, -3), (92.6, 8)], ['!', (102, -3), (102.6, 8)]], 700: [['!', (84.6, -3), (85.2, 10)], ['!', (102, -3), (102.6, 10)]], 900: [['!', (80.6, -3), (81.2, 10)], ['!', (100.6, -3), (101.2, 10)]]}
RING = {300: [['o', (89, -3), (102, -3), (102, 10), (89, 10), (89, -3)]], 700: [['o', (83, -3), (102, -3), (102, 17), (83, 17), (83, -3)]], 900: [['o', (82.4, -3), (101.4, -3), (101.4, 17), (82.4, 17), (82.4, -3)]]}

def read(name, plain):
    found = {}
    for row in filter(None, (HERE / 'letters' / name).read_text(encoding='utf-8').splitlines()):
        ch, _, rest = row.partition(' ')
        box, width, ease = FACE, EM, (1, 1)
        if plain:
            size, _, rest = rest.partition(' '); size = int(size) * 10
            box, width = (SIDE, FOOT, SIDE + size, CAPITAL), size + 2 * SIDE
        if rest.startswith('@'): size, _, rest = rest.partition(' '); ease = tuple(map(float, size[1:].split(',')))
        lines = [[c for c in '!*o' if c in line] + [tuple(map(float, p.split(','))) for p in line.strip(' !*o').split()] for line in rest.split(';')]
        if ch in found: raise SystemExit('twice: ' + ch)
        found[ch] = lines, box, width, ease
    return found

def joined(lines):
    lines = [list(l) for l in lines]; near = lambda a, b: abs(a[0] - b[0]) < 1.6 and abs(a[1] - b[1]) < 1.6; again = True
    while again:
        again = False
        for i in range(len(lines)):
            for k in range(i + 1, len(lines)):
                a, b = lines[i], lines[k]
                if isinstance(a[0], str) or isinstance(b[0], str) or near(a[0], a[-1]) or near(b[0], b[-1]): continue
                pair = next(((p, q) for p in (a, a[::-1]) for q in (b, b[::-1]) if near(p[-1], q[0])), None)
                if not pair: continue
                p, q = pair; spot = q[0]
                if sum(near(spot, e) for l in lines if not isinstance(l[0], str) for e in (l[0], l[-1])) != 2: continue
                (x, y), (u, v), (s, t) = p[-2], spot, q[1]; one, two = (u - x, v - y), (s - u, t - v)
                far = ((one[0] ** 2 + one[1] ** 2) * (two[0] ** 2 + two[1] ** 2)) ** .5
                if one[0] * two[0] + one[1] * two[1] < -.8 * far or abs(one[0] * two[1] - one[1] * two[0]) < .25 * far or kind(p[-2], spot, FACE) == kind(spot, q[1], FACE) == 'bar': continue
                lines[i] = p[:-1] + q; del lines[k]; again = True; break
            if again: break
    return lines

def met(lines):
    lines = [list(l) for l in lines]; plain = [i for i, l in enumerate(lines) if not isinstance(l[0], str)]; old = [list(l) for l in lines]
    for i in plain:
        if len(lines[i]) < 2 or old[i][0] == old[i][-1]: continue
        for tip, next_ in ((0, 1), (-1, -2)):
            (x, y), (u, v) = old[i][tip], old[i][next_]; best = None
            for k in plain:
                for (a, b), (c, d) in zip(old[k], old[k][1:]):
                    if k == i: continue
                    den = (x - u) * (d - b) - (y - v) * (c - a); far = hypot(x - u, y - v); span = hypot(c - a, d - b)
                    if not span or not far or abs(den) < .3 * far * span: continue
                    t = ((a - u) * (d - b) - (b - v) * (c - a)) / den; s = ((a - u) * (y - v) - (b - v) * (x - u)) / den; off = abs(t - 1) * far
                    if -2.5 <= s * span <= span + 2.5 and off < NEAR and (best is None or off < best[0]): best = off, (u + (x - u) * t, v + (y - v) * t)
            if best and best[0] > .05: lines[i][tip] = best[1]
    return lines

def hung(lines, box):
    lines = joined(met(lines))
    out = [list(l) for l in lines]
    for i, line in enumerate(lines):
        if len(line) < 2 or isinstance(line[0], str): continue
        (x, y), (u, v) = line[0], line[1]
        if abs(x - u) > 3 or v - y < 25 or y < 3: continue
        for other in lines:
            if other is line or isinstance(other[0], str): continue
            for a, b in zip(other, other[1:]):
                if a[1] > b[1]: a, b = b, a
                if b[1] - a[1] < 8 or abs(b[0] - a[0]) < 6 or kind(a, b, box) != 'post' or not min(a[0], b[0]) - 1 <= x <= max(a[0], b[0]) + 1: continue
                at = a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0]) + 5
                if abs(at - y) < 16 and at < b[1] + 6: out[i][0] = x, at
    return out

def speech(lines, start):
    sizes = [[p[0] for p in l if not isinstance(p, str)] for l in lines]; left = [max(x) <= 46 for x in sizes]; high, low = max(max(x) for x, l in zip(sizes, left) if l), min(min(x) for x, l in zip(sizes, left) if not l)
    by = lambda x, l: x * min(1, WORD / high) if l else start + (x - low) * (100 - start) / (100 - low)
    return [[p if isinstance(p, str) else (by(p[0], l), p[1]) for p in line] for line, l in zip(lines, left)], left

def standing(name):
    return {row[0]: (float((parts := row[2:].split(' ', 1))[0]), [[tuple(map(float, p.split(','))) for p in line.split()] for line in parts[1].split(';')] if parts[1] else []) for row in (HERE / 'letters' / name).read_text(encoding='utf-8').splitlines()}

def bold(lines, box, share, stands, marks, crowded):
    plain = [l for l in lines if l[0] not in MARK]; dots = [l for l in lines if l[0] in MARK]; pen = PEN[700][0]
    if stands: apart, pens = stands[1], [(stands[0],) * 2] * len(plain)
    else: apart, pens = heavy(plain, box, pen * share, crowded, [(l[1:], pen * BOLD[700][l[0]]) for l in [*dots, *marks]]) if plain else ([], [])
    return [*apart, *dots, *marks], pens

def held(lines, like, box, cut, pens):
    for _ in range(6 if lines else 0):
        reach = [x - LEAN * (y - (box[1] + box[3]) / 2) for q in draw(lines, box, 900, pens, like, cut) for x, y in q]; low, high = min(reach), max(reach); left, right = max(low, MARGIN), min(high, EM - MARGIN)
        if left - low < .3 and high - right < .3: break
        wide = (right - left) / (high - low); size = (box[2] - box[0] - pens[0][0]) / GRID; first = box[0] + pens[0][0] / 2; lines = [[((left + (first + x * size - low) * wide - first) / size, y) for x, y in l] for l in lines]
    return lines

def blackest(lines, box, stands, marks, least, seven):
    plain = [l for l in lines if l[0] not in MARK]; dots = [l for l in lines if l[0] in MARK]
    if stands: apart, pens = stands[1], [(stands[0],) * 2] * len(plain)
    else: apart, pens = black(plain, WIDER[box], box, [(l[1:], BOLD[900][l[0]]) for l in [*dots, *marks]], least, seven) if plain else ([], [])
    return [*held(apart, plain, WIDER[box], box, pens), *dots, *marks], pens

def under(lines, box, own):
    for x, y in sorted(((x, y) for x in range(94, 58, -2) for y in range(94, 78, -2)), key=lambda s: -s[0] * s[1] ** 1.4):
        body = [[(p * x / 100, 100 - y + q * y / 100) for p, q in line] for line in lines]
        drawn = [Polygon(q).buffer(0) for q in draw(body + own, box, 300)]; n = sum(len(m) - 2 for m in own)
        if unary_union(drawn[:-n]).distance(unary_union(drawn[-n:])) >= CLEAR: break
    return body

def both(job):
    ch, lines, box, share, marks, stands = job; marks = marks or {300: [], 700: [], 900: []}; crowded = 0x4e00 <= ord(ch) < 0xff00
    if marks[300]: lines = under(lines, box, marks[300])
    seven, pens = bold(lines, box, share, stands[700], marks[700], CROWDED[700]); least = (PEN[300][0] + (pens[0][0] - PEN[300][0]) * (dict(EVEN)[700] - 300) / 600) * CLIMB if crowded else None
    between = [[tuple(a + (b - a) * (dict(EVEN)[700] - 300) / 600 for a, b in zip(p, r)) for p, r in zip(l, h)] for l, h in zip(lines, seven)] if crowded else None; nine, thick = blackest(lines, box, stands[900], marks[900], least, between); return ch, ({300: lines + marks[300], 700: seven, 900: nine}, box, EM, {700: pens, 900: thick})

def wide(entry):
    lines, box, width, ease = entry; shift = (EM - width) // 2
    return lines, (box[0] + shift, box[1], box[2] + shift, box[3]), EM, ease

class Drawn(dict): pass

def second():
    out = {}
    texts = [row.split(' ', 1) for row in (HERE / 'letters/latin-second.txt').read_text(encoding='utf-8').splitlines()]
    for ch, row in [*texts, *extra(texts, SECOND_KIT)]:
        wide, _, rest = row.split(' ', 2); looks = [[[(float(x), CAPITAL - float(y)) for x, y in (p.split(',') for p in q[2:].split())] for q in look.split('; ')] for look in rest.split(' | ')]
        turn = [sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])) > 0 for q in looks[-1]]
        out[ch] = Drawn({w: [[(x + SLANT * (y - CAPITAL / 2), y) for x, y in (q[::-1] if t else q)] for q, t in zip(look, turn)] for w, look in zip(THIN, looks)}), (0, FOOT, int(wide), CAPITAL), int(wide), (1, 1)
    return out

def mixed():
    if ENGLISH[0] == 'second': return second()
    def sized(kind): return {ch: (a, (*box[:2], (right := SIDE + round((box[2] - SIDE) * kind['narrow'])), box[3]), right + SIDE, ease) for ch, (a, box, _, ease) in read(f"latin-{kind['letters']}.txt", 1).items()}
    one, two = sized(ONE), sized(TWO); out = {}
    if ENGLISH[0] == ENGLISH[1]: return one
    for ch, (a, box, wide, ease) in one.items():
        b, other, full, soft = two[ch]
        if [len(l) for l in a] != [len(l) for l in b]: out[ch] = one[ch] if SHARE < .5 else two[ch]; continue
        blend = lambda p, q: p if isinstance(p, str) else tuple(map(between, p, q)); right = round(between(box[2], other[2]))
        out[ch] = [[blend(p, q) for p, q in zip(k, l)] for k, l in zip(a, b)], (*box[:2], right, box[3]), right + SIDE, blend(ease, soft)
    return out

def letters():
    found = mixed()
    for name, plain in (('latin-signs.txt', 1), ('signs.txt', 0), ('hiragana.txt', 0), ('katakana.txt', 0), ('kanji.txt', 0)):
        part = read(name, plain)
        if name == 'latin-signs.txt': part = {c: e for c, e in part.items() if c not in found}
        if set(part) & set(found): raise SystemExit('twice: ' + ''.join(set(part) & set(found)))
        found |= part
    for ch, entry in read('kanji-wiki.txt', 0).items(): found.setdefault(ch, entry)
    light, jobs, stands = {}, [], {700: standing('bold.txt'), 900: standing('black.txt')}
    for ch, (lines, box, width, ease) in found.items():
        if box != FACE: continue
        if 0x4e00 <= ord(ch) < 0xff00: lines = hung(lines, box)
        light[ch] = speech(lines, SPEECH[ch])[0] if ch in SPEECH else lines
        jobs.append((ch, light[ch], box, 1, None))
    jobs += [(ch, light[base], LITTLE, LITTLE_PEN, None) for ch, base in SMALLER.items()] + [(ch, light.get(ch, light[base]), FACE, 1, marks) for table, marks in ((VOICED, TICKS), (RINGED, RING)) for ch, base in table.items()]
    with ProcessPoolExecutor() as pool: found |= pool.map(both, [(*job, {w: s.get(job[0]) for w, s in stands.items()}) for job in jobs], chunksize=8)
    for code in range(0xff01, 0xff5f):
        if chr(code) not in found and chr(code - 0xfee0) in found: found[chr(code)] = wide(found[chr(code - 0xfee0)])
    found['￥'] = wide(found['¥'])
    return found

def pictures(chosen):
    out = {}
    for row in (HERE.parent / 'letters' / PICTURES).read_text(encoding='utf-8').splitlines():
        ch, rest = row.split(' ', 1)
        if ch not in chosen: continue
        size, *looks = rest.split(' | '); by = 1 / 1.28 if ch in SHAPES else 1; size = float(size) * by; side = (EM - size) / 2
        top = min(float(p.split(',')[1]) for look in looks[:2] for q in look.split('; ') for p in q[2:].split()); low = 860 / (860 - top) if top < -5 else 1
        spot = lambda p: (EM / 2 + ((p[0] * by - size / 2) + LEAN * (430 - p[1])) * low, (860 - p[1]) * low - 55)
        shapes = [swollen(swollen(unary_union([Polygon(r) for q in look.split('; ') for r in sound([spot(tuple(map(float, p.split(',')))) for p in q[2:].split()])]), 1, join_style='mitre'), -1, join_style='mitre') for look in looks[:2]]
        fat, thin = [traced(rounded(s, ROUND[ch]), True) if ch in ROUND else traced(s) for s in shapes]
        out[ch] = thin, fat
    return out

def glyph(contours):
    g = Glyph(); g.numberOfContours = len(contours)
    if not contours: return g
    points = [(round(x), round(y)) for c in contours for x, y in c]
    g.coordinates = GlyphCoordinates(points); g.flags = bytearray([1] * len(points)); g.flags[0] |= flagOverlapSimple
    g.endPtsOfContours = [sum(len(c) for c in contours[:i + 1]) - 1 for i in range(len(contours))]
    g.program = Program(); g.program.fromBytecode(b'')
    return g

def quads(entry, weight):
    lines, box, _, ease = entry
    if isinstance(lines, Drawn): return [[(x + box[0], y) for x, y in q] for q in lines[weight]]
    return draw(lines[weight], WIDER[box] if weight == 900 else box, weight, ease.get(weight, (1, 1)), lines[300], box) if isinstance(lines, dict) else draw(lines, box, weight, ease)

def settled():
    return {row[0]: {int(n): (int(x), int(y)) for n, x, y in (p.split(',') for p in row[2:].split())} for row in (HERE / 'letters/light.txt').read_text(encoding='utf-8').splitlines()}

def broad(q):
    sides = [hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(q, q[1:] + q[:1])]; return Polygon(q).area / max(sides[0] + sides[2], sides[1] + sides[3]) * 2

def fair(looks, lean):
    made = even(looks, lean, [(1, 2, .2), (1, 2, .6)])[2]; return made if all(abs(broad(p) / broad(q) - 1) < .04 for p, q in zip(made, looks[2])) else looks[2]

def levelled(entry, corners=None):
    if isinstance(entry[0], Drawn): return entry
    lean = SLANT if entry[1][1] == FOOT else LEAN; wide = (0, *entry[1][1:]), entry[2], (1, 1)
    if not isinstance(entry[0], dict): return Drawn(zip(THIN, even([quads(entry, w) for w in THIN], lean, [(1, 2, .2), (1, 2, .6)]))), *wide
    thin = [[(corners or {}).get(4 * n + k, p) for k, p in enumerate(q)] for n, q in enumerate(quads(entry, 300))]; heavy = fair([thin, thin, quads(entry, 700)], lean)
    on = lambda w: [[tuple(a + (b - a) * (dict(EVEN)[w] - 300) / 600 for a, b in zip(p, r)) for p, r in zip(u, v)] for u, v in zip(thin, heavy)]
    return Drawn({300: thin, 400: on(400), 700: on(700), 900: fair([thin, on(700), quads(entry, 900)], lean)}), *wide

def master(found, drawn, weight):
    names = {ord(c): named(c) for c in [*found, *drawn]} | {0x20: 'space', 0xa0: 'uni00A0', 0x3000: 'uni3000'}; fat = [named(c) + '.fat' for c in drawn]
    fb = FontBuilder(EM, isTTF=True)
    fb.setupGlyphOrder(['.notdef', *names.values(), *fat]); fb.setupCharacterMap(names)
    frame = [[[(0, 0), (GRID, 0), (GRID, GRID), (0, GRID), (0, 0)]], (SIDE, FOOT, SIDE + 500, CAPITAL)]
    if weight == 700:
        only = {named(c): e for c, e in found.items() if 700 in e[0]}; fb.setupGlyphOrder([*only]); fb.setupGlyf(outlines := {n: glyph(quads(e, 700)) for n, e in only.items()})
        for g in outlines.values(): g.recalcBounds(fb.font['glyf'])
        wide = {'.notdef': 600, 'space': 250, 'uni00A0': 250, 'uni3000': EM} | {named(c): e[2] for c, e in found.items()} | {n: EM for c in drawn for n in (named(c), named(c) + '.fat')}
        fb.setupHorizontalMetrics({n: (w, outlines[n].xMin if n in outlines else 0) for n, w in wide.items()}); return fb.font
    glyphs, widths = {'.notdef': glyph(draw(*frame, weight)), 'space': glyph([]), 'uni00A0': glyph([]), 'uni3000': glyph([])}, {'.notdef': 600, 'space': 250, 'uni00A0': 250, 'uni3000': EM}
    for ch, entry in found.items(): glyphs[named(ch)] = glyph(quads(entry, weight)); widths[named(ch)] = entry[2]
    for ch, (light, heavy) in drawn.items():
        for name, g in ((named(ch), light), (named(ch) + '.fat', heavy)): glyphs[name] = g; widths[name] = EM
    fb.setupGlyf(glyphs)
    for g in glyphs.values(): g.recalcBounds(fb.font['glyf'])
    fb.setupHorizontalMetrics({n: (widths[n], g.xMin if g.numberOfContours else 0) for n, g in glyphs.items()})
    fb.setupHorizontalHeader(ascent=UP, descent=-DOWN); titled(fb, FAMILY, WEIGHTS[weight])
    fb.setupOS2(version=4, sTypoAscender=UP, sTypoDescender=-DOWN, sTypoLineGap=0, usWinAscent=UP, usWinDescent=HANG, usWeightClass=weight, fsType=0, sxHeight=SMALL, sCapHeight=CAPITAL, fsSelection=0xC0)
    pages(fb.font); unhinted(fb.font); fb.setupPost(italicAngle=0); fb.updateHead(fontRevision=float(VERSION), created=3880864800, modified=3880864800)
    return fb.font

def merged(found, drawn):
    doc = DesignSpaceDocument(); axis = AxisDescriptor(); axis.name, axis.tag, axis.minimum, axis.default, axis.maximum = 'Weight', 'wght', 300, 300, 900; axis.map = EVEN; doc.addAxis(axis)
    for weight in PEN:
        s = SourceDescriptor(); s.font, s.location, s.name = master(found, drawn, weight), {'Weight': axis.map_forward(weight)}, str(weight); doc.addSource(s)
    for weight, style in sorted(INSTANCES.items()): doc.addInstanceDescriptor(familyName=FAMILY, styleName=style, location={'Weight': axis.map_forward(weight)}, postScriptFontName=f'{PLAIN}-{style}')
    font = merge(doc)[0]; still = [c for c in found if not font['gvar'].variations.get(named(c))]
    if still: raise SystemExit('one weight only: ' + ' '.join(still))
    latin = lambda weight: {c: (e[2], unary_union([Polygon(q).buffer(0) for q in quads(e, weight)])) for c, e in found.items() if ord(c) < 0x250 or c in '‘’“”ẞẀẁẂẃẄẅỲỳ'}
    pairs = kerned(latin(900), CLOSE, 150, latin(300))
    anchors(font, written(pairs, found, named)); places = {w: axis.map_forward(w) for w in title.LADDER}; spot = lambda w: normalizeValue(axis.map_forward(w), (300, 300, 900))
    runs, korean = title.added(font, places); rules = [([{'wght': (spot(FAT), 1.0)}], {named(c): named(c) + '.fat' for c in drawn}), *runs]
    addFeatureVariations(font, rules, featureTag='rvrn'); stat(font, dict(sorted(INSTANCES.items())), 700); overlaps(font); return font, rules, {w: (spot(w), korean[w]) for w in WEIGHTS}

def smoothed(font, drawn):
    for name in font.getGlyphOrder():
        g = font['glyf'][name]
        if name in drawn or g.numberOfContours <= 0 or not all(g.flags): continue
        spots, ends, _ = g.getCoordinates(font['glyf']); start, rings = 0, []
        for end in ends: rings += [r] if len(r := clean(list(spots[start:end + 1]))) > 2 else []; start = end + 1
        if sum(map(len, rings)) < len(spots): font['glyf'][name] = glyph(rings); font['glyf'][name].recalcBounds(font['glyf'])

def fixed(font, weight, style, rules, at, korean):
    out = instancer.instantiateVariableFont(font, {'wght': weight}, inplace=False, overlap=instancer.OverlapMode.KEEP_AND_SET_FLAGS)
    for conditions, swaps in rules:
        if any(low <= at <= high for low, high in (c['wght'] for c in conditions)):
            for table in out['cmap'].tables: table.cmap = {k: swaps.get(n, n) for k, n in table.cmap.items()}
    for name, own in korean.items():
        g = out['glyf'].glyphs[out.getBestCmap()[int(name[3:], 16)]] = own; g.recalcBounds(out['glyf']); out['hmtx'][out.getBestCmap()[int(name[3:], 16)]] = EM, g.xMin
    out['name'].names = [n for n in out['name'].names if n.nameID < 25 and n.nameID not in (16, 17)]; plain = style in ('Regular', 'Bold')
    for n, text in ((1, FAMILY if plain else f'{FAMILY} {style}'), (2, style if plain else 'Regular'), (3, f'{PLAIN}-{style} {VERSION}'), (4, f'{FAMILY} {style}'), (6, f'{PLAIN}-{style}')): out['name'].setName(text, n, 3, 1, 0x409)
    if not plain: out['name'].setName(FAMILY, 16, 3, 1, 0x409); out['name'].setName(style, 17, 3, 1, 0x409)
    out['OS/2'].usWeightClass = weight; out['OS/2'].fsSelection = 0xA0 if style == 'Bold' else 0xC0; out['head'].macStyle = int(style == 'Bold')
    options = subset.Options(); options.layout_features = ['kern', *MARKS]; options.name_IDs = ['*']; options.notdef_outline = True; options.glyph_names = True
    worker = subset.Subsetter(options); worker.populate(unicodes=list(out.getBestCmap())); worker.subset(out); removeOverlaps(out); smoothed(out, {out.getBestCmap()[int(name[3:], 16)] for name in korean}); overlaps(out); stat(out, {weight: style}); return out

def main(out, chosen):
    out = Path(out); found = letters(); drawn = pictures(chosen)
    with ProcessPoolExecutor() as pool: corners = settled(); found = dict(zip(found, pool.map(levelled, found.values(), map(corners.get, found), chunksize=16)))
    for part in ('ttf', 'variable', 'webfonts'): (out / 'fonts' / part).mkdir(parents=True, exist_ok=True)
    font, rules, spots = merged(found, drawn); whole = out / 'fonts/variable' / f'{PLAIN}[wght].ttf'; font.save(whole)
    for weight, style in WEIGHTS.items(): fixed(font, weight, style, rules, *spots[weight]).save(out / 'fonts/ttf' / f'{PLAIN}-{style}.ttf')
    korean = set(map(ord, title.SYLLABLES + title.LETTERS))
    return sliced(whole, out, PLAIN, FAMILY, '300 900', {name: lambda c, wanted=wanted: c not in korean and wanted(c) for name, wanted in SLICES.items()})
