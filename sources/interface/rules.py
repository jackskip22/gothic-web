FAMILY = 'Gothic Web'
EM = 1000
UP, DOWN, HANG = 880, 120, 210
WEIGHTS = {300: 'Light', 400: 'Regular', 500: 'Medium', 700: 'Bold', 900: 'Black'}
INSTANCES = WEIGHTS | {600: 'SemiBold', 800: 'ExtraBold'}
LEAN = .0699
FAT = 500

PEN = {300: (57, 56), 400: (68, 62), 700: (128, 128), 900: (156, 156)}
EVEN = [(300, 300), (400, 400), (700, 726), (900, 900)]
MARK = {'!': {300: (.75, .8), 900: (.42, .5)}, 'o': {300: (.7, .7), 900: (.34, .55)}, '*': {300: (1.2, 1.1), 900: (.86, 1.25)}}
BOLD = {700: {'!': .78, 'o': .6, '*': 1.2}, 900: {'!': .72, 'o': .6, '*': 1.2}}
CLEAR = 26
FACE = 52, -24, 948, 786
LITTLE = 150, -60, 850, 600
GRID = 100

AIR = {300: 1, 900: .32}
FEW, PUNCH = 5, .45
CROWDED = {700: (40, 48, .5, .58, .72)}
CLIMB, FEWEST, DARK, SHARE_OUT, SLIVER = 1.2, 132, .515, 150, 42
WIDER = {FACE: (32, -62, 968, 824), LITTLE: (134, -92, 866, 628)}
STEP = .93
GIVES = 12
MARGIN = 19
NEARLY, NARROW, EYELET, FINER, LITTLE_PEN = 28, 14, 60, .82, .92
STEEP, FIRM = .7, 14
THIN = {300: 300, 400: 300, 900: 900}
NEAR = 4.6
WORD = 39
SPEECH = {'計': 47.5, '記': 48, '訓': 48.5, '討': 52, '訪': 49, '設': 52, '許': 49, '訳': 48.5, '証': 45, '詞': 51.5, '試': 48, '詩': 50, '話': 51, '詳': 50.5, '誌': 51.5, '認': 52, '誕': 47, '語': 48.5, '誠': 45.5, '誤': 50.5, '説': 40, '読': 47.5, '課': 50.5, '調': 45, '談': 51.5, '論': 50, '諸': 51, '講': 49, '謝': 50, '識': 46.5, '議': 48, '護': 49}

CLOSE = 56
ENGLISH = 'second', 'second', 0
KINDS = {
    'second': dict(letters='second', foot=0, capital=730, small=445, side=44, slant=.0699, narrow=1, pens={300: (56, 53), 400: (69, 60), 900: (190, 83)}),
    'title': dict(letters='tall', foot=-16, capital=776, small=594, side=48, slant=.0699, narrow=.965, pens={300: (56, 54), 400: (68, 61), 900: (161, 95)}),
    'tall': dict(letters='tall', foot=-45, capital=795, small=565, side=50, slant=.1, narrow=1, pens={300: (56, 56), 400: (80, 63), 900: (200, 100)}),
    'low': dict(letters='low', foot=0, capital=763, small=458, side=46, slant=.0699, narrow=1, pens={300: (56, 54), 400: (66, 59), 900: (197, 82)}),
    'wide': dict(letters='wide', foot=0, capital=763, small=481, side=46, slant=.0699, narrow=1, pens={300: (56, 54), 400: (66, 59), 900: (184, 88)}),
}
ONE, TWO, SHARE = KINDS[ENGLISH[0]], KINDS[ENGLISH[1]], ENGLISH[2]
def between(a, b): return a + (b - a) * SHARE
FOOT, CAPITAL, SMALL, SIDE = (round(between(ONE[k], TWO[k])) for k in ('foot', 'capital', 'small', 'side'))
SLANT = between(ONE['slant'], TWO['slant'])
LATIN = {w: tuple(map(between, ONE['pens'][w], TWO['pens'][w])) for w in ONE['pens']}
