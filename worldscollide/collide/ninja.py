"""Kage, the 8-bit sprite. Drawn on a grid of double-size pixels with the methods of hand-made pixel art:

- every material is a ramp of three colours, shifted in hue as well as brightness;
- light comes from the upper left, one pixel of highlight and up to two of shade, never a ring all round;
- forms inside the figure are parted by the dark tone of whatever lies behind; ink is kept for the outside;
- the head and eyes are placed pixel by pixel; limbs on the far side are a step darker.
"""
from functools import lru_cache
from math import atan2, cos, hypot, sin

import numpy as np
import pygame

from .pixel import rgb

INK = '#0c0a1c'
ROUND = ((1, 0), (-1, 0), (0, 1), (0, -1))
LOOK = {
    'suit': ('#1c1e50', '#30449c', '#5c88e0'), 'far': ('#14153a', '#222c6c', '#30449c'), 'cloth': ('#7c1838', '#d83440', '#f88858'), 'skin': ('#a85840', '#eca068', '#fcd8a0'),
    'wrap': ('#6870a0', '#b0b8d8', '#f0f4fc'), 'farwrap': ('#444a78', '#7078a4', '#98a0c8'), 'steel': ('#7888b0', '#c8d8f0', '#ffffff'), 'gold': ('#a06028', '#f0b848', '#fcf0a0'), 'wood': ('#38183c', '#642c50', '#985068'),
}
ALT = {'suit': ('#481028', '#94283c', '#d8605c'), 'far': ('#300c20', '#641c30', '#94283c'), 'cloth': ('#6c7098', '#d0d4e8', '#ffffff'), 'wrap': ('#3c3448', '#645c70', '#a098a8'), 'wood': ('#181c38', '#2c3860', '#50689c'), 'farwrap': ('#2c2438', '#443c50', '#645c70')}

SIDE = '''
...bbbbb...
..bbllbbb..
.nbllbbbbb.
RRRRRoooRRR
rrRRRRRRRRR
.nbssSSkkk.
.nbsSSSwkS.
.nbbssSSSS.
.nnbbbbbbbb
.nnbbllbbb.
..nnbbbbb..
...nnnbb...
'''
FACE = '''
...bbbbb...
..bbllbbn..
.bbllbbbbn.
RRRoooRRRRr
rRRRRRRRRrr
.nkkSSSkkn.
.nSwkSkwSn.
.nsSSSSSsn.
.nbbbbbbbn.
.nbbllbbnn.
..nbbbbnn..
...nnnnn...
'''


@lru_cache(300)
def turned(art, step):
    """(x, y, letter) for each pixel of a hand-placed drawing, turned by step / 24 radians round its middle."""
    rows = art.split()
    w, h, c, s = len(rows[0]), len(rows), cos(step / 24), sin(step / 24)
    r, out = max(w, h), []
    for x in range(-r, r + 1):
        for y in range(-r, r + 1):
            u, v = round(x * c + y * s + (w - 1) / 2), round(y * c - x * s + (h - 1) / 2)
            if 0 <= u < w and 0 <= v < h and rows[v][u] != '.':
                out.append((x, y, rows[v][u]))
    return out


class Pix:
    """A small canvas built up part by part; each part is shaded from its own silhouette."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px, self.on = np.zeros((w, h, 3), np.uint8), np.zeros((w, h), bool)
        self.dark = np.zeros((w, h, 3), np.uint8)            # the line colour to use if something passes in front
        self.m, self.box = pygame.Surface((w, h), 0, 32), []
        self.x, self.y = np.arange(w)[:, None], np.arange(h)[None, :]

    def limb(self, pts, radii):
        for (a, b), (ra, rb) in zip(zip(pts, pts[1:]), zip(radii, radii[1:])):
            d = max(.01, hypot(b[0] - a[0], b[1] - a[1]))
            nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
            self.poly([(a[0] + nx * ra, a[1] + ny * ra), (b[0] + nx * rb, b[1] + ny * rb), (b[0] - nx * rb, b[1] - ny * rb), (a[0] - nx * ra, a[1] - ny * ra)])
            for p, r in ((a, ra), (b, rb)):
                self.box.append(pygame.draw.circle(self.m, 1, p, r))

    def poly(self, pts):
        self.box.append(pygame.draw.polygon(self.m, 1, pts))

    def line(self, a, b, w=1):
        self.box.append(pygame.draw.line(self.m, 1, a, b, w))

    def take(self):
        """What was drawn on the mask, as (area, true or false per pixel) with a margin of 3 all round; the mask is wiped."""
        q = self.box[0].unionall(self.box[1:]).inflate(8, 8)
        self.box = []
        x0, y0, x1, y1 = max(0, q.x), max(0, q.y), min(self.w, q.right), min(self.h, q.bottom)
        if x1 - x0 < 1 or y1 - y0 < 1:
            return (slice(0, 0), slice(0, 0)), np.zeros((0, 0), bool)
        area = slice(x0, x1), slice(y0, y1)
        m = np.zeros((x1 - x0 + 6, y1 - y0 + 6), bool)
        m[3:-3, 3:-3] = pygame.surfarray.pixels2d(self.m)[area] != 0
        self.m.fill(0, (x0, y0, x1 - x0, y1 - y0))
        return area, m

    def paint(self, ramp, shade=2, line=True, stripes=None):
        """Lay down what was drawn on the mask. stripes: (from, to, period) paints bandage turns across that direction."""
        area, wide = self.take()
        if not wide.size:
            return
        w, h = wide.shape
        at = lambda m, dx, dy: m[3 - dx:w - 3 - dx, 3 - dy:h - 3 - dy]                                 # the mask moved by (dx, dy)
        near = sum(at(wide, *d).astype(np.int8) for d in ROUND)
        m = at(wide, 0, 0) & (near > 1)                      # no stray pixels
        wide[:] = False
        wide[3:-3, 3:-3] = m
        px, on, dark = self.px[area], self.on[area], self.dark[area]
        lo, mid, hi = (np.array(rgb(c), np.uint8) for c in ramp)
        if line:                                             # part it from what lies behind
            ring = (at(wide, 1, 0) | at(wide, -1, 0) | at(wide, 0, 1) | at(wide, 0, -1)) & ~m & on
            px[ring] = dark[ring]
        px[m] = mid
        px[m & ~(at(wide, 1, 1) & at(wide, 0, 1)) & at(wide, -1, -1)] = hi
        px[m & ~(at(wide, -1, -1) & at(wide, -(shade > 1), -shade))] = lo
        if stripes:
            a, b, k = stripes
            d = max(.01, hypot(b[0] - a[0], b[1] - a[1]))
            t = ((self.x[area[0]] - a[0]) * (b[0] - a[0]) + (self.y[:, area[1]] - a[1]) * (b[1] - a[1])) / d
            px[m & (np.floor(t) % k == 0)] = lo
        on |= m
        dark[m] = lo * .72
        return area, m

    def dot(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y], self.on[x, y] = rgb(c), True

    def stamp(self, art, C, at, rot=0):
        """Pixels placed by hand, turned to the nearest pixel."""
        key = dict(n=C['suit'][0], b=C['suit'][1], l=C['suit'][2], r=C['cloth'][0], R=C['cloth'][1], o=C['cloth'][2], s=C['skin'][0], S=C['skin'][1], k=INK, w='#ffffff')
        cells = [(int(at[0]) + x, int(at[1]) + y, k) for x, y, k in turned(art, round(rot * 24)) if 0 < int(at[0]) + x < self.w - 1 and 0 < int(at[1]) + y < self.h - 1]
        for x, y, _ in cells:
            for i, j in ROUND:
                if self.on[x + i, y + j]:
                    self.px[x + i, y + j] = self.dark[x + i, y + j]
        for x, y, k in cells:
            self.px[x, y], self.on[x, y], self.dark[x, y] = rgb(key[k]), True, rgb(C['suit'][0])

    def done(self, z):
        """Ink the outside and enlarge."""
        on = self.on
        full = np.zeros((self.w + 2, self.h + 2), bool)
        full[1:-1, 1:-1] = on
        edge = (full[2:, 1:-1] | full[:-2, 1:-1] | full[1:-1, 2:] | full[1:-1, :-2]) & ~on
        self.px[edge] = rgb(INK)
        s = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        pygame.surfarray.pixels3d(s)[:] = self.px
        pygame.surfarray.pixels_alpha(s)[:] = (on | edge) * 255
        return pygame.transform.scale(s, (self.w * z, self.h * z)) if z != 1 else s


def mix(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def ribbon(g, pts, w0, w1):
    n = len(pts)
    top, bot = [], []
    for i, p in enumerate(pts):
        q, o = pts[min(i + 1, n - 1)], pts[max(i - 1, 0)]
        d = max(.01, hypot(q[0] - o[0], q[1] - o[1]))
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        top.append((p[0] - (q[1] - o[1]) / d * w, p[1] + (q[0] - o[0]) / d * w)); bot.append((p[0] + (q[1] - o[1]) / d * w, p[1] - (q[0] - o[0]) / d * w))
    g.poly(top + [mix(pts[-1], pts[-2], .9)] + bot[::-1])    # the end is cut like a swallow's tail


def draw(J, tail, alt, z, w, h, ox, oy, turn=None):
    """The whole figure. J: joints in fighter space. z: screen pixels per sprite pixel."""
    C = {**LOOK, **(ALT if alt else {})}
    g = Pix(w // 2, h // 2)
    P = {k: ((ox + v[0]) / 2, (oy + v[1]) / 2) for k, v in J.items() if isinstance(v, tuple)}
    rot, front = J['rot'], turn is not None
    c, hip, head = P['chest'], P['hip'], P['head']
    a = atan2(hip[1] - c[1], hip[0] - c[0])
    al = lambda p, d, x, y=0: (p[0] + cos(d) * x - sin(d) * y, p[1] + sin(d) * x + cos(d) * y)
    tail = [((ox + x) / 2, (oy + y) / 2) for x, y in tail]
    if len(tail) > 2:
        ribbon(g, tail, 2.6, 4.6); g.paint(C['cloth'])
    g.limb([al(c, a, -5, 5.5), al(hip, a, 1, -1)], [1.2, 1.2]); g.paint(C['wood'], 1)                     # sheath across the back
    g.dot(*al(c, a, -6, 6), C['gold'][1])

    def arm(s, suit, wrap):
        sh, e, hd = P['s' + s], P['e' + s], P['h' + s]
        g.limb([sh, mix(sh, e, .55), e], [2.7, 2.6, 2.2]); g.paint(C[suit])
        g.limb([mix(e, hd, .12), mix(e, hd, .82)], [1.9, 1.7]); g.paint(C[wrap], 1, True, (e, hd, 3))
        g.limb([hd, al(hd, atan2(hd[1] - e[1], hd[0] - e[0]), .5)], [1.7, 1.6]); g.paint(C['skin'], 1)

    def leg(s, suit, wrap):
        l, k, f = P['l' + s], P['k' + s], P['f' + s]
        g.limb([mix(k, f, .15), mix(k, f, .95)], [2.2, 1.7]); g.paint(C[wrap], 1, True, (k, f, 3))
        d = atan2(f[1] - k[1], f[0] - k[0]) - 1.5708
        d = d if abs(d) > .75 else d * .3
        if front:
            i = -1 if s == 'f' else 1
            toe, heel = (f[0] + i * 1.6, f[1] + 1), (f[0] - i * .6, f[1] + .4)
        else:
            toe, heel = al(f, d, 4, .9), al(f, d, -1, .3)
        g.limb([heel, toe], [1.9, 1.4]); g.paint(C['far' if suit == 'far' else 'suit'], 1)
        g.limb([l, mix(l, k, .55), k], [3.2, 3.7, 2.9]); g.paint(C[suit])                                  # baggy trousers gathered at the knee
    leg('b', 'far', 'farwrap'); arm('b', 'far', 'farwrap')
    if front:
        leg('f', 'suit', 'wrap')
    g.limb([(c[0], c[1] + 1), mix(c, hip, .55), hip], [4.6, 3.7, 3.4]); g.paint(C['suit'])
    lap = C['suit'][0]
    for i in range(7):                                       # crossed collar
        g.dot(*al(c, a, i - 1, (3.4 - i * .8) if front else (1.6 - i * .75)), lap)
        if front and i < 3: g.dot(*al(c, a, i - 1, -3 + i * .9), lap)
    if not front:
        leg('f', 'suit', 'wrap')
    g.limb([al(hip, a, -1.8, -3), al(hip, a, -1.8, 3)], [1.3, 1.3]); g.paint(C['cloth'], 1)               # sash with a hanging end
    k = al(hip, a, -1.6, -2.6 if not front else 2.4)
    g.limb([k, (k[0] - .8, k[1] + 3), (k[0] - .2 - 1.6 * sin(rot), k[1] + 6)], [1.1, 1.1, .9]); g.paint(C['cloth'], 1)
    n = mix(c, head, .32)
    g.limb([al(n, rot, -2.6, .6), al(n, rot, 2.8, .3)], [1.9, 1.7]); g.paint(C['cloth'], 1)               # scarf round the neck
    if not front:                                            # the knot of the headband
        o = al(head, rot, -5, -1.2)
        g.limb([o, al(o, rot, -3, .4), al(o, rot, -5.4, 2.4)], [1, .9, .8]); g.paint(C['cloth'], 1)
    g.stamp(FACE if front else SIDE, C, (head[0] + (.5 if not front else 0), head[1] - .5), rot)
    hd, wa = P['hf'], J['w']                                  # sword: hilt, guard, two-tone blade
    for x in range(-3, 0): g.dot(*al(hd, wa, x), C['wood'][1])
    tip, base, side = al(hd, wa, 14.5), al(hd, wa, 3), -1 if cos(wa) >= 0 else 1
    g.line(base, tip, 2)
    blade = g.paint((C['steel'][1],) * 3, 1)
    g.line(al(base, wa, 0, side * .6), al(tip, wa, -1, side * .6))
    area, m = g.take()
    if blade and m.size:                                     # the lit edge, only where there is blade
        lit = np.zeros_like(g.on); lit[area] = m[3:-3, 3:-3]
        g.px[blade[0]][lit[blade[0]] & blade[1]] = rgb('#ffffff')
    arm('f', 'suit', 'wrap')
    for y in (-1.5, -.5, .5, 1.5): g.dot(*al(hd, wa, 2.6, y), C['gold'][1])
    return g.done(z), al(hd, wa, 14)


EYE = {'side': '''
kkkkkk...
..kkkkkkk
SSSwwikwS
sSSwwikwS
''', 'front': '''
kkkk.......kkkk
.kkkkk...kkkkk.
SwwikwSSSwkiwwS
.SwikwSSSwkiwS.
'''}


@lru_cache(8)
def bust(alt, front):
    """Head and shoulders at 40 x 40, for faces shown large."""
    C = {**LOOK, **(ALT if alt else {})}
    g = Pix(44, 44)
    p = lambda *v: g.poly([(v[i] + 2, v[i + 1] + 2) for i in range(0, len(v), 2)])
    if not front:
        p(0, 20, 9, 11, 12, 14, 7, 22, 4, 21); g.paint(C['cloth'], 1); p(1, 27, 4, 21, 10, 13, 13, 15, 9, 24, 5, 26); g.paint(C['cloth'], 1)
    g.limb([(35, 42), (26, 31)] if front else [(4, 44), (12, 32)], [1.8, 1.8]); g.paint(C['wood'], 1)
    p(-2, 42, 1, 35, 9, 31, 31, 31, 38, 35, 42, 42); g.paint(C['suit'], 3)
    for i in range(9):
        g.dot(13 + i + 2 * front, 34 + i, C['suit'][0]); g.dot(14 + i + 2 * front, 34 + i, C['suit'][2])
        if i < 6: g.dot(33 - i, 34 + i, C['suit'][0])
    p(9, 30, 13, 26, 28, 26, 32, 30, 29, 35, 20, 37, 12, 35); g.paint(C['cloth'], 2)                     # scarf
    for x, y, n in ((14, 34, 7), (22, 37, 6), (26, 32, 5)):
        for i in range(n): g.dot(x + i, y - i // 3, C['cloth'][0])
    if front:
        p(20, 3, 27, 5, 31, 11, 32, 19, 30, 26, 24, 30, 16, 30, 10, 26, 8, 19, 9, 11, 13, 5)
    else:
        p(18, 3, 26, 4, 31, 9, 33, 16, 33, 20, 35, 22, 33, 26, 29, 29, 19, 30, 12, 26, 9, 19, 9, 11, 12, 6)
    g.paint(C['suit'], 3)
    if front:
        p(11, 15, 29, 15, 29, 21, 26, 22, 14, 22, 11, 21)
    else:
        p(19, 15, 33, 15, 33, 21, 30, 22, 21, 22, 18, 19)
    g.paint((C['skin'][0], C['skin'][1], C['skin'][1]), 1)
    eye = EYE['front' if front else 'side'].split()
    for j, row in enumerate(eye):
        for i, k in enumerate(row):
            if k in 'kwi': g.dot((15 if front else 25) + i, 18 + j, {'k': INK, 'w': '#ffffff', 'i': '#3878d0'}[k])
    if front:                                                # headband with a steel plate
        p(8, 10, 32, 10, 32, 15, 8, 15)
    else:
        p(9, 10, 32, 9, 33, 14, 9, 15)
    g.paint(C['cloth'], 1)
    p(*((14, 10, 26, 10, 26, 15, 14, 15) if front else (22, 9, 32, 9, 32, 14, 22, 14))); g.paint(C['steel'], 1)
    for x in ((17, 27) if front else (25, 33)): g.dot(x, 14, C['steel'][0])
    for x, y, n, s in ((15, 28, 9, -1), (17, 30, 7, -1)) if not front else ((14, 27, 7, 1), (27, 29, 5, -1)):   # folds in the mask
        for i in range(n): g.dot(x + i, y + s * (i // 3), C['suit'][0]); g.dot(x + i, y + 1 + s * (i // 3), C['suit'][2] if i % 4 else C['suit'][1])
    s = g.done(1)
    return s.subsurface((2, 2, 40, 40)).copy()


def portrait(size, alt, front):
    z = max(1, round(size / 37))
    b = bust(alt, front)
    n = -(-size // z)
    cut = b.subsurface((20 - min(40, n) // 2, 1 if n < 40 else 0, min(40, n), min(39, n) if n < 40 else 40))
    if size < 30:
        return pygame.transform.scale(b.subsurface((7, 3, 30, 30)), (size, size))
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    big = pygame.transform.scale(cut, (cut.get_width() * z, cut.get_height() * z))
    out.blit(big, ((size - big.get_width()) // 2, size - big.get_height()))
    return out
