from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from fontTools.pens.pointPen import ReverseContourPointPen
from fontTools.ufoLib import UFOWriter
from .rules import FAMILY

NAMES = {0: 'copyright', 1: 'familyName', 2: 'styleName', 5: 'openTypeNameVersion', 9: 'openTypeNameDesigner', 11: 'openTypeNameManufacturerURL', 13: 'openTypeNameLicense', 14: 'openTypeNameLicenseURL'}

def info(font, style):
    os2, hhea, post, names = font['OS/2'], font['hhea'], font['post'], font['name']; major, minor = names.getDebugName(5).split()[1].split('.')
    return SimpleNamespace(**{k: names.getDebugName(n) for n, k in NAMES.items()} | dict(familyName=FAMILY, styleName=style, versionMajor=int(major), versionMinor=int(minor), unitsPerEm=font['head'].unitsPerEm, ascender=os2.sCapHeight, descender=hhea.descent, capHeight=os2.sCapHeight, xHeight=os2.sxHeight, italicAngle=post.italicAngle,
        openTypeHheaAscender=hhea.ascent, openTypeHheaDescender=hhea.descent, openTypeHheaLineGap=0, openTypeOS2TypoAscender=os2.sTypoAscender, openTypeOS2TypoDescender=os2.sTypoDescender, openTypeOS2TypoLineGap=0, openTypeOS2WinAscent=os2.usWinAscent, openTypeOS2WinDescent=os2.usWinDescent, openTypeOS2WeightClass=os2.usWeightClass, openTypeOS2Type=[], openTypeOS2Selection=[7],
        openTypeOS2StrikeoutPosition=os2.yStrikeoutPosition, openTypeOS2StrikeoutSize=os2.yStrikeoutSize, postscriptUnderlinePosition=post.underlinePosition, postscriptUnderlineThickness=post.underlineThickness, postscriptIsFixedPitch=True, openTypeOS2Panose=[2, 0, 0, 9, 0, 0, 0, 0, 0, 0]))

def write(to, font, style, features):
    order, glyf, codes = font.getGlyphOrder(), font['glyf'], {}
    for code, name in font.getBestCmap().items(): codes.setdefault(name, []).append(code)
    with TemporaryDirectory() as spot:
        home = Path(spot) / f'{to.stem}.ufo'; ufo = UFOWriter(home, fileCreator='gothic-web'); ufo.writeInfo(info(font, style)); ufo.writeFeatures(features); ufo.writeLib({'public.glyphOrder': order}); glyphs = ufo.getGlyphSet()
        for name in order: glyphs.writeGlyph(name, SimpleNamespace(width=font['hmtx'][name][0], unicodes=sorted(codes.get(name, ()))), lambda pen: glyf[name].drawPoints(ReverseContourPointPen(pen), glyf))
        glyphs.writeContents(); ufo.writeLayerContents(['public.default']); ufo.close(); hold = BytesIO()
        with ZipFile(hold, 'w', ZIP_DEFLATED, compresslevel=9) as pack:
            for file in sorted(p for p in home.rglob('*') if p.is_file()): pack.writestr(ZipInfo(str(file.relative_to(spot))), file.read_bytes(), ZIP_DEFLATED, 9)
    to.write_bytes(hold.getvalue())
