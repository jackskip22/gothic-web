from pathlib import Path
from fontTools.cu2qu import curves_to_quadratic
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib import build as merge, instancer
from make import named, sliced, titled
from rules import VERSION
from .letters import draw
from .rules import EM, EMPTY, FAMILY, GEIST, LINE, SMALL, SPARE, STRIKE, TALL, UNDER, WEIGHTS, WIDE, characters

PLAIN = FAMILY.replace(' ', '')
ENDS = min(WEIGHTS), max(WEIGHTS)
CLOSE = .12

def glyphs(looks):
    done = [([], [], []) for _ in looks]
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
            g.coordinates = GlyphCoordinates([(round(x), round(y)) for x, y in coords]); g.flags = bytearray(flags); g.flags[0] |= flagOverlapSimple
            g.endPtsOfContours = stops; g.program = Program(); g.program.fromBytecode(b'')
        out.append(g)
    return out

def masters():
    names = {c: named(chr(c)) for c in characters()} | {0x20: 'space'}
    frame = [[[a, b] for a, b in zip(r, r[1:] + r[:1])] for r in ([(80, 0), (80, 710), (520, 710), (520, 0)], [(140, 60), (460, 60), (460, 650), (140, 650)])]
    drawn = {'.notdef': glyphs([frame, frame])} | {n: glyphs([[], []] if c in EMPTY else [draw(chr(c), w) for w in ENDS]) for c, n in names.items()}
    for i, weight in enumerate(ENDS):
        fb = FontBuilder(EM, isTTF=True); fb.setupGlyphOrder(list(drawn)); fb.setupCharacterMap(names)
        made = {n: g[i] for n, g in drawn.items()}; fb.setupGlyf(made)
        for g in made.values(): g.recalcBounds(fb.font['glyf'])
        fb.setupHorizontalMetrics({n: (WIDE, g.xMin if g.numberOfContours else 0) for n, g in made.items()}); fb.setupHorizontalHeader(ascent=LINE[0], descent=LINE[1]); titled(fb, FAMILY, WEIGHTS[weight], GEIST)
        fb.setupOS2(version=4, sTypoAscender=LINE[0], sTypoDescender=LINE[1], sTypoLineGap=0, usWinAscent=SPARE[0], usWinDescent=SPARE[1], usWeightClass=weight, fsType=0, sxHeight=SMALL, sCapHeight=TALL, yStrikeoutPosition=STRIKE[0], yStrikeoutSize=STRIKE[1], fsSelection=0xC0)
        fb.font['OS/2'].panose.bFamilyType = 2; fb.font['OS/2'].panose.bProportion = 9
        fb.setupPost(isFixedPitch=1, underlinePosition=UNDER[0], underlineThickness=UNDER[1]); fb.updateHead(fontRevision=float(VERSION), created=3880864800, modified=3880864800); yield weight, fb.font

def fixed(font, weight, style):
    out = instancer.instantiateVariableFont(font, {'wght': weight}, inplace=False, overlap=instancer.OverlapMode.KEEP_AND_SET_FLAGS)
    out['name'].names = [n for n in out['name'].names if n.nameID < 25 and n.nameID not in (16, 17)]; plain = style in ('Regular', 'Bold')
    for n, text in ((1, FAMILY if plain else f'{FAMILY} {style}'), (2, style if plain else 'Regular'), (3, f'{PLAIN}-{style} {VERSION}'), (4, f'{FAMILY} {style}'), (6, f'{PLAIN}-{style}')): out['name'].setName(text, n, 3, 1, 0x409)
    if not plain: out['name'].setName(FAMILY, 16, 3, 1, 0x409); out['name'].setName(style, 17, 3, 1, 0x409)
    out['OS/2'].usWeightClass = weight; out['OS/2'].fsSelection = 0xA0 if style == 'Bold' else 0xC0; out['head'].macStyle = int(style == 'Bold'); removeOverlaps(out); return out

def main(out):
    out = Path(out); doc = DesignSpaceDocument(); axis = AxisDescriptor(); axis.name, axis.tag, axis.minimum, axis.default, axis.maximum = 'Weight', 'wght', ENDS[0], ENDS[0], ENDS[1]; doc.addAxis(axis)
    for part in ('ttf', 'variable', 'webfonts'): (out / 'fonts' / part).mkdir(parents=True, exist_ok=True)
    for weight, font in masters(): s = SourceDescriptor(); s.font, s.location, s.name = font, {'Weight': weight}, str(weight); doc.addSource(s)
    for weight, style in WEIGHTS.items(): doc.addInstanceDescriptor(familyName=FAMILY, styleName=style, location={'Weight': weight}, postScriptFontName=f'{PLAIN}-{style}')
    font = merge(doc)[0]; whole = out / 'fonts/variable' / f'{PLAIN}[wght].ttf'; font.save(whole)
    for weight, style in WEIGHTS.items(): fixed(font, weight, style).save(out / 'fonts/ttf' / f'{PLAIN}-{style}.ttf')
    return sliced(whole, out, PLAIN, FAMILY, f'{ENDS[0]} {ENDS[1]}', {'all': lambda c: True})
