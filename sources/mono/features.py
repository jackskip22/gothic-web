from unicodedata import normalize
from .lean import FLOOR

UNDER, OGONEK = '\u0326\u0327\u0331', '\u0328'
RAISE = '-–—()[]{}|/\\:·•«»‹›¡¿@<>'
SCRIPTS = 'languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n' + ''.join(f'languagesystem latn {tongue};\n' for tongue in ('ROM', 'MOL', 'CAT', 'NLD'))

def group(names, signs): return '[' + ' '.join(names[c] for c in signs) + ']'
def block(tag, lines): return f'feature {tag} {{\n' + '\n'.join(lines) + f'\n}} {tag};\n'
def one(names, pairs): return [f'sub {names[a]} by {names[b]};' for a, b in pairs]

def kinds(names):
    marks = [c for c in names if '\u0300' <= c < '\u0332']
    return [c for c in marks if c not in UNDER + OGONEK], [c for c in marks if c in UNDER], [c for c in marks if c == OGONEK]

def soft(names):
    top, *below = kinds(names); bare = {'i': 'ı', 'і': 'ı', 'j': 'ȷ', 'ј': 'ȷ'}; low = group(names, [m for c in below for m in c]); top = group(names, top); dotted = group(names, bare)
    return '\n'.join(['lookup bare {', *one(names, bare.items()), '} bare;', 'lookup clawed {', f"sub {names['į']} by {names['ı']} {names[chr(0x328)]};", '} clawed;\n']), [f"sub {dotted}' lookup bare {top};", f"sub {dotted}' lookup bare {low} {top};", f"sub {names['į']}' lookup clawed {top};"]
def composed(names):
    whole = [(normalize('NFD', c), c) for c in names if len(c) == 1 and c < 'Ḁ' and len(normalize('NFD', c)) == 2 and all(p in names for p in normalize('NFD', c))]; lookups, dotless = soft(names)
    return lookups + block('ccmp', ['lookup whole {', *(f'sub {names[b]} {names[m]} by {names[c]};' for (b, m), c in whole), '} whole;', *dotless])

def local(names, dot=None):
    below = one(names, ('ŞȘ', 'şș', 'ŢȚ', 'ţț')); out = [line for tongue in ('ROM', 'MOL') for line in ('script latn;', f'language {tongue};', *below)]
    n = names; split = f"lookup parted {{ sub {n['j']} by {n['ȷ']} {n[chr(0x301)]}; }} parted;\n"
    out += ['script latn;', 'language NLD;', f"sub {n['í']} {n['j']}' lookup parted;"]
    if dot: out += ['script latn;', 'language CAT;', f"sub {n['l']} {n['·']}' {n['l']} by {n[dot[0]]};", f"sub {n['L']} {n['·']}' {n['L']} by {n[dot[1]]};"]
    return split + block('locl', out)

def placed(names, spots, scale=1, by=0):
    at = lambda x, y: f'<anchor {round((x + (y - FLOOR) * by) * scale)} {round(y * scale)}>'; out = []
    for tag, marks in zip(('top', 'low', 'tail'), kinds(names)): out += [f'markClass {names[m]} {at(*spots[m])} @{tag};' for m in marks]
    return '\n'.join(out) + '\n' + block('mark', [f'pos base {names[c]} {at(*top)} mark @top {at(*low)} mark @low {at(*tail)} mark @tail;' for c, (top, low, tail) in ((c, spot) for c, spot in spots.items() if len(spot) == 3)]) + block('mkmk', [f'pos mark {names[m]} {at(spots[m][0], spots[m][1] + 190)} mark @top;' for m in kinds(names)[0]])

def stacked(spots, names): return spots | {c: ((x, y + 190 * (b[1] < '\u0326')), low, tail) for c in names if len(c) == 1 and len(b := normalize('NFD', c)) == 2 and len(spots.get(b[0], ())) == 3 for (x, y), low, tail in [spots[b[0]]]}

def capital(names, middle, scale=1, by=0): return block('case', [f'pos {names[c]} <{round((355 - middle(c)) * by * scale)} {round((355 - middle(c)) * scale)} 0 0>;' for c in RAISE if c in names])
def middle(P): ys = [y for k in P for e in k for _, y in (e[0], e[-1])]; return (min(ys) + max(ys)) / 2
