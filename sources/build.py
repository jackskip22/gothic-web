import os, sys
from concurrent.futures import ProcessPoolExecutor
from math import hypot
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from shapely.geometry import Polygon
from shapely.ops import unary_union
from accents import TITLE_KIT, extra
from kern import kerned, written
from level import even
from make import anchors, glyph, named, overlaps, pages, sliced, sound, stat, titled, unhinted
from pen import draw, sort
from rules import AIR, DOWN, DRAWN, EM, FULLWIDTH, HANG, INWARD, KANA, KANJI, KEEP, LATIN, LEAN, LEG, MARK, MEANT, NAMES, PICTURES, ROUND, SHAPES, SHEET, SIGNS, SMALL, SPEECH, STYLES, SYMBOLS, UP, VERSION
from interface.build import main as interface, speech
from korean.files import main as korean
from mono.build import main as mono, pointed
from styles import Letter
from weigh import fine, split, weigh

HERE = Path(__file__).parent
os.environ.setdefault('SOURCE_DATE_EPOCH', '1798020000')

VOICED = dict(zip('がぎぐげござじずぜぞだぢづでどばびぶべぼガギグゲゴザジズゼゾダヂヅデドバビブベボゔヴゞヾ', 'かきくけこさしすせそたちつてとはひふへほカキクケコサシスセソタチツテトハヒフヘホうウゝヽ'))
RINGED = dict(zip('ぱぴぷぺぽパピプペポ', 'はひふへほハヒフヘホ'))
SMALLER = dict(zip('ぁぃぅぇぉっゃゅょゎゕゖァィゥェォッャュョヮヵヶ', 'あいうえおつやゆよわかけアイウエオツヤユヨワカケ'))
TICKS = (270 * MARK, [((round(96 * MARK), 60), [(0, 0), (0, 18)]), ((round(96 * MARK), 60), [(100, 0), (100, 18)])])
RING = (260 * MARK, [((round(74 * MARK), 56), [(0, 0), (0, 17)]), ((round(74 * MARK), 56), [(100, 0), (100, 17)]), ((round(56 * MARK), 56), [(0, 0), (100, 0)]), ((round(56 * MARK), 56), [(0, 17), (100, 17)])])
SHEETS = ('signs.txt', SIGNS, 1), ('hiragana.txt', KANA, 1), ('katakana.txt', KANA, 1), ('kanji.txt', KANJI, 0), ('kanji-wiki.txt', KANJI, 0)

def rows(name):
    for row in (HERE / 'letters' / name).read_text(encoding='utf-8').splitlines(): yield row.split(' ', 1)

def read(name, sized):
    for ch, rest in rows(name):
        size, rest = rest.split(' ', 1) if sized else ('0', rest); lines, tall = [], []; sharp = rest.startswith('^')
        for part in rest.lstrip('^').split(';'):
            head, _, body = part.rpartition(':'); lines.append([tuple(map(float, p.split(','))) for p in body.split()]); tall.append(int(head.strip(' /') or 0))
        yield ch, int(size) * 10, lines, tall, sharp

def entry(rule, size, lines, pens, sharp=False, box=None):
    box = box or (rule['side'], rule['low'], rule['side'] + size, rule['high']); beam = round(LEG * .85 * (box[3] - box[1]))
    if pens: pens = [(w, max(h, beam)) if w > 100 and abs(l[0][1] - l[-1][1]) > 4 and sort(l[0], l[1], box) == 'bar' else (w, h) for l, (w, h) in zip(lines, pens)]
    return dict(rule=rule, lines=lines, pens=pens, sharp=sharp, box=box, width=size + 2 * rule['side'])

def roofed(lines, tall, box):
    lines, tall = list(lines), list(tall)
    for i in range(len(lines)):
        for k in range(i + 1, len(lines)):
            a, b = lines[i], lines[k]
            if a is None or b is None or len(a) != 2 or len(b) != 2: continue
            (a, c), (b, d) = sorted(a, key=lambda p: p[1]), sorted(b, key=lambda p: p[1])
            if hypot(a[0] - b[0], a[1] - b[1]) < 5 and (c[0] - a[0]) * (d[0] - b[0]) < 0 and all(sort(p, q, box) == 'bar' and q[1] - p[1] > 12 for p, q in ((a, c), (b, d))): lines[i], lines[k] = [c, ((a[0] + b[0]) / 2, min(a[1], b[1])), d], None
    return [l for l in lines if l], [t for l, t in zip(lines, tall) if l]

def dressed(job):
    rule, size, lines, tall, sharp, start = job; cut, high = [], []
    if start: lines, sides = speech(lines, start); edge = max(p[0] for l, left in zip(lines, sides) if left for p in l) + .1
    if rule['tall'] == KANJI['tall']: lines, tall = roofed(lines, tall, (0, 0, size, rule['tall']))
    for line, t in zip(lines, tall): run = [line] if sharp else split([line], (0, 0, size, rule['tall'])); cut += run; high += [t] * len(run)
    e = entry(rule, size, cut, None, sharp); e['pens'] = weigh(cut, e['box'], rule, high, [max(p[0] for p in l) <= edge for l in cut] if start else None); return e

def fat(e): return draw(e.get('fat', e['lines']), e['box'], e['pens'], e['sharp'])

def shape(e, cut=slice(None)): return unary_union([Polygon(q).buffer(0) for _, q in fat(e)[cut]])

def marked(base, mark):
    span, marks = mark; rule = base['rule']; side, low, right, high = base['box']; size = right - side; best = None
    for more in range(0, 300, 15):
        for top in range(0, 40, 3):
            full = size + more
            body = [[(p[0] * size / full, top + p[1] * (100 - top) / 100, *p[2:]) for p in l] for l in base['lines']]
            ticks = [[(100 - (100 - x) * span / full, y) for x, y in l] for _, l in marks]
            e = entry(rule, full, body + ticks, base['pens'] + [p for p, _ in marks]); n = sum(len(l) - 1 for l in body)
            if shape(e, slice(n)).distance(shape(e, slice(n, None))) >= 26:
                if best is None or more + top * 9 < best[0]: best = more + top * 9, e
                break
    if best is None: raise SystemExit('no room for the mark')
    return best[1]

def notched(base, mark):
    lines = [[tuple(p) for p in l] for l in base['lines']]; side, low, right, high = base['box']; size = right - side
    corner = next(((i, k) for i, a in enumerate(lines) for k, b in enumerate(lines) if i != k and a[-1][:2] == b[0][:2] and a[-1][0] > 95 and a[-1][1] < 40 and a[0][1] == a[-1][1] and b[-1][1] > b[0][1] + 30), None)
    if not corner: return None
    i, k = corner; at = lines[i][-1][1]; span, marks = mark; wide = span - 60
    def lowered(to): return [[(p[0], max(at, to) + (p[1] - at) * (100 - max(at, to)) / (100 - at) if p[1] >= at else p[1] * max(at, to) / max(at, 1)) for p in l] for l in lines]
    ticks = lambda tall, wide: [[(100 - (100 - x) * wide / size, y / 17 * tall) for x, y in l] for _, l in marks]
    full = lowered(9); (x, y), (u, v) = full[k][0], full[k][1]; down = 26
    full[i][-1] = (100 - (wide + 24) / size * 100, full[i][-1][1]); full[k][0] = (x + (u - x) * (down - y) / (v - y), down, 0)
    e = entry(base['rule'], size, lowered(20.5) + ticks(6.5, 160 * MARK), base['pens'] + [(80 if w > 80 else 56, 50) for (w, _), _ in marks]); e['fat'] = full + ticks(12, wide); return e

def lined():
    found, jobs = {}, {}
    for name, rule, sized in SHEETS:
        for ch, size, lines, tall, sharp in read(name, sized):
            if ch in jobs: raise SystemExit('twice: ' + ch)
            jobs[ch] = rule, round(size * rule['wide']) or FULLWIDTH - 2 * rule['side'], lines, tall, sharp, SPEECH.get(ch) if name.startswith('kanji') else None
    with ProcessPoolExecutor() as pool: found = dict(zip(jobs, pool.map(dressed, jobs.values(), chunksize=4)))
    for table, mark in ((VOICED, TICKS), (RINGED, RING)):
        for ch, base in table.items(): own = found.get(ch, found[base]); found[ch] = mark is TICKS and notched(own, mark) or marked(own, mark)
    for ch, base in SMALLER.items():
        e = found[base]; x, low, r, high = e['box']; size = round((r - x) * SMALL[0])
        found[ch] = entry(e['rule'], size, e['lines'], [(round(w * SMALL[2]) if w > 80 else w, round(h * .94)) for w, h in e['pens']], box=(x, low, x + size, low + round((high - low) * SMALL[1])))
    return found

def levelled(job): width, heavy, thin, high, tall = job; return width, Letter(*[[(t, q) for (t, _), q in zip(look, even([[q for _, q in look]], LEAN)[0])] for look in (heavy, thin)], high, tall)

def letters():
    found = {}
    for ch, e in lined().items():
        rule = e['rule']; hair = [fine(e['lines'], e['box'], rule['hair'])] * len(e['lines'])
        x, low, r, high = e['box']; step = INWARD.get(ch, rule.get('inward', 0))
        found[ch] = e['width'], fat(e), draw(e['lines'], (x + step, low, r - step, high), hair, e['sharp']), rule['high'], rule['tall']
    with ProcessPoolExecutor() as pool: found = dict(zip(found, pool.map(levelled, found.values(), chunksize=16)))
    texts = list(rows(DRAWN)); plain = [(c, r) for c, r in texts if 'A' <= c <= 'Z' or 'a' <= c <= 'z' or c == ',']
    for ch, row in [*texts, *extra(plain, TITLE_KIT), *((ch, row) for ch, row in rows(PICTURES) if ch in SHAPES + SYMBOLS)]:
        size, *looks = row.split(' | '); picture = ch in SHAPES + SYMBOLS; rule = KANA if picture or '\u3000' <= ch < '\u4e00' else LATIN if ch < '\u3000' else KANJI
        k = rule['tall'] / rule['base']; wide = float(size) * k; side = 0 if '\u0300' <= ch < '\u0370' else AIR if ch < '\u2000' and ch.isupper() else rule['side']; middle = (rule['low'] + rule['high']) / 2
        spot = lambda p: (side + p[0] * k + LEAN * (rule['high'] - p[1] * k - middle), rule['high'] - p[1] * k)
        a, thin = [[(q[0], s) for q in look.split('; ') for s in sound([spot(tuple(map(float, p.split(',')))) for p in q[2:].split()])] for look in looks]
        found[ch] = round(wide) + 2 * side, Letter(a, thin, rule['high'], rule['tall']); found[ch][1].picture = ROUND.get(ch, picture)
    return found

def moved(letter, by):
    shift = lambda quads: [(t, [(x + by, y) for x, y in q]) for t, q in quads]
    out = Letter(shift(letter.fat), shift(letter.thin), letter.top, letter.tall); out.keep, out.picture = letter.keep, letter.picture; return out

def shaped(job):
    style, letter = job; shape = getattr(letter, style.lower())(); base = letter.thin if style == 'Blade' else letter.fat
    gone = [1 for kind, q in base if (kind == 'p' or style not in ('Retro', 'Shadow', 'Edge')) and shape.buffer(24 if style == 'Neon' else 2).intersection(Polygon(q)).area < (.2 if style == 'Neon' else .72) * Polygon(q).area]
    return glyph(shape, letter.picture not in (True, False)), len(gone)

def font(style, found, pairs, pool):
    family, look, weight = NAMES[style]; plain = family.replace(' ', '')
    names = {ord(c): named(c) for c in found} | {0x20: 'space', 0xa0: 'uni00A0', 0x3000: 'uni3000'}
    tabular = {f'{named(c)}.tnum': c for c in '0123456789'}; fb = FontBuilder(EM, isTTF=True); fb.setupGlyphOrder(['.notdef', *names.values(), *tabular]); fb.setupCharacterMap(names)
    glyphs = {'.notdef': glyph(Polygon([(40, 0), (40, 700), (560, 700), (560, 0)], [[(90, 50), (510, 50), (510, 650), (90, 650)]])), 'space': glyph(Polygon()), 'uni00A0': glyph(Polygon()), 'uni3000': glyph(Polygon())}
    made = dict(zip(found, pool.map(shaped, ((style, l) for _, l in found.values()), chunksize=8))); glyphs |= {names[ord(c)]: g for c, (g, _) in made.items()}; glyphs |= {n: pointed(named(c), 4) for n, c in tabular.items()}
    if any(n for c, (_, n) in made.items() if c not in MEANT): print(style, 'loses strokes in', ''.join(c for c, (_, n) in made.items() if n and c not in MEANT))
    widths = {'.notdef': 600, 'space': 330, 'uni00A0': 330, 'uni3000': FULLWIDTH} | {names[ord(c)]: w for c, (w, _) in found.items()} | {n: found[c][0] for n, c in tabular.items()}
    fb.setupGlyf(glyphs)
    for g in glyphs.values(): g.recalcBounds(fb.font['glyf'])
    fb.setupHorizontalMetrics({n: (widths[n], g.xMin if g.numberOfContours else 0) for n, g in glyphs.items()}); fb.setupHorizontalHeader(ascent=UP, descent=-DOWN)
    titled(fb, family, look)
    fb.setupOS2(version=4, sTypoAscender=UP, sTypoDescender=-DOWN, sTypoLineGap=0, usWinAscent=UP, usWinDescent=HANG, usWeightClass=weight, fsType=0, sxHeight=round(LATIN['high'] * .586), sCapHeight=LATIN['high'], fsSelection=0xC0)
    pages(fb.font); unhinted(fb.font); fb.setupPost(italicAngle=0); fb.updateHead(fontRevision=float(VERSION), created=3880864800, modified=3880864800)
    boxes = {ord(c): Polygon([p for _, q in l.fat for p in q]).bounds for c, (_, l) in found.items()}
    anchors(fb.font, written(pairs, found, named), boxes, tabular.values()); stat(fb.font, {weight: look}); overlaps(fb.font); return fb.font, family, plain, look, weight

def main(out):
    out = Path(out); found = letters()
    for ch in KEEP:
        if ch in found: found[ch][1].keep = True
    for ch in [chr(c) for c in range(0x21, 0x7f)]:
        w, l = found[ch]; found[chr(ord(ch) + 0xfee0)] = FULLWIDTH, moved(l, (FULLWIDTH - w) // 2)
    w, l = found['¥']; found['￥'] = FULLWIDTH, moved(l, (FULLWIDTH - w) // 2)
    pairs = kerned({c: (w, unary_union([Polygon(q).buffer(0) for _, q in l.fat])) for c, (w, l) in found.items() if ord(c) < 0x250})
    for part in ('ttf', 'variable', 'webfonts'): (out / 'fonts' / part).mkdir(parents=True, exist_ok=True)
    css = interface(out, SHAPES + SYMBOLS)
    with ProcessPoolExecutor() as pool:
        for style in STYLES:
            made, family, plain, look, weight = font(style, found, pairs, pool); path = out / 'fonts/ttf' / f'{plain}-{look}.ttf'; made.save(path); file = plain if look == 'Regular' else plain + look
            css += sliced(path, out, file, family, weight)
    css = korean(out, css + mono(out))
    (out / SHEET).write_text('\n'.join(css) + '\n')
    print(len(found), 'letters,', len(STYLES) + 2, 'styles')

if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else HERE.parent)
