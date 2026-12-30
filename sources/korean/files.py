from io import BytesIO
from multiprocessing import Pool
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont
from make import based, spans
from . import build, strokes
from .font import cut, extended, slices, small
from .looks import FAMILIES, WEIGHTS

BROAD = 8


def families(): return {**{f: build.whole(f) for f in FAMILIES}, **{f'GothicWeb{s}': strokes.whole(s) for s in ('Shadow', 'Neon', 'Retro')}}


def axes(out, family):
    path = out / 'fonts/variable' / f'{family}[wght].ttf'
    if not path.exists(): return {}
    font = TTFont(path); axis = font['fvar'].axes[0]; return dict(axis=(axis.minValue, axis.defaultValue, axis.maxValue), segments=font['avar'].segments['wght'])


def lettered(otf, ttf):
    old, new = TTFont(otf, recalcTimestamp=False), TTFont(ttf, recalcTimestamp=False); old.ensureDecompiled(); top = old['CFF '].cff.topDictIndex[0]; made = {n: top.CharStrings[n] for n in old.getGlyphOrder()}; info = {k: v for k, v in top.rawDict.items() if k in ('FullName', 'FamilyName', 'version')}; shapes = new.getGlyphSet(); more = [n for c, n in sorted(new.getBestCmap().items()) if n not in made]
    for g in made.values(): g.decompile()
    for n in more: pen = T2CharStringPen(new['hmtx'][n][0], shapes); shapes[n].draw(pen); made[n] = pen.getCharString()
    ps = old['name'].getDebugName(6); old.setGlyphOrder([*old.getGlyphOrder(), *more]); fb = FontBuilder(font=old); fb.isTTF = False; fb.setupCFF(ps, info, made, {}); fb.setupMaxp()
    for n in more: old['hmtx'][n] = new['hmtx'][n][0], round(made[n].calcBounds(None)[0])
    for table in old['cmap'].tables:
        if table.isUnicode(): table.cmap = table.cmap | {c: n for c, n in new.getBestCmap().items() if n in more}
    old['BASE'] = new['BASE']
    for tag in ('ulCodePageRange1', 'ulUnicodeRange2'): setattr(old['OS/2'], tag, getattr(new['OS/2'], tag))
    old.save(otf)


def one(job):
    path, family = job; font = TTFont(path, recalcTimestamp=False); None if family == 'GothicWeb' else extended(font, family, MADE[family], None if 'fvar' in font else WEIGHTS[path.stem.split('-')[1].removesuffix('Italic') or 'Regular'], **AXES[family]); based(font); whole = 'variable' in path.parts or family not in ('GothicWeb', 'GothicWebMono'); font.save(path); out = None
    if whole and 'Italic' not in path.stem: data = BytesIO(); small(TTFont(path, recalcTimestamp=False), [ord(c) for s in slices().values() for c in s]).save(data); out = family, data.getvalue()
    if (otf := path.parents[1] / 'otf' / f'{path.stem}.otf').exists(): lettered(otf, path)
    return out


def rules(family):
    name = 'Gothic Web' + (f' {family[9:]}' if family[9:] else ''); weight = {'GothicWeb': '300 900', 'GothicWebMono': '300 600'}.get(family, '400'); parts = list(slices().items()); css = []
    for how in ('', 'font-style:italic;') if family == 'GothicWebMono' else ('',):
        for piece, signs in [*parts[-1:BROAD - 2:-1], *parts[:BROAD - 1]]: css.append(f"@font-face{{font-family:'{name}';{how}font-weight:{weight};font-display:swap;src:url(fonts/webfonts/{family}-{piece}.woff2) format('woff2');unicode-range:{f'U+{ord(signs[0]):X}-{ord(signs[-1]):X}' if (piece, signs) in parts[BROAD - 1:] else spans(map(ord, signs))}}}")
    return css


def main(out, css):
    global MADE, AXES
    out = Path(out); MADE = families(); AXES = {f: axes(out, f) for f in MADE}; jobs = [(p, p.stem.split('[')[0].split('-')[0]) for p in sorted([*(out / 'fonts/ttf').glob('*.ttf'), *(out / 'fonts/variable').glob('*.ttf')], key=lambda p: -p.stat().st_size)]
    with Pool(4) as pool: bases = dict(filter(None, pool.imap_unordered(one, jobs, 1))); pool.map(cut, [(bases[f], [ord(c) for c in signs], out / 'fonts/webfonts' / f'{f}-{piece}.woff2') for f in bases for piece, signs in slices().items()], 1)
    return css[:-1] + [r for f in [*MADE, 'GothicWeb'] for r in rules(f)] + css[-1:]
