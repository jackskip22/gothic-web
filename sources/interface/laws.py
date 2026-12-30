from hashlib import sha1
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from .build import HERE, PLAIN
MOST = 1.2

def points(shapes, name): pen = DecomposingRecordingPen(shapes); shapes[name].draw(pen); return [v for _, p in pen.value for q in p for v in q]

def digest(spots): return sha1(' '.join(str(round(v)) for v in spots).encode()).hexdigest()[:12]

def rows(name): return {row[0]: row[2:] for row in (HERE / 'letters' / name).read_text(encoding='utf-8').splitlines()}

def moved(path):
    font = TTFont(path); names = font.getBestCmap(); light, bold = (font.getGlyphSet(location={'wght': w}) for w in (300, 700)); bad = []
    for ch, stands in rows('held.txt').items():
        if ord(ch) not in names or digest(points(light, names[ord(ch)])) != stands: bad.append(f'{PLAIN}: the light of {ch} moved')
    for ch, stands in rows('seen.txt').items():
        got, stands = points(bold, names[ord(ch)]) if ord(ch) in names else [], [float(v) for v in stands.split()]
        if len(got) != len(stands) or max(abs(a - b) for a, b in zip(got, stands)) > MOST: bad.append(f'{PLAIN}: the 700 of {ch} moved')
    return bad
