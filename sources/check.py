import hashlib, sys
from math import asin, atan2, degrees, dist, hypot, radians, sin
from multiprocessing import Pool
from pathlib import Path
import ots
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from build import HERE, letters
from accents import LOOSE as MARKED
from rules import DOWN, HANG, ROUND, SHAPES, STYLES, SYMBOLS, UP
from interface.build import letters as interface
from korean.laws import ALL as KOREAN, drawings, firm, jobs as korean, judged, looked, twins
from interface.rules import WEIGHTS
from interface.laws import moved
from mono.laws import broken, leaning
from mono.tied import WEIGHTS as TIED, checked, jogged
from mono.lean import STEP
from mono.japanese import CELL, signs as eastern, width
from mono.laws_japanese import broken as astray, sound as true
from mono.shaped import accents, shaper
from mono.world import SAME, STRESSED, script
from mono.rules import BIG, EMPTY, LINE, MORE, TERMINAL, LOOSE, NEEDS, RANGES, WORLD, SPARE, WEIGHTS as CODE, WIDE, characters

hangul = set(KOREAN)
ALIKE = {'ヘへ', 'ベべ', 'ペぺ', '＠@', 'lI', 'ĐÐ', '‚,', 'ȚŢ', 'țţ', 'ŢȚ', 'ţț', '\ue0bf\ue0b9', '\ue0bd\ue0bb'}
SOLID = 0xe0a2, *range(0xe0b0, 0xe0c0, 2)
STEPS = {'Medium': 'ĄĮį', 'Edge': '球静段流濃致校野貧賃貿健傾兵興茨蚕造選銭鮮', 'Retro': 'め部布', 'Neon': '近貿', 'Mono': '毀', 'Mono-Medium': '殿贈錯'}
root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent
signs = {ord(c) for c in letters()}; wide, bad = signs | {0xffe5} | {c + 0xfee0 for c in signs if 0x21 <= c <= 0x7e}, []
even = {ord(c) for c in interface()} | {ord(c) for c in SHAPES + SYMBOLS}
if wide != even: bad.append('not the same letters: ' + ''.join(map(chr, sorted(wide ^ even))))
files = sorted(p for p in (root / 'fonts').rglob('*') if p.is_file())
def opened(path):
    out = [f'{path.name}: refused by ots'] if ots.sanitize(str(path), capture_output=True).returncode else []; TTFont(path).ensureDecompiled(); return out

def big(font): return font['head'].unitsPerEm / 1000
def drawn(font, shapes, name):
    pen = DecomposingRecordingPen(shapes); shapes[name].draw(pen); k = big(font); pen.value = [(what, tuple(p and (p[0] / k, p[1] / k) for p in points)) for what, points in pen.value]; return pen

def rings(pen):
    ring = []
    for name, points in pen.value:
        ring += [p for p in points if p]
        if name == 'closePath': yield [p for i, p in enumerate(ring) if p != ring[i - 1]]; ring = []

def step(ring):
    most, n = 0, len(ring)
    for i in range(n if n > 5 else 0):
        a, b, c, d = (ring[(i + k) % n] for k in range(-1, 3)); u, v, w = ((q[0] - p[0], q[1] - p[1]) for p, q in ((a, b), (b, c), (c, d))); far, end = hypot(*u), hypot(*w)
        if hypot(*v) < 14 and min(far, end) > 60 and u[0] * w[0] + u[1] * w[1] > .99 * far * end: most = max(most, abs(u[0] * v[1] - u[1] * v[0]) / far)
    return most

def outer(all_):
    size = [(min(x for x, _ in r), min(y for _, y in r), -max(x for x, _ in r), -max(y for _, y in r)) for r in all_]
    return [r for r, s in zip(all_, size) if not any(t != s and all(a <= b for a, b in zip(t, s)) for t in size)]

def face(task):
    path, wanted, line, low, high = task; bad, widths = [], {}
    font = TTFont(path); names, shapes, seen = font.getBestCmap(), font.getGlyphSet(), {}
    if wanted - set(names): bad.append(f'{path.name}: missing ' + ''.join(map(chr, wanted - set(names))))
    if (font['hhea'].ascent, font['hhea'].descent, font['hhea'].lineGap, font['OS/2'].sTypoAscender, font['OS/2'].sTypoDescender, font['OS/2'].usWinAscent, -font['OS/2'].usWinDescent) != tuple(v * big(font) for v in line): bad.append(f'{path.name}: line')
    kerning = hashlib.sha1(font.getTableData('GPOS')).hexdigest() if 'GPOS' in font else ''
    for code in sorted(wanted & set(names)):
        ch, name = chr(code), names[code]; pen = drawn(font, shapes, name); full = font['hmtx'][name][0] / big(font)
        spots = [p for _, points in pen.value for p in points if p]
        if not spots: bad.append(f'{path.name}: empty {ch}'); continue
        xs, ys = [x for x, _ in spots], [y for _, y in spots]
        if min(ys) < line[6] or max(ys) > line[5]: bad.append(f'{path.name}: Windows would cut {ch}, {min(ys)} {max(ys)}')
        if min(ys) < low or max(ys) > high or min(xs) < (-560 if code in LOOSE else -215) or max(xs) > full + 140: bad.append(f'{path.name}: outside {ch} {min(xs)} {max(xs) - full} {min(ys)} {max(ys)}')
        widths[ch] = full
        runs = list(rings(pen)); runs = outer(runs) if 'Neon' in path.name else runs; off = max(map(step, runs), default=0)
        if off >= 2 and not any(k in path.stem and ch in who for k, who in STEPS.items()): bad.append(f'{path.name}: a step of {off:.0f} in {ch}')
        key = hashlib.sha1(repr((pen.value, full)).encode()).hexdigest()
        if key in seen and ch + seen[key] not in ALIKE and SAME.get(ch, ch) != SAME.get(seen[key], seen[key]) and 'Shadow' not in path.name: bad.append(f'{path.name}: {ch} is drawn like {seen[key]}')
        seen[key] = ch
    return bad, widths, kerning

def family(pool, fonts, wanted, count, line, low=-240, high=900):
    if len(fonts) != count: bad.append(f'{len(fonts)} fonts, {count} wanted')
    return fonts, pool.map_async(face, [(p, wanted, line, low, high) for p in fonts], 1)

def joined(fonts, looks):
    widths, kerning = {}, set()
    for path, (faults, wide, kern) in zip(fonts, looks.get()):
        bad.extend(faults); kerning.add(('Italic' in path.name, kern)); bad.extend(f'{path.name}: width {c}' for c, w in wide.items() if widths.setdefault(c, w) != w)
    if len(kerning) > len({slant for slant, _ in kerning}): bad.append('kerning differs')

HOOKS = 'ЗЗззεες23369?e£§§æœç∂ℇℇ²³³½¾¾¿'
CUTS = ((HOOKS, 0, 1), ('ээєє5SSsscc¢¢₴₴', 22.2, 1.5), ('ЭЭЄЄCCGJ€€', 33.3, 1.5))

def bends(pen):
    for name, points in pen.value:
        if name == 'moveTo': now = start = points[0]; ring = []
        elif name == 'lineTo':
            if points[0] != now: ring.append((now, None, points[0])); now = points[0]
        elif name == 'qCurveTo':
            if points[-1] is None: a, b = points[-2], points[0]; now = start = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; ring, points = [], (*points[:-1], start)
            for i, c in enumerate(points[:-1]): to = points[-1] if i == len(points) - 2 else ((c[0] + points[i + 1][0]) / 2, (c[1] + points[i + 1][1]) / 2); ring.append((now, c, to)); now = to
        elif name == 'closePath':
            if now != start: ring.append((now, None, start))
            yield ring

def ends(ring, shear=0):
    for i, (p, c, q) in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]; d = q[0] - p[0], q[1] - p[1]; far = hypot(*d)
        if c or not 40 < far < 170: continue
        drop = not a[1] and not b[1] and ring[i - 2][1] and ring[(i + 2) % len(ring)][1] and max(dist(a[0], a[2]), dist(b[0], b[2])) < 60
        if not drop and not (a[1] and b[1]): continue
        u, v = (a[2][0] - (a[1] or a[0])[0], a[2][1] - (a[1] or a[0])[1]), (b[0][0] - (b[1] or b[2])[0], b[0][1] - (b[1] or b[2])[1])
        if not any(u) or not any(v) or u[0] * v[0] + u[1] * v[1] <= 0: continue
        t = u[0] / hypot(*u) + v[0] / hypot(*v), u[1] / hypot(*u) + v[1] / hypot(*v); yield degrees(atan2(abs(d[1]), abs(d[0] - d[1] * shear))), degrees(asin(min(1, abs(t[0] * d[1] - t[1] * d[0]) / hypot(*t) / far)))

def kink(ring, wide=25):
    most = 0
    for i, (p, c, q) in enumerate(ring):
        a = ring[i - 1]
        if not c and not a[1]: continue
        u, v = (p[0] - (a[1] or a[0])[0], p[1] - (a[1] or a[0])[1]), ((c or q)[0] - p[0], (c or q)[1] - p[1])
        if any(u) and any(v) and 1 < abs(turn := degrees(atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]))) < wide: most = max(most, abs(sin(radians(turn))) * min(hypot(*u), hypot(*v), 60))
    return most

def curved(path):
    bad = []; font = TTFont(path); shapes, names = font.getGlyphSet(), {c: n for c, n in font.getBestCmap().items() if chr(c) not in hangul}; shear = STEP if 'Italic' in path.name else 0; w = font['OS/2'].usWeightClass
    for code in names:
        pen = drawn(font, shapes, names[code]); runs = list(bends(pen)); ch = chr(code)
        if (off := max((kink(r, 7 if code in east else 25) for r in runs), default=0)) >= 3 and ch not in 'gĝğġģ': bad.append(f'{path.name}: a bend of {off:.1f} in {ch}')
        for table, want, tol in CUTS:
            if ch in table and len([1 for ring in runs for cut, _ in ends(ring, shear) if abs(cut - want) < tol]) < table.count(ch): bad.append(f'{path.name}: an end missing or not at {want} in {ch}')
        if ch in 'aª' and not any(cut < 1 if w <= (400 if ch == 'a' else 300) else 3 < cut < 23 for ring in runs for cut, _ in ends(ring, shear)): bad.append(f'{path.name}: arm end out of range in {ch}')
    bad += [f'{path.name}: {a} is a copy of {b}, not a reference' for a, b in SAME.items() if not font['glyf'][names[ord(a)]].isComposite() or font['glyf'][names[ord(a)]].components[0].glyphName != names[ord(b)]]
    if any(font['hmtx'][n][0] != (0 if c in LOOSE else CELL * big(font) if c == 0x3000 else width(chr(c)) * big(font) if c in east else WIDE) for c, n in names.items()) or set(names) != set(characters()) | east | {0x3000}: bad.append(f'{path.name}: another width or other letters')
    return bad + accents(path)

def dressed(path):
    font = TTFont(path); os2, names, whole, bad = font['OS/2'], font.getBestCmap(), 'fvar' in font, []; mono = 'Mono' in path.name; go = shaper(path)
    latin = path.parent.name == 'google'
    if os2.ulCodePageRange1 & 0xa0003 != 3 * latin + 0xa0003 * (not latin): bad.append('code pages')
    if not latin and {r.BaseScriptTag for r in font['BASE'].table.HorizAxis.BaseScriptList.BaseScriptRecord} != {'DFLT', 'hang', 'hani', 'kana', 'latn'}: bad.append('no BASE of its own')
    if font.sfntVersion != 'OTTO' and not ('gasp' in font and 'prep' in font): bad.append('gasp or prep')
    if 'STAT' not in font or not font['name'].getDebugName(4).startswith(font['name'].getDebugName(16) or font['name'].getDebugName(1)): bad.append('STAT or names')
    if whole and 'Italic' in path.name and font['name'].getDebugName(25) != 'GothicWebMonoItalic': bad.append('the italic names')
    if font['hmtx'][names[0xa0]][0] != font['hmtx'][names[0x20]][0]: bad.append('the no-break space')
    if whole and not mono and [i.coordinates['wght'] for i in font['fvar'].instances] != [*range(300, 1000, 100)]: bad.append('named weights')
    if not mono:
        for text in ('q\u0301', 'x\u0327', 'i\u030a', 'j\u0303'):
            signs, places = go(text)
            if len(signs) != 2 or places[1][2] or not places[1][0] or signs[0] != {'i': 'ı', 'j': 'ȷ'}.get(text[0], text[0]): bad.append(f'{text} came as {signs} {places}')
        if 'GothicWeb-' not in path.name and not whole:
            wide = font['hmtx'][names[0x30]][0]
            if any(p[2] != wide for p in go('1A7.4T', 'tnum')[1][::2]) or go('A1')[1][0][2] == go('A1', 'tnum')[1][0][2]: bad.append('numbers in tables')
        shapes = font.getGlyphSet()
        for sign in ROUND:
            pen = DecomposingRecordingPen(shapes); shapes[names[ord(sign)]].draw(pen)
            for ring in bends(pen):
                sides = [(q[0] - p[0], q[1] - p[1]) if not c and dist(p, q) > 30 else None for p, c, q in ring]; turns = [degrees(atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])) if u and v else 0 for u, v in zip(sides, sides[1:] + sides[:1])]
                if any(a * b > 0 and 2 < min(abs(a), abs(b)) and max(abs(a), abs(b)) < 20 for a, b in zip(turns, turns[1:] + turns[:1])): bad.append(f'{sign} is a polygon')
    return [f'{path.name}: {b}' for b in bad]

def ink(path):
    font = TTFont(path); shapes, out = font.getGlyphSet(), {}
    for code, name in font.getBestCmap().items():
        if chr(code) in hangul: continue
        pen = AreaPen(shapes); shapes[name].draw(pen); out[code] = abs(pen.value)
    return out

def placed_signs(path):
    from fontTools.pens.boundsPen import BoundsPen
    from mono.heights import BOXES, SIDE, SLANTS, one_head
    font = TTFont(path); cmap, k, out = font.getBestCmap(), big(font), []
    for at in [{'wght': w} for w in CODE] if 'fvar' in font else [None]:
        shapes = font.getGlyphSet(location=at); where = f'{path.name}{" at %d" % at["wght"] if at else ""}'
        def ends(c): pen = BoundsPen(shapes); shapes[cmap[ord(c)]].draw(pen); return [v / k for v in pen.bounds]
        x = ends('x')[3]
        for signs, high in (({*SLANTS} | {*'→←+'}, x), (BOXES, SIDE)):
            for c in signs:
                left, low, right, top = ends(c)
                if abs(low) > 1.5 or abs(top - high) > 1.5 or 'Italic' not in path.name and (left < -2 or right > 602): out.append(f'{where}: {c} runs from {low:.1f} to {top:.1f}, {left:.0f} to {right:.0f} across')
        out += [f'{where}: {fault}' for fault in one_head(shapes, cmap, k)]
    return out

line = UP, -DOWN, 0, UP, -DOWN, UP, -HANG; fonts = sorted((root / 'fonts/ttf').glob('*.ttf')); code = {c for c in characters() if c not in EMPTY}; east = {ord(c) for c in eastern()}
mono = [p for p in fonts if p.name.startswith('GothicWebMono-')]; web = [p for p in fonts if p.name.startswith('GothicWeb-')]
with Pool() as pool:
    sound = pool.map_async(opened, sorted(files, key=lambda p: -p.stat().st_size), 1); laws = [pool.apply_async(f) for f in (broken, leaning, astray)]; strokes = pool.map_async(true, list(dict.fromkeys(eastern())), 24)
    held = pool.apply_async(moved, [root / 'fonts/variable/GothicWeb[wght].ttf']); looks = [family(pool, [p for p in fonts if p not in mono and p not in web], wide, len(STYLES), line), family(pool, web, even, len(WEIGHTS), line), family(pool, mono, code | east, 2 * len(CODE), tuple(v / BIG for v in (*LINE, 0, *LINE, SPARE[0], -SPARE[1])), -345, 966)]
    jogs = pool.map_async(jogged, [(p, [chr(c) for c in characters() if c not in EMPTY and script(c) != 'terminal' and c != 0x20a6]) for p in mono], 1); ties = pool.map_async(checked, [(root / f'fonts/variable/GothicWebMono{slope}[wght].ttf', w, [chr(c) for c in characters() if c not in EMPTY and script(c) != 'terminal' and not 0x2190 <= c < 0x2800]) for slope in ('', '-Italic') for w in TIED], 1); curves = pool.map_async(curved, mono, 1); weights = pool.map_async(ink, [root / f'fonts/ttf/GothicWebMono-{look}.ttf' for look in ('Light', 'SemiBold', 'LightItalic', 'SemiBoldItalic')], 1)
    anew = pool.map_async(placed_signs, [*mono, *(root / 'fonts/variable').glob('GothicWebMono*.ttf'), *(root / 'fonts/otf').glob('GothicWebMono*.otf')], 1)
    signs = pool.imap_unordered(looked, korean(root), 1); firmness = pool.map_async(firm, drawings(), 1); alike = pool.map_async(twins, fonts, 1); tables = pool.map_async(dressed, [p for p in files if 'webfonts' not in p.parts], 1)
    for look in looks: joined(*look)
    for part in (*anew.get(), held.get(), *sound.get(), *curves.get(), *ties.get(), *jogs.get(), *strokes.get(), *(l.get() for l in laws)): bad += part
    light, heavy, *slanted = weights.get(); bad += judged(signs, root)
    for part in (*firmness.get(), *alike.get(), *tables.get()): bad += part
for code, much, heavy in [(c, much, b) for a, b in ((light, heavy), slanted) for c, much in a.items()]:
    if much and heavy[code] < 1.195 * much and not 0x2580 <= code < 0x25a0 and code not in SOLID and chr(code) not in '▲▶▼◀●■▪◆❖⬥§【】〓': bad.append(f'Mono: {chr(code)} is hardly bolder in SemiBold, {heavy[code] / much:.2f}')
for name, signs in {name: {c for c in characters() if script(c) == name} for name in ('cyrillic', 'greek', 'terminal', 'all')}.items():
    for look in ('-Light', '-Regular', '-Medium', '-SemiBold', '-LightItalic', '-Italic', '-MediumItalic', '-SemiBoldItalic') if name != 'terminal' else ():
        piece = f'GothicWebMono{look}{"" if name == "all" else "-" + name}.woff2'
        if set(TTFont(root / 'fonts/webfonts' / piece).getBestCmap()) != signs: bad.append(f'{piece}: holds other letters')
    for look in ('', 'Italic') if name != 'all' else ():
        if set(TTFont(root / f'fonts/webfonts/GothicWebMono{look}-{name}.woff2').getBestCmap()) != signs: bad.append(f'Mono{look}: the part {name} holds other letters')
for look in ('', 'Italic'):
    parts = {name: set(TTFont(root / f'fonts/webfonts/GothicWebMono{look}-{name}.woff2').getBestCmap()) for name in ('all', 'signs', 'accents')}
    if parts['all'] != set(characters((RANGES,))) or parts['signs'] | parts['accents'] < set(characters((NEEDS,))): bad.append('Mono: a web part holds other letters')
pieces = [set(TTFont(root / f'fonts/webfonts/GothicWebMono-{name}.woff2').getBestCmap()) for name in ('kana', *(f'kanji-{n}' for n in range(1, 8)))]
if sum(map(len, pieces)) != len(set().union(*pieces)) or set().union(*pieces) != east | {0x3000}: bad.append('Mono: the Japanese parts overlap or miss letters')
for look in ('', 'Italic'):
    if set(TTFont(root / f'fonts/webfonts/GothicWebMono{look}-more.woff2').getBestCmap()) != {c for c in characters((MORE,)) if script(c) == 'all'}: bad.append(f'Mono{look}: the part more holds other letters')
for look in ('', *STYLES):
    accented, latin = (set(map(chr, TTFont(root / f'fonts/webfonts/GothicWeb{look}-{name}.woff2').getBestCmap())) for name in ('accents', 'latin'))
    if not MARKED < accented or MARKED & latin or '\xa0' not in latin: bad.append(f'{look}: the web parts hold other letters')
print(len(files), 'files,', len(wide), 'letters,', len(characters()) + len(east) + 1, 'in Mono,', len(KOREAN), 'in Korean'); print('\n'.join(bad) or 'all good'); sys.exit(bool(bad))
