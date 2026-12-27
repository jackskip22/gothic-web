from shapely.geometry import LineString
from accents import BESIDE, CLAWS, FIRST, SECOND, TALL, WANTED, heads
from rules import KERN

FEW, MOST, NEAR, DEEP = 12, 90, 34, 150
ROWS = range(-100, 721, 20)

def sides(shape, width):
    left, right = [], []
    for y in ROWS:
        cut = shape.intersection(LineString([(-400, y + .5), (width + 400, y + .5)]))
        if cut.is_empty: left.append(None); right.append(None)
        else: left.append(cut.bounds[0]); right.append(width - cut.bounds[2])
    return left, right

def gap(right, left):
    both = [min(a + b, DEEP) if a is not None and b is not None else DEEP for a, b in zip(right, left)]
    live = [g for g, a, b in zip(both, right, left) if a is not None or b is not None]
    touch = [a + b for i, a in enumerate(right) if a is not None for b in left[max(0, i - 1):i + 2] if b is not None]
    return sum(live) / len(live), min(touch, default=DEEP)

def kerned(letters, near=NEAR, most=MOST, more=None):
    if not KERN: return {}
    use = [c for c in letters if c not in 'ªºȷ' and (c not in WANTED and c not in SECOND and c.isalnum() or c in '.,-\'"\u2018\u2019\u201c\u201d:;!?/%')]; pairs = {}
    looks = [{c: sides(shape, width) for c, (width, shape) in look.items() if c in use} for look in (letters, more) if look]; edges = looks[0]; even = gap(edges['H'][1], edges['H'][0])[0]
    for a in use:
        for b in use:
            if a.isdigit() and b.isdigit(): continue
            mean, _ = gap(edges[a][1], edges[b][0]); least = min(gap(look[a][1], look[b][0])[1] for look in looks)
            k = round(near - least if least < near else -min(most, max(0, (mean - even) * KERN * .8), least - near))
            if abs(k) >= FEW: pairs[a, b] = k
    return pairs

def written(pairs, letters, named):
    first, second = {}, {}
    for c in letters:
        if c in 'ªºȷ' or '̀' <= c < 'Ͱ': continue
        if c not in BESIDE: first.setdefault(heads(c, FIRST), []).append(named(c))
        second.setdefault(heads(c, SECOND), []).append(named(c))
    lone = lambda a, b: len(first[a]) == len(second[b]) == 1; group = lambda names: '[' + ' '.join(names) + ']'
    return ' '.join([f'pos {named(a)} {named(b)} {k};' for (a, b), k in pairs.items() if lone(a, b)] + [f'enum pos {group(map(named, CLAWS))} {group(map(named, "jĵ"))} 70;', f'enum pos {group(map(named, "ďľ"))} {group(map(named, TALL))} 90;'] + [f'pos {group(first[a])} {group(second[b])} {k};' for (a, b), k in pairs.items() if not lone(a, b)])
