from concurrent.futures import ProcessPoolExecutor
from math import hypot
from pathlib import Path
from fontTools import subset
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, RuleDescriptor, SourceDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib import addGSUBFeatureVariations, build as merge, instancer
from shapely.geometry import Polygon
from shapely.ops import unary_union
from accents import SECOND_KIT, extra
from kern import kerned, written
from level import clean, even
from make import MARKS, anchors, glyph as traced, named, overlaps, pages, sliced, sound, stat, titled, unhinted
from rules import PICTURES, ROUND, SHAPES, VERSION
from styles import rounded, swollen
from .pen import draw, kind, nib
from .rules import BESIDE, CAPITAL, CLEAR, CLOSE, DOWN, HANG, EM, ENGLISH, EVEN, FACE, FAMILY, FAT, FEW, FOOT, FULLER, GRID, INSTANCES, LEAN, LEAST, NEAR, ONE, PEN, SHARE, SIDE, SLANT, SMALL, SPACE, SPEECH, SPREAD, TALL, THIN, TOUCH, TWO, UP, WEIGHTS, WORD, between

HERE = Path(__file__).parent
PLAIN = FAMILY.replace(' ', '')

VOICED = dict(zip('がぎぐげござじずぜぞだぢづでどばびぶべぼガギグゲゴザジズゼゾダヂヅデドバビブベボヴゞヾゔ', 'かきくけこさしすせそたちつてとはひふへほカキクケコサシスセソタチツテトハヒフヘホウゝヽう'))
RINGED = dict(zip('ぱぴぷぺぽパピプペポ', 'はひふへほハヒフヘホ'))
SMALLER = dict(zip('ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶゕゖ', 'あいうえおつやゆよわアイウエオツヤユヨワカケかけ'))
TICKS = {300: [['!', (92, -3), (92.6, 8)], ['!', (102, -3), (102.6, 8)]], 900: [['!', (87.3, -3), (87.8, 9)], ['!', (102, -3), (102.5, 9)]]}
RING = {300: [['o', (89, -3), (102, -3), (102, 10), (89, 10), (89, -3)]], 900: [['o', (86, -3), (102, -3), (102, 12), (86, 12), (86, -3)]]}
LITTLE = 150, -60, 850, 600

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

def weigh(lines, box, touch, left=None):
    size = (box[2] - box[0]) * (box[3] - box[1]); counts = [len(l) - 1 for l in lines]; owner = [i for i, n in enumerate(counts) for _ in range(n)]
    shapes = lambda pens: [Polygon(q).buffer(0) for q in draw(lines, box, 900, pens)]
    holes = lambda s, least: sum(1 for p in getattr(s, 'geoms', [s]) for r in p.interiors if Polygon(r).area > least)
    slits = lambda s: s.buffer(10, join_style='bevel').buffer(-10, join_style='bevel').area - s.area
    thin = shapes([PEN[300]] * len(lines)); n = len(thin); wide, high = nib(lines, box, 900); few = len(owner) <= FEW
    across = {(i, k) for i in range(n) for k in range(i) if left and left[owner[i]] != left[owner[k]]}
    apart = {(i, k): min(SPACE, .5 * d) for i in range(n) for k in range(i) if (i, k) not in across and (d := thin[i].distance(thin[k])) > 26}
    whole = unary_union(thin); open_, tight = holes(whole, 1500), slits(whole); own = [(56, min(high, 60))] * len(lines)
    def fits(pens, only=None, loose=1, more=2600):
        made = shapes(pens)
        if any(made[x].distance(made[y]) < BESIDE for x, y in across if only is None or only in (owner[x], owner[y])): return False
        for (x, y), g in apart.items():
            if only is None or only in (owner[x], owner[y]):
                d = made[x].distance(made[y])
                if d < g * loose and not (loose < 1 and g < touch and d == 0): return False
        s = unary_union(made); return holes(s, 600) >= open_ and slits(s) <= tight + more and s.area / size <= FULLER
    for h in range(int(min(high, TALL)), 50, -4):
        pens = [(56, h)] * len(lines)
        if fits(pens): own = pens; break
    open_ = min(open_, holes(unary_union(shapes(own)), 600))
    posts = {i for i, l in enumerate(lines) if any(kind(a, b, box) == 'post' for a, b in zip(l, l[1:]))}
    for most, loose, more in ((PEN[900][0], 1, 2600), (LEAST, .4, 9000), (LEAST, .4, 9000), (PEN[900][0], .7, 9000)):
        live = set(posts)
        while live:
            for i in sorted(live, key=lambda i: own[i][0]):
                top = min(most, SPREAD * min(own[k][0] for k in posts)); found = None
                for step in (8, 24, 44, 68)[:4 if loose < 1 else 1]:
                    pens = list(own); pens[i] = own[i][0] + step, own[i][1]
                    if pens[i][0] <= top and fits(pens, i, loose, more): found = pens; break
                if found: own = found
                else: live.discard(i)
    return own

def marked(base, marks):
    lines, box, width, ease = base; out = {}
    for weight, own in marks.items():
        sizes = sorted(((x, y) for x in range(94, 58, -2) for y in range(94, 78, -2)), key=lambda s: -s[0] * s[1] ** 1.4)
        for x, y in sizes:
            body = [[(p * x / 100, 100 - y + q * y / 100) for p, q in line] for line in lines]
            drawn = [Polygon(q).buffer(0) for q in draw(body + own, box, weight, ease)]; n = sum(len(m) - 2 for m in own)
            if unary_union(drawn[:-n]).distance(unary_union(drawn[-n:])) >= CLEAR[weight]: break
        out[weight] = body + own
    return out, box, width, ease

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
    for ch, (lines, box, width, ease) in found.items():
        if 0x4e00 <= ord(ch) < 0xff00: found[ch] = hung(lines, box), box, width, (1, 1)
    full = [ch for ch in found if 0x4e00 <= ord(ch) < 0xff00 and found[ch][3] == (1, 1)]
    sides = {c: speech(found[c][0], SPEECH[c][1]) if c in SPEECH else (found[c][0], None) for c in full}
    with ProcessPoolExecutor() as pool:
        for ch, ease in zip(full, pool.map(weigh, [sides[c][0] for c in full], [FACE] * len(full), [next((t for t, who in TOUCH.items() if c in who), SPACE) for c in full], [sides[c][1] for c in full], chunksize=16)):
            lines = {300: speech(found[ch][0], SPEECH[ch][0])[0], 900: sides[ch][0]} if ch in SPEECH else found[ch][0]; found[ch] = lines, *found[ch][1:3], ease
    for table, marks in ((VOICED, TICKS), (RINGED, RING)):
        for ch, base in table.items(): found[ch] = marked(found.get(ch, found[base]), marks)
    for ch, base in SMALLER.items(): lines, _, width, ease = found[base]; found[ch] = lines, LITTLE, width, ease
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
    return draw(lines[THIN[weight]] if isinstance(lines, dict) else lines, box, weight, ease)

def levelled(entry):
    if isinstance(entry[0], Drawn): return entry
    lean = SLANT if entry[1][1] == FOOT else LEAN; looks = even([quads(entry, w) for w in THIN], lean, [(1, 2, .2), (1, 2, .6)])
    return Drawn(zip(THIN, looks)), (0, *entry[1][1:]), entry[2], (1, 1)

def master(found, drawn, weight):
    names = {ord(c): named(c) for c in [*found, *drawn]} | {0x20: 'space', 0xa0: 'uni00A0', 0x3000: 'uni3000'}; fat = [named(c) + '.fat' for c in drawn]
    fb = FontBuilder(EM, isTTF=True)
    fb.setupGlyphOrder(['.notdef', *names.values(), *fat]); fb.setupCharacterMap(names)
    frame = [[[(0, 0), (GRID, 0), (GRID, GRID), (0, GRID), (0, 0)]], (SIDE, FOOT, SIDE + 500, CAPITAL)]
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
    for weight in THIN:
        s = SourceDescriptor(); s.font, s.location, s.name = master(found, drawn, weight), {'Weight': weight}, str(weight); doc.addSource(s)
    for weight, style in sorted(INSTANCES.items()): doc.addInstanceDescriptor(familyName=FAMILY, styleName=style, location={'Weight': axis.map_forward(weight)}, postScriptFontName=f'{PLAIN}-{style}')
    rule = RuleDescriptor(name='fat', conditionSets=[[dict(name='Weight', minimum=axis.map_forward(FAT), maximum=900)]], subs=[(named(c), named(c) + '.fat') for c in drawn])
    font = merge(doc)[0]; still = [c for c in found if not font['gvar'].variations.get(named(c))]
    if still: raise SystemExit('one weight only: ' + ' '.join(still))
    latin = lambda weight: {c: (e[2], unary_union([Polygon(q).buffer(0) for q in quads(e, weight)])) for c, e in found.items() if ord(c) < 0x250 or c in '‘’“”ẞẀẁẂẃẄẅỲỳ'}
    pairs = kerned(latin(900), CLOSE, 150, latin(300))
    anchors(font, written(pairs, found, named)); doc.addRule(rule); addGSUBFeatureVariations(font, doc); stat(font, dict(sorted(INSTANCES.items())), 700); overlaps(font); return font

def smoothed(font):
    for name in font.getGlyphOrder():
        g = font['glyf'][name]
        if g.numberOfContours <= 0 or not all(g.flags): continue
        spots, ends, _ = g.getCoordinates(font['glyf']); start, rings = 0, []
        for end in ends: rings += [r] if len(r := clean(list(spots[start:end + 1]))) > 2 else []; start = end + 1
        if sum(map(len, rings)) < len(spots): font['glyf'][name] = glyph(rings); font['glyf'][name].recalcBounds(font['glyf'])

def fixed(font, weight, style, drawn):
    out = instancer.instantiateVariableFont(font, {'wght': weight}, inplace=False, overlap=instancer.OverlapMode.KEEP_AND_SET_FLAGS)
    if weight >= FAT:
        for table in out['cmap'].tables: table.cmap = {k: n + '.fat' if chr(k) in drawn else n for k, n in table.cmap.items()}
    out['name'].names = [n for n in out['name'].names if n.nameID < 25 and n.nameID not in (16, 17)]; plain = style in ('Regular', 'Bold')
    for n, text in ((1, FAMILY if plain else f'{FAMILY} {style}'), (2, style if plain else 'Regular'), (3, f'{PLAIN}-{style} {VERSION}'), (4, f'{FAMILY} {style}'), (6, f'{PLAIN}-{style}')): out['name'].setName(text, n, 3, 1, 0x409)
    if not plain: out['name'].setName(FAMILY, 16, 3, 1, 0x409); out['name'].setName(style, 17, 3, 1, 0x409)
    out['OS/2'].usWeightClass = weight; out['OS/2'].fsSelection = 0xA0 if style == 'Bold' else 0xC0; out['head'].macStyle = int(style == 'Bold')
    options = subset.Options(); options.layout_features = ['kern', *MARKS]; options.name_IDs = ['*']; options.notdef_outline = True; options.glyph_names = True
    worker = subset.Subsetter(options); worker.populate(unicodes=list(out.getBestCmap())); worker.subset(out); removeOverlaps(out); smoothed(out); overlaps(out); stat(out, {weight: style}); return out

def main(out, chosen):
    out = Path(out); found = letters(); drawn = pictures(chosen)
    with ProcessPoolExecutor() as pool: found = dict(zip(found, pool.map(levelled, found.values(), chunksize=16)))
    for part in ('ttf', 'variable', 'webfonts'): (out / 'fonts' / part).mkdir(parents=True, exist_ok=True)
    font = merged(found, drawn); whole = out / 'fonts/variable' / f'{PLAIN}[wght].ttf'; font.save(whole)
    for weight, style in WEIGHTS.items(): fixed(font, weight, style, drawn).save(out / 'fonts/ttf' / f'{PLAIN}-{style}.ttf')
    return sliced(whole, out, PLAIN, FAMILY, '300 900')
