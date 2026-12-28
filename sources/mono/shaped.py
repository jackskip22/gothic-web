import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

def shaper(path):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path)))); plain = TTFont(path); order, names = plain.getGlyphOrder(), {n: chr(c) for c, n in plain.getBestCmap().items()}
    def go(text, feature=None, tongue=None):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
        if tongue: b.language = tongue
        hb.shape(font, b, {feature: 1} if feature else {}); return [names.get(order[g.codepoint], order[g.codepoint]) for g in b.glyph_infos], [(p.x_offset, p.y_offset, p.x_advance) for p in b.glyph_positions]
    return go

LOOSE = 'e\u0301', 'A\u030a', 'c\u0327', 'a\u0328', 's\u0326', 'i\u0308'
def accents(path):
    go, out = shaper(path), []
    for c, name in TTFont(path).getBestCmap().items():
        if name not in (came := go(chr(c))[0]) and chr(c) not in came: out.append(f'{path.name}: {chr(c)} alone came as {came}')
    for pair in LOOSE:
        if len(go(pair)[0]) != 1: out.append(f'{path.name}: {pair} stays in two parts')
    for text, base in (('x\u0304', 'x'), ('i\u0304\u0301', 'ī'), ('j\u0301', 'ȷ'), ('Q\u0303', 'Q'), ('і\u0301', 'ı'), ('i\u0331', 'i')):
        signs, places = go(text)
        if signs[0] != base or places[-1][2] or len(signs) != 2: out.append(f'{path.name}: {text} came as {signs}')
    if go('i\u0304\u0301')[1][1][1] <= go('x\u0301')[1][1][1]: out.append(f'{path.name}: two accents lie on each other')
    for text, tongue, want in (('şţŞŢ', 'ro', 'șțȘȚ'), ('şţŞŢ', 'mo', 'șțȘȚ'), ('şţŞŢ', 'tr', 'şţŞŢ'), ('íj', 'nl', 'íȷ\u0301')):
        if ''.join(go(text, tongue=tongue)[0]) != want: out.append(f'{path.name}: {text} in {tongue} came as {go(text, tongue=tongue)[0]}')
    glyphs, codes = TTFont(path).getGlyphSet(), TTFont(path).getBestCmap(); tall = []
    for c in 'iį': pen = BoundsPen(glyphs); glyphs[codes[ord(c)]].draw(pen); tall.append(round(pen.bounds[3]))
    if tall[0] != tall[1]: out.append(f'{path.name}: į has lost its dot')
    dots = [chr(c) for c in range(0x2801, 0x2900)]
    if 0x2801 in codes and (go(''.join(dots), 'ss01')[0] != [f'dots.{ord(c):04X}' for c in dots] or go(''.join(dots))[0] != dots): out.append(f'{path.name}: the braille dots do not part')
    if not go('-', 'case')[1][0][1] > go('-')[1][0][1]: out.append(f'{path.name}: the dash stays low between capitals')
    return out
