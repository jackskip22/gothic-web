import hashlib, sys
from math import asin, atan2, degrees, dist, hypot, radians, sin
from multiprocessing import Pool
from pathlib import Path
import ots
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from build import HERE, letters
from rules import DOWN, SHAPES, STYLES, SYMBOLS, UP
from interface.build import letters as interface
from interface.rules import WEIGHTS
from mono.laws import broken
from mono.rules import EMPTY, LINE, SPARE, WEIGHTS as CODE, WIDE, characters

ALIKE = {'ヘへ', 'ベべ', 'ペぺ', '＠@', 'lI', 'ĐÐ', '‚,', 'ȚŢ', 'țţ', 'ŢȚ', 'ţț'}
STEPS = {'Medium': 'ĄĮį', 'Edge': '球静段流濃致校野貧賃貿健傾兵興茨蚕造選銭鮮', 'Retro': 'め部布', 'Neon': '近貿'}
root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent
signs = {ord(c) for c in letters()}; wide, bad = signs | {0xffe5} | {c + 0xfee0 for c in signs if 0x21 <= c <= 0x7e}, []
even = {ord(c) for c in interface()} | {ord(c) for c in SHAPES + SYMBOLS}
if wide != even: bad.append('not the same letters: ' + ''.join(map(chr, sorted(wide ^ even))))
files = sorted(p for p in (root / 'fonts').rglob('*') if p.is_file())
def opened(path):
    out = [f'{path.name}: refused by ots'] if ots.sanitize(str(path), capture_output=True).returncode else []; TTFont(path).ensureDecompiled(); return out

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
    if (font['hhea'].ascent, font['hhea'].descent, font['hhea'].lineGap, font['OS/2'].sTypoAscender, font['OS/2'].sTypoDescender, font['OS/2'].usWinAscent, -font['OS/2'].usWinDescent) != line: bad.append(f'{path.name}: line')
    kerning = hashlib.sha1(font.getTableData('GPOS')).hexdigest() if 'GPOS' in font else ''
    for code in sorted(wanted & set(names)):
        ch, name = chr(code), names[code]; pen = DecomposingRecordingPen(shapes); shapes[name].draw(pen); full = font['hmtx'][name][0]
        spots = [p for _, points in pen.value for p in points if p]
        if not spots: bad.append(f'{path.name}: empty {ch}'); continue
        xs, ys = [x for x, _ in spots], [y for _, y in spots]
        if min(ys) < low or max(ys) > high or min(xs) < -215 or max(xs) > full + 140: bad.append(f'{path.name}: outside {ch} {min(xs)} {max(xs) - full} {min(ys)} {max(ys)}')
        widths[ch] = full
        runs = list(rings(pen)); runs = outer(runs) if 'Neon' in path.name else runs; off = max(map(step, runs), default=0)
        if off >= 2 and not any(k in path.stem and ch in who for k, who in STEPS.items()): bad.append(f'{path.name}: a step of {off:.0f} in {ch}')
        key = hashlib.sha1(repr((pen.value, full)).encode()).hexdigest()
        if key in seen and ch + seen[key] not in ALIKE and 'Shadow' not in path.name: bad.append(f'{path.name}: {ch} is drawn like {seen[key]}')
        seen[key] = ch
    return bad, widths, kerning

def family(pool, fonts, wanted, count, line, low=-240, high=900):
    if len(fonts) != count: bad.append(f'{len(fonts)} fonts, {count} wanted')
    return fonts, pool.map_async(face, [(p, wanted, line, low, high) for p in fonts], 1)

def joined(fonts, looks):
    widths, kerning = {}, set()
    for path, (faults, wide, kern) in zip(fonts, looks.get()):
        bad.extend(faults); kerning.add(kern); bad.extend(f'{path.name}: width {c}' for c, w in wide.items() if widths.setdefault(c, w) != w)
    if len(kerning) > 1: bad.append('kerning differs')

HOOKS = '233569CCGSSJ?acce¢¢€€£§§æœç∂₴₴ℇℇ²³³½¾¾ª¿'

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

def ends(ring):
    for i, (p, c, q) in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]; d = q[0] - p[0], q[1] - p[1]; far = hypot(*d)
        if c or not 40 < far < 170: continue
        drop = not a[1] and not b[1] and ring[i - 2][1] and ring[(i + 2) % len(ring)][1] and max(dist(a[0], a[2]), dist(b[0], b[2])) < 60
        if not drop and not (a[1] and b[1]): continue
        u, v = (a[2][0] - (a[1] or a[0])[0], a[2][1] - (a[1] or a[0])[1]), (b[0][0] - (b[1] or b[2])[0], b[0][1] - (b[1] or b[2])[1])
        if not any(u) or not any(v) or u[0] * v[0] + u[1] * v[1] <= 0: continue
        t = u[0] / hypot(*u) + v[0] / hypot(*v), u[1] / hypot(*u) + v[1] / hypot(*v); yield degrees(atan2(abs(d[1]), abs(d[0]))), degrees(asin(min(1, abs(t[0] * d[1] - t[1] * d[0]) / hypot(*t) / far)))

def kink(ring):
    most = 0
    for i, (p, c, q) in enumerate(ring):
        a = ring[i - 1]
        if not c and not a[1]: continue
        u, v = (p[0] - (a[1] or a[0])[0], p[1] - (a[1] or a[0])[1]), ((c or q)[0] - p[0], (c or q)[1] - p[1])
        if any(u) and any(v) and 1 < abs(turn := degrees(atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]))) < 25: most = max(most, abs(sin(radians(turn))) * min(hypot(*u), hypot(*v), 60))
    return most

def curved(path):
    bad = []; font = TTFont(path); shapes, names = font.getGlyphSet(), font.getBestCmap()
    for code in names:
        pen = DecomposingRecordingPen(shapes); shapes[names[code]].draw(pen); runs = list(bends(pen))
        if (off := max(map(kink, runs), default=0)) >= 3 and chr(code) not in 'gĝğġģ': bad.append(f'{path.name}: a bend of {off:.1f} in {chr(code)}')
        if chr(code) not in HOOKS: continue
        level = [square for ring in runs for cut, square in ends(ring) if cut < 1]
        if len(level) < HOOKS.count(chr(code)): bad.append(f'{path.name}: an end missing or not level in {chr(code)}, {len(level)}')
    if {w for w, _ in font['hmtx'].metrics.values()} != {WIDE} or set(font.getBestCmap()) != set(characters()): bad.append(f'{path.name}: not {WIDE} wide or other letters')
    return bad

def ink(path):
    font = TTFont(path); shapes, out = font.getGlyphSet(), {}
    for code, name in font.getBestCmap().items(): pen = AreaPen(shapes); shapes[name].draw(pen); out[code] = abs(pen.value)
    return out

line = UP, -DOWN, 0, UP, -DOWN, UP, -DOWN; fonts = sorted((root / 'fonts/ttf').glob('*.ttf')); code = {c for c in characters() if c not in EMPTY}
mono = [p for p in fonts if p.name.startswith('GothicWebMono-')]; web = [p for p in fonts if p.name.startswith('GothicWeb-')]
with Pool() as pool:
    sound = pool.map_async(opened, sorted(files, key=lambda p: -p.stat().st_size), 1); laws = pool.apply_async(broken)
    looks = [family(pool, [p for p in fonts if p not in mono and p not in web], wide, len(STYLES), line), family(pool, web, even, len(WEIGHTS), line), family(pool, mono, code, len(CODE), (*LINE, 0, *LINE, SPARE[0], -SPARE[1]), -345, 966)]
    curves = pool.map_async(curved, mono, 1); weights = pool.map_async(ink, [root / f'fonts/ttf/GothicWebMono-{look}.ttf' for look in ('Light', 'SemiBold')], 1)
    for look in looks: joined(*look)
    for part in (*sound.get(), *curves.get(), laws.get()): bad += part
    light, heavy = weights.get()
for code, much in light.items():
    if much and heavy[code] < 1.195 * much and not 0x2580 <= code < 0x25a0 and chr(code) not in '▲▶▼◀●§': bad.append(f'Mono: {chr(code)} is hardly bolder in SemiBold, {heavy[code] / much:.2f}')
print(len(files), 'files,', len(wide), 'letters,', len(characters()), 'in Mono'); print('\n'.join(bad) or 'all good'); sys.exit(bool(bad))
