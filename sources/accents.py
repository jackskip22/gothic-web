import unicodedata

ABOVE = {'\u0300': 'grave', '\u0301': 'acute', '\u0302': 'roof', '\u0303': 'wave', '\u0304': 'flat', '\u0306': 'cup', '\u0307': 'dot', '\u0308': 'dots', '\u030a': 'ring', '\u030b': 'twice', '\u030c': 'hook'}
BELOW = {'\u0326': 'comma', '\u0327': 'tail', '\u0328': 'claw'}
WANTED = 'ÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕÖÙÚÛÜÝàáâãäåçèéêëìíîïñòóôõöùúûüýÿĀāĂăĄąĆćĈĉĊċČčĎďĒēĔĕĖėĘęĚěĜĝĞğĠġĢģĤĥĨĩĪīĬĭĮįİĴĵĶķĹĺĻļĽľŃńŅņŇňŌōŎŏŐőŔŕŖŗŘřŚśŜŝŞşŠšŢţŤťŨũŪūŬŭŮůŰűŲųŴŵŶŷŸŹźŻżŽžȘșȚțẀẁẂẃẄẅỲỳ'
OTHERS = 'ÆÐØÞßæðøþĐđĦħıŁłŊŋŒœŦŧẞĲĳĿŀŉĸſ'
TALL = 'bdfhijkltßþđħłťďìíîïĩīĭĳĥĺļľŀķ' + ''.join(map(chr, range(65, 91))) + ''.join(c for c in WANTED + OTHERS if c.isupper()) + '0123456789!?\'"’”)'
COMMA = 'ĢģĶķĻļŅņŖŗŢţ'
BESIDE = 'ďťľĽ'
CLAWS = 'ĄąĘęĮįŲų'
FIRST = {'Æ': 'E', 'Œ': 'E', 'æ': 'e', 'œ': 'e', 'Ð': 'D', 'Đ': 'D', 'đ': 'd', 'Ø': 'O', 'ø': 'o', 'ð': 'o', 'þ': 'p', 'ħ': 'h', 'Ħ': 'H', 'ı': 'i', 'Ł': 'L', 'ł': 'l', 'ŋ': 'n', 'Ŋ': 'N', 'Ŧ': 'T', 'ŧ': 't', 'Ĳ': 'J', 'ĳ': 'j', 'ŉ': 'n', 'ĸ': 'k', 'ſ': 'f'}
SECOND = FIRST | {'Æ': 'A', 'Œ': 'O', 'æ': 'a', 'œ': 'o', 'þ': 'b', 'Ĳ': 'I', 'ĳ': 'i', 'Ŀ': 'L', 'ŀ': 'l', 'ŉ': 'ŉ', 'ĸ': 'n', 'ſ': 'h'}

def split(ch): base, mark = unicodedata.normalize('NFD', ch); return base, '\u0326' if ch in COMMA else mark
def heads(ch, table): return table.get(ch) or (split(ch)[0] if ch in WANTED else ch)

def rect(x, y, u, v): return 'p', [(x, y), (u, y), (u, v), (x, v)]
def lean(x, u, y, v, t): return 'p', [(x - t / 2, y), (x + t / 2, y), (u + t / 2, v), (u - t / 2, v)]
def span(quads): xs = [x for _, q in quads for x, _ in q]; return min(xs), max(xs)

def mark(kind, k, room):
    t, h, s = k['slant'], k['tall'], k['reach']; dot, d = k['dot'], k['high']
    if kind in ('roof', 'hook', 'twice') and room < 300: t = min(t, room * .37); s = min(s, (room - t) / 2)
    if kind == 'acute': return [lean(s * .42, -s * .42, 0, h, t)]
    if kind == 'comma': return [lean(t * .22, -t * .3, 0, h, t * .95)]
    if kind == 'grave': return [lean(-s * .42, s * .42, 0, h, t)]
    if kind == 'roof': return [lean(-k['point'], -s, 0, h, t), lean(k['point'], s, 0, h, t)]
    if kind == 'hook': return [lean(-s, -k['point'], 0, h, t), lean(s, k['point'], 0, h, t)]
    if kind == 'twice': a = (t + k['slit']) / 2; return [lean(a * i + s * .25, a * i - s * .25, 0, h, t) for i in (-1, 1)]
    if kind == 'dot': return [rect(-dot / 2, h - d, dot / 2, h)]
    if kind == 'dots': w = min(dot, (room - k['slit']) / 2); a = max(k['slit'] / 2, min(s + t / 2, room / 2) - w); return [rect(-a - w, h - d, -a, h), rect(a, h - d, a + w, h)]
    if kind == 'flat': a = min(s + t / 2, room / 2); return [rect(-a, h - k['bar'], a, h)]
    if kind == 'cup': a = min(s + t / 2, room / 2); w = min(t, a * .7); return [rect(-a, 0, w - a, h), rect(a - w, 0, a, h), rect(-a, h - k['bar'] * .75, a, h)]
    if kind == 'ring': a, w, b = k['round'], k['wall'], k['rim']; o = min(0, h - k['hoop']); return [rect(-a, o, w - a, h), rect(a - w, o, a, h), rect(-a, o, a, o + b), rect(-a, h - b, a, h)]
    if kind == 'wave': a = min(s + t / 2, room / 2) * 1.05; b, e = k['bar'], h * .12; return [('p', [(x, y), (u, v), (u, v + b), (x, y + b)]) for (x, y), (u, v) in (((-a, h - b), (-a * .34, e)), ((-a * .34, e), (a * .34, h - b)), ((a * .34, h - b), (a, e)))]

def under(kind, k, quads, low):
    near = [q for q in quads if max(y for _, y in q[1]) > low - 5]; x, u = span(near); m = (x + u) / 2; t, h = k['foot'], k['drop']
    if kind == 'comma': return [lean(m + t * .34, m - t * .5, low + k['gap'] * .8, low + h, t * .9)]
    if kind == 'tail': return [rect(m - t / 2, low - 5, m + t / 2, low + h), rect(m - t / 2 - k['toe'], low + h - k['bar'], m + t / 2, low + h)]
    e, foot = max((max(foot := [p[0] for p in q if p[1] > low - 5]), foot) for _, q in near); own = e - min(foot); t = own if abs(own - t) < 16 else t
    return [rect(e - t, low - 5, e, low + h), rect(e - t, low + h - k['bar'], e + k['toe'], low + h)]

def accented(ch, looks, width, kit):
    base, sign = split(ch); out = []; more = 0
    for look, k in zip(looks, kit['looks']):
        quads = list(look); small = base.islower(); low = kit['low']
        if sign in BELOW and ch != 'ģ': out.append(quads + under(BELOW[sign], k, quads, low)); continue
        if base in 'ij': quads = [q for q in quads if min(y for _, y in q[1]) > kit['small'] - 5]
        top = min(y for _, q in quads for _, y in q); x, u = span(quads)
        if ch in BESIDE:
            r = max(p[0] for _, q in quads for p in q if min(y for _, y in q) < kit['small'] - 20); at = r + k['gap'] + k['slant'] / 2 + (2 if base != 'L' else 14 + k['gap'])
            out.append(quads + [lean(at, at - 26, 0, k['tall'] + 50, k['slant'] * .9)]); more = 60 if base in 'dl' else 0; continue
        a, b = span([q for q in quads if min(y for _, y in q[1]) < top + 10]); m = (a + b) / 2; room = max(b - a, kit['room'])
        if top > 200: k = k | dict(tall=k['tall'] * 1.22, high=k['high'] * 1.1, bar=k['bar'] * 1.1)
        up = top - k['gap'] - k['tall']; out.append(quads + [(t, [(m + x, up + y) for x, y in q]) for t, q in mark(ABOVE.get(sign, 'comma'), k, room)])
    return width + max(0, round(more)), out

def built(ch, rows, kit):
    get = lambda c: ([list(l) for l in rows[c][1]], rows[c][0]); low, mid = kit['low'], kit['small']; K = kit['looks']
    if ch in 'ÆŒæœ':
        (a, w), (b, v) = get({'Æ': 'A', 'Œ': 'O', 'æ': 'a', 'œ': 'o'}[ch]), get('E' if ch in 'ÆŒ' else 'e'); out = []
        full = round(w + v - 2 * kit['side'] - max(k['post'] for k in K))
        for l, r, k in zip(a, b, K):
            by = span(l)[1] - k['post'] - span(r)[0]; both = l + [(t, [(x + by, y) for x, y in q]) for t, q in r]; x0, x1 = span(both); edge = w - span(l)[1] if kit['side'] else 0
            f = min(1, (full - x0 - edge) / (x1 - x0)); out.append([(t, [(x0 + (x - x0) * f, y) for x, y in q]) for t, q in both])
        return full, out
    if ch in 'Ĳĳ': (a, w), (b, v) = get('I' if ch == 'Ĳ' else 'i'), get('J' if ch == 'Ĳ' else 'j'); w += 0 if kit['side'] else 108 if ch == 'Ĳ' else 72; return w + v, [l + [(t, [(x + w, y) for x, y in q]) for t, q in r] for l, r in zip(a, b)]
    if ch in 'Ŀŀ':
        a, w = get('L' if ch == 'Ŀ' else 'l'); at = max(max(x for _, q in l[:1] for x, _ in q) + 40 for l in a); more = 0 if ch == 'Ŀ' else round(at + max(k['dot'] for k in K) + kit['side'] - w); m = at + max(k['dot'] for k in K) / 2
        return w + max(0, more), [l + [rect(m - k['dot'] / 2, low * .42, m + k['dot'] / 2, low * .42 + k['high'])] for l, k in zip(a, K)]
    if ch == 'ŉ': a, w = get('n'); by = 190; return w + by, [[(t, [(x + by, y) for x, y in q]) for t, q in l] + [lean(kit['side'] + 100, kit['side'] + 74, 0, 160, k['slant'] * .9)] for l, k in zip(a, K)]
    if ch == 'ĸ': a, w = get('k'); return w, [[(t, [(x, max(y, mid)) for x, y in q]) for t, q in l] for l in a]
    if ch == 'ſ':
        a, w = get('f'); out = []
        for l in a: post = [q for q in l if min(y for _, y in q[1]) < 5]; x, u = span([q for q in l if max(y for _, y in q[1]) > low - 5]); cross = [q for q in l if q not in post][0]; ys = [y for _, y in cross[1]]; out.append(post + [('p', rect(min(p for p, _ in cross[1]), min(ys), u - 10, max(ys))[1])])
        return w, out
    if ch == 'ı': a, w = get('i'); return w, [[q for q in l if min(y for _, y in q[1]) > mid - 5] for l in a]
    if ch in 'Øø':
        a, w = get(ch == 'Ø' and 'O' or 'o'); top = 0 if ch == 'Ø' else mid; out = []
        for l, k in zip(a, K): x, u = span(l); t = k['cross']; out.append(l + [('p', [(u - t + 14, top - 30), (u + 14, top - 30), (x + t - 14, low + 30), (x - 14, low + 30)])])
        return w, out
    if ch in 'ĐÐđĦħŦŧŁł':
        a, w = get({'Đ': 'D', 'Ð': 'D', 'đ': 'd', 'Ħ': 'H', 'ħ': 'h', 'Ŧ': 'T', 'ŧ': 't', 'Ł': 'L', 'ł': 'l'}[ch]); out = []
        for l, k in zip(a, K):
            x, u = span(l); p, b = k['post'], k['bar']; h = k['beam']
            if ch in 'ĐÐ': y = low * .5; add = [rect(x - 34, y - h / 2, x + p + (u - x - 2 * p) * .45, y + h / 2)]
            elif ch in 'đħ': y = 92; e = (x, x + p) if ch == 'ħ' else (u - p, u); add = [rect(e[0] - (34 if ch == 'ħ' else 130), y, e[1] + (130 if ch == 'ħ' else 34), y + b)]
            elif ch == 'Ħ': y = 130; add = [rect(x - 30, y, u + 30, y + b)]
            elif ch in 'Ŧŧ': m = [q for q in l if max(y for _, y in q[1]) > low - 5 and q[0] == 'p'][0]; a0, b0 = span([m]); y = low * (.5 if ch == 'Ŧ' else .66); add = [rect(a0 - 96, y - b / 2, b0 + 96, y + b / 2)]
            else: y = low * .47; add = [('p', [(x - 38, y + 40), (x + p + 62, y - 62), (x + p + 62, y - 62 + h), (x - 38, y + 40 + h)])]
            out.append(l + add)
        return w, out
    if ch in 'Ŋŋ':
        a, w = get('N' if ch == 'Ŋ' else 'n'); out = []
        for l, k in zip(a, K): u = span(l)[1]; out.append(l + [rect(u - k['post'], low - 5, u, kit['deep']), rect(u - k['post'] - kit['curl'], kit['deep'] - k['h'], u, kit['deep'])])
        return w, out
    if ch in 'Þþ':
        a, w = get('H' if ch == 'Þ' else 'b'); out = []
        for l, k in zip(a, K):
            x, u = span(l); p, h = k['post'], k['h']
            if ch == 'þ': out.append([rect(x, 0, x + p, kit['deep']), *l[1:]]); continue
            y, v = low * .2, low * .8; out.append([rect(x, 0, x + p, low), ('b', rect(x, y, u, y + h)[1]), ('b', rect(x, v - h, u, v)[1]), rect(u - p, y, u, v)])
        return w, out
    if ch == 'ð':
        a, w = get('o'); out = []
        for l, k in zip(a, K): x, u = span(l); p = k['post']; out.append(l + [('p', [(u - p, mid + 5), (u - p * .78 - 150, 0), (u - 150, 0), (u, mid + 5)]), rect(u - p - 150, 118, u + 24, 118 + k['bar'])])
        return w, out
    a, w = get('B' if ch == 'ẞ' else 'b'); out = []
    for l, k in zip(a, K):
        x, u = span(l); u += 60; p, h = k['post'], k['h']; y = low * .43; m = (x + u) / 2 + 20
        out.append([rect(x, 0, x + p, low), ('b', rect(x, 0, u - 40, h)[1]), rect(u - 40 - p, 0, u - 40, y), ('b', rect(m - 20 + p * .3, y, u, y + h)[1]), rect(u - p, y, u, low), ('b', rect(m - 20 + p * .3, low - h, u, low)[1])])
    return w + 60, out

def extra(texts, kit):
    rows = {}
    for ch, row in texts:
        wide, *looks = row.split(' | '); rows[ch] = float(wide), [[(q[0], [tuple(map(float, p.split(','))) for p in q[2:].split()]) for q in look.split('; ')] for look in looks]
    for ch, (wide, looks) in everything(rows, kit).items():
        yield ch, ' | '.join([f'{wide:g}', *('; '.join(t + ' ' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in q) for t, q in look) for look in looks)])

SPACING = {'¨': 'dots', '¯': 'flat', '´': 'acute', '¸': 'tail', 'ˆ': 'roof', 'ˇ': 'hook', '˘': 'cup', '˙': 'dot', '˚': 'ring', '˛': 'claw', '˜': 'wave', '˝': 'twice'}
SIGNS_EXTRA = 'ȷ‚„ªº®™'
LOOSE = {*ABOVE, *BELOW, *SPACING, *SIGNS_EXTRA, *'‹›−'}

def scaled_quads(quads, sx, sy, x0, y0, dx, dy):
    return [(t, [(dx + (x - x0) * sx, dy + (y - y0) * sy) for x, y in q]) for t, q in quads]

def standalone(ch, rows, kit):
    get = lambda c: ([list(l) for l in rows[c][1]], rows[c][0]); low, mid, side = kit['low'], kit['small'], kit['side']; K = kit['looks']
    if ch == 'ȷ': a, w = get('j'); return w, [[q for q in l if min(y for _, y in q[1]) > mid - 5] for l in a]
    if ch == '‚': return get(',')[1], get(',')[0]
    if ch == '„':
        a, w = get(','); by = round(max(span(l)[1] - span(l)[0] for l in a) + (74 if side else 96))
        return w + by, [l + [(t, [(x + by, y) for x, y in q]) for t, q in l] for l in a]
    if ch in 'ªº':
        a, w = get('a' if ch == 'ª' else 'o'); out = []
        for l in a:
            x0, _ = span(l); out.append(scaled_quads(l, .64, .74, x0, mid, side, 0))
        return round((w - 2 * side) * .64 + 2 * side), out
    if ch == '™':
        (ta, _), (ma, _) = get('T'), get('M'); out = []; gap = 42 if side else 56
        for tl, ml in zip(ta, ma):
            tx0, tx1 = span(tl); mx0, _ = span(ml); q1 = scaled_quads(tl, .5, .52, tx0, 0, side, 0)
            q2 = scaled_quads(ml, .5, .52, mx0, 0, side + (tx1 - tx0) * .5 + gap, 0); out.append(q1 + q2)
        return round(max(span(l)[1] for l in out) + side), out
    if ch == '®':
        ra, _ = get('R'); out = []; fw = 840 if side else 1080
        for rl, k in zip(ra, K):
            p, h = min(k['post'], 128 if side else 134), min(k['h'], 66)
            frame = [rect(side, 0, side + p, low), rect(side + fw - p, 0, side + fw, low), ('b', rect(side, 0, side + fw, h)[1]), ('b', rect(side, low - h, side + fw, low)[1])]
            r_thin = ra[0] if p > 100 else rl
            rx0_t, rx1_t = span(r_thin); dx_t = side + (fw - (rx1_t - rx0_t) * .48) / 2
            out.append(frame + scaled_quads(r_thin, .48, .52, rx0_t, 0, dx_t, low * .24))
        return fw + 2 * side, out
    comb = '̀' <= ch < 'Ͱ'
    kind = ABOVE.get(ch) or BELOW.get(ch) or SPACING[ch]
    below = kind in ('comma', 'tail', 'claw')
    w = 0 if comb else (420 if below else 500) if side else (380 if below else 460)
    out = []
    for k in K:
        if below:
            xm = (-10 if side else 35) if comb else w / 2
            t, h = k['foot'], k['drop']
            if kind == 'comma': qs = [lean(xm + t * .34, xm - t * .5, low + k['gap'] * .8, low + h, t * .9)]
            elif kind == 'tail': qs = [rect(xm - t / 2, low - 5, xm + t / 2, low + h), rect(xm - t / 2 - k['toe'], low + h - k['bar'], xm + t / 2, low + h)]
            else: qs = [rect(xm - t / 2, low - 5, xm + t / 2, low + h), rect(xm - t / 2, low + h - k['bar'], xm + t / 2 + k['toe'], low + h)]
            out.append(qs)
        else:
            xm = (-65 if side else -72) if comb else w / 2
            up = mid - k['gap'] - k['tall']
            out.append([(t, [(xm + x, up + y) for x, y in q]) for t, q in mark(kind, k, kit['room'] + 40)])
    return w, out

def everything(rows, kit):
    out = {ch: accented(ch, rows[split(ch)[0]][1], rows[split(ch)[0]][0], kit) for ch in WANTED} | {ch: built(ch, rows, kit) for ch in OTHERS}
    return out | {ch: standalone(ch, rows, kit) for ch in [*SIGNS_EXTRA, *SPACING, *ABOVE, *BELOW]}

SECOND_KIT = dict(low=730, small=285, deep=900, side=44, room=250, curl=240, looks=[
    dict(post=56, h=53, slant=62, tall=104, reach=112, point=22, dot=64, high=64, bar=48, slit=44, round=66, wall=42, rim=36, hoop=0, gap=40, foot=54, drop=122, toe=62, cross=60, beam=50),
    dict(post=69, h=60, slant=74, tall=106, reach=114, point=24, dot=78, high=72, bar=54, slit=44, round=70, wall=48, rim=36, hoop=0, gap=38, foot=66, drop=122, toe=62, cross=70, beam=58),
    dict(post=190, h=83, slant=128, tall=112, reach=150, point=36, dot=132, high=96, bar=62, slit=40, round=118, wall=66, rim=34, hoop=0, gap=32, foot=128, drop=130, toe=46, cross=100, beam=76)])
TITLE_KIT = dict(low=700, small=290, deep=900, side=0, room=236, curl=250, looks=[
    dict(post=221.8, h=79.2, slant=140, tall=116, reach=160, point=40, dot=140, high=100, bar=64, slit=44, round=126, wall=66, rim=43, hoop=134, gap=42, foot=140, drop=130, toe=44, cross=96, beam=78),
    dict(post=52.4, h=50, slant=62, tall=108, reach=140, point=20, dot=64, high=60, bar=48, slit=60, round=80, wall=46, rim=40, hoop=134, gap=42, foot=52, drop=130, toe=44, cross=60, beam=50)])
