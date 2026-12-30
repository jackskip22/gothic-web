from multiprocessing import Pool
from pathlib import Path
from tempfile import TemporaryDirectory
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from shapely.affinity import affine_transform
from shapely.geometry.polygon import orient
from . import draw
from .marry import build_variable_font

SYLLABLES = [chr(0xac00 + i) for i in range(11172)]
CONSONANTS = 'ㄱㄲㄳㄴㄵㄶㄷㄸㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅃㅄㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
VOWELS = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
LETTERS = [chr(0x3131 + i) for i in range(51)]
EM, CELL, MIDDLE = 1000, 920 * 1.13, 381
LIGHT = dict(WID=1.13, V=63, H=59, SLIT=60, GAP=116, ARM=98, HAT=1.25, EDGE=80, BETWEEN=128, FLAG=30, ROOM=.90, HOLE=.8, AIR=92, HOOK=122, FOOT=16)
BOLD = dict(WID=1.13, V=142, H=122, SLIT=40, GAP=60, ARM=92, HAT=.66, EDGE=70, BETWEEN=64, FLAG=46, ROOM=.82, HOLE=.9, AIR=46, HOOK=176, FOOT=16)
BLACK = dict(WID=1.13, V=196, H=164, SLIT=28, GAP=38, ARM=84, HAT=.46, EDGE=60, BETWEEN=36, FLAG=44, ROOM=.50, HOLE=1.9, AIR=32, HOOK=200, FOOT=30)
LADDER = {300: 0, 400: .139, 500: .43, 600: .70, 700: 1, 800: 1.47, 900: 2}
SCALE = EM / CELL
LIFT = MIDDLE - (880 - (66 + 962) / 2) * SCALE


def setup(weight):
    share = LADDER[weight]
    low, high, share = (LIGHT, BOLD, share) if share <= 1 else (BOLD, BLACK, share - 1)
    step = {k: low[k] + (high[k] - low[k]) * share for k in low}
    draw.S.clear(); draw.S.update(P=step, V=step['V'], H=step['H'], TURN=step['HOOK'], SQ=2.7, FLAG=step['FLAG'], HAT=step['HAT'], LEGS='curve')


def letter(ch):
    cell, step = CELL, draw.S['P']
    if ch in CONSONANTS:
        wide, high = cell - 2 * step['EDGE'], 896; middle = cell / 2
        v = min(step['V'], (wide * .72 - step['SLIT'] * (draw.COL[ch] - 1) * .9) / draw.COL[ch]); h = min(step['H'], (high * .76 - draw.ROW[ch][1] * step['SLIT']) / draw.ROW[ch][0])
        pen = draw.Heavy(h, v, step['SLIT']); pen.k0 = .48 - v / (wide * .72)
        return pen.cons(ch, middle - wide * .36, 66 + high * .12, middle + wide * .36, 962 - high * .12, 'final')
    shape = draw.syllable(chr(0xac00 + 11 * 588 + VOWELS.index(ch) * 28), bare=True)
    left, top, right, foot = shape.bounds
    return affine_transform(shape, [1, 0, 0, 1, cell / 2 - (left + right) / 2, (66 + 962) / 2 - (top + foot) / 2])


def shaped(ch):
    shape = draw.syllable(ch) if ch >= '가' else letter(ch)
    shape = affine_transform(shape, [SCALE, 0, 0, -SCALE, 0, 880 * SCALE + LIFT])
    return shape.buffer(-1, join_style=2, mitre_limit=8).buffer(1, join_style=2, mitre_limit=8)


def glyph(ch):
    pen = TTGlyphPen(None); shape = shaped(ch)
    for part in getattr(shape, 'geoms', [shape]):
        part = orient(part.simplify(.3), -1)
        for ring in [part.exterior, *part.interiors]:
            spots = [(round(x), round(y)) for x, y in ring.coords[:-1]]; pen.moveTo(spots[0]); [pen.lineTo(p) for p in spots[1:]]; pen.closePath()
    return pen.glyph()


def master(weight, chars, to):
    setup(weight)
    with Pool() as pool: made = pool.map(glyph, chars, chunksize=32)
    names = [f'uni{ord(c):04X}' for c in chars]; glyphs = {'.notdef': TTGlyphPen(None).glyph()} | dict(zip(names, made))
    fb = FontBuilder(EM, isTTF=True); fb.setupGlyphOrder(list(glyphs)); fb.setupCharacterMap({ord(c): n for c, n in zip(chars, names)}); fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (EM, getattr(g, 'xMin', 0) or 0) for n, g in glyphs.items()}); fb.setupHorizontalHeader(ascent=880, descent=-120)
    fb.setupNameTable({'familyName': 'Title', 'styleName': str(weight)}); fb.setupOS2(); fb.setupPost(); fb.save(to)


def married(places, chars=None):
    chars = chars or SYLLABLES + LETTERS
    with TemporaryDirectory() as folder:
        files = [str(Path(folder) / f'{w}.ttf') for w in places]
        for weight, file in zip(places, files): master(weight, chars, file)
        out = str(Path(folder) / 'married.ttf'); rules = build_variable_font(files, list(places.values()), out, default=places[300])['rules']
        font = TTFont(out); font.ensureDecompiled(); drawn = {}
        for weight, file in zip(places, files): own = TTFont(file); own.ensureDecompiled(); drawn[weight] = {n: own['glyf'][n] for n in own.getGlyphOrder()[1:]}
        return font, rules, drawn


def added(font, places):
    made, rules, drawn = married(places); glyf, hmtx = font['glyf'], font['hmtx']; names = made.getGlyphOrder()[1:]; order = list(font.getGlyphOrder()) + names
    moves = {n: made['gvar'].variations[n] for n in names}
    font.setGlyphOrder(order); glyf.setGlyphOrder(order)
    for n in names: g = glyf.glyphs[n] = made['glyf'][n]; g.recalcBounds(glyf); hmtx[n] = EM, g.xMin
    for table in font['cmap'].tables:
        if table.isUnicode(): table.cmap = table.cmap | made.getBestCmap()
    font['gvar'].variations.update(moves)
    if 'HVAR' in font: data = font['HVAR'].table.VarStore.VarData[0]; data.Item += [[0] * len(data.VarRegionIndex) for _ in names]; data.ItemCount = len(data.Item)
    font['OS/2'].ulCodePageRange1 |= 1 << 19; font['OS/2'].ulUnicodeRange2 |= 1 << 20 | 1 << 24
    return rules, drawn
