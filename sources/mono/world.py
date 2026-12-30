from math import radians, sin
from .flow import flow
from . import shared

SAME = dict(zip('АВЕКМНОРСТХЅІЈЇЁЀаеорсухѕіјїёѐћұΑΒΕΖΗΙΚΜΝΟΡΤΥΧΪΫΓΠΦονόφγκμ΄ΔүҮһә', 'ABEKMHOPCTXSIJÏËÈaeopcyxsijïëèħұABEZHIKMNOPTYXÏŸГПФovóфүкµ´∆үYhә'))
SAME = {a: b for a, b in SAME.items() if a != b} | {'\u0387': '\xb7', 'ʼ': '’'}
STRESSED = 'аеиоуыэюяіїєАЕИОУЫЭЮЯІЇЄ'
def script(c): return 'greek' if 0x370 <= c < 0x400 else 'cyrillic' if 0x400 <= c < 0x530 else 'terminal' if 0x2800 <= c < 0x2900 or 0xe0a0 <= c < 0xe0c0 else 'all'
CAP, LOW, TALL, DEEP, OVER, MID, WAIST, TAIL = 710, 530, 737, -176, 14, 300, 370, -132
THIN = {**dict.fromkeys('ЖЮЫФЉЊΨ', (.97, .87)), **dict.fromkeys('ЯЂЋ', (.98, .93)), **dict.fromkeys('вя', (.98, .95)), **dict.fromkeys('ШЩжюыфљњψω', (.95, .84)), **dict.fromkeys('шщ', (.93, .82))}

def world(t):
    on, bar, post, oval, whole, bitten, lobe, stand, mirror, cup, bows, till, back, ends, across, fork, slant, leg = (getattr(t, n) for n in 'on bar post oval whole bitten lobe stand mirror cup bows till back ends across fork limb leg'.split())
    LEFT, RIGHT, HIGH_, LOW_, CROWN, STEM, ELBOW, TILT, turn, G = t.LEFT, t.RIGHT, t.HIGH_, t.LOW_, t.CROWN, t.STEM, t.ELBOW, t.TILT, t.turn, t.G
    t.PEN.update(THIN)
    top = lambda c: CAP if c.isupper() else LOW
    side = lambda z, c: z(64, 52) if c.isupper() else z(*STEM)
    def turned(s, tall, n=0): s.P[n:] = [[[(600 - x, tall - y) for x, y in e] for e in k] for k in s.P[n:]]
    def moved(s, dx, dy=0, n=0): s.P[n:] = [[[(x + dx, y + dy) for x, y in e] for e in k] for k in s.P[n:]]
    def foot(s, x, r): s.box(x, 0, r, s.B); s.box(r - s.V, TAIL, r, s.B)
    def hook(s, z, x, tall, left, y=0): e = min(z(*ELBOW), x - left - 8); s.run([(x, tall, -90), (x, y + s.B / 2 + z(*ELBOW), -90), (x - e, y + s.B / 2, 180), (left, y + s.B / 2, 180)])

    @on('Пп')
    def pe(s, z, c):
        e = side(z, c); bar(s, e, 600 - e, top(c) - s.B / 2)
        for x in (e + s.V / 2, 600 - e - s.V / 2): post(s, x, 0, top(c))
    @on('ЦцЏџ')
    def tse(s, z, c):
        mid = c in 'Џџ'; e = side(z, c); a, b = (e, 600 - e) if mid else (z(48, 36), z(508, 516)); bar(s, a, b, s.B / 2)
        for x in (a + s.V / 2, b - s.V / 2): post(s, x, 0, top(c))
        post(s, MID, TAIL, s.B) if mid else foot(s, a, z(580, 588))
    @on('ШшЩщ')
    def sha(s, z, c):
        tail = c in 'Щщ'; a = z(34, 24); b = z(526, 530) if tail else 600 - a; bar(s, a, b, s.B / 2)
        for x in (a + s.V / 2, (a + b) / 2, b - s.V / 2): post(s, x, 0, top(c))
        if tail: foot(s, a, z(588, 594))
    @on('ЧчҺ')
    def che(s, z, c):
        e, tall = side(z, c), top(c); s.box(e, 0, e + s.V, tall); stand(s, e, 600 - e, {'Ч': 430, 'ч': 336, 'Һ': 440}[c])
        if c != 'Һ': turned(s, tall)

    @on('ЛлЉљ')
    def el(s, z, c):
        tall, tied = top(c), c in 'Љљ'; x, r = (z(168, 160), z(336, 340)) if tied else (z(206, 200), 600 - side(z, c)); hook(s, z, x, tall, z(12, 6) if tied else z(34, 22)); s.box(x - s.V / 2, tall - s.B, r, tall); s.box(r - s.V, 0, r, tall)
        if tied: soft(s, r - s.V, z(590, 596), tall)
    @on('Њњ')
    def nje(s, z, c): tall, a, r = top(c), z(24, 14), z(336, 340); s.box(a, 0, a + s.V, tall); s.box(r - s.V, 0, r, tall); bar(s, a, r, high(s, tall) - s.B / 2); soft(s, r - s.V, z(588, 594), tall)

    def high(s, tall): return WAIST + s.B / 2 if tall == CAP else LOW / 2 + 10 + s.B / 2
    def soft(s, l, r, tall): lobe(s, l, r, 0, high(s, tall))
    @on('ЬьЪъЫыБ')
    def yer(s, z, c):
        tall = top(c); l, r = {'ь': (z(100, 88), z(536, 544)), 'ъ': (z(172, 160), z(566, 576)), 'ы': (z(34, 24), z(404, 410))}.get(c.lower(), (z(84, 70), z(552, 560))); s.box(l, 0, l + s.V, tall); soft(s, l, r, tall)
        if c in 'Ъъ': s.box(z(22, 12), tall - s.B, l + 1, tall)
        if c in 'Ыы': s.box(600 - l - s.V, 0, 600 - l, tall)
        if c == 'Б': s.box(l, CAP - s.B, z(516, 526), CAP)
    @on('в')
    def ve(s, z, c): l, y = z(92, 78), LOW / 2 + 10; s.box(l, 0, l + s.V, LOW); lobe(s, l, z(506, 512), y - s.B / 2, LOW); lobe(s, l, z(532, 542), 0, y + s.B / 2)

    @on('Дд')
    def de(s, z, c):
        tall = top(c); lean = turn(1); r = z(506, 512); w = across(s, lean, 1); a = z(100, 96) + w / 2; b = a + (tall - s.B) * lean; s.slant(a, s.B, b, tall); s.box(b, tall - s.B, r, tall); s.box(r - s.V, 0, r, tall)
        l, k = z(22, 12), z(578, 588); s.box(l, 0, k, s.B); s.box(l, TAIL, l + s.V, s.B); s.box(k - s.V, TAIL, k, s.B)

    @on('Жж')
    def zhe(s, z, c):
        tall = top(c); y = tall / 2 + (12 if c == 'Ж' else 6); e = z(8, 0); post(s, MID, 0, tall); n = len(s.P)
        for x, end in ((z(566, 578), tall), (z(584, 594), 0)):
            w = s.V
            for _ in range(8): w = across(s, x - w / 2 - MID, abs(end - y) + s.B * .2)
            s.slant(x - w / 2, end, MID, y - (s.B * .2 if end else -s.B * .2))
        s.P += [[[(600 - x, q) for x, q in e][::-1] for e in k][::-1] for k in s.P[n:]]

    @on('к')
    def ka(s, z, c): e = z(92, 76); post(s, e + s.V / 2, 0, LOW); fork(s, e, LOW, turn(4), z(540, 566), z(558, 586))
    @on('м')
    def em(s, z, c):
        e = z(56, 42); w = across(s, turn(2.5), 1); a = e + w / 2
        for x in (e + s.V / 2, 600 - e - s.V / 2): post(s, x, 0, LOW)
        s.slant(a, LOW, MID, LOW - (MID - a) / turn(2.5)); s.slant(600 - a, LOW, MID, LOW - (MID - a) / turn(2.5))

    @on('ЭэЄє')
    def ee(s, z, c):
        if c in 'ЭЄ': bitten(s, 42, 558, LOW_, HIGH_, z(528, 526), z(182, 184), CROWN, (shared.OPEN, shared.OPEN)); bar(s, 42 + s.V / 2, z(420, 430), CAP / 2)
        else: bitten(s, LEFT, RIGHT, -OVER, LOW + OVER, z(388, 386), z(142, 144), cut=(shared.CUT, shared.CUT)); bar(s, LEFT + s.V / 2, z(410, 420), LOW / 2)
        if c in 'Ээ': mirror(s)
    @on('Юю')
    def yu(s, z, c): tall = top(c); a, l = z(28, 18), z(196, 188); s.box(a, 0, a + s.V, tall); whole(s, l, z(584, 592), -OVER if c == 'ю' else LOW_, tall + (OVER if c == 'ю' else 8), CROWN); bar(s, a, l + s.V / 2, tall / 2)
    @on('Фф')
    def ef(s, z, c): big = c == 'Ф'; whole(s, z(30, 20), z(570, 580), 88 if big else -OVER, 622 if big else LOW + OVER); post(s, MID, 0 if big else DEEP, CAP if big else TALL)
    @on('Зз')
    def ze(s, z, c):
        big = c == 'З'; lo, hi = (LOW_, HIGH_) if big else (-OVER, LOW + OVER); part = z(.92, .94); h = (hi - lo + s.B) / 2; l, r = (LEFT, RIGHT) if big else (z(76, 64), z(524, 534)); g = (r - l) * (1 - part) / 2
        bows(s, (l + g, r - g, hi - h, hi), (l, r, lo, lo + h), hi - z(*((172, 170) if big else (150, 150))), lo + z(*((172, 170) if big else (150, 150))), z(216, 206) if big else z(232, 222))
    @on('ε')
    def epsilon(s, z, c): ze(s, z, 'з'); mirror(s)

    @on('Яя')
    def ya(s, z, c):
        if c == 'Я': G['R'](s, s.q); return mirror(s)
        l, r, hip = z(84, 70), z(536, 544), 222; s.box(l, 0, l + s.V, LOW); lobe(s, l, r, hip - s.B / 2, LOW); leg(s, l, r, hip); mirror(s)

    @on('ЂЋђ')
    def dje(s, z, c):
        if c == 'ђ': l = z(*STEM); s.box(l, 0, l + s.V, TALL); stand(s, l, 600 - l, LOW, 60); bar(s, 14, 336, 604, .84); return hook(s, z, 600 - l - s.V / 2, 61, z(300, 290), DEEP)
        l, r = z(120, 108), z(560, 568); s.box(l, 0, l + s.V, CAP); s.box(z(14, 6), CAP - s.B, z(486, 494), CAP); stand(s, l, r, 442, 0 if c == 'Ћ' else 60)
        if c == 'Ђ': hook(s, z, r - s.V / 2, 61, z(330, 320), DEEP)

    @on('Ґґ')
    def ghe(s, z, c): G['Г' if c == 'Ґ' else 'г'](s, s.q); r = z(528, 536); s.box(r - s.V, top(c) - s.B, r, top(c) + z(112, 118))
    @on('Ғғ')
    def ghayn(s, z, c): G['Г' if c == 'Ғ' else 'г'](s, s.q); moved(s, 24); bar(s, 24, z(436, 444), top(c) / 2 + 10)
    @on('Ққ')
    def qa(s, z, c): G['K' if c == 'Қ' else 'к'](s, s.q); moved(s, -24); foot(s, z(450, 440), z(580, 590))
    @on('Ңң')
    def nga(s, z, c): G['H' if c == 'Ң' else 'н'](s, s.q); moved(s, -24); foot(s, 600 - side(z, c) - 24 - s.V, z(580, 588))
    @on('Ҷҷ')
    def djhe(s, z, c): G['Ч' if c == 'Ҷ' else 'ч'](s, s.q); moved(s, -24); foot(s, 600 - side(z, c) - 24 - s.V, z(580, 588))
    @on('Ҳҳ')
    def kha(s, z, c): G['X' if c == 'Ҳ' else 'x'](s, s.q); moved(s, -24); foot(s, *((z(452, 428), z(580, 590)) if c == 'Ҳ' else (z(426, 406), z(568, 580))))
    @on('Җҗ')
    def zhje(s, z, c): G['Ж' if c == 'Җ' else 'ж'](s, s.q); s.P[:] = [[[(x * .95, y) for x, y in e] for e in k] for k in s.P]; foot(s, z(478, 460) if c == 'Җ' else z(474, 458), z(588, 596))
    @on('Ұұ')
    def straight(s, z, c): G['Y' if c == 'Ұ' else 'ү'](s, s.q); bar(s, 110, 490, 160 if c == 'Ұ' else -20)
    @on('Өө')
    def barred(s, z, c): G['O' if c == 'Ө' else 'o'](s, s.q); bar(s, 70, 530, CAP / 2 if c == 'Ө' else LOW / 2)
    @on('Әә')
    def schwa(s, z, c):
        if c == 'ә': G['e'](s, s.q); return turned(s, LOW)
        y = z(372, 368) - s.B / 2; bitten(s, 42, 558, LOW_, HIGH_, y, z(204, 206), CROWN); s.box(42 + s.V / 2, y, 558 - s.V / 2, y + s.B); turned(s, CAP)
    @on('Λ')
    def lamda(s, z, c): t.peak(s, z(22, 14), 0, CAP)
    @on('Θθ')
    def theta(s, z, c):
        if c == 'Θ': whole(s, 42, 558, LOW_, HIGH_, CROWN); bar(s, z(176, 180), z(424, 420), CAP / 2)
        else: whole(s, z(76, 64), z(524, 536), -OVER, TALL + OVER, CROWN); bar(s, 100, 500, TALL / 2)
    @on('Ξ')
    def xi(s, z, c): bar(s, 70, 530, CAP - s.B / 2); bar(s, 112, 488, CAP / 2 + 5); bar(s, 62, 538, s.B / 2)
    @on('Σ')
    def sigma(s, z, c):
        e, r = z(64, 54), z(540, 548); lean = turn(4); w = across(s, lean, 1); y = CAP / 2; tip = z(386, 398) - w / 2; a = tip - (y - s.B) * lean
        s.box(a - w / 2, CAP - s.B, r, CAP); s.box(a - w / 2, 0, r, s.B)
        for q, d in ((0, 1), (CAP, -1)): s.slant(a, q + d * (s.B - 1), tip, y)
    @on('Ψψ')
    def psi(s, z, c): big = c == 'Ψ'; cup(s, z(40, 30), z(560, 570), 176 if big else -OVER, top(c)); post(s, MID, 0 if big else DEEP, CAP if big else LOW)
    @on('Ω')
    def omega(s, z, c):
        v, b = ends(s); x = z(206, 208); flow(s, [(x, s.B - 1, 128), (42 + v, 390, 90), (MID, HIGH_ - b, 0), (558 - v, 390, -90), (600 - x, s.B - 1, -128)], (1, 1)); w = x + v / sin(radians(52)) - 2
        s.box(46, 0, w, s.B); s.box(600 - w, 0, 554, s.B)

    @on('α')
    def alpha(s, z, c): G['b'](s, s.q); s.P[0] = [[(x, min(y, LOW)) for x, y in e] for e in s.P[0]]; mirror(s)
    @on('β')
    def beta(s, z, c): l, y = z(80, 66), 400; x, e = l + s.V / 2, z(*ELBOW); s.run([(x, DEEP, 90), (x, TALL - s.B / 2 - e, 90), (x + e, TALL - s.B / 2, 0), (x + e + 10, TALL - s.B / 2, 0)]); lobe(s, x + e, z(506, 514), y - s.B / 2, TALL); lobe(s, x + e, z(544, 552), 0, y + s.B / 2); s.box(x, 0, x + e + 1, s.B)
    @on('η')
    def eta(s, z, c): l = z(*STEM); s.box(l, 0, l + s.V, LOW); stand(s, l, 600 - l, LOW, DEEP)
    @on('λ')
    def lam(s, z, c):
        slope = z(TILT, turn(1.8)); w = across(s, slope, 1); b = MID - 20; s.slant(b - (TALL - LOW) * slope, TALL, b + LOW * slope, 0); way = (LOW - 90) * slope / (LOW - 30); half, x = across(s, way, 1) / 2, b - (LOW - 120) * slope; ends_ = [(b + (LOW - y) * slope, y) for d in (half, -half) for y in [(b + LOW * slope - x - d) / (way + slope)]]; s.poly([(x - half, 0), (x + half, 0), *ends_])
    @on('π')
    def pi_(s, z, c): bar(s, 24, 576, LOW - s.B / 2); [post(s, x, 0, LOW) for x in (z(160, 156), z(440, 444))]
    @on('τ')
    def tau(s, z, c): x, e = z(280, 282), z(*ELBOW); bar(s, LEFT, RIGHT, LOW - s.B / 2); s.run([(x, LOW, -90), (x, s.B / 2 + e, -90), (x + e, s.B / 2, 0), (z(500, 508), s.B / 2, 0)])
    @on('ρ')
    def rho(s, z, c): whole(s, LEFT + 8, RIGHT + 8, -OVER, LOW + OVER); s.box(LEFT + 8, DEEP, LEFT + 8 + s.V, LOW / 2)
    @on('σ')
    def sig(s, z, c): whole(s, 34, 34 + 2 * t.SIDE - 8, -OVER, LOW); s.box(278, LOW - s.B, z(580, 588), LOW)
    @on('υ')
    def upsilon(s, z, c): cup(s, z(*STEM), 600 - z(*STEM), -OVER, LOW)
    @on('χ')
    def chi(s, z, c): w = across(s, turn(3), 1); d = (LOW - DEEP) * turn(2.5) / 2; s.slant(MID - d, LOW, MID + d, DEEP); s.slant(MID + d, LOW, MID - d, DEEP)
    @on('ω')
    def om(s, z, c):
        cup(s, z(22, 12), MID + s.V / 2, -OVER, LOW, inner=z(390, 380)); s.P += [[[(600 - x, y) for x, y in e][::-1] for e in k][::-1] for k in s.P]

    def tail(s, z): v, b = ends(s); return [(z(520, 528) - v, z(-34, -30), -90), (z(384, 352), DEEP + b, 180)]
    @on('ζ')
    def zeta(s, z, c): v, b = ends(s); s.box(z(104, 96), TALL - s.B, z(520, 530), TALL); flow(s, [(z(520, 530) - v / sin(radians(40)) - 1, TALL - s.B + 1, -140), (LEFT + v, 250, -90), (z(300, 300), z(44, 46), 0), *tail(s, z)], (1, 0))
    @on('ξ')
    def xi_(s, z, c):
        v, b = ends(s); y = 400; flow(s, [(z(510, 520), TALL - b, 180), (330, TALL - b, 180), (z(112, 100) + v, (TALL - b + y) / 2, -90), (330, y, 0), (z(450, 456), y, 0)]); flow(s, [(330, y, 180), (LEFT + v, 220, -90), (300, z(44, 46), 0), *tail(s, z)])
    @on('ς')
    def final(s, z, c): v, b = ends(s); flow(s, [(z(534, 540) - v, z(370, 368), 102), (MID, LOW + OVER - b, 180), (LEFT + v, 270, -90), (z(300, 300), z(44, 46), 0), *tail(s, z)], (1, 0))
    @on('δ')
    def delta(s, z, c): v, b = ends(s); whole(s, LEFT, RIGHT, -OVER, 440); flow(s, [(z(500, 508), TALL - b, 180), (z(345, 340), TALL - b, 180), (z(150, 142) + v, z(590, 584), -90), (z(338, 338), z(442, 440), None), (RIGHT - v, 235, -90)])
    @on('б')
    def be(s, z, c): v, b = ends(s); whole(s, LEFT, RIGHT, -OVER, 450); flow(s, [(LEFT + v, 222, 90), (z(250, 250), z(622, 618), None), (z(506, 514), TALL - b, 0)])
