"""Fighters drawn from a jointed skeleton: inked, three-tone 16-bit limbs. Kage alone is still an 8-bit sprite."""
from functools import lru_cache
from math import atan2, cos, degrees, hypot, pi, radians, sin

import numpy as np
import pygame

from . import ninja
from .faces import FACES
from .pixel import quant, rgb
from .roster import ROSTER, P

INK = (22, 14, 30)
W, H, OX, OY = 300, 230, 150, 185


@lru_cache(None)
def ramp(c):
    r, g, b = rgb(c)
    dark = (r * .55 + 6, g * .5, b * .62 + 14)
    light = (r + (255 - r) * .42, g + (255 - g) * .40, b + (255 - b) * .30)
    return [quant(tuple(int(max(0, min(255, v))) for v in x), 16) for x in (dark, (r, g, b), light)]


@lru_cache(None)
def tones5(c):
    """Five steps from a cool deep shadow to a warm highlight."""
    r, g, b = rgb(c)
    mix3 = lambda k, t: tuple(int(max(0, min(255, a + (z - a) * k))) for a, z in zip((r, g, b), t))
    return [quant(x, 16) for x in (mix3(.62, (r * .3, g * .22, b * .42 + 22)), mix3(.36, (r * .35, g * .28, b * .5 + 20)), (r, g, b), mix3(.26, (255, 246, 214)), mix3(.56, (255, 252, 232)))]


@lru_cache(None)
def ink_of(c):
    """Outline in a very dark version of the colour it surrounds."""
    r, g, b = rgb(c)
    return quant((int(r * .2 + 8), int(g * .13 + 4), int(b * .24 + 16)), 16)


LOOK = {
    'ace': dict(suit='#6c7c3c', vest='#e86820', skin='#e8a878', helmet='#e8e8f0', stripe='#d82038', boot='#3a3440', glove='#50404c', scarf='#f0f0e8'),
    'kage': dict(suit='#0000bc', dark='#0000bc', skin='#fcbc80', scarf='#f83800', steel='#fcfcfc', belt='#f83800'),
    'ren': dict(gi='#e0dcd0', hakama='#34407c', armor='#b02c34', skin='#dc9c6c', hair='#2c2434', band='#d02838', steel='#d0dcec', hilt='#5c2c48', sash='#d8a838'),
    'oyuki': dict(robe='#eceef8', trim='#d0304c', skin='#f4ccb0', hair='#2c2a50', sash='#d0304c', feather='#a8c0e8', leg='#d4d8ec'),
    'tetsu': dict(skin='#a86844', apron='#7c4c30', pants='#4c4858', glove='#c07838', beard='#c0b8b8', cloth='#c43828', steel='#8890a4', wood='#8c5c34', boot='#3c3038'),
    'volk': dict(coat='#5c6858', trim='#c8a848', skin='#e0b090', hair='#d8d8e0', cap='#3c4840', band='#a82830', boot='#28242c', glove='#6c5038', scarf='#a82830', shirt='#b8b098'),
    'shogun': dict(plate='#383048', gold='#e0a838', cloth='#7c1c30', mask='#c03028', skin='#d09870', lace='#c84048', steel='#d8e4f0', wood='#4c2c30', boot='#2c2438'),
    'zuri': dict(skin='#8c5438', top='#f08828', pants='#f0ece0', stripe='#28a068', hair='#2c1c28', band='#28b0a0', sash='#e04868', gold='#f8d050'),
    'coin': dict(case='#3868c8', side='#284890', hose='#a8b0c0', glove='#e83848', boot='#484858', screen='#102818', glow='#58f8a0', sign='#f8c838', trim='#f0f0f0'),
    'duke': dict(skin='#b47848', line='#7c4830', trunks='#2c3c98', belt='#282430', gold='#f0c040', glove='#d02c34', cuff='#f0f0e8', boot='#282c44', hair='#201820', towel='#e8e8f0'),
    'corvo': dict(coat='#3c3c50', cape='#282434', pants='#4c4048', boot='#30282c', glove='#7c5030', mask='#dcc8a0', lens='#d83028', hat='#302c3c', band='#8c2838', brass='#d0a040', wood='#5c3c30'),
    'safira': dict(skin='#48a0c8', hair='#2c1c58', top='#c83080', smoke='#5c60d0', wisp='#a8b8f8', gold='#f0c048', gem='#f04858', veil='#e868a8'),
    'brine': dict(suit='#b89c68', brass='#d08c34', glass='#50b0c0', lead='#586078', boot='#484c5c', glove='#7c4830', iron='#68708c', hose='#a83830', skin='#e0a880', beard='#e8e8e8'),
}
ALT = {
    'ace': dict(suit='#3c5c8c', vest='#f0c030', stripe='#2860d0', scarf='#e04040', helmet='#f0c848'), 'kage': dict(suit='#a80020', dark='#a80020', scarf='#fcfcfc', belt='#fcfcfc'),
    'ren': dict(gi='#50485c', hakama='#7c2838', armor='#c89830', band='#f0f0f0', sash='#e0e0e0'), 'oyuki': dict(robe='#584870', trim='#e8b840', sash='#e8b840', hair='#d8d8e8', feather='#9878b8', leg='#786890'),
    'tetsu': dict(skin='#7c5c50', apron='#345868', pants='#584030', cloth='#40a088', beard='#d87830', steel='#c8a050'),
    'volk': dict(coat='#74584c', band='#3868a8', scarf='#3868a8', cap='#4c3830'), 'shogun': dict(plate='#e0d8c8', cloth='#284878', mask='#404058', lace='#3878b8', boot='#584c50'),
    'zuri': dict(top='#7848c0', pants='#404058', stripe='#f8c838', band='#f06898', sash='#f8c838'), 'coin': dict(case='#c04888', side='#803060', glove='#48b0e8', sign='#58e8e0', glow='#f8a040', screen='#301808'),
    'duke': dict(skin='#7c4c34', line='#502c20', trunks='#d0a030', glove='#3458b0', boot='#702830', belt='#f0f0f0', hair='#d8c060'), 'corvo': dict(coat='#6c2c34', cape='#401c28', hat='#582430', band='#d8b050', lens='#48c8a0', mask='#a8a8b0'),
    'safira': dict(skin='#d07848', hair='#481818', top='#208878', smoke='#d85030', wisp='#f8c878', veil='#48c0a0', gem='#48c8f0'), 'brine': dict(suit='#5c7088', brass='#a8b0b8', glove='#403848', hose='#e0b030', iron='#a07840', beard='#c06030'),
}
SKINS = {c[k] for t in (LOOK, ALT) for c in t.values() for k in ('skin', 'hose') if k in c}
CROUCH = P((-6, -26), (0, -49), hf=(20, -46), hb=(12, -40), ff=(14, 0), fb=(-16, 0))
AIRUP = P((0, -52), (2, -77), hf=(18, -80), hb=(-10, -76), ff=(8, -14), fb=(-6, -6))
AIRTUCK = P((0, -52), (4, -76), hf=(22, -66), hb=(-8, -66), ff=(12, -26), fb=(-10, -24))
HURTHI = P((4, -44), (-12, -66), hf=(4, -48), hb=(-24, -52), ff=(16, 0), fb=(-14, 0), head=(-6, -14))
HURTLO = P((-8, -42), (8, -62), hf=(18, -42), hb=(8, -40), ff=(12, 0), fb=(-18, 0), head=(9, -11))
GUARD = P((-6, -43), (-6, -68), hf=(14, -76), hb=(10, -66), ff=(12, 0), fb=(-20, 0), w=-80, head=(2, -14))
GUARDLO = P((-8, -25), (-4, -47), hf=(16, -52), hb=(12, -40), ff=(12, 0), fb=(-18, 0), w=-80, head=(2, -14))
FLOAT = P((0, -40), (-2, -65), hf=(-10, -84), hb=(-24, -78), ff=(20, -14), fb=(4, -2))
LIE = P((0, -9), (-2, -34), hf=(12, -44), hb=(-8, -56), ff=(5, 36), fb=(-6, 38), rot=-90, head=(0, -16))
KNEEL = P((-6, -24), (4, -45), hf=(16, -18), hb=(4, -22), ff=(16, 0), fb=(-22, 0), head=(6, -13), w=20)
RUN = P((4, -42), (16, -64), hf=(26, -52), hb=(-8, -50), ff=(24, -8), fb=(-24, -4), w=-20)
HOP = P((-4, -46), (-6, -71), hf=(16, -68), hb=(8, -60), ff=(16, -8), fb=(-10, -4))
HOLD = P((-2, -42), (2, -67), hf=(24, -78), hb=(22, -70), ff=(16, 0), fb=(-18, 0))
HOLDUP = P((0, -44), (0, -69), hf=(14, -92), hb=(10, -88), ff=(14, 0), fb=(-14, 0))
LOSE = P((-4, -26), (6, -46), hf=(14, -14), hb=(6, -14), ff=(14, 0), fb=(-22, 0), head=(9, -10), w=20)
WIN = {
    'ace': P((0, -47), (-1, -73), hf=(16, -98), hb=(-10, -48), ff=(9, 0), fb=(-9, 0)), 'kage': P((-2, -30), (2, -54), hf=(12, -58), hb=(8, -54), ff=(18, 0), fb=(-18, 0), w=-90),
    'ren': P((0, -47), (0, -73), hf=(12, -46), hb=(-8, -48), ff=(8, 0), fb=(-9, 0), w=65), 'oyuki': P((0, -48), (0, -74), hf=(26, -100), hb=(-28, -98), ff=(10, -30), fb=(-1, 0), head=(2, -17)),
    'tetsu': P((0, -45), (0, -70), hf=(20, -88), hb=(-14, -46), ff=(18, 0), fb=(-18, 0), w=-120),
    'volk': P((0, -47), (-1, -73), hf=(10, -94), hb=(-10, -52), ff=(8, 0), fb=(-8, 0)), 'shogun': P((0, -46), (0, -72), hf=(18, -64), hb=(-14, -50), ff=(15, 0), fb=(-15, 0), w=-90),
    'zuri': P((0, -52), (0, -77), hf=(9, -106), hb=(-9, -106), ff=(18, -26), fb=(-12, -8), rot=180), 'coin': P((0, -44), (0, -70), hf=(30, -108), hb=(-30, -108), ff=(15, 0), fb=(-15, 0)),
    'duke': P((0, -46), (0, -71), hf=(20, -104), hb=(-18, -102), ff=(11, 0), fb=(-11, 0), head=(2, -17)), 'corvo': P((0, -46), (2, -70), hf=(22, -48), hb=(-4, -60), ff=(9, 0), fb=(-9, 0), w=74, head=(7, -13)),
    'safira': P((0, -56), (0, -81), hf=(10, -72), hb=(8, -70), ff=(8, -12), fb=(-4, -14), head=(2, -16)), 'brine': P((0, -44), (0, -69), hf=(18, -96), hb=(-18, -48), ff=(17, 0), fb=(-17, 0), w=-90),
}

UPF = (0, -17)
FRONT = {   # pose and head turn for the select screen: everybody stands their own way
    'ace': (P((2, -46), (0, -71), hf=(-15, -48), hb=(25, -90), ff=(-10, 0), fb=(13, 0), head=UPF), .55), 'kage': (P((0, -45), (0, -70), hf=(9, -62), hb=(-9, -58), ff=(-8, 0), fb=(8, 0), w=-48, head=(0, -16)), 0),
    'ren': (P((0, -46), (0, -71), hf=(0, -50), hb=(0, -58), ff=(-14, 0), fb=(14, 0), w=90, head=UPF), -.6), 'oyuki': (P((3, -47), (0, -72), hf=(-27, -92), hb=(12, -54), ff=(-3, 0), fb=(9, 0), head=(2, -17)), .5),
    'tetsu': (P((0, -44), (0, -69), hf=(-17, -60), hb=(20, -45), ff=(-16, 0), fb=(16, 0), w=-118, head=(0, -16)), 0), 'volk': (P((-1, -46), (0, -71), hf=(-16, -46), hb=(9, -89), ff=(-8, 0), fb=(8, 0), head=UPF), -.55),
    'shogun': (P((0, -45), (0, -70), hf=(-27, -62), hb=(18, -47), ff=(-15, 0), fb=(15, 0), w=-90, head=(0, -16)), 0), 'zuri': (P((3, -46), (-1, -70), hf=(-25, -94), hb=(27, -60), ff=(-6, 0), fb=(17, -16), head=(-2, -17)), .45),
    'coin': (P((0, -43), (0, -69), hf=(-29, -102), hb=(29, -50), ff=(-13, 0), fb=(13, 0), head=(0, -17)), 0),
    'duke': (P((0, -45), (0, -70), hf=(-9, -66), hb=(9, -62), ff=(-13, 0), fb=(13, 0), head=UPF), -.35), 'corvo': (P((0, -46), (0, -71), hf=(-20, -46), hb=(22, -84), ff=(-7, 0), fb=(7, 0), w=95, head=UPF), .5),
    'safira': (P((0, -50), (0, -75), hf=(-6, -62), hb=(7, -60), ff=(8, -10), fb=(2, -12), head=UPF), -.4), 'brine': (P((0, -44), (0, -69), hf=(-27, -44), hb=(20, -46), ff=(-16, 0), fb=(16, 0), w=92, head=(0, -17)), .25),
}

for _k, (_p, _t) in FRONT.items():                       # stand tall: lift everything above the feet until the legs are nearly straight
    _p = list(_p)
    _up = 49 + _p[1]
    for _i in (1, 3, 7, 9):
        _p[_i] -= _up
    FRONT[_k] = tuple(_p), _t


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


a_b = mix


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def crouched(form):
    st, c = ROSTER[form].stance, list(CROUCH)
    c[14] = st[14]
    if getattr(ROSTER[form], 'two', False):
        c[6:10] = (20, -36, 14, -34)
    return tuple(c)


def pose_for(f, clock):
    """Target pose and how quickly to get there (1 = at once)."""
    d, t = f.d, f.t
    st = d.stance
    sway = sin(clock * .075 + f.side) * 1.3
    if f.st == 'move' or (f.st == 'throwing' and t < 3):
        m = f.move or f.hold
        q = f.mt if f.move else m.su
        base = crouched(f.form) if f.key[0] == '2' and m.tier < 3 else st if f.ground else AIRTUCK
        if m.tier == 4 and q <= 2:
            q = 6 if f.mt > 0 else 2
        if q < m.su * .55:
            p = mix(base, m.wind, ease(q / (m.su * .5)))
        elif q < m.su:
            p = mix(m.wind, m.strike, ease((q - m.su * .55) / (m.su * .45)) ** 1.5)
        elif q < m.su + m.ac + m.rc * .3:
            p = m.strike
        else:
            p = mix(m.strike, base, ease((q - m.su - m.ac - m.rc * .3) / (m.rc * .65)))
        p = list(p)
        if m.keys == 'spin' and m.su <= q < m.su + m.ac:
            c = cos((q - m.su) * .85)
            for i in (6, 8, 10, 12):
                p[i] *= c
        turn = min(1, max(0, (q - m.su) / m.ac))
        if m.keys == 'cart' and q >= m.su - 2:               # one full wheel over the hands
            p[15] = 360 * turn
            p = p if turn < 1 else list(mix(p, base, .5))
        elif m.keys == 'roll' and m.su <= q < m.su + m.ac:
            p[15] = 1080 * turn
        elif m.keys == 'whirl' and m.su <= q < m.su + m.ac:
            p[14] = 1080 * turn
        elif m.keys == 'dance' and m.su <= q < m.su + m.ac:   # a new kick on every beat
            i = (q - m.su) // 8
            k = ((50, -72, -10), (46, -20, 0), (52, -52, -6), (30, -92, -14))[i % 4]
            p[10], p[11], p[2] = k[0], k[1], k[2] + 2
            p[6], p[8] = (-18, -28) if i % 2 else (16, 8)
            p[3] += 3 * sin(q)
        elif m.keys == 'flurry' and m.su <= q < m.su + m.ac:  # left, right, left, right
            i = (q - m.su) // 5
            u = sin(((q - m.su) % 5 + 1) / 5 * pi)
            near, far = (50, -78 + (i * 17) % 30), (14, -72)
            one, two = (near, far) if i % 2 else (far, near)
            p[6:10] = [14 + (one[0] - 14) * (u if i % 2 else 1), one[1], 12 + (two[0] - 12) * (1 if i % 2 else u), two[1]]
            p[2] += 3 * u
        if m.keys == 'flip' and m.su <= q < m.su + m.ac + 4:
            p[15] = -360 * ease((q - m.su) / (m.ac + 4))
        return tuple(p), 1
    if f.st in ('walk', 'dash', 'back') and getattr(d, 'hover', False):   # nothing to walk with: lean and glide
        k = {'dash': 2.2, 'back': -1.8}.get(f.st, f.now.x * f.face)
        p = list(st)
        p[2] += 7 * k; p[10] -= 9 * k; p[12] -= 9 * k; p[6] += 3 * k; p[8] -= 5 * k
        return tuple(p), .3
    if f.st == 'walk':
        a = f.x * f.face * .115
        p = list(st)
        p[10], p[11] = 4 + 17 * cos(a), -max(0, -sin(a)) * 9
        p[12], p[13] = -4 - 17 * cos(a), -max(0, sin(a)) * 9
        for i in (1, 3, 7, 9):
            p[i] += abs(sin(a)) * -1.8
        return tuple(p), .6
    if f.st in ('idle', 'crouch') and f.guarding:
        return (GUARDLO if f.now.y > 0 else GUARD), .5
    if f.st == 'idle':
        p = list(st)
        for i, k in ((1, .5), (3, 1), (7, 1.5), (9, 1.3)):
            p[i] += sway * k
        return tuple(p), .35
    if f.st == 'crouch' or f.st == 'pre':
        return crouched(f.form), .45
    if f.st == 'jump':
        p = AIRUP if f.vy < -2.5 else AIRTUCK
        if getattr(d, 'glide', False) and f.vy > 0:
            p = P((0, -50), (4, -74), hf=(38, -84 + 5 * sin(clock * .3)), hb=(-36, -84 + 5 * sin(clock * .3)), ff=(-4, -14), fb=(-14, -10))
        return p[:14] + (st[14], 0), .3
    if f.st == 'dash':
        return RUN[:14] + (st[14], 0), .4
    if f.st == 'back':
        return HOP[:14] + (st[14], 0), .4
    if f.st == 'hit':
        return mix(st, HURTHI if f.high else HURTLO, min(1, f.stun / 9)), .8
    if f.st == 'block':
        return (GUARDLO if f.now.y > 0 else GUARD), .7
    if f.st == 'air':
        return FLOAT[:14] + (st[14], max(-100, min(-25, -60 - f.vy * 5))), .4
    if f.st == 'thrown':
        return FLOAT[:14] + (st[14], -170 if f.foe.grabbed == 'drop' else -80 - 6 * max(0, f.foe.t - 10)), .35
    if f.st == 'throwing':
        up = f.t > 6
        return (HOLDUP if up else HOLD)[:14] + (st[14], 0), .35
    if f.st == 'down':
        return LIE[:14] + (10, -90), .6
    if f.st == 'rise':
        return KNEEL, .16
    if f.st == 'win':
        return WIN[f.form], .12
    if f.st == 'lose':
        return LOSE, .12
    return st, .3


def ik(a, b, l1, l2, bend):
    """Middle joint of a two-bone limb from a towards b. Also returns where the limb really ends."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(.01, hypot(dx, dy))
    if d > (l1 + l2) * .995:
        k = (l1 + l2) * .995 / d
        dx, dy, d = dx * k, dy * k, d * k
        b = (a[0] + dx, a[1] + dy)
    d = max(d, abs(l1 - l2) + .5)
    c = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    t = atan2(dy, dx) + bend * np.arccos(c)
    return (a[0] + l1 * cos(t), a[1] + l1 * sin(t)), b


class Brush:
    """Draws inked shapes in fighter space. flat: 8-bit colours and no shading."""

    def __init__(self, surf, ox, oy, k, flat=False):
        self.s, self.ox, self.oy, self.k, self.flat = surf, ox, oy, k, flat
        self.ink = max(1, k) if not flat else 1

    def pt(self, p):
        return self.ox + p[0] * self.k, self.oy + p[1] * self.k

    def tones(self, c):
        return [quant(c, 8)] if self.flat else ramp(c)

    def capsule(self, a, b, ra, rb, col):
        d = max(.01, hypot(b[0] - a[0], b[1] - a[1]))
        nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
        pygame.draw.polygon(self.s, col, [(a[0] + nx * ra, a[1] + ny * ra), (b[0] + nx * rb, b[1] + ny * rb), (b[0] - nx * rb, b[1] - ny * rb), (a[0] - nx * ra, a[1] - ny * ra)])
        pygame.draw.circle(self.s, col, a, ra)
        pygame.draw.circle(self.s, col, b, rb)

    def limb(self, pts, radii, cols):
        """A chain of tapered tubes. cols: one colour per bone."""
        pts, radii = [self.pt(p) for p in pts], [max(1, r * self.k) for r in radii]
        for i in range(len(pts) - 1):
            self.capsule(pts[i], pts[i + 1], radii[i] + self.ink, radii[i + 1] + self.ink, ink_of(cols[i] if isinstance(cols, (list, tuple)) else cols) if not self.flat else (0, 0, 0))
        if not self.flat:
            return self.round(pts, radii, cols)
        for lay in range(1):
            for i in range(len(pts) - 1):
                c = self.tones(cols[i] if isinstance(cols, (list, tuple)) else cols)[lay]
                q, off = (1, .72, .28)[lay], (0, .22, .42)[lay]
                a, b, ra, rb = pts[i], pts[i + 1], radii[i], radii[i + 1]
                if min(ra, rb) * q < 1 and lay == 2:
                    continue
                self.capsule((a[0] - ra * off * .6, a[1] - ra * off), (b[0] - rb * off * .6, b[1] - rb * off), ra * q, rb * q, c)

    def round(self, pts, radii, cols):
        """Shade a chain of tubes as solid, lit from the upper left, with creases where cloth bends."""
        one = not isinstance(cols, (list, tuple))
        for lay, (q, off) in enumerate(((1, 0), (.88, .10), (.70, .24), (.42, .42), (.16, .56))):
            for i in range(len(pts) - 1):
                a, b, ra, rb = pts[i], pts[i + 1], radii[i], radii[i + 1]
                if (lay == 3 and min(ra, rb) < 2.4) or (lay == 4 and min(ra, rb) < 5):
                    continue
                self.capsule((a[0] - ra * off * .7, a[1] - ra * off), (b[0] - rb * off * .7, b[1] - rb * off), max(1, ra * q), max(1, rb * q), tones5(cols if one else cols[i])[lay])
        if len(pts) == 3 and radii[1] > 4.4:
            c = cols if one else cols[1]
            if c in SKINS:
                return
            (ax, ay), (mx, my), (bx, by) = pts
            bend = (mx - ax) * (by - my) - (my - ay) * (bx - mx)
            if abs(bend) < 12 * self.k * self.k:
                return
            t = tones5(c)
            for u, p in ((.24, a_b(pts[1], pts[0], .24)), (.2, a_b(pts[1], pts[2], .2))):
                d = atan2(by - ay, bx - ax)
                r = radii[1] * .8
                s = 1 if bend > 0 else -1
                e = (p[0] - sin(d) * r * s, p[1] + cos(d) * r * s)
                pygame.draw.line(self.s, t[0], e, a_b(e, p, 1.1), max(1, round(self.k * .8)))

    def poly(self, pts, col, shade=1, ink=True):
        pts = [self.pt(p) for p in pts]
        t = self.tones(col)
        pygame.draw.polygon(self.s, t[min(shade, len(t) - 1)], pts)
        if ink:
            if not self.flat and shade == 1 and len(pts) >= 4:
                self.sheen(pts, col)
            pygame.draw.lines(self.s, ink_of(col) if not self.flat else (0, 0, 0), True, pts, max(1, round(self.ink)))

    def sheen(self, pts, col):
        """A lit upper-left edge and a shaded lower-right one, so flat plates look thick."""
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        t, w = tones5(col), max(1, round(self.k * 1.3))
        for i in range(len(pts)):
            a, b = a_b(pts[i], (cx, cy), .16), a_b(pts[(i + 1) % len(pts)], (cx, cy), .16)
            side = (a[0] + b[0]) / 2 - cx + ((a[1] + b[1]) / 2 - cy) * 1.4
            if abs(side) > 2 * self.k:
                pygame.draw.line(self.s, t[3 if side < 0 else 1], a, b, w)

    def eye(self, p, r, x, y, iris, brow, k=1.0):
        """Only close-ups are big enough for a real eye."""
        if self.k < 1.4 or self.flat:
            return
        q = lambda i, j: along(p, r, x + i * k, y + j * k)
        self.poly([q(-1.9, -.1), q(-.4, -1.2), q(1.6, -.9), q(2, .3), q(.4, .9), q(-1.2, .7)], '#f8f4ec', 2, False)
        self.dot(q(.6, -.1), .95 * k, iris); self.dot(q(.7, -.1), .5 * k, '#140c18')
        if self.k > 2.4:
            self.dot(q(.35, -.45), .3 * k, '#ffffff')
        self.line(q(-2.1, -.3), q(-.4, -1.4), .7 * k, '#20141c'); self.line(q(-.4, -1.4), q(1.9, -.9), .7 * k, '#20141c')
        self.line(q(-2.3, -2.5), q(.4, -3.1), 1.0 * k, brow); self.line(q(.4, -3.1), q(2.3, -2.3), .8 * k, brow)

    def nose(self, p, r, skin, y=2.4, x=8.6):
        """Profile, cheek shadow and lower lip for close-ups."""
        if self.k < 1.4 or self.flat:
            return
        t = tones5(skin)
        q = lambda i, j: along(p, r, i, j)
        self.poly([q(x - .6, y - 3), q(x + 2.2, y), q(x + 1.6, y + .9), q(x - .8, y + .7)], skin, 1, False)
        pygame.draw.line(self.s, t[3], self.pt(q(x - .1, y - 2.4)), self.pt(q(x + 1.5, y - .2)), max(1, round(self.k * .5)))
        pygame.draw.line(self.s, t[0], self.pt(q(x - 1.2, y + .9)), self.pt(q(x + 1.5, y + 1)), max(1, round(self.k * .5)))
        pygame.draw.line(self.s, t[1], self.pt(q(1.4, 4.6)), self.pt(q(4, 7.4)), max(1, round(self.k * 1.1)))
        pygame.draw.line(self.s, t[1], self.pt(q(x - 3.2, y + 4)), self.pt(q(x - 1.2, y + 3.9)), max(1, round(self.k * .6)))

    def ball(self, p, r, col):
        self.limb([p, (p[0] + .1, p[1])], [r, r], col)

    def dot(self, p, r, col):
        pygame.draw.circle(self.s, quant(col, 8 if self.flat else 16), self.pt(p), max(1, r * self.k))

    def line(self, a, b, w, col):
        pygame.draw.line(self.s, quant(col, 8 if self.flat else 16), self.pt(a), self.pt(b), max(1, round(w * self.k)))


def skeleton(p, form, front=False):
    """Joint positions from a pose, whole-body rotation applied. front: seen from the front, so shoulders and hips spread."""
    hx, hy, cx, cy, ax, ay, fx, fy, bx, by, lx, ly, mx, my, w, rot = p
    z = ROSTER[form].size
    wide = {'tetsu': 1.7, 'coin': 2.6, 'shogun': 1.4, 'duke': 1.3, 'brine': 1.6}.get(form, 1)
    hip, chest = (hx, hy), (cx, cy)
    if getattr(ROSTER[form], 'two', False) and not (front and form == 'shogun'):   # both hands on the sword
        a = radians(w)
        grip = getattr(ROSTER[form], 'grip', 8)
        bx, by = fx - cos(a) * grip, fy - sin(a) * grip
    sf, sb = (cx - 4 * wide, cy + 3), (cx + 4 * wide, cy + 2)
    if front:
        w2 = {'tetsu': 14, 'shogun': 12, 'coin': 16, 'oyuki': 8, 'kage': 8, 'zuri': 8, 'duke': 13, 'corvo': 9, 'safira': 8, 'brine': 14}.get(form, 10)
        sf, sb = (cx - w2, cy + 3), (cx + w2, cy + 3)
    J = dict(hip=hip, chest=chest, head=(cx + ax, cy + ay), sf=sf, sb=sb)
    bone = lambda s, x, y: max(18, hypot(x - s[0], y - s[1]) * .53) if getattr(ROSTER[form], 'stretch', False) else 18
    J['ef'], J['hf'] = ik(sf, (fx, fy), bone(sf, fx, fy), bone(sf, fx, fy), 1)
    J['eb'], J['hb'] = ik(sb, (bx, by), bone(sb, bx, by), bone(sb, bx, by), 1)
    lf, lb = (hx - 2 * wide, hy + 1), (hx + 2 * wide, hy + 1)
    J['lf'], J['lb'] = lf, lb
    if front:
        lf, lb = (hx - (7 if form in ('tetsu', 'brine') else 4.6), hy + 1), (hx + (7 if form in ('tetsu', 'brine') else 4.6), hy + 1)
        J['lf'], J['lb'] = lf, lb
        J['eb'], J['hb'] = ik(sb, (bx, by), bone(sb, bx, by), bone(sb, bx, by), -1)        # elbows and knees point outwards
    J['kf'], J['ff'] = ik(lf, (lx, ly - 4), 23, 23, 1 if front else -1)
    J['kb'], J['fb'] = ik(lb, (mx, my - 4), 23, 23, -1)
    c, s = cos(radians(rot)), sin(radians(rot))
    out = {k: ((hx + (x - hx) * c - (y - hy) * s) * z, (hy + (x - hx) * s + (y - hy) * c) * z) for k, (x, y) in J.items()}
    out['w'], out['rot'], out['z'] = radians(w + rot), radians(rot), z
    out['front'] = front
    return out


def along(p, a, d, n=0):
    return p[0] + cos(a) * d - sin(a) * n, p[1] + sin(a) * d + cos(a) * n


def foot(b, J, side, col, r=4.2, n=9):
    f, kn = J['f' + side], J['k' + side]
    if J['front']:
        d, z = (-1 if side == 'f' else 1), J['z']
        b.limb([(f[0] - d * z, f[1]), (f[0] + d * n * .5 * z, f[1] + 2.4 * z)], [r * z, r * .85 * z], col)
        return
    a = atan2(f[1] - kn[1], f[0] - kn[0]) - pi / 2
    a = a if abs(a) > .75 else a * .3
    z = J['z']
    b.limb([along(f, a, -2 * z), along(f, a, n * z, 1.5 * z)], [r * z, r * .72 * z], col)


def katana(b, J, C, n=46):
    h, a = J['hf'], J['w']
    b.limb([along(h, a, -14), along(h, a, 3)], [1.8, 1.8], C['hilt'])
    pts = [along(h, a, 5, -1.6), along(h, a, n * .6, -3.6), along(h, a, n, -5.5), along(h, a, n * .6, .6), along(h, a, 5, 1.8)]
    b.poly(pts, C['steel'], 2)
    b.line(along(h, a, 6, 1), along(h, a, n * .6, -.6), 1, '#8898b8')
    b.limb([along(h, a, 4, -4), along(h, a, 4, 4)], [1.3, 1.3], C['sash'])
    return along(h, a, n, -5)


def ribbon(b, pts, w0, w1, col, shade=1):
    if len(pts) < 2:
        return
    top, bot, n = [], [], len(pts)
    for i, p in enumerate(pts):
        q, o = pts[min(i + 1, n - 1)], pts[max(i - 1, 0)]
        d = max(.01, hypot(q[0] - o[0], q[1] - o[1]))
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        nx, ny = -(q[1] - o[1]) / d * w, (q[0] - o[0]) / d * w
        top.append((p[0] + nx, p[1] + ny))
        bot.append((p[0] - nx, p[1] - ny))
    b.poly(top + bot[::-1], col, shade)


# ---- the five bodies -----------------------------------------------------------------------------
def ace(b, J, C, X):
    ribbon(b, X['tail'], 5, 8, C['scarf'])
    b.limb([J['sb'], J['eb'], J['hb']], [5, 4.6, 3.6], C['suit']); b.ball(J['hb'], 4.3, C['glove'])
    b.limb([J['lb'], J['kb'], J['fb']], [7.4, 5.8, 4.4], C['suit']); b.limb([mix(J['kb'], J['fb'], .55), J['fb']], [5, 4.6], C['boot']); foot(b, J, 'b', C['boot'])
    c, h, r = J['chest'], J['hip'], J['rot']
    b.limb([(c[0], c[1] + 3), mix(c, h, .55), h], [10.5, 9, 8], C['suit'])
    m, t = mix(c, h, .05), mix(c, h, .62)
    a = atan2(h[1] - c[1], h[0] - c[0])
    b.poly([along(m, a, 0, -9), along(m, a, 0, 9), along(t, a, 0, 8.4), along(t, a, 0, -8.4)], C['vest'])
    b.line(along(m, a, 1, -3), along(t, a, 0, -3), 2, '#f8c860'); b.line(along(m, a, 9, -8), along(m, a, 9, 8), 1.6, '#802810'); b.dot(along(m, a, 9, -3), 1.7, '#f8f0d0')
    b.limb([along(h, a, -3, -7.4), along(h, a, -3, 7.4)], [2, 2], C['glove'])
    b.limb([J['lf'], J['kf'], J['ff']], [8, 6.2, 4.6], C['suit']); b.ball(J['kf'], 4.2, C['glove']); b.limb([mix(J['kf'], J['ff'], .5), J['ff']], [5.4, 4.8], C['boot']); foot(b, J, 'f', C['boot'])
    p = J['head']
    b.limb([mix(c, p, .3), mix(c, p, .55)], [4.6, 4.4], C['skin'])
    ribbon(b, [along(c, r, -8, -3), along(c, r, 0, -5), along(c, r, 8, -3)], 6, 5, C['scarf'], 2)
    if 'turn' in X:
        FACES['ace'](b, p, r, C, X['turn'])
    else:
        b.ball(along(p, r, 2, 2), 7, C['skin'])
        b.limb([along(p, r, -2, -2), along(p, r, 1, -3)], [9.3, 8.8], C['helmet'])
        b.limb([along(p, r, -4, 3), along(p, r, -4, 4)], [4, 3.6], C['helmet']); b.dot(along(p, r, -4, 3), 2.3, '#404050')
        b.poly([along(p, r, 1, -5), along(p, r, 9, -5), along(p, r, 11, -1), along(p, r, 9, 1.6), along(p, r, 1, .8)], '#e8a020', 1)
        b.line(along(p, r, 3, -3.6), along(p, r, 8, -3.4), 1.4, '#fff0b0')
        b.line(along(p, r, -8, -8), along(p, r, 4, -10.5), 2.4, C['stripe'])
        b.line(along(p, r, 5, 6), along(p, r, 8, 5.6), 1, '#803830')
    b.limb([J['sf'], J['ef'], J['hf']], [5.8, 5.2, 4], C['suit']); b.dot(along(J['sf'], r, -1, 2), 2.6, C['stripe']); b.ball(J['hf'], 4.8, C['glove'])
    return J['hf']


def ren(b, J, C, X):
    ribbon(b, X['tail'], 3, 4, C['band'])
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    b.limb([J['sb'], J['eb'], J['hb']], [6, 6.6, 4], [C['gi'], C['skin']]); b.ball(J['hb'], 3.8, C['skin'])
    b.limb([J['lb'], J['kb'], J['fb']], [8.4, 8.8, 7.6], C['hakama']); foot(b, J, 'b', C['gi'], 3.8)
    a = atan2(h[1] - c[1], h[0] - c[0])
    b.limb([along(h, a, -4, 9), along(h, a, 6, 34)], [2.2, 1.8], C['hilt'])                 # scabbard
    b.limb([(c[0], c[1] + 3), h], [11, 8.4], C['gi'])
    b.poly([along(c, a, -4, -7), along(c, a, 14, -1), along(c, a, -4, 3)], C['skin'], 1)
    b.poly([along(c, a, 8, -10), along(c, a, 10, 10), along(h, a, -4, 8), along(h, a, -4, -8)], C['armor'])
    for i in (13, 17, 21):
        b.line(along(c, a, i, -9), along(c, a, i, 9), 1, '#f0c060')
    b.limb([J['lf'], J['kf'], J['ff']], [9, 9.6, 8.4], C['hakama'])
    for t in (.35, .7):
        q = mix(J['kf'], J['ff'], t)
        b.line(mix(J['lf'], J['kf'], t), q, 1, '#1c2450')
    foot(b, J, 'f', C['gi'], 3.8)
    b.limb([along(h, a, -4, -8), along(h, a, -4, 8)], [2.8, 2.8], C['sash'])
    b.limb([mix(c, p, .3), mix(c, p, .6)], [4.4, 4.2], C['skin'])
    if 'turn' in X:
        FACES['ren'](b, p, r, C, X['turn'])
    else:
        b.limb([along(p, r, -7, -7), along(p, r, -12, -13)], [3, 4], C['hair'])
        b.ball(along(p, r, -1, -2), 9, C['hair']); b.limb([along(p, r, 2, 0), along(p, r, 3, 3)], [7, 5.6], C['skin'])
        b.poly([along(p, r, -9, -3), along(p, r, -4, -9.5), along(p, r, 7, -8), along(p, r, 5, -5), along(p, r, -2, -4), along(p, r, -4, 4)], C['hair'], 0, False)
        b.poly([along(p, r, -9, -5), along(p, r, 9, -6), along(p, r, 9, -3.6), along(p, r, -9, -2.4)], C['band'], 1, False)
        b.line(along(p, r, 4, -1.6), along(p, r, 8, -.8), 1.4, '#201820'); b.dot(along(p, r, 6.4, .6), 1, '#201820'); b.line(along(p, r, 5, 5), along(p, r, 8, 4.6), 1, '#803828')
        b.nose(p, r, C['skin']); b.eye(p, r, 6, .2, '#583420', C['hair'])
    tip = katana(b, J, C)
    b.limb([J['sf'], J['ef'], J['hf']], [6.6, 7, 4], [C['gi'], C['skin']]); b.ball(J['hf'], 4.2, C['skin'])
    s = J['sf']
    e = atan2(J['ef'][1] - s[1], J['ef'][0] - s[0])
    b.poly([along(s, e, -7, -8), along(s, e, -7, 8), along(s, e, 13, 9), along(s, e, 13, -9)], C['armor'])       # shoulder plate
    for i in (-1, 5):
        b.line(along(s, e, i, -7), along(s, e, i, 7), 1, '#f0c060')
    return tip


def sleeve(b, J, side, C):
    e, h, s = J['e' + side], J['h' + side], J['s' + side]
    a = atan2(h[1] - e[1], h[0] - e[0])
    drop = lambda p, n: (p[0] - cos(a) * n * .5, p[1] + n)
    b.poly([e, h, drop(h, 20), drop(mix(h, e, .5), 27), drop(e, 14)], C['robe'], 1 if side == 'f' else 0)
    b.line(drop(h, 20), drop(mix(h, e, .5), 27), 2.6, C['trim'])
    for t in (.15, .45, .75):
        q = mix(h, e, t)
        b.line(drop(q, 9), drop(q, 20), 1, C['feather'])
    b.limb([s, e, h], [5.4, 5.2, 4.8], C['robe'])


def oyuki(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    ribbon(b, X['tail'], 13, 5, C['hair'], 0)
    sleeve(b, J, 'b', C); b.ball(J['hb'], 3.2, C['skin'])
    b.limb([J['lb'], J['kb'], J['fb']], [6.6, 5, 3.6], C['leg']); foot(b, J, 'b', C['trim'], 3.2)
    a = atan2(h[1] - c[1], h[0] - c[0])
    kb, kf = J['kb'], J['kf']
    b.poly([along(h, a, -3, 8), along(h, a, 0, -8), mix(J['lf'], kf, .5), mix(kb, h, .1), along(mix(h, kb, .9), a, 8, 9)], C['robe'], 0)
    b.limb([(c[0], c[1] + 3), mix(c, h, .6), h], [8.6, 6.8, 8], C['robe'])
    b.limb([J['lf'], J['kf'], J['ff']], [7, 5.2, 3.8], C['leg']); foot(b, J, 'f', C['trim'], 3.4)
    q = mix(J['lf'], kf, .95)
    b.poly([along(h, a, -4, -8), along(h, a, -4, 7), along(mix(h, q, .7), a, 6, 9), along(q, a, 2, 3), along(q, a, -5, -6)], C['robe'], 1)
    b.line(along(mix(h, q, .7), a, 6, 9), along(q, a, 2, 3), 2.4, C['trim'])
    b.line(along(c, a, -3, -6), along(c, a, 12, 2), 2.6, C['trim'])
    b.limb([along(h, a, -8, -6.4), along(h, a, -8, 6.4)], [4.2, 4.2], C['sash']); b.line(along(h, a, -8, -7), along(h, a, -8, 7), 1.4, '#f0c860')
    b.limb([mix(c, p, .25), mix(c, p, .6)], [3.4, 3.4], C['skin'])
    if 'turn' in X:
        FACES['oyuki'](b, p, r, C, X['turn'])
    else:
        b.ball(along(p, r, -2, -2), 9, C['hair']); b.limb([along(p, r, 2, 0), along(p, r, 3.4, 3)], [6.6, 4.8], C['skin'])
        b.poly([along(p, r, -8, 4), along(p, r, -9, -6), along(p, r, 0, -10.5), along(p, r, 8, -6.5), along(p, r, 3, -4), along(p, r, -1, -3), along(p, r, -3, 6)], C['hair'], 1, False)
        b.line(along(p, r, 4.6, -1), along(p, r, 8, -1.4), 1.3, '#201828'); b.dot(along(p, r, 6.4, .6), 1, '#3050a0'); b.line(along(p, r, 6, 4.6), along(p, r, 7.6, 4.4), 1.2, '#c02040')
        b.nose(p, r, C['skin'], 2.2, 8); b.eye(p, r, 6, .2, '#3868c0', '#282040', 1.1)
        for i, l in ((-2.5, 13), (-2.1, 16), (-1.75, 12)):                                             # heron plumes
            q = along(p, r, -4, -8)
            b.poly([q, along(q, i + r, l * .6, -2), along(q, i + r, l), along(q, i + r, l * .6, 2)], C['feather'], 2)
        b.dot(along(p, r, -4, -7), 2, C['trim'])
    sleeve(b, J, 'f', C); b.ball(J['hf'], 3.6, C['skin'])
    return J['hf']


def tetsu(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    b.limb([J['sb'], J['eb'], J['hb']], [8.4, 7.2, 5.6], C['skin']); b.limb([mix(J['eb'], J['hb'], .6), J['hb']], [6.6, 6.4], C['glove'])
    b.limb([J['lb'], J['kb'], J['fb']], [10, 8, 6], C['pants']); foot(b, J, 'b', C['boot'], 5.2, 10)
    a = atan2(h[1] - c[1], h[0] - c[0])
    b.limb([(c[0] - 1, c[1] + 5), mix(c, h, .6), h], [15.5, 15, 13], C['skin'])
    b.limb([J['lf'], J['kf'], J['ff']], [11, 8.8, 6.6], C['pants']); foot(b, J, 'f', C['boot'], 5.6, 10)
    b.poly([along(c, a, 3, -13), along(c, a, 3, 5), along(h, a, 0, 12), along(h, a, 20, 9), along(h, a, 20, -12), along(h, a, 0, -14)], C['apron'])
    b.line(along(c, a, 3, -11), along(c, a, -9, -6), 2.4, C['apron']); b.line(along(c, a, 3, 4), along(c, a, -9, 3), 2.4, C['apron'])
    b.line(along(h, a, -5, -14), along(h, a, -5, 13), 3, '#3c2418'); b.dot(along(h, a, -5, -6), 2.6, '#e8c050')
    for q in ((8, -7), (14, 3), (10, 5)):
        b.dot(along(h, a, *q), 1.2, '#3c2418')
    b.limb([mix(c, p, .3), mix(c, p, .6)], [7, 6.4], C['skin'])
    if 'turn' in X:
        FACES['tetsu'](b, p, r, C, X['turn'])
    else:
        b.limb([along(p, r, 0, -1), along(p, r, 2, 3)], [9, 7.6], C['skin'])
        b.poly([along(p, r, -7, 1), along(p, r, -2, 4), along(p, r, 9, 3), along(p, r, 11, 8), along(p, r, 5, 17), along(p, r, -3, 13)], C['beard'])
        b.line(along(p, r, 3, 8), along(p, r, 4, 14), 1, '#78707c'); b.line(along(p, r, 4, 5.6), along(p, r, 9, 5), 1.4, '#602820')
        b.poly([along(p, r, -9.6, -2), along(p, r, -7, -9), along(p, r, 1, -11), along(p, r, 8, -7.4), along(p, r, 9.6, -3.4)], C['cloth'])
        b.line(along(p, r, 3, -1.6), along(p, r, 9, -.4), 2, '#e8e0e0'); b.dot(along(p, r, 6.6, 1), 1.1, '#201018')
        b.nose(p, r, C['skin'], 3.4, 9.4); b.eye(p, r, 6.4, 1, '#402818', C['beard'])
    hd, w = J['hf'], J['w']
    b.limb([along(hd, w, -9), along(hd, w, 26)], [2.2, 2.2], C['wood'])
    b.poly([along(hd, w, 21, -13), along(hd, w, 35, -13), along(hd, w, 35, 11), along(hd, w, 21, 11)], C['steel'])
    b.poly([along(hd, w, 21, -13), along(hd, w, 25, -13), along(hd, w, 25, 11), along(hd, w, 21, 11)], C['steel'], 2, False)
    b.limb([J['sf'], J['ef'], J['hf']], [9.6, 8, 6], C['skin']); b.limb([mix(J['ef'], J['hf'], .55), J['hf']], [7, 6.8], C['glove'])
    return along(hd, w, 34)



def volk(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0])
    ribbon(b, X['tail'], 5, 6, C['scarf'])
    b.limb([J['sb'], J['eb'], J['hb']], [6.2, 5.6, 4.6], C['coat']); b.ball(J['hb'], 4.4, C['glove'])
    b.limb([J['lb'], J['kb'], J['fb']], [7.6, 6, 5], [C['coat'], C['boot']]); foot(b, J, 'b', C['boot'])
    b.poly([along(h, a, -4, 8), along(h, a, -4, -6), mix(J['lb'], J['kb'], .9), along(J['kb'], a, 9, 11)], C['coat'], 0)          # coat tails, behind
    b.limb([J['lf'], J['kf'], J['ff']], [8, 6.4, 5.2], [C['coat'], C['boot']]); foot(b, J, 'f', C['boot'])
    b.limb([(c[0], c[1] + 3), mix(c, h, .6), h], [12, 10, 9], C['coat'])
    b.poly([along(h, a, -5, -10), along(h, a, -5, 8), along(mix(h, J['kf'], .7), a, 4, 3), along(J['kf'], a, 7, -8)], C['coat'])
    b.line(along(h, a, -4, 3), along(mix(h, J['kf'], .8), a, 5, 0), 1, C['trim'])
    b.poly([along(c, a, -3, -9), along(c, a, 9, -3), along(c, a, -3, 1)], C['shirt'], 2)
    for i in (6, 12, 18):
        b.dot(along(c, a, i, -7), 1.3, C['trim']); b.dot(along(c, a, i, -1), 1.3, C['trim'])
    b.limb([along(h, a, -5, -8.6), along(h, a, -5, 8.6)], [2.4, 2.4], C['boot']); b.dot(along(h, a, -5, -4), 2, C['trim'])
    for i in (-5, 1, 7):
        b.ball(along(h, a, -9, i), 2.2, '#486038')                                                                               # grenades on the belt
    b.limb([mix(c, p, .3), mix(c, p, .6)], [4.8, 4.6], C['skin'])
    ribbon(b, [along(c, r, -8, -3), along(c, r, 0, -5), along(c, r, 8, -3)], 6, 5, C['scarf'], 1)
    if 'turn' in X:
        FACES['volk'](b, p, r, C, X['turn'])
    else:
        b.ball(along(p, r, -2, 1), 8, C['hair']); b.limb([along(p, r, 1, 0), along(p, r, 3, 3)], [7.4, 6], C['skin'])
        b.poly([along(p, r, -7, -2), along(p, r, -2, -2), along(p, r, -3, 6), along(p, r, -8, 6)], C['hair'], 1, False)
        b.poly([along(p, r, -9, -4), along(p, r, -10, -11), along(p, r, 3, -14), along(p, r, 11, -9), along(p, r, 9, -4)], C['cap'])
        b.line(along(p, r, -8, -5), along(p, r, 8, -5), 2.6, C['band']); b.poly([along(p, r, 5, -4), along(p, r, 14, -2), along(p, r, 6, -1.6)], C['boot'], 0); b.dot(along(p, r, 6, -8.6), 2, C['trim'])
        b.poly([along(p, r, 3.6, -2), along(p, r, 8, -1.6), along(p, r, 7.4, 2), along(p, r, 4.4, 2)], '#181420', 0, False); b.line(along(p, r, -4, 1), along(p, r, 5, -1), 1, '#181420')       # eye patch
        b.line(along(p, r, 5, 6), along(p, r, 9, 5), 1.2, '#703830'); b.line(along(p, r, 4, 3), along(p, r, 5, 7), 1, '#b07060')
        b.nose(p, r, C['skin'], 2.8, 8.8)
        if b.k > 1.4:
            b.line(along(p, r, 5, -2.6), along(p, r, 9, -2), 1.2, C['hair'])
    b.limb([J['sf'], J['ef'], J['hf']], [6.8, 6, 5], C['coat']); b.limb([mix(J['ef'], J['hf'], .55), J['hf']], [5.6, 5], C['glove'])
    b.poly([along(J['sf'], r, -8, -5), along(J['sf'], r, 6, -6), along(J['sf'], r, 6, -2), along(J['sf'], r, -8, -1)], C['trim'])
    return J['hf']


def shogun(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0])
    ribbon(b, X['tail'], 14, 20, C['cloth'], 0)
    b.limb([J['sb'], J['eb'], J['hb']], [7, 6.2, 5], [C['cloth'], C['plate']]); b.ball(J['hb'], 4.4, C['boot'])
    b.limb([J['lb'], J['kb'], J['fb']], [9, 7.6, 6], [C['cloth'], C['plate']]); foot(b, J, 'b', C['boot'], 4.8)
    b.limb([J['lf'], J['kf'], J['ff']], [9.6, 8, 6.4], [C['cloth'], C['plate']]); foot(b, J, 'f', C['boot'], 5); b.line(mix(J['kf'], J['ff'], .1), mix(J['kf'], J['ff'], .8), 1.6, C['gold'])
    b.limb([(c[0], c[1] + 3), h], [13.6, 11], C['plate'])
    for i in (4, 9, 14, 19):
        b.line(along(c, a, i, -12), along(c, a, i, 12), 1.4, C['lace'])
    b.dot(along(c, a, 8, -3), 4.4, C['gold']); b.dot(along(c, a, 8, -3), 2.2, C['cloth'])
    for n0, n1, s in ((3, 13, 0), (-13, -4, 1), (-5, 5, 1)):                                    # skirt of plates
        q = [along(h, a, -2, n0), along(h, a, -2, n1), along(h, a, 18, n1 * 1.3), along(h, a, 18, n0 * 1.3)]
        b.poly(q, C['plate'], s); b.line(q[3], q[2], 2, C['gold']); b.line(mix(q[0], q[3], .5), mix(q[1], q[2], .5), 1.2, C['lace'])
    b.limb([along(h, a, -4, -10), along(h, a, -4, 10)], [2.8, 2.8], C['cloth'])
    b.limb([mix(c, p, .2), mix(c, p, .6)], [6, 5.4], C['boot'])
    if 'turn' in X:
        FACES['shogun'](b, p, r, C, X['turn'])
    else:
        b.poly([along(p, r, -6, -4), along(p, r, -15, 6), along(p, r, -8, 9), along(p, r, 0, 4)], C['plate']); b.line(along(p, r, -13, 5), along(p, r, -7, 8), 1.4, C['lace'])
        b.limb([along(p, r, 0, 0), along(p, r, 2.4, 3)], [8, 6.8], C['mask'])
        b.line(along(p, r, 3.6, -1.6), along(p, r, 9, -.2), 2, '#180c18'); b.dot(along(p, r, 6.6, -.8), 1.1, '#f8e868')
        b.line(along(p, r, 3, 5), along(p, r, 9, 4.4), 1.6, '#f0e8d8'); b.poly([along(p, r, 2, 7), along(p, r, 8, 7), along(p, r, 5, 13)], '#e8e0e0', 1, False)
        b.poly([along(p, r, -10, -1), along(p, r, -9, -8), along(p, r, -2, -12), along(p, r, 6, -10), along(p, r, 11, -3)], C['plate']); b.line(along(p, r, -9, -3), along(p, r, 11, -4), 2, C['gold'])
        for n, x in ((1, 5), (.7, 0)):                                                                 # horns
            b.poly([along(p, r, x, -9), along(p, r, x + 3, -10), along(p, r, x + 8 * n, -17), along(p, r, x + 6 * n, -27 * n), along(p, r, x + 3 * n, -18)], C['gold'], 2 if n == 1 else 1)
    hd, w = J['hf'], J['w']
    b.limb([along(hd, w, -46), along(hd, w, 40)], [2, 2], C['wood']); b.limb([along(hd, w, 36), along(hd, w, 41)], [2.8, 2.8], C['gold'])
    b.poly([along(hd, w, 41, -2), along(hd, w, 52, -4), along(hd, w, 64, -10), along(hd, w, 58, 0), along(hd, w, 50, 3), along(hd, w, 41, 2)], C['steel'], 2)
    b.limb([J['sf'], J['ef'], J['hf']], [7.4, 6.6, 5], [C['cloth'], C['plate']]); b.ball(hd, 4.8, C['boot'])
    s = J['sf']; e = atan2(J['ef'][1] - s[1], J['ef'][0] - s[0])
    b.poly([along(s, e, -8, -10), along(s, e, -8, 10), along(s, e, 15, 11), along(s, e, 15, -11)], C['plate'])
    for i in (-2, 4, 10):
        b.line(along(s, e, i, -9), along(s, e, i, 9), 1.4, C['lace'])
    b.line(along(s, e, 14, -10), along(s, e, 14, 10), 2, C['gold'])
    return along(hd, w, 62, -6)


def zuri(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0])
    ribbon(b, X['tail'], 5, 7, C['sash'])
    b.limb([J['sb'], J['eb'], J['hb']], [4.8, 4, 3.2], C['skin']); b.limb([mix(J['eb'], J['hb'], .7), mix(J['eb'], J['hb'], .85)], [4, 4], C['gold'])
    b.limb([J['lb'], J['kb'], mix(J['kb'], J['fb'], .75)], [7.6, 7, 6.4], C['pants']); b.limb([mix(J['kb'], J['fb'], .8), J['fb']], [3.6, 3.4], C['skin']); foot(b, J, 'b', C['skin'], 3.4)
    b.limb([(c[0], c[1] + 3), mix(c, h, .6), h], [9, 7, 8], [C['top'], C['skin']])
    b.poly([along(c, a, -3, -8), along(c, a, -3, 8), along(c, a, 14, 7), along(c, a, 14, -7)], C['top'])
    b.line(along(c, a, 13, -7), along(c, a, 13, 7), 1.6, C['gold'])
    b.limb([J['lf'], J['kf'], mix(J['kf'], J['ff'], .75)], [8.2, 7.6, 7], C['pants']); b.limb([mix(J['kf'], J['ff'], .8), J['ff']], [3.8, 3.6], C['skin']); foot(b, J, 'f', C['skin'], 3.6)
    b.line(J['lf'], J['kf'], 2.4, C['stripe']); b.line(J['kf'], mix(J['kf'], J['ff'], .75), 2.4, C['stripe'])
    b.limb([along(h, a, -4, -8), along(h, a, -4, 8)], [3, 3], C['sash'])
    b.limb([mix(c, p, .25), mix(c, p, .6)], [3.8, 3.6], C['skin'])
    if 'turn' in X:
        FACES['zuri'](b, p, r, C, X['turn'])
    else:
        for x, y, q in ((-9, -3, 6.4), (-7, -10, 6.6), (0, -13, 6.6), (6, -10, 5.4), (-5, 3, 5)):        # a big cloud of hair
            b.ball(along(p, r, x, y), q, C['hair'])
        b.dot(along(p, r, -3, -6), 9, ramp(C['hair'])[1]); b.limb([along(p, r, 1.6, 0), along(p, r, 3.2, 3)], [7, 5.4], C['skin'])
        b.poly([along(p, r, -8, -4), along(p, r, 8.6, -7), along(p, r, 9, -4), along(p, r, -7, -.6)], C['band'], 1, False)
        b.line(along(p, r, 4.4, -1.4), along(p, r, 8, -1.6), 1.4, '#180c18'); b.dot(along(p, r, 6.4, .4), 1.1, '#f8f0e8'); b.line(along(p, r, 5, 5), along(p, r, 8, 4), 1.4, '#e87868'); b.dot(along(p, r, -2.4, 5), 2, C['gold'])
        b.nose(p, r, C['skin'], 2.2, 8.2); b.eye(p, r, 6, -.1, '#683818', C['hair'], 1.1)
        if b.k > 1.4:
            for x, y in ((-12, -5), (-8, -14), (-2, -17), (4, -14), (-5, -9), (1, -11), (-10, 1)):
                b.line(along(p, r, x, y), along(p, r, x + 2.4, y - 1.2), .9, '#604050')
    b.limb([J['sf'], J['ef'], J['hf']], [5.2, 4.4, 3.4], C['skin']); b.limb([mix(J['ef'], J['hf'], .66), mix(J['ef'], J['hf'], .86)], [4.2, 4.2], C['gold']); b.ball(J['hf'], 3.6, C['skin'])
    return J['hf']


def hose(b, s, e, h, C, w):
    """A corrugated tube with a boxing glove on the end."""
    pts = [(((1 - t) ** 2) * s[0] + 2 * t * (1 - t) * e[0] + t * t * h[0], ((1 - t) ** 2) * s[1] + 2 * t * (1 - t) * e[1] + t * t * h[1]) for t in (0, .2, .4, .6, .8, 1)]
    b.limb(pts, [w] * 6, C['hose'])
    n = max(6, int(hypot(h[0] - s[0], h[1] - s[1]) / 5))
    for i in range(1, n):
        t = i / n
        x, y = ((1 - t) ** 2) * s[0] + 2 * t * (1 - t) * e[0] + t * t * h[0], ((1 - t) ** 2) * s[1] + 2 * t * (1 - t) * e[1] + t * t * h[1]
        d = atan2((1 - t) * (e[1] - s[1]) + t * (h[1] - e[1]), (1 - t) * (e[0] - s[0]) + t * (h[0] - e[0]))
        b.line(along((x, y), d, 0, -w), along((x, y), d, 0, w), 1, '#586078')
    d = atan2(h[1] - e[1], h[0] - e[0])
    b.limb([along(h, d, -5), along(h, d, -2)], [5, 5], C['trim']); b.limb([along(h, d, 2), along(h, d, 5)], [7.6, 7], C['glove']); b.ball(along(h, d, 1, 5.4), 3.2, C['glove'])


def coin(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0]) - pi / 2
    q = lambda x, y: along(c, a, x, y)
    hose(b, J['sb'], J['eb'], J['hb'], C, 3.2)
    for s in 'bf':
        b.limb([J['l' + s], J['k' + s], J['f' + s]], [5, 4.6, 4.2], C['hose']); b.ball(J['k' + s], 4.6, C['side']); foot(b, J, s, C['boot'], 6, 10)
    b.poly([q(-17, -14), q(13, -14), q(13, 30), q(-17, 30)], C['side'], 0)                                # the cabinet
    b.poly([q(-13, -14), q(15, -14), q(15, 6), q(21, 12), q(21, 16), q(16, 18), q(16, 31), q(-13, 31)], C['case'])
    b.line(q(-10, -12), q(-10, 29), 2, ramp(C['case'])[2])
    b.poly([q(-6, 9), q(15, 7), q(21, 12), q(20, 16), q(-6, 16)], C['boot'], 1); b.line(q(8, 12), q(9, 4), 1.6, '#e8e8f0'); b.dot(q(9, 3), 2.4, C['glove'])
    for i, k in ((-2, '#f8d038'), (2, '#58c8f8'), (15, '#f86080')):
        b.dot(q(i, 12.6), 1.6, k)
    b.poly([q(2, 20), q(11, 20), q(11, 28), q(2, 28)], C['side'], 0); b.line(q(5, 22), q(5, 25), 1.4, C['sign']); b.line(q(8, 22), q(8, 25), 1.4, C['sign'])
    b.poly([q(-8, -10), q(13, -10), q(13, 6), q(-8, 7)], C['boot'], 0)
    b.limb([mix(c, p, .1), mix(c, p, .5)], [6, 5], C['hose'])
    e = lambda x, y: along(p, r, x, y)
    if 'turn' in X:
        FACES['coin'](b, p, r, C, X['turn'])
    else:
        b.poly([e(-13, -11), e(12, -11), e(14, 8), e(-13, 9)], C['case'], 1)                                  # head: marquee and screen
        b.poly([e(-9, -6), e(12, -6), e(13, 6), e(-9, 7)], C['screen'], 1)
        for x in (1, 8):
            b.poly([e(x - 1.4, -4), e(x + 1.6, -4), e(x + 1.6, 1), e(x - 1.4, 1)], C['glow'], 1, False)
        b.line(e(-1, 4), e(10, 3.6), 1.6, C['glow']); b.line(e(-2, 2.6), e(-1, 4), 1.2, C['glow'])
        b.poly([e(-15, -20), e(15, -20), e(14, -11), e(-14, -11)], C['sign'], 1); b.line(e(-9, -15.6), e(9, -15.6), 2.6, C['glove']); b.line(e(-13, -18), e(13, -18), 1, '#fff8d0')
    # the big-pixel test pattern plays on the belly screen
    for i, k in enumerate(('#58c8f8', '#f8d038', '#f86080')):
        b.poly([q(-5 + i * 6, 3 - i * 3), q(-1 + i * 6, 3 - i * 3), q(-1 + i * 6, 5), q(-5 + i * 6, 5)], k, 1, False)
    hose(b, J['sf'], J['ef'], J['hf'], C, 3.6)
    return J['hf']


def glove(b, e, h, C, z=1.0):
    d = atan2(h[1] - e[1], h[0] - e[0])
    b.limb([along(h, d, -7), along(h, d, -3)], [4.4 * z, 4.8 * z], C['cuff']); b.limb([along(h, d, 0), along(h, d, 4)], [6.6 * z, 6.4 * z], C['glove']); b.ball(along(h, d, 0, -5 * z), 2.8 * z, C['glove'])


def duke(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0])
    ribbon(b, X['tail'], 6, 7, C['towel'])
    b.limb([J['sb'], J['eb'], J['hb']], [6.8, 5.8, 4.4], C['skin']); glove(b, J['eb'], J['hb'], C)
    for s in 'bf':
        k, f = J['k' + s], J['f' + s]
        b.limb([J['l' + s], k, f], [7.8, 6.2, 4.6], C['skin']); b.limb([mix(k, f, .4), f], [5.4, 5], C['boot']); foot(b, J, s, C['boot'])
        b.line(mix(k, f, .5), mix(k, f, .95), 1.2, C['cuff'])
        if s == 'b':
            b.limb([J['lb'], mix(J['lb'], k, .72)], [9, 9], C['trunks'])
    b.limb([(c[0], c[1] + 3), mix(c, h, .55), h], [13.4, 10.6, 9.4], C['skin'])
    b.line(along(c, a, 9, -10), along(c, a, 10, -1), 1.2, C['line']); b.line(along(c, a, 0, -4), along(c, a, 19, -4), 1, C['line'])
    for i in (14, 18):
        b.line(along(c, a, i, -8), along(c, a, i, 0), 1, C['line'])
    b.limb([J['lf'], mix(J['lf'], J['kf'], .74)], [9.8, 10], C['trunks']); b.line(along(J['lf'], a, 0, 2), mix(J['lf'], J['kf'], .8), 2.6, C['cuff'])
    b.limb([along(h, a, -5, -9.4), along(h, a, -5, 9.4)], [3.4, 3.4], C['belt']); b.dot(along(h, a, -5, -5), 3.8, C['gold']); b.dot(along(h, a, -5, -5), 1.8, C['glove'])
    b.limb([mix(c, p, .2), mix(c, p, .6)], [6, 5.4], C['skin']); b.limb([along(c, r, -7, -3), along(c, r, 5, -4)], [2.8, 2.8], C['towel'])
    if 'turn' in X:
        FACES['duke'](b, p, r, C, X['turn'])
    else:
        b.limb([along(p, r, 0, -1), along(p, r, 2.6, 3.4)], [8.4, 6.8], C['skin'])
        b.poly([along(p, r, -8.6, -1), along(p, r, -9, -12), along(p, r, 7, -13.4), along(p, r, 7.6, -7), along(p, r, 0, -6), along(p, r, -3, 1)], C['hair'])
        b.line(along(p, r, 3.4, -2.8), along(p, r, 9, -2.4), 1.7, C['hair']); b.dot(along(p, r, 6.6, 0), 1.1, '#201018'); b.dot(along(p, r, -2.6, 2), 1.8, C['line'])
        b.line(along(p, r, 1.6, 4.4), along(p, r, 5, 2.8), 2, '#f0e8d8'); b.line(along(p, r, 5, 6), along(p, r, 9, 5.4), 1.4, '#602020')
        b.nose(p, r, C['skin'], 2.8, 8.8); b.eye(p, r, 6.2, .2, '#402010', C['hair'])
    b.limb([J['sf'], J['ef'], J['hf']], [7.8, 6.4, 4.8], C['skin']); glove(b, J['ef'], J['hf'], C, 1.08)
    return J['hf']


def corvo(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0])
    ribbon(b, X['tail'], 16, 24, C['cape'], 0)
    b.limb([J['sb'], J['eb'], J['hb']], [6.2, 5.6, 5], C['coat']); b.ball(J['hb'], 4.2, C['glove'])
    b.limb([J['lb'], J['kb'], J['fb']], [7, 5.6, 4.8], [C['pants'], C['boot']]); foot(b, J, 'b', C['boot'])
    b.poly([along(h, a, -5, 9), along(h, a, -5, -5), along(mix(J['lb'], J['kb'], 1), a, 10, -2), along(J['kb'], a, 12, 10)], C['coat'], 0)
    b.limb([J['lf'], J['kf'], J['ff']], [7.4, 6, 5], [C['pants'], C['boot']]); foot(b, J, 'f', C['boot'])
    b.limb([(c[0], c[1] + 3), mix(c, h, .6), h], [11, 9, 8.6], C['coat'])
    b.poly([along(h, a, -6, -9), along(h, a, -6, 8), along(mix(h, J['kf'], .8), a, 8, 5), along(J['kf'], a, 9, -8)], C['coat'])
    for i in range(4):
        b.dot(along(c, a, 3 + i * 6, -6), 1.3, C['brass'])
    b.line(along(c, a, -3, 7), along(h, a, -3, -8), 2.4, C['glove'])                                                      # a strap of little bottles
    for i, k in enumerate(('#70d850', '#d850a8', '#58b8e8')):
        b.dot(along(mix(along(c, a, -3, 7), along(h, a, -3, -8), .3 + i * .22), a, 2, 0), 2, k)
    b.limb([mix(c, p, .2), mix(c, p, .6)], [6, 5.4], C['cape'])
    if 'turn' in X:
        FACES['corvo'](b, p, r, C, X['turn'])
    else:
        b.limb([along(p, r, -1.4, 0), along(p, r, -1, 4)], [8.8, 7], C['cape'])
        b.poly([along(p, r, 0, -5), along(p, r, 7, -5), along(p, r, 11, -1.4), along(p, r, 19, 4), along(p, r, 25, 11), along(p, r, 15, 8.6), along(p, r, 7, 7), along(p, r, 0, 6)], C['mask'])
        b.line(along(p, r, 9, 3), along(p, r, 23, 9.6), 1, '#806848'); b.dot(along(p, r, 5, -.6), 3.4, C['brass']); b.dot(along(p, r, 5, -.6), 2.2, C['lens']); b.dot(along(p, r, 5.6, -1.2), .8, '#ffe0c0')
        b.poly([along(p, r, -8, -7), along(p, r, -6.4, -19), along(p, r, 6, -20), along(p, r, 8.6, -7)], C['hat']); b.line(along(p, r, -7, -9), along(p, r, 7.6, -9.4), 2.6, C['band'])
        b.limb([along(p, r, -14, -5.4), along(p, r, 0, -7.4), along(p, r, 15, -6)], [1.6, 2, 1.6], C['hat'])
    hd, w = J['hf'], J['w']
    b.limb([along(hd, w, -9), along(hd, w, 40)], [1.7, 1.5], C['wood']); b.limb([along(hd, w, -9), along(hd, w, -13, 3), along(hd, w, -12, 8)], [2, 2, 1.4], C['brass']); b.limb([along(hd, w, 38), along(hd, w, 42)], [2, 1.6], C['brass'])
    b.limb([J['sf'], J['ef'], J['hf']], [6.8, 6, 5.4], C['coat']); b.ball(hd, 4.4, C['glove'])
    return along(hd, w, 42)


def safira(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0])
    ribbon(b, X['tail'], 8, 5, C['hair'], 0)
    b.limb([J['sb'], J['eb'], J['hb']], [4.6, 3.8, 3], C['skin']); b.limb([mix(J['eb'], J['hb'], .66), mix(J['eb'], J['hb'], .84)], [3.8, 3.8], C['gold'])
    f, k = J['ff'], mix(J['kf'], J['kb'], .35)                                                                            # smoke instead of legs
    d = atan2(f[1] - k[1], f[0] - k[0])
    b.limb([h, mix(h, k, .6), mix(k, f, .15), mix(k, f, .6), f, along(f, d, 7, 4), along(f, d, 8, 10)], [9, 9.4, 7.6, 5.4, 3.4, 2, 1], C['smoke'])
    b.line(along(h, a, 6, -5), mix(k, f, .3), 1.4, C['wisp']); b.line(along(k, d, -4, 3), mix(k, f, .85), 1.2, C['wisp'])
    b.limb([(c[0], c[1] + 3), mix(c, h, .6), h], [8.8, 6.4, 7.8], [C['top'], C['skin']])
    b.poly([along(c, a, -2, -8), along(c, a, -2, 8), along(c, a, 9, 7), along(c, a, 11, 0), along(c, a, 9, -7.6)], C['top']); b.line(along(c, a, 9, -7), along(c, a, 9, 6), 1.4, C['gold'])
    b.limb([along(h, a, -3, -8), along(h, a, -3, 8)], [2.8, 2.8], C['gold']); b.dot(along(h, a, -3, -4), 2.2, C['gem'])
    for i in (-7, -3, 1, 5):
        b.dot(along(h, a, 2.4, i), 1.2, C['gold'])
    b.limb([mix(c, p, .25), mix(c, p, .6)], [3.4, 3.4], C['skin']); b.limb([along(c, r, -5, -3), along(c, r, 5, -3)], [1.6, 1.6], C['gold'])
    if 'turn' in X:
        FACES['safira'](b, p, r, C, X['turn'])
    else:
        b.ball(along(p, r, -2, -2), 9, C['hair']); b.limb([along(p, r, 2, 0), along(p, r, 3.2, 3)], [6.8, 5], C['skin'])
        b.poly([along(p, r, -8, 4), along(p, r, -9, -6), along(p, r, 0, -10.6), along(p, r, 7.6, -6.6), along(p, r, 2, -4), along(p, r, -2, 2)], C['hair'], 1, False)
        b.poly([along(p, r, -2, 2.4), along(p, r, 9, 2), along(p, r, 9, 6), along(p, r, 4, 11), along(p, r, -2, 8)], C['veil'])
        b.line(along(p, r, 4.2, -1.2), along(p, r, 8, -1.6), 1.4, '#181028'); b.dot(along(p, r, 6.4, .3), 1.1, '#f8f0a0'); b.line(along(p, r, -7, -5), along(p, r, 8, -5.6), 1.8, C['gold']); b.dot(along(p, r, 7, -6.4), 2, C['gem'])
        b.eye(p, r, 6, -.2, '#e0a020', C['hair'], 1.1); b.dot(along(p, r, -3, 5), 2, C['gold'])
        b.limb([along(p, r, -6, -9), along(p, r, -8, -13)], [3.6, 4], C['hair']); b.limb([along(p, r, -5.6, -8.6), along(p, r, -7, -9.4)], [3.4, 3.4], C['gold'])
    b.limb([J['sf'], J['ef'], J['hf']], [5, 4.2, 3.2], C['skin']); b.limb([mix(J['ef'], J['hf'], .64), mix(J['ef'], J['hf'], .84)], [4, 4], C['gold']); b.ball(J['hf'], 3.4, C['skin'])
    return J['hf']


def anchor(b, h, w, C):
    b.limb([along(h, w, -8), along(h, w, 30)], [2.2, 2.6], C['iron']); b.limb([along(h, w, 4, -9), along(h, w, 4, 9)], [1.8, 1.8], C['iron'])
    b.limb([along(h, w, 17, -17), along(h, w, 27, -12), along(h, w, 32, 0), along(h, w, 27, 12), along(h, w, 17, 17)], [2, 3, 3.6, 3, 2], C['iron'])
    for s in (-1, 1):
        b.poly([along(h, w, 11, s * 18), along(h, w, 21, s * 22), along(h, w, 21, s * 11)], C['iron'], 2)
    b.ball(along(h, w, -11), 3.6, C['iron']); b.dot(along(h, w, -11), 1.8, '#181420')


def brine(b, J, C, X):
    c, h, r, p = J['chest'], J['hip'], J['rot'], J['head']
    a = atan2(h[1] - c[1], h[0] - c[0])
    ribbon(b, X['tail'], 4, 4, C['hose'], 1)
    b.limb([J['sb'], J['eb'], J['hb']], [8, 7.4, 6], C['suit']); b.limb([mix(J['eb'], J['hb'], .75), J['hb']], [6.6, 5.8], C['glove'])
    b.limb([J['lb'], J['kb'], J['fb']], [10, 8.6, 7], C['suit']); foot(b, J, 'b', C['boot'], 6, 11)
    b.limb([(c[0] - 1, c[1] + 5), mix(c, h, .6), h], [14.6, 14, 12.4], C['suit'])
    b.limb([J['lf'], J['kf'], J['ff']], [10.8, 9.2, 7.4], C['suit']); b.limb([mix(J['kf'], J['ff'], .1), mix(J['kf'], J['ff'], .16)], [9.4, 9.4], C['glove']); foot(b, J, 'f', C['boot'], 6.4, 11)
    b.poly([along(c, a, 5, -12), along(c, a, 5, 0), along(c, a, 17, 0), along(c, a, 17, -12)], C['lead']); b.line(along(c, a, -4, -9), along(c, a, 6, -9), 2, C['glove']); b.line(along(c, a, -4, -2), along(c, a, 6, -2), 2, C['glove'])
    b.line(along(c, a, 11, -10), along(c, a, 11, -2), 1.4, '#98a0b8')
    b.limb([along(h, a, -3, -12), along(h, a, -3, 12)], [3.2, 3.2], C['glove'])
    for i in (-9, -2, 5):
        b.poly([along(h, a, -6, i - 2.6), along(h, a, -6, i + 2.6), along(h, a, 1, i + 2.6), along(h, a, 1, i - 2.6)], C['lead'])
    b.limb([along(p, r, -9, 12), along(p, r, 9, 12)], [4.4, 4.4], C['brass'])
    if 'turn' in X:
        FACES['brine'](b, p, r, C, X['turn'])
    else:
        b.ball(along(p, r, 0, -1), 12.4, C['brass']); b.limb([along(p, r, -3, -13), along(p, r, -3, -16)], [2.6, 2], C['brass'])
        b.dot(along(p, r, 6, -.6), 8, tones5(C['brass'])[0]); b.dot(along(p, r, 6.4, -.6), 6.6, C['glass']); b.dot(along(p, r, 7, .6), 4.6, C['skin']); b.dot(along(p, r, 8.4, -.6), 1, '#101018'); b.poly([along(p, r, 4, 2), along(p, r, 11, 2), along(p, r, 9, 5.4), along(p, r, 5, 5.4)], C['beard'], 1, False)
        b.line(along(p, r, 3, -4.6), along(p, r, 6, -6), 1.4, '#f0ffff'); b.line(along(p, r, 6.4, -7), along(p, r, 6.4, 6), 1.2, C['brass'])
        b.dot(along(p, r, -7, -2), 3.4, tones5(C['brass'])[0]); b.dot(along(p, r, -7, -2), 2.2, C['glass'])
        for x, y in ((-3, 8), (-9, 5), (-1, -9)):
            b.dot(along(p, r, x, y), 1, '#fff0b0')
    anchor(b, J['hf'], J['w'], C)
    b.limb([J['sf'], J['ef'], J['hf']], [9, 8, 6.4], C['suit']); b.limb([mix(J['ef'], J['hf'], .72), J['hf']], [7, 6.2], C['glove'])
    return along(J['hf'], J['w'], 32)


BODY = dict(ace=ace, ren=ren, oyuki=oyuki, tetsu=tetsu, volk=volk, shogun=shogun, zuri=zuri, coin=coin, duke=duke, corvo=corvo, safira=safira, brine=brine)
ANCHOR = {'ace': ('chest', -5, -5, 9), 'kage': ('chest', -5, -5, 10), 'ren': ('head', -9, -3, 8), 'oyuki': ('head', -6, 0, 8), 'tetsu': ('head', -8, 0, 2), 'volk': ('chest', -5, -4, 5), 'shogun': ('chest', -8, -2, 8), 'zuri': ('hip', -7, -3, 7), 'coin': ('hip', 0, 0, 2), 'duke': ('chest', -7, -3, 4), 'corvo': ('chest', -7, -2, 8), 'safira': ('head', -8, -12, 8), 'brine': ('head', -8, 4, 8)}
LINK = {'ace': 5, 'kage': 5.5, 'ren': 4, 'oyuki': 6, 'tetsu': 2, 'volk': 4, 'shogun': 7, 'zuri': 4.5, 'coin': 1, 'duke': 4.5, 'corvo': 6.4, 'safira': 5, 'brine': 5}


def corrupt(s, clock, amount=1.0):
    """Glitch: rows slip sideways, colour channels part company, blocks go missing."""
    rng = np.random.default_rng(clock // 4)
    px, al = pygame.surfarray.pixels3d(s), pygame.surfarray.pixels_alpha(s)
    h = px.shape[1]
    for _ in range(int(5 * amount)):
        y, n, d = int(rng.integers(10, h - 24)), int(rng.integers(3, 16)), int(rng.integers(-9, 10))
        px[:, y:y + n] = np.roll(px[:, y:y + n], d, 0)
        al[:, y:y + n] = np.roll(al[:, y:y + n], d, 0)
    px[..., 0] = np.roll(px[..., 0], 2, 0)
    y = clock * 3 % h
    px[:, y:y + 14] = 255 - px[:, y:y + 14]
    f = px.astype(np.int16)
    f[..., 1] = f[..., 1] * .55
    f[..., 2] = np.clip(f[..., 2] * .8 + 70, 0, 255)
    px[:] = np.where((al > 0)[..., None], f, 0).astype(np.uint8)


def draw_pose(p, form, cid=None, alt=False, k=1, tail=None, clock=0, turn=None):
    """Render a pose facing right, or towards the viewer if turn is given (-1 looks left, 1 right). Returns (surface, origin x, origin y, joints, weapon tip)."""
    C = {**LOOK[form], **(ALT[form] if alt else {})}
    J = skeleton(p, form, turn is not None)
    q, flat = k, form == 'kage'
    if tail is None:
        j, x, y, n = ANCHOR[form]
        o = along(J[j], J['rot'], x, y)
        tail = [(o[0] - i * LINK[form] * (.35 if form == 'oyuki' else .8), o[1] + i * LINK[form] * (.95 if form == 'oyuki' else .45) + sin(clock * .1 + i * .8) * i * .3) for i in range(n)]
    if flat:                                                 # one sprite, enlarged by whole pixels only
        z = max(1, round(k * 2))
        s, tip = ninja.draw(J, tail, alt, z, W, H, OX, OY, turn)
        k = z / 2
    else:
        s = pygame.Surface((int(W * q), int(H * q)), pygame.SRCALPHA)
        tip = BODY[form](Brush(s, OX * q, OY * q, q), J, C, dict(tail=tail) if turn is None else dict(tail=tail, turn=turn))
    if cid == 'glitch':
        corrupt(s, clock)
    return s, OX * k, OY * k, J, tip


class Body:
    """What a fighter looks like over time: eases between poses, carries cloth and weapon trails."""

    def __init__(self, f, alt=False):
        self.f, self.alt, self.form = f, alt, None
        self.shown, self.tail, self.trail, self.last, self.moved = f.d.stance, [], [], None, None

    def update(self, clock, frozen):
        f = self.f
        if frozen and self.last and self.form == f.form and f.move is self.moved:
            return
        p, k = pose_for(f, clock)
        if abs(self.shown[15]) > 180 and abs(p[15]) < 90:
            self.shown = self.shown[:15] + (0,)
        self.shown = mix(self.shown, p, k)
        J = skeleton(self.shown, f.form)
        j, x, y, n = ANCHOR[f.form]
        a = along(J[j], J['rot'], x, y)
        a = (f.x + a[0] * f.face, f.y + a[1])
        if self.form != f.form or not self.tail or abs(self.tail[0][0] - a[0]) > 60:
            self.tail = [[a[0] - f.face * i * 3, a[1] + i * 3, 0, 0] for i in range(n)]
        self.form, link = f.form, LINK[f.form]
        self.tail[0][:2] = a
        hair = f.form in ('oyuki', 'shogun')
        for i in range(1, n):
            q, o = self.tail[i], self.tail[i - 1]
            q[2] = q[2] * .82 - f.face * (.12 if hair else .5)
            q[3] = q[3] * .82 + (.9 if hair else .42) + sin(clock * .13 + i * .7) * (.1 if hair else .35)
            nx, ny = q[0] + q[2], min(-1, q[1] + q[3])
            d = max(.01, hypot(nx - o[0], ny - o[1]))
            nx, ny = o[0] + (nx - o[0]) / d * link, o[1] + (ny - o[1]) / d * link
            q[2], q[3] = (nx - q[0]) * .9, (ny - q[1]) * .9
            q[0], q[1] = nx, ny
        m = f.move
        self.moved = m
        if m and m.trail and m.su - 4 <= f.mt <= m.su + m.ac + 2:
            tip = J[m.trail] if m.trail in ('ff', 'hb') else self.tip(J)
            base = J['kf'] if m.trail == 'ff' else J['eb'] if m.trail == 'hb' else mix(J['hf'], tip, .35)
            self.trail.append(tuple((f.x + v[0] * f.face, f.y + v[1]) for v in (tip, base)))
            self.trail = self.trail[-6:]
        elif self.trail:
            self.trail.pop(0)

    def tip(self, J):
        n = {'ren': 46, 'kage': 28, 'tetsu': 34, 'shogun': 62, 'corvo': 42, 'brine': 30}.get(self.f.form)
        return along(J['hf'], J['w'], n) if n else J['hf']

    def sprite(self, clock):
        f = self.f
        tail = [((q[0] - f.x) * f.face, q[1] - f.y) for q in self.tail]
        s, ox, oy, J, _ = draw_pose(self.shown, f.form, f.cid, self.alt, 1, tail, clock)
        if f.face < 0:
            s = pygame.transform.flip(s, True, False)
            ox = s.get_width() - ox
        return s, ox, oy


@lru_cache(64)
def portrait(cid, size=56, alt=False, front=False):
    """Close-up of a face, drawn at that size rather than enlarged. front: the fighter's own angle instead of a profile."""
    if cid == 'kage':
        return ninja.portrait(size, alt, front)
    form = cid if cid != 'glitch' else 'ren'
    st = ROSTER[form].stance
    k = size / 34
    turn = None
    if form in ('duke', 'safira'):                           # hands down, or they hide the face
        st = st[:6] + (22, -46, 8, -44) + st[10:]
    if front:
        st, turn = FRONT[form]
        k *= .92
        turn = .6 if cid == 'glitch' else turn
        if form in ('ace', 'kage', 'oyuki', 'zuri', 'volk', 'corvo', 'safira', 'brine'):                # arms down, clear of the face
            st = st[:6] + (-17, -46, 17, -46) + st[10:]
    s, ox, oy, J, _ = draw_pose(st, form, cid, alt, k, clock=8, turn=turn)
    x, y = J['head']
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    out.blit(s, (size * (.5 if front else .46) - ox - x * k, size * (.52 if front else .46) - oy - y * k))
    return out
