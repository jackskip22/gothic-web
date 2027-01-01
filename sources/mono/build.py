from multiprocessing import Pool
from io import BytesIO
from pathlib import Path
from unicodedata import normalize
from fontTools.cu2qu import curves_to_quadratic
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib import TTFont, newTable
from fontTools.varLib import build as merge, instancer
from string import ascii_letters as LETTERS
from .files import ACCENTS, cut, otf, ranges, straight
from make import SLICES, named, overlaps, pages, stat, titled, unhinted
from . import japanese
from .features import SCRIPTS, block, capital, composed, local, middle, placed, stacked
from .heights import LONG
from .lean import STEP
from .ufo import write
from .letters import draw
from .more import HOOKS, LEANT, SPOTS
from .terminal import BRAILLE, loose as parted
from .world import SAME, STRESSED, script
from .strokes import TALL as HEAD
from .rules import BIG, EM, EMPTY, FAMILY, LINE, LOOSE, MASTERS, MORE, TERMINAL, NEEDS, RANGES, WORLD, SMALL, SPARE, STEPS, STRIKE, TALL, UNDER, VERSION, WEIGHTS, WIDE, characters

PLAIN = FAMILY.replace(' ', '')
ENDS = min(WEIGHTS), max(WEIGHTS)
LATE = 4
CLOSE = .45
PARTS = {'cyrillic': '-cyrillic', 'greek': '-greek', 'all': ''}

def large(P): return [[[(x * BIG, y * BIG) for x, y in e] for e in r] for r in P]
def glyphs(looks, coarse=False):
    k = round(BIG) if coarse else 1; looks = looks if coarse else [large(P) for P in looks]; done = [([], [], []) for _ in looks]
    for rings in zip(*looks):
        for coords, flags, stops in done: stops.append(0)
        for pieces in zip(*rings):
            bent = curves_to_quadratic(pieces, [CLOSE] * len(pieces)) if len(pieces[0]) == 4 else pieces
            for (coords, flags, _), piece in zip(done, bent): coords += piece[1:]; flags += [0] * (len(piece) - 2) + [1]
        for coords, _, stops in done: stops[-1] = len(coords) - 1
    out = []
    for coords, flags, stops in done:
        g = Glyph(); g.numberOfContours = len(stops)
        if stops:
            g.coordinates = GlyphCoordinates([(round(x) * k, round(y) * k) for x, y in coords]); g.flags = bytearray(flags); g.flags[0] |= flagOverlapSimple
            g.endPtsOfContours = stops; g.program = Program(); g.program.fromBytecode(b'')
        out.append(g)
    return out

def joined(style): return style.replace(' ', '')
def styled(style, italic): return style if not italic else 'Italic' if style == 'Regular' else f'{style} Italic'
def slanted(font, italic):
    if not italic: return
    font['post'].italicAngle = -11; font['hhea'].caretSlopeRise, font['hhea'].caretSlopeRun = 1000, 194; font['OS/2'].fsSelection = font['OS/2'].fsSelection & ~0x40 | 1; font['head'].macStyle |= 2
def whole(italic): return f"{PLAIN}{'-Italic' if italic else ''}[wght].ttf"

def spots(names, italic):
    here, hooks = (SPOTS | LEANT[0], HOOKS | LEANT[1]) if italic else (SPOTS, HOOKS); out = {c: ((300, 710 if c.isupper() else HEAD if c in 'bdfhklt' else 530), (300, 0), (hooks.get(c, 300), 0)) for c in names if len(normalize('NFD', c)) == 1 and c.isalpha() and (ord(c) < 0x250 or 0x370 <= ord(c) < 0x530) and c not in 'ªº'} | {'◌': ((300, 672), (300, 40), (300, 40))}
    for c in out: x = here.get(SAME.get(c, c)); out[c] = out[c] if x is None else ((x, out[c][0][1]), *out[c][1:])
    return out | {'ı': out['i'], 'ȷ': out['j']} | {c: (-300, 530 if ord(c) < 0x320 else 0) for c in names if ord(c) in LOOSE}

def pointed(name, flags=0x204):
    g = Glyph(); g.numberOfContours = -1; c = GlyphComponent(); c.glyphName, c.x, c.y, c.flags = name, 0, 0, flags; g.components = [c]; return g

def tall(signs): return block('case', [f'sub {signs[c]} by {n};' for n, c in LONG.items()])

def stacked_dots(code):
    g = Glyph(); g.numberOfContours = -1; g.components = []
    for i in range(8):
        if code >> i & 1: part = GlyphComponent(); part.glyphName, part.x, part.y, part.flags = parted(0x2800 + (1 << i)), 0, 0, 4; g.components.append(part)
    return g

def look(sign): return [(japanese.draw if japanese.known(sign) else draw)(sign, w) for w in MASTERS]

def eastern(east):
    codes = {ord(c) for c in east}; late = sorted(c for c in codes if 0x4e00 <= c < 0xff00 and not any(SLICES[f'kanji-{n}'](c) for n in (1, 2, 3))) + sorted(c for c in codes if c > 0xffff); size = -(-len(late) // LATE)
    return [('kana', {c for c in codes if not 0x4e00 <= c < 0xff00 and c <= 0xffff} | {0x3000}), *((f'kanji-{n}', {c for c in codes if SLICES[f'kanji-{n}'](c)}) for n in (1, 2, 3)), *((f'kanji-{n + 4}', set(late[n * size:(n + 1) * size])) for n in range(LATE))]

def masters(sets, italic=False, east=None):
    names = {c: named(chr(c)) for c in characters(sets)} | {0x20: 'space'}
    frame = [[[a, b] for a, b in zip(r, r[1:] + r[:1])] for r in ([(80, 0), (80, 710), (520, 710), (520, 0)], [(140, 60), (460, 60), (460, 650), (140, 650)])]
    drawn = {'.notdef': glyphs([frame] * len(MASTERS))} | {n: glyphs([[]] * len(MASTERS) if c in EMPTY else [draw(chr(c), w, italic=italic) for w in MASTERS]) if chr(c) not in SAME else [pointed(names[ord(SAME[chr(c)])]) for _ in MASTERS] for c, n in names.items()}
    if NEEDS in sets: drawn |= {parted(c): glyphs([draw(parted(c), w) for w in MASTERS]) if (c - 0x2800).bit_count() == 1 else [stacked_dots(c) for _ in MASTERS] for c in BRAILLE}
    drawn |= {n: glyphs([draw(n, w, italic=italic) for w in MASTERS]) for n in LONG}
    loose = {names[c] for c in LOOSE if c in names}; signs = {chr(c): n for c, n in names.items()}; put = stacked(spots(signs, italic), signs)
    wide = {}
    if east: names |= {ord(c): named(c) for c in east} | {0x3000: 'uni3000'}; wide = {named(c): round(japanese.width(c) * BIG) for c in east} | {'uni3000': round(japanese.CELL * BIG)}; drawn |= {named(c): glyphs(east[c], c not in japanese.WIDE) for c in east} | {'uni3000': glyphs([[]] * len(MASTERS))}
    for i, weight in enumerate(MASTERS):
        fb = FontBuilder(EM, isTTF=True); fb.setupGlyphOrder(list(drawn)); fb.setupCharacterMap(names)
        made = {n: g[i] for n, g in drawn.items()}; fb.setupGlyf(made)
        for g in made.values(): g.recalcBounds(fb.font['glyf'])
        fb.setupHorizontalMetrics({n: (0 if n in loose else wide.get(n, WIDE), g.xMin if g.numberOfContours else 0) for n, g in made.items()}); fb.setupHorizontalHeader(ascent=LINE[0], descent=LINE[1]); titled(fb, FAMILY, styled(WEIGHTS[weight], italic), number=VERSION)
        fb.setupOS2(version=4, sTypoAscender=LINE[0], sTypoDescender=LINE[1], sTypoLineGap=0, usWinAscent=SPARE[0], usWinDescent=SPARE[1], usWeightClass=weight, fsType=0, sxHeight=SMALL, sCapHeight=TALL, yStrikeoutPosition=STRIKE[0], yStrikeoutSize=STRIKE[1], fsSelection=0xC0)
        if east: fb.font['OS/2'].xAvgCharWidth = WIDE; fb.font['OS/2'].recalcUnicodeRanges(fb.font)
        fb.font['OS/2'].panose.bFamilyType = 2; fb.font['OS/2'].panose.bProportion = 9; pages(fb.font); unhinted(fb.font)
        fb.setupPost(isFixedPitch=1, underlinePosition=UNDER[0], underlineThickness=UNDER[1]); fb.updateHead(fontRevision=float(VERSION), created=3880864800, modified=3880864800); slanted(fb.font, italic); by = STEP if italic else 0; gpos = gsub = ''
        if NEEDS in sets: gpos = placed(signs, put, BIG, by) + capital(signs, lambda c: middle(draw(c, weight)), BIG, by) + block('ss02', [f"pos {signs[':']}' <0 {round(35 * BIG)} 0 0> {signs['=']};"]); gsub = SCRIPTS + composed(signs) + local(signs) + tall(signs) + block('ss01', ['featureNames { name "Braille dots"; };', *(f'sub {signs[chr(c)]} by {parted(c)};' for c in BRAILLE)]); addOpenTypeFeaturesFromString(fb.font, gpos, tables={'GPOS', 'GDEF'}); addOpenTypeFeaturesFromString(fb.font, gsub, tables={'GSUB', 'name'})
        else: gsub = tall(signs); addOpenTypeFeaturesFromString(fb.font, gsub, tables={'GSUB'})
        yield weight, fb.font, gsub + gpos

def fixed(font, weight, style, italic=False):
    out = instancer.instantiateVariableFont(font, {'wght': weight}, inplace=False, overlap=instancer.OverlapMode.KEEP_AND_SET_FLAGS)
    kept = {f.Feature.FeatureParams.UINameID for f in out['GSUB'].table.FeatureList.FeatureRecord if f.Feature.FeatureParams}
    out['name'].names = [n for n in out['name'].names if (n.nameID < 25 or n.nameID in kept) and n.nameID not in (16, 17)]; bold = weight == ENDS[1]; plain = style == 'Regular' or bold; own, style = style, styled(style, italic)
    for n, text in ((1, FAMILY if plain else f'{FAMILY} {own}'), (2, styled('Bold' if bold else 'Regular', italic)), (3, f'{PLAIN}-{joined(style)} {VERSION}'), (4, f'{FAMILY} {style}'), (6, f'{PLAIN}-{joined(style)}')): out['name'].setName(text, n, 3, 1, 0x409)
    if own != 'Regular': out['name'].setName(FAMILY, 16, 3, 1, 0x409); out['name'].setName(style, 17, 3, 1, 0x409)
    out['OS/2'].usWeightClass = weight; out['OS/2'].fsSelection = 0xA0 if bold else 0xC0; out['head'].macStyle = int(bold); slanted(out, italic); removeOverlaps(out); straight(out, sorted({n for c, n in out.getBestCmap().items() if c < 0x2e80})); overlaps(out); return out

def single(task):
    out, weight, style, drawn, italic, latin = task; name = f'{PLAIN}-{joined(styled(style, italic))}'; ttf = out / 'fonts/ttf' / f'{name}.ttf'; fixed(TTFont(out / 'fonts/variable' / whole(italic), recalcTimestamp=False), weight, style, italic).save(ttf)
    otf(ttf, drawn, MASTERS, STEPS.get(weight, weight), out / 'fonts/otf' / f'{name}.otf', BIG); small = BytesIO(); fixed(TTFont(BytesIO(latin), recalcTimestamp=False), weight, style, italic).save(small)
    for part, end in PARTS.items(): small.seek(0); cut(TTFont(small, recalcTimestamp=False), out / 'fonts/webfonts' / f'{name}{end}.woff2', [c for c in characters() if script(c) == part], ('*',) if part == 'all' else ('kern',))

def variable(sets=(RANGES, NEEDS, WORLD, TERMINAL, MORE), italic=False, east=None, to=None):
    doc = DesignSpaceDocument(); axis = AxisDescriptor(); axis.name, axis.tag, axis.minimum, axis.default, axis.maximum = 'Weight', 'wght', ENDS[0], 400, ENDS[1]; axis.map = [(w, STEPS.get(w, w)) for w in WEIGHTS]; doc.addAxis(axis)
    for weight, font, features in masters(sets, italic, east):
        s = SourceDescriptor(); s.font, s.location, s.name = font, {'Weight': weight}, str(weight); s.familyName, s.styleName = FAMILY, styled(WEIGHTS[weight], italic); doc.addSource(s)
        if to: s.filename = f"{PLAIN}{'-Italic' * italic}-{weight}.ufoz"; write(to / s.filename, font, s.styleName, features)
    for weight, style in WEIGHTS.items(): doc.addInstanceDescriptor(familyName=FAMILY, styleName=styled(style, italic), location={'Weight': STEPS.get(weight, weight)}, postScriptFontName=f'{PLAIN}-{joined(styled(style, italic))}')
    if to: doc.write(to / f"{PLAIN}{'-Italic' * italic}.designspace")
    font = merge(doc)[0]; stat(font, WEIGHTS, more=[dict(tag='ital', name='Italic', values=[dict(value=1, name='Italic') if italic else dict(value=0, name='Roman', flags=2, linkedValue=1)])]); overlaps(font)
    if italic: font['name'].setName(f'{PLAIN}Italic', 25, 3, 1, 0x409)
    return font

def listed(data, to): font = TTFont(BytesIO(data), recalcTimestamp=False); tongues = font['meta'] = newTable('meta'); tongues.data = {'dlng': 'Cyrl, Grek, Latn', 'slng': 'Cyrl, Grek, Latn'}; [font['name'].setName('Copyright 2026 The Gothic Web Project Authors (https://github.com/jackskip22/gothic-web)', 0, r.platformID, r.platEncID, r.langID) for r in font['name'].names if r.nameID == 0]; font.save(to)

def family(out, east, italic=False):
    file = out / 'fonts/variable' / whole(italic); mark, how_ = ('Italic', 'font-style:italic;') if italic else ('', ''); variable(italic=italic, east=east).save(file); latin = BytesIO(); variable(italic=italic, to=out / 'sources/ufo').save(latin); listed(latin.getvalue(), out / 'fonts/google' / whole(italic)); before = BytesIO(); variable((RANGES,), italic).save(before)
    drawn = {chr(c): [draw(chr(c), w, italic=italic) for w in MASTERS] for c in characters() if c not in EMPTY} | {parted(c): [draw(parted(c), w) for w in MASTERS] for c in BRAILLE} | {n: [draw(n, w, italic=italic) for w in MASTERS] for n in LONG} | east; drawn = {c: [large(P) for P in looks] for c, looks in drawn.items()}
    with Pool() as pool: pool.map(single, [(out, w, n, drawn, italic, latin.getvalue()) for w, n in WEIGHTS.items()], 1)
    loose = {ord(c) for c in LETTERS + STRESSED} | {c for c in characters() if c in LOOSE}; signs = set(characters((NEEDS,))) - loose; css = []
    for name, codes, font, how in (('accents', loose, latin, ACCENTS), ('terminal', set(characters((TERMINAL,))), latin, ('ss01',)), *((name, {c for c in characters((WORLD, MORE)) if script(c) == name}, latin, ('kern',)) for name in ('cyrillic', 'greek')), ('signs', signs, latin, ('kern',)), ('more', {c for c in characters((MORE,)) if script(c) == 'all'}, latin, ('kern',)), ('all', set(characters((RANGES,))), before, ('kern', 'case'))):
        font.seek(0)
        cut(TTFont(font, recalcTimestamp=False), out / 'fonts/webfonts' / f'{PLAIN}{mark}-{name}.woff2', codes, how); css.append(f"@font-face{{font-family:'{FAMILY}';{how_}font-weight:{ENDS[0]} {ENDS[1]};font-display:swap;src:url(fonts/webfonts/{PLAIN}{mark}-{name}.woff2) format('woff2');unicode-range:{ranges(codes)}}}")
    for name, codes in eastern(east):
        if not italic: cut(TTFont(file, recalcTimestamp=False), out / 'fonts/webfonts' / f'{PLAIN}-{name}.woff2', codes, ())
        css.append(f"@font-face{{font-family:'{FAMILY}';{how_}font-weight:{ENDS[0]} {ENDS[1]};font-display:swap;src:url(fonts/webfonts/{PLAIN}-{name}.woff2) format('woff2');unicode-range:{ranges(codes)}}}")
    return css

def main(out):
    out = Path(out)
    for part in ('google', 'otf', 'ttf', 'variable', 'webfonts'): (out / 'fonts' / part).mkdir(parents=True, exist_ok=True)
    (out / 'sources/ufo').mkdir(parents=True, exist_ok=True); signs = list(dict.fromkeys(japanese.signs()))
    with Pool() as pool: east = dict(zip(signs, pool.map(look, signs, 24)))
    return family(out, east) + family(out, east, True) + ["@font-face{font-family:'Gothic Web Mono Fallback';src:local('Courier New'),local('Liberation Mono');size-adjust:99.98%;ascent-override:100.52%;descent-override:29.51%;line-gap-override:0%}"]
