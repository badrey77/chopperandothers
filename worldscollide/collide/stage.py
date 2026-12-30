"""The arenas: painted parallax layers over a perspective floor, recalculated every row like a console's rotating-background mode."""
from functools import lru_cache
from math import pi, sin

import numpy as np
import pygame

from .guest import chopper
from .light import enrich, ripple, shine, wet
from .pixel import Pen, bayer, finish, gradient, quant, rgb, text

SW, SH, FLOOR, HORIZON, VANISH = 480, 270, 244, 200, 150
TEX = 256
NAMES = {'deck': 'Carrier Deck, dusk', 'bamboo': 'Bamboo Temple, 8-bit night', 'castle': 'Castle Roof, sunset', 'lake': 'Frozen Lake, aurora', 'forge': 'The Forge, midnight', 'base': 'Desert Missile Base, noon', 'keep': 'The Shogun\'s Hall, storm', 'beach': 'Festival Beach, afternoon', 'hall': 'Coin-Op\'s Corner, 1991', 'gym': 'Title Night, round one', 'town': 'Quarantine Street, fog', 'dunes': 'The Moonlit Palace', 'reef': 'Forty Fathoms Down', 'void': 'Where the worlds collide'}
MUSIC = {'deck': (45, 'heroic', .118), 'bamboo': (50, 'insen', .108), 'castle': (50, 'hira', .125), 'lake': (52, 'aeolian', .135), 'forge': (40, 'phrygian', .12), 'void': (41, 'chaos', .105),
         'base': (43, 'march', .118), 'keep': (38, 'court', .13), 'beach': (48, 'samba', .108), 'hall': (45, 'bit', .1),
         'gym': (43, 'heroic', .104), 'town': (40, 'aeolian', .15), 'dunes': (45, 'phrygian', .112), 'reef': (41, 'hira', .14)}

_ROWS = np.arange(HORIZON, SH)
_S = (_ROWS - VANISH) / (FLOOR - VANISH)
_U = (np.arange(SW)[:, None] - SW / 2) / _S[None, :]
_ROW = np.arange(SH - HORIZON)[None, :]
_V = (520 / _S).astype(int) % TEX


def layer(f):
    s = pygame.Surface((round(SW + 280 * f) + 8, SH), pygame.SRCALPHA)
    return s, Pen(s, 16, 0, 0, 1)


def noise_tex(base, spread, seed, blocks=1):
    r = np.random.default_rng(seed)
    n = r.integers(-spread, spread + 1, (TEX * 2 // blocks, TEX // blocks)).repeat(blocks, 0).repeat(blocks, 1)
    return np.clip(np.array(rgb(base))[None, None] + n[..., None], 0, 255).astype(np.float32)


class Stage:
    def __init__(self, name):
        self.name, self.layers, self.t = name, [], 0
        rng = np.random.default_rng(7)
        self.motes = np.stack([rng.uniform(0, SW, 60), rng.uniform(0, SH, 60), rng.uniform(.4, 1.2, 60), rng.uniform(0, 6, 60)], 1)
        self.mirror = 0
        getattr(self, name)()
        if name not in ('void', 'bamboo'):                   # the 8-bit stage stays as it was painted
            far = tuple(self.sky.get_at((240, 196)))[:3]
            for i, (s, f) in enumerate(self.layers):
                enrich(s, i + 3, far if f < .4 else None, .55 if f < .4 else 0)
        self.front = self.frame_layer() if name != 'void' else None
        self.crowd = []
        self.strip = None
        if name == 'reef': self.shaft = pygame.Surface((90, 200))
        if name == 'town':
            x, y = np.arange(480)[:, None], np.arange(44)[None, :]
            a = np.clip(1 - np.abs(y - 22 - 6 * np.sin(x * 2 * pi / 240)) / 20, 0, 1) * (.6 + .4 * np.sin(x * 2 * pi / 160 + 1))
            self.fog = pygame.Surface((480, 44), pygame.SRCALPHA); self.fog.fill('#a8c098')
            pygame.surfarray.pixels_alpha(self.fog)[:] = (np.floor(a * 6 + bayer(480, 44)) / 6 * 92).astype(np.uint8)

    # ---- painting ----
    def deck(self):
        self.sky = gradient(SW, SH, [(0, '#30285c'), (.3, '#8c3c6c'), (.55, '#f07850'), (.72, '#f8d078'), (1, '#f8e8b0')], 22, 16)
        pygame.draw.circle(self.sky, quant('#fff0b8', 16), (330, 148), 30)
        s, p = layer(.15)
        for x, y, w in ((40, 60, 90), (230, 84, 120), (410, 50, 80), (150, 112, 70)):
            for i in range(4):
                p.rect(x + i * 9, y + i * 3, w - i * 16, 3, '#f8a870' if i % 2 else '#c86070')
        self.layers.append((s, .15))
        s, p = layer(.3)
        p.rect(0, 160, 700, 60, '#40507c')
        rng = np.random.default_rng(3)
        for _ in range(170):
            x, y = rng.integers(0, 560), rng.integers(161, 200)
            p.rect(x, y, int(rng.integers(4, 18)), 1, '#f8c080' if abs(x - 340) < 50 else '#6c78a0')
        p.poly((60, 160, 70, 152, 100, 152, 104, 144, 118, 144, 120, 152, 150, 152, 144, 160), '#302c50'); p.rect(108, 134, 3, 10, '#302c50')
        self.layers.append((s, .3))
        s, p = layer(.5)
        p.rect(0, 190, 800, 14, '#485064'); p.rect(0, 190, 800, 2, '#8c98ac')
        for x in range(10, 640, 46):
            p.rect(x, 178, 2, 13, '#383c50')
        p.line(0, 181, 640, 181, 1, '#606880'); p.line(0, 186, 640, 186, 1, '#606880')
        p.poly((450, 190, 456, 96, 540, 96, 552, 190), '#5c6478'); p.poly((450, 190, 456, 96, 468, 96, 464, 190), '#7c869c')      # island tower
        p.rect(446, 106, 104, 14, '#30384c')
        for x in range(452, 546, 13):
            p.rect(x, 109, 9, 7, '#f8d890')
        p.rect(490, 50, 5, 46, '#4c5468'); p.rect(470, 62, 46, 3, '#4c5468'); p.circ(492, 50, 8, '#8c98ac'); p.rect(470, 128, 60, 2, '#404860')
        for x, y in ((472, 140), (500, 140), (472, 160), (500, 160)):
            p.circ(x, y, 4, '#303848'); p.circ(x, y, 2.4, '#f8c870')
        big = pygame.Surface((400, 200), pygame.SRCALPHA)
        chopper(Pen(big, 16, 200, 130, .95), 'blackhawk', 0)
        art, _ = finish(big, 16)
        s.blit(art, (108, 190 - art.get_height() + 3))
        for x, c in ((290, '#d82848'), (306, '#d82848'), (298, '#e84858')):
            p.rect(x, 176 if x != 298 else 163, 14, 14, c); p.rect(x, 180 if x != 298 else 167, 14, 2, '#f8d0b0')
        self.layers.append((s, .5))
        t = noise_tex('#58606c', 5, 1, 2)
        t[::64] *= .7
        t[:, ::64] *= .72
        t[120:136] = np.array(rgb('#e8b830')); t[376:392] = np.array(rgb('#e8e8e8'))
        self.tex, self.mote = t, ('#f8d8a0', .5, -.1, 1)

    def bamboo(self):
        """Painted at half size in console colours, then doubled: a stage from the older world."""
        s = pygame.Surface((SW // 2, SH // 2)); s.fill('#000000')
        rng = np.random.default_rng(5)
        for y, c in ((0, '#000000'), (48, '#0000bc'), (80, '#0058f8')):
            s.fill(c, (0, y, SW // 2, 140))
        for y in range(40, 48, 2): s.fill('#0000bc', (0, y, SW // 2, 1))
        for y in range(70, 80, 2): s.fill('#0058f8', (0, y, SW // 2, 1))
        for _ in range(60):
            s.set_at((int(rng.integers(0, 240)), int(rng.integers(0, 60))), '#fcfcfc' if rng.random() < .5 else '#7c7c7c')
        pygame.draw.circle(s, '#f8d878', (168, 34), 17); pygame.draw.circle(s, '#fcfcfc', (166, 32), 14)
        for x, y in ((160, 28), (171, 36), (164, 38)): pygame.draw.circle(s, '#d8d8d8', (x, y), 3)
        self.sky = pygame.transform.scale(s, (SW, SH))

        def small(f, fn):
            big, _ = layer(f)
            q = pygame.Surface((big.get_width() // 2, SH // 2), pygame.SRCALPHA)
            fn(q)
            self.layers.append((pygame.transform.scale(q, (q.get_width() * 2, SH)), f))

        def temple(q):
            for x, h in ((0, 22), (30, 30), (70, 20), (190, 26), (230, 34), (270, 20)):
                pygame.draw.polygon(q, '#004058', [(x - 30, 102), (x + 12, 102 - h), (x + 60, 102)])
            for i in range(3):
                y, w = 88 - i * 22, 30 - i * 6
                q.fill('#a81000', (110 - w + 6, y - 8, w * 2 - 12, 20)); q.fill('#f8b800', (110 - 4, y - 5, 8, 8)); q.fill('#000000', (110 - 1, y - 5, 1, 8))
                pygame.draw.polygon(q, '#000000', [(110 - w - 8, y - 5), (110 - w + 8, y - 15), (110 + w - 8, y - 15), (110 + w + 8, y - 5)])
                pygame.draw.polygon(q, '#7c7c7c', [(110 - w - 3, y - 7), (110 - w + 9, y - 14), (110 + w - 9, y - 14), (110 + w + 3, y - 7)])
            q.fill('#f8b800', (109, 18, 2, 12))

        def grove(q):
            r = np.random.default_rng(2)
            for x in list(range(4, 70, 13)) + list(range(150, 330, 12)):
                x += int(r.integers(-3, 4)); c = ('#00a800', '#005800', '#007800')[int(r.integers(0, 3))]
                q.fill(c, (x, 0, 5, 102)); q.fill('#b8f818' if c == '#00a800' else c, (x + 1, 0, 1, 102))
                for y in range(int(r.integers(0, 14)), 102, 17):
                    q.fill('#000000', (x, y, 5, 1))
                    if r.random() < .5:
                        d = 1 if r.random() < .5 else -1
                        pygame.draw.polygon(q, '#58d854', [(x + 2, y), (x + 2 + d * 11, y + 3), (x + 2 + d * 5, y + 5)])
            for x in (90, 140):
                q.fill('#7c7c7c', (x - 3, 84, 7, 18)); q.fill('#bcbcbc', (x - 7, 80, 15, 4)); q.fill('#f8b800', (x - 4, 72, 9, 8)); q.fill('#bcbcbc', (x - 8, 69, 17, 3)); q.fill('#fcfcfc', (x - 1, 74, 3, 5))
        small(.25, temple); small(.5, grove)
        t = np.zeros((TEX * 2, TEX, 3), np.float32) + np.array(rgb('#503000'))
        t[:] = np.array(rgb('#ac7c00')); t[:, ::32] = 0; t[:, 1::32] = 0
        for i in range(8):
            t[(i * 64 + (32 if i % 2 else 0)) % 512, :] = 0
        t[:, 32:64] = np.where(t[:, 32:64] > 0, np.array(rgb('#881400'), np.float32), 0)
        self.tex, self.mote, self.retro = t, ('#b8f818', .3, .25, 2), True

    retro = False

    def castle(self):
        self.sky = gradient(SW, SH, [(0, '#502858'), (.35, '#c84850'), (.6, '#f89048'), (.8, '#f8d880')], 20, 16)
        pygame.draw.circle(self.sky, quant('#f8e8a8', 16), (140, 130), 44); pygame.draw.circle(self.sky, quant('#fff8d8', 16), (140, 130), 36)
        s, p = layer(.18)
        rng = np.random.default_rng(4)
        for base, c, a in ((176, '#a84860', 40), (194, '#783850', 26)):
            pts = [0, 270]
            for x in range(0, 581, 12):
                pts += [x, base - a * abs(sin(x * .013 + base)) - int(rng.integers(0, 7))]
            p.poly((*pts, 580, 270), c)
        self.layers.append((s, .18))
        s, p = layer(.42)

        def tier(x, y, w, h):
            p.rect(x - w / 2, y - h, w, h, '#f0dcc0'); p.rect(x - w / 2, y - h, w, 4, '#b89080')
            for i in np.arange(x - w / 2 + 7, x + w / 2 - 8, 15):
                p.rect(i, y - h + 9, 8, 9, '#40283c'); p.rect(i + 3, y - h + 9, 1, 9, '#c8a078')
            p.poly((x - w / 2 - 18, y - h + 4, x - w / 2 + 6, y - h - 15, x + w / 2 - 6, y - h - 15, x + w / 2 + 18, y - h + 4, x + w / 2 + 12, y - h - 1, x - w / 2 - 12, y - h - 1), '#38405c')
            for i in np.arange(x - w / 2, x + w / 2, 6):
                p.line(i, y - h - 2, x + (i - x) * .86, y - h - 14, 1, '#58648c')
        for i, (w, h) in enumerate(((150, 40), (116, 38), (82, 36), (50, 32))):
            tier(400, 206 - i * 38, w, h)
        p.poly((370, 46, 400, 28, 430, 46), '#38405c'); p.rect(392, 22, 3, 8, '#f0c040'); p.rect(405, 22, 3, 8, '#f0c040')
        for x, y, r in ((60, 176, 34), (30, 192, 30), (96, 190, 28), (560, 184, 36)):
            p.circ(x, y, r, '#b84878'); p.circ(x - 5, y - 7, r * .75, '#e878a0'); p.circ(x - 9, y - 12, r * .4, '#f8b0c8')
        self.layers.append((s, .42))
        s, p = layer(.5)
        p.rect(0, 188, 800, 14, '#282c48'); p.rect(0, 186, 800, 4, '#505c84')
        for x in range(0, 640, 14):
            p.circ(x, 194, 5, '#38405c'); p.circ(x, 194, 2.5, '#6874a0')
        for x in (30, 590):
            p.rect(x - 1, 130, 3, 58, '#402030'); p.poly((x + 2, 132, x + 24, 134, x + 22, 176, x + 2, 178), '#b02838'); p.circ(x + 12, 152, 7, '#f0dcc0'); p.circ(x + 12, 152, 4, '#b02838')
        self.layers.append((s, .5))
        t = noise_tex('#4c5678', 6, 2, 2)
        x = np.arange(TEX * 2) % 32
        t *= (.72 + .42 * np.sin(x / 32 * pi))[:, None, None]
        t[:, ::32] *= .5
        self.tex, self.mote = t, ('#f8a8c0', .9, .7, 2)

    def lake(self):
        self.sky = gradient(SW, SH, [(0, '#080c30'), (.4, '#143860'), (.7, '#3080a0'), (1, '#a8d8e0')], 24, 16)
        rng = np.random.default_rng(6)
        for _ in range(80):
            self.sky.set_at((int(rng.integers(0, SW)), int(rng.integers(0, 120))), '#c8e0f8')
        s, p = layer(.2)
        for base, c, l, n in ((190, '#406890', '#a8d0e8', 7), (204, '#284c70', '#7cb0d0', 9)):
            for i in range(n):
                x, h = i * 86 - 10 + base % 40, 50 + (i * 37) % 46 - (base - 190) * 2
                p.poly((x - 66, base, x, base - h, x + 70, base), c)
                p.poly((x, base - h, x - 24, base - h * .62, x - 12, base - h * .68, x - 4, base - h * .5, x + 8, base - h * .66, x + 25, base - h * .63), '#f0f8f8' if base < 200 else l)
        self.layers.append((s, .2))
        s, p = layer(.5)
        p.rect(0, 188, 800, 20, '#c8e0f0'); p.rect(0, 188, 800, 3, '#f8f8f8')
        for x, h in ((20, 74), (52, 56), (84, 40), (500, 48), (536, 80), (572, 60), (606, 78)):
            for i in range(4):
                w, y = (4 - i) * h * .1 + 5, 190 - i * h * .2
                p.poly((x - w, y, x, y - h * .42, x + w, y), '#184848'); p.poly((x - w * .8, y - 4, x, y - h * .42, x + w * .2, y - h * .2), '#e0f0f8')
        for x in (232, 330):                                                # torii
            p.rect(x, 92, 9, 100, '#b82840'); p.rect(x, 92, 3, 100, '#e85860'); p.rect(x - 2, 184, 13, 8, '#302838')
        p.poly((206, 82, 366, 82, 374, 72, 198, 72), '#b82840'); p.poly((196, 72, 376, 72, 382, 64, 190, 64), '#302838'); p.poly((196, 64, 376, 64, 370, 60, 202, 60), '#f0f8f8'); p.rect(218, 100, 138, 8, '#b82840'); p.rect(279, 82, 16, 18, '#302838'); p.rect(281, 84, 12, 14, '#e8c860')
        self.layers.append((s, .5))
        t = noise_tex('#88b8d4', 5, 3, 2)
        r = np.random.default_rng(9)
        for _ in range(26):                                                  # cracks
            x, y = r.integers(0, TEX * 2), r.integers(0, TEX)
            for _ in range(60):
                x, y = (x + r.integers(-1, 3)) % (TEX * 2), (y + r.integers(-1, 2)) % TEX
                t[x, y] = (232, 246, 250)
        self.tex, self.mote, self.mirror = t, ('#f8f8f8', .3, .9, 2), 90

    def forge(self):
        self.sky = gradient(SW, SH, [(0, '#140c18'), (.5, '#38181c'), (.8, '#782c1c'), (1, '#c85020')], 18, 16)
        s, p = layer(.25)
        for x in range(-10, 600, 74):
            p.rect(x, 0, 16, 210, '#2c1820'); p.rect(x, 0, 4, 210, '#50282c')
            for y in range(14, 200, 26):
                p.circ(x + 8, y, 2, '#6c3830')
        p.rect(0, 40, 600, 10, '#381c24'); p.rect(0, 40, 600, 2, '#683430')
        for x in (120, 290, 470):
            for y in range(50, 100, 7):
                p.ell(x, y, 2.4, 4, '#503038')
            p.poly((x - 18, 100, x + 18, 100, x + 13, 126, x - 13, 126), '#483038'); p.rect(x - 18, 100, 36, 4, '#f8a030'); p.rect(x - 14, 100, 28, 2, '#f8e070')
        self.layers.append((s, .25))
        s, p = layer(.5)
        p.rect(0, 184, 800, 20, '#30202c'); p.rect(0, 184, 800, 3, '#805048')
        for x in (90, 520):
            p.poly((x - 62, 190, x - 52, 88, x - 26, 62, x + 26, 62, x + 52, 88, x + 62, 190), '#54343c'); p.poly((x - 62, 190, x - 52, 88, x - 26, 62, x - 18, 62, x - 40, 92, x - 46, 190), '#7c4c4c')
            p.rect(x - 14, 0, 28, 62, '#402830'); p.rect(x - 14, 0, 6, 62, '#684048')
            for y in range(76, 188, 14):
                p.line(x - 50, y, x + 50, y, 1, '#382028')
            p.ell(x, 150, 32, 32, '#281418'); p.rect(x - 32, 150, 64, 40, '#281418'); p.ell(x, 156, 26, 26, '#e84818'); p.rect(x - 26, 156, 52, 34, '#e84818'); p.ell(x, 168, 19, 20, '#f89028'); p.ell(x, 178, 12, 14, '#f8e070')
            for i in range(-24, 28, 8):
                p.rect(x + i, 140, 2, 50, '#38181c')
        p.poly((270, 190, 276, 176, 262, 166, 246, 160, 246, 154, 330, 154, 330, 162, 312, 168, 306, 176, 314, 190), '#606880'); p.rect(246, 154, 84, 3, '#a8b4cc')
        p.line(270, 152, 316, 152, 3, '#f8b040'); p.rect(350, 150, 3, 38, '#906040'); p.rect(342, 146, 19, 9, '#8890a4')
        self.layers.append((s, .5))
        t = noise_tex('#4c3c44', 8, 4, 4)
        t[::64] *= .45; t[:, ::64] *= .45
        for i in range(0, 512, 128):
            t[i + 60:i + 68] = np.array(rgb('#e85818')); t[i + 62:i + 66] = np.array(rgb('#f8c050'))
        self.tex, self.mote = t, ('#f8a040', .2, -.9, 1)

    def base(self):
        self.sky = gradient(SW, SH, [(0, '#3878d0'), (.4, '#78b8e8'), (.7, '#f0e8c8'), (1, '#f8f0d0')], 24, 16)
        s, p = layer(.18)
        for x, y, w in ((50, 40, 70), (250, 62, 100), (420, 34, 80)):
            p.ell(x, y, w * .4, 9, '#e8f0f8'); p.ell(x + w * .25, y - 7, w * .24, 11, '#f8f8f8'); p.ell(x + w * .45, y, w * .3, 7, '#d0e0f0')
        for base, c, l, a in ((186, '#c88858', '#e0a870', 34), (202, '#a86840', '#c88450', 22)):
            for i in range(9):
                x = i * 78 - 30 + base % 50; h = a + (i * 23) % 22
                p.poly((x - 54, base + 20, x - 30, base - h, x + 24, base - h, x + 50, base + 20), c); p.poly((x - 54, base + 20, x - 30, base - h, x - 12, base - h, x - 22, base + 20), l); p.rect(x - 30, base - h * .6, 54, 2, l)
        self.layers.append((s, .18))
        s, p = layer(.5)
        p.rect(0, 190, 800, 14, '#988058'); p.rect(0, 189, 800, 3, '#d8c088')
        for x in (150, 214, 540):                                           # missiles on their pads
            p.rect(x - 17, 180, 34, 12, '#585c50'); p.line(x + 15, 186, x + 11, 96, 4, '#787c68')
            for y in range(100, 184, 12): p.line(x + 8, y, x + 16, y + 6, 1, '#a0a488')
            p.rect(x - 9, 92, 18, 88, '#d8dcd0'); p.rect(x - 9, 92, 6, 88, '#f8f8f0'); p.rect(x + 5, 92, 4, 88, '#989c90'); p.poly((x - 9, 92, x, 64, x + 9, 92), '#c83830'); p.rect(x - 9, 120, 18, 5, '#c83830'); p.poly((x - 9, 160, x - 17, 180, x - 9, 180), '#c83830'); p.poly((x + 9, 160, x + 17, 180, x + 9, 180), '#902828')
        p.poly((276, 190, 288, 146, 448, 146, 462, 190), '#787860'); p.poly((276, 190, 288, 146, 300, 146, 292, 190), '#a0a080'); p.rect(300, 158, 134, 9, '#28302c'); p.rect(288, 144, 160, 4, '#b0b090')
        for x in range(306, 430, 22): p.rect(x, 160, 12, 5, '#f8c850')
        p.rect(396, 104, 6, 42, '#585c50'); p.ell(400, 96, 26, 15, '#a8ac98'); p.ell(404, 93, 21, 11, '#d8dcc8'); p.line(404, 93, 420, 78, 2, '#585c50'); p.circ(421, 77, 3, '#e83838')
        for i in range(12):
            p.ell(20 + i * 9, 186 - (i % 2) * 5, 7, 5, '#b89860'); p.ell(18 + i * 9, 184 - (i % 2) * 5, 4, 2.4, '#d8bc80')
        for x in (482, 498): p.rect(x, 172, 13, 18, '#486038'); p.rect(x, 172, 4, 18, '#708858'); p.rect(x, 178, 13, 2, '#28301c')
        self.layers.append((s, .5))
        t = noise_tex('#c8a870', 9, 11, 1)
        t[::128] *= .75; t[:, ::128] *= .75
        for i in range(0, 512, 32): t[i:i + 16, 100:108] = np.array(rgb('#e8c040')); t[i + 16:i + 32, 100:108] = np.array(rgb('#302c28'))
        self.tex, self.mote = t, ('#f0dca0', 1.4, .1, 1)

    def keep(self):
        self.sky = gradient(SW, SH, [(0, '#080818'), (.6, '#202850'), (1, '#404878')], 18, 16)
        s, p = layer(.3)
        for x in range(0, 620, 38): p.circ(x, 190 + (x * 7) % 9, 24, '#101430')                       # treetops far below
        self.layers.append((s, .3))
        s, p = layer(.5)
        p.rect(0, 0, 800, 58, '#381420'); p.rect(0, 52, 800, 8, '#c89838'); p.rect(0, 50, 800, 2, '#f8d878')
        for x in range(0, 640, 20): p.rect(x, 0, 3, 50, '#502030')
        for x in (0, 260, 366, 610): p.rect(x, 60, 16 if x else 60, 134, '#481828')
        p.rect(60, 60, 200, 134, '#d8a840'); p.rect(382, 60, 228, 134, '#d8a840')                     # painted screens
        for x0, w in ((60, 200), (382, 228)):
            for x in range(x0, x0 + w, 50): p.rect(x, 60, 3, 134, '#381420')
            for i in range(9):
                x = x0 + 14 + (i * 47) % (w - 30); p.ell(x, 82 + (i * 29) % 46, 15, 4, '#f0cc70')
            p.path((x0 + 6, 186, x0 + 40, 150, x0 + 66, 142, x0 + 100, 112, x0 + 150, 104), 6, '#483020'); p.path((x0 + 66, 142, x0 + 96, 152, x0 + 130, 146), 4, '#483020')
            for i, (x, y) in enumerate(((44, 142), (74, 130), (104, 104), (134, 98), (156, 100), (126, 142), (92, 148))): p.ell(x0 + x, y, 19, 9, '#287048'); p.ell(x0 + x - 3, y - 3, 13, 5, '#48a068')
        for x in range(276, 366, 15): p.rect(x, 60, 2, 134, '#301018')                                # the open window
        for y in range(76, 194, 28): p.rect(276, y, 90, 2, '#301018')
        for x in (36, 262, 368, 596):
            p.rect(x - 9, 0, 20, 196, '#a82838'); p.rect(x - 9, 0, 6, 196, '#d85058'); p.rect(x + 7, 0, 4, 196, '#701828'); p.rect(x - 12, 186, 26, 10, '#282030'); p.rect(x - 12, 54, 26, 8, '#e8b848')
        for x in (150, 500):
            p.rect(x - 2, 158, 4, 34, '#282030'); p.poly((x - 12, 158, x + 12, 158, x + 7, 168, x - 7, 168), '#484058'); p.ell(x, 150, 7, 11, '#f07028'); p.ell(x, 153, 4, 7, '#f8e070')
        self.layers.append((s, .5))
        t = noise_tex('#6c3424', 5, 12, 2)
        t[:, ::32] *= .55
        for i in range(8): t[(i * 64 + (32 if i % 2 else 0)) % 512, (i % 8) * 32:(i % 8) * 32 + 32] *= .55
        t[216:296] = t[216:296] * .3 + np.array(rgb('#a01c30')) * .8; t[218:222] = t[290:294] = np.array(rgb('#e8b848'))
        self.tex, self.mote, self.mirror = t, ('#f8a850', .2, -.5, 1), 55

    def beach(self):
        self.sky = gradient(SW, SH, [(0, '#2880d8'), (.45, '#68c8f0'), (.68, '#d0f0f0'), (1, '#f8f8e0')], 24, 16)
        s, p = layer(.2)
        for x, y, k in ((70, 46, 1), (300, 30, 1.3), (460, 64, .9)):
            for a, b, r in ((-22, 4, 12), (-6, -4, 17), (12, 0, 14), (27, 5, 9)): p.circ(x + a * k, y + b * k, r * k, '#f8f8f8')
            p.rect(x - 34 * k, y + 7 * k, 70 * k, 8 * k, '#d0e8f8')
        p.rect(0, 152, 700, 60, '#1890b8'); p.rect(0, 166, 700, 40, '#28b8c8'); p.rect(0, 182, 700, 30, '#70e0d0')
        rng = np.random.default_rng(8)
        for _ in range(110): p.rect(int(rng.integers(0, 560)), int(rng.integers(153, 192)), int(rng.integers(4, 16)), 1, '#c0f8f0')
        p.poly((330, 153, 352, 126, 376, 134, 398, 112, 440, 136, 470, 153), '#308058'); p.poly((352, 126, 376, 134, 398, 112, 392, 136, 366, 144), '#58a868')
        p.poly((150, 158, 190, 158, 184, 165, 156, 165), '#a04030'); p.poly((168, 156, 168, 126, 190, 154), '#f8f8f0'); p.poly((166, 156, 166, 132, 150, 154), '#f8a040')
        self.layers.append((s, .2))
        s, p = layer(.5)
        p.rect(0, 188, 800, 16, '#e8cc88'); p.rect(0, 186, 800, 3, '#f8f8e8')
        for i, (x, c) in enumerate(((190, '#e84050'), (330, '#f8a828'), (470, '#28a088'))):             # stalls
            for q in (x - 40, x + 38): p.rect(q, 126, 4, 64, '#906040')
            p.rect(x - 44, 164, 90, 26, '#b87848'); p.rect(x - 44, 162, 90, 4, '#e8b078')
            for k in range(8): p.poly((x - 50 + k * 13, 126, x - 42 + k * 11, 108, x - 31 + k * 11, 108, x - 37 + k * 13, 126), c if k % 2 else '#f8f8f0')
            for k in range(7): p.circ(x - 34 + k * 11, 158, 4.4, ('#f86048', '#f8d038', '#58b848', '#f890a8')[(k + i) % 4])
        for a, b in ((0, 150), (150, 290), (290, 430), (430, 620)):                                     # bunting
            for k in range(11):
                t = k / 10; x, y = a + (b - a) * t, 84 + 26 * (1 - (2 * t - 1) ** 2) - 10
                p.poly((x - 5, y, x + 5, y, x, y + 10), ('#e84050', '#f8d038', '#28a0d8', '#58b848')[k % 4])
        for x, l in ((66, 1), (590, -1)):
            p.path((x, 192, x + 5 * l, 150, x + 14 * l, 108, x + 28 * l, 72), 8, '#885830'); p.path((x - 2, 190, x + 3 * l, 150, x + 12 * l, 108, x + 26 * l, 74), 3, '#b88048')
            tx, ty = x + 28 * l, 70
            for a in range(7):
                g = -.3 + a * .62; ex, ey = tx + 46 * np.cos(g + pi), ty - 24 * abs(sin(g)) + (24 if a in (0, 5, 6) else 4)
                p.poly((tx, ty - 3, (tx + ex) / 2, min(ty, ey) - 14, ex, ey, (tx + ex) / 2, min(ty, ey) - 4), '#208048' if a % 2 else '#40a858')
            p.circ(tx - 3, ty + 4, 4, '#684020'); p.circ(tx + 5, ty + 5, 4, '#805030')
        self.layers.append((s, .5))
        t = noise_tex('#ecd498', 9, 13, 1)
        y = np.arange(TEX)[None, :]; x = np.arange(TEX * 2)[:, None]
        t *= (.95 + .06 * np.sin(y * 2 * pi / 32 + 2 * np.sin(x * 2 * pi / 128)))[..., None]
        self.tex, self.mote = t, ('#f8f8f8', .4, .2, 2)

    def hall(self):
        self.sky = pygame.Surface((SW, SH)); self.sky.fill('#100820')
        s, p = layer(.25)
        for x in range(0, 600, 60): p.rect(x, 0, 2, 200, '#28184c')
        for y in range(8, 200, 40): p.rect(0, y, 600, 1, '#28184c')
        for i, (x, y) in enumerate(((60, 90), (180, 60), (330, 100), (470, 70))):
            c = ('#f04898', '#40d8f0', '#f8d038', '#58f8a0')[i]
            [p.poly((x, y, x + 22, y + 34, x - 22, y + 34), c), p.poly((x, y + 9, x + 14, y + 30, x - 14, y + 30), '#100820')] if i % 2 else [p.circ(x, y + 14, 19, c), p.circ(x, y + 14, 15, '#100820')]
        self.layers.append((s, .25))
        s, p = layer(.5)
        p.rect(0, 192, 800, 12, '#201038'); p.rect(0, 190, 800, 2, '#f04898')
        sign = text('GAME CENTER', '#f8e8f8', 3, '#f04898'); s.blit(sign, (220, 34)); p.rect(208, 26, 214, 2, '#40d8f0'); p.rect(208, 64, 214, 2, '#40d8f0')
        self.screens = []
        for i in range(11):
            x, c = 8 + i * 57, ('#c83858', '#3868c8', '#28a068', '#d88828', '#7848b8')[i % 5]
            p.rect(x, 96, 42, 96, '#181028'); p.rect(x + 2, 98, 38, 92, c); p.rect(x + 2, 98, 4, 92, '#f8f8f8'); p.rect(x + 2, 98, 38, 13, '#f8e890'); p.rect(x + 9, 102, 24, 4, c)
            p.poly((x, 146, x + 42, 146, x + 46, 154, x - 2, 154), '#302848'); p.circ(x + 12, 147, 3, '#e83838'); p.circ(x + 26, 149, 2, '#58c8f8'); p.circ(x + 33, 149, 2, '#f8d038'); p.rect(x + 7, 114, 28, 28, '#101018'); p.rect(x + 14, 166, 14, 16, '#181028'); p.rect(x + 18, 169, 2, 5, '#f8d038')
            self.screens.append((x + 9, 116, i))
        self.layers.append((s, .5))
        t = noise_tex('#241450', 3, 14, 2)
        r = np.random.default_rng(15)
        for i in range(60):                                                  # that carpet
            x, y, c = int(r.integers(0, 490)), int(r.integers(0, 236)), rgb(('#f04898', '#40d8f0', '#f8d038', '#58f8a0')[i % 4])
            if i % 3 == 0: t[x:x + 14, y:y + 3] = c
            elif i % 3 == 1: t[x:x + 3, y:y + 14] = c; t[x:x + 10, y:y + 3] = c
            else:
                for k in range(12): t[x + k:x + k + 3, y + abs(k % 8 - 4):y + abs(k % 8 - 4) + 3] = c
        self.tex, self.mote, self.mirror = t, ('#f890d0', .15, -.2, 1), 40

    def gym(self):
        self.sky = gradient(SW, SH, [(0, '#100c1c'), (.5, '#2c1c3c'), (1, '#483048')], 20, 16)
        s, p = layer(.25)
        for x in range(-20, 620, 70):                                       # roof trusses and lamps
            p.line(x, 0, x + 35, 26, 2, '#483c58'); p.line(x + 35, 26, x + 70, 0, 2, '#483c58')
        p.rect(0, 25, 620, 3, '#5c5070')
        r = np.random.default_rng(21)
        for row in range(5):                                                # the public
            for i in range(44):
                x, y = i * 14 + (row % 2) * 7 + int(r.integers(-2, 3)), 108 + row * 17
                c = ('#3c3050', '#4c3850', '#38405c', '#503c40')[int(r.integers(0, 4))]
                p.ell(x, y + 13, 7.4, 9, c); p.circ(x, y, 4.6, ('#a87858', '#7c5040', '#c89878')[int(r.integers(0, 3))])
                if r.random() < .16: p.line(x + 5, y + 6, x + 9, y - 7, 2, c)
        self.layers.append((s, .25))
        s, p = layer(.5)
        sign = text('TITLE NIGHT', '#f8e8a0', 3, '#a02030')
        p.rect(214, 40, 218, 40, '#701828'); p.rect(217, 43, 212, 34, '#a82838'); s.blit(sign, (322 - sign.get_width() // 2, 49))
        for x in (232, 412): p.line(x, 0, x, 40, 1, '#8890a0')
        for x in (110, 322, 534): p.poly((x - 26, 14, x + 26, 14, x + 16, 2, x - 16, 2), '#383848'); p.rect(x - 24, 14, 48, 4, '#fff8d0')
        p.rect(0, 188, 800, 16, '#283c80'); p.rect(0, 188, 800, 2, '#6888d0')
        for y, c in ((120, '#d83040'), (142, '#f0f0f0'), (164, '#3858c0')):
            p.rect(0, y, 800, 4, c); p.rect(0, y + 3, 800, 1, '#201828')
        for x, c in ((60, '#d83040'), (580, '#3858c0')):
            p.rect(x - 6, 106, 12, 96, '#808898'); p.rect(x - 5, 106, 3, 96, '#c8d0e0')
            p.rect(x - 11, 112, 22, 62, c); p.rect(x - 9, 114, 4, 58, '#f0f0f0')
        self.layers.append((s, .5))
        t = noise_tex('#a8b0c4', 4, 22, 2)
        t[:, ::64] *= .86; t[::128] *= .86
        x, y = np.meshgrid(np.arange(TEX * 2) - 256, np.arange(TEX) - 128, indexing='ij')
        d = np.hypot(x, y * 1.5)
        t[(d < 120) & (d > 104)] = np.array(rgb('#b83848')); t[d < 40] = np.array(rgb('#38509c'))
        self.tex, self.mote = t, ('#f8f0c0', .1, .1, 1)

    def town(self):
        self.sky = gradient(SW, SH, [(0, '#101c28'), (.4, '#284048'), (.75, '#587858'), (1, '#90a070')], 22, 16)
        pygame.draw.circle(self.sky, quant('#d8e8b0', 16), (120, 56), 24); pygame.draw.circle(self.sky, quant('#b8cc98', 16), (112, 50), 5); pygame.draw.circle(self.sky, quant('#b8cc98', 16), (128, 64), 4)
        s, p = layer(.2)
        for i, x in enumerate(range(-20, 560, 44)):
            h = 40 + (i * 31) % 34
            p.rect(x, 190 - h, 46, h + 10, '#304840'); p.poly((x - 4, 190 - h, x + 23, 166 - h, x + 50, 190 - h), '#28403c')
        p.rect(276, 60, 40, 140, '#28403c'); p.poly((270, 62, 296, 6, 322, 62), '#203430'); p.circ(296, 82, 10, '#c8d090'); p.line(296, 82, 296, 75, 1, '#203430'); p.line(296, 82, 301, 85, 1, '#203430'); p.rect(295, -6, 2, 14, '#203430')
        self.layers.append((s, .2))
        s, p = layer(.5)
        r = np.random.default_rng(4)
        for i, (x, w, h) in enumerate(((-6, 92, 128), (92, 76, 104), (250, 88, 122), (344, 70, 98), (470, 84, 116), (560, 96, 134))):     # crooked timbered houses
            y, wall = 194 - h, ('#a89870', '#988060', '#a08c78')[i % 3]
            p.rect(x + 6, y + 40, w - 12, h - 34, wall); p.rect(x, y, w, 44, wall); p.rect(x, y + 42, w, 4, '#382820')
            for k in (0, w // 2 - 2, w - 5): p.rect(x + k, y, 5, 44, '#483028')
            p.line(x + 4, y + 40, x + w // 2, y + 3, 3, '#483028'); p.line(x + w - 4, y + 40, x + w // 2, y + 3, 3, '#483028'); p.rect(x + 6, y + 46, 5, h - 46, '#483028'); p.rect(x + w - 11, y + 46, 5, h - 46, '#483028')
            p.poly((x - 9, y + 2, x + w // 2, y - 34, x + w + 9, y + 2), '#503038'); p.poly((x - 9, y + 2, x + w // 2, y - 34, x + w // 2, y - 26, x + 2, y + 2), '#785058')
            for k in (12, w - 28):
                lit = r.random() < .6
                p.rect(x + k - 2, y + 14, 19, 21, '#382820'); p.rect(x + k, y + 16, 15, 17, '#f8c858' if lit else '#304048'); p.rect(x + k + 7, y + 16, 1, 17, '#382820'); p.rect(x + k, y + 24, 15, 1, '#382820')
            p.rect(x + w // 2 - 10, 156, 20, 40, '#382820'); p.rect(x + w // 2 - 8, 158, 16, 38, '#583828')
            if i in (1, 4): p.line(x + w // 2 - 7, 164, x + w // 2 + 7, 180, 3, '#d8d0b0'); p.line(x + w // 2 + 7, 164, x + w // 2 - 7, 180, 3, '#d8d0b0')     # shut by order
        for x in (208, 440):
            p.rect(x - 2, 112, 4, 84, '#182024'); p.rect(x - 7, 190, 14, 6, '#182024'); p.poly((x - 8, 94, x + 8, 94, x + 5, 112, x - 5, 112), '#f8e888'); p.poly((x - 10, 94, x, 84, x + 10, 94), '#182024')
        self.layers.append((s, .5))
        t = noise_tex('#58605c', 5, 23, 1)
        for i in range(32):
            for j in range(16):
                x, y = i * 16, j * 16
                o = 8 if i % 2 else 0
                t[x:x + 16, (y + o) % 256] *= .5; t[x, y:y + 16] *= .5; t[x + 1:x + 15, (y + o + 2) % 256] *= 1.25
                t[x:x + 16, y:y + 16] *= r.uniform(.88, 1.1)
        self.tex, self.mote, self.mirror = t, ('#b8d0a0', .35, -.08, 1), 26

    def dunes(self):
        self.sky = gradient(SW, SH, [(0, '#181040'), (.35, '#402868'), (.6, '#a04870'), (.78, '#f08860'), (1, '#f8c880')], 24, 16)
        r = np.random.default_rng(9)
        for _ in range(90): self.sky.set_at((int(r.integers(0, SW)), int(r.integers(0, 110))), '#f8f0e0')
        pygame.draw.circle(self.sky, quant('#f8f0d0', 16), (356, 52), 26); pygame.draw.circle(self.sky, quant('#302058', 16), (346, 46), 23)
        s, p = layer(.2)
        for x, w, c, l, y in ((60, 200, '#884058', '#c06860', 150), (300, 240, '#884058', '#c06860', 142), (180, 220, '#703050', '#a85058', 164), (470, 200, '#703050', '#a85058', 160)):
            p.poly((x - w, 200, x, y, x + w, 200), c); p.poly((x - w, 200, x, y, x + w * .12, 200 - (200 - y) * .5, x - w * .3, 200), l)
        for i in range(4):                                                   # a caravan, far off
            x = 196 + i * 17; p.ell(x, 158, 5, 2.6, '#401838'); p.circ(x - 1, 155, 2, '#401838'); p.line(x - 3, 159, x - 3, 164, 1, '#401838'); p.line(x + 3, 159, x + 3, 164, 1, '#401838'); p.line(x + 5, 157, x + 8, 153, 1, '#401838')
        self.layers.append((s, .2))
        s, p = layer(.5)
        def dome(x, y, w, c, l):
            p.poly([v for i in range(17) for v in (x + w * np.cos(pi + i * pi / 16) * (1.12 if 1 < i < 15 else .9), y - w * 1.15 * sin(i * pi / 16) ** .8)], c)
            p.poly((x - 3, y - w * 1.1, x, y - w * 1.55, x + 3, y - w * 1.1), c); p.ell(x - w * .4, y - w * .55, w * .22, w * .36, l); p.circ(x, y - w * 1.58, 2, '#f8d860')
        p.rect(170, 104, 300, 96, '#c08878'); p.rect(170, 104, 300, 5, '#f0c090'); p.rect(170, 109, 300, 3, '#784858')
        for x in (190, 450): p.rect(x - 11, 54, 22, 146, '#d8a088'); p.rect(x - 11, 54, 5, 146, '#f0c8a0'); p.rect(x - 14, 52, 28, 5, '#f0c090'); dome(x, 52, 13, '#3888a8', '#80d0d8')
        dome(320, 104, 46, '#3888a8', '#80d0d8'); p.rect(270, 100, 100, 6, '#f0c860')
        for x in (226, 274, 320, 366, 414):
            k = 15 if x == 320 else 11
            p.poly((x - k, 200, x - k, 146, x - k * .9, 134, x, 120, x + k * .9, 134, x + k, 146, x + k, 200), '#482848'); p.poly((x - k + 3, 200, x - k + 3, 147, x, 126, x + k - 3, 147, x + k - 3, 200), '#f0a050' if x == 320 else '#683858')
        for x, l in ((92, 1), (560, -1)):
            p.path((x, 196, x + 4 * l, 150, x + 12 * l, 104), 8, '#704048'); p.path((x - 2, 194, x + 2 * l, 150, x + 10 * l, 106), 2, '#a86858')
            for a in range(7):
                g = -.3 + a * .62; ex, ey = x + 12 * l + 42 * np.cos(g + pi), 102 - 22 * abs(sin(g)) + (22 if a in (0, 5, 6) else 4)
                p.poly((x + 12 * l, 99, (x + 12 * l + ex) / 2, min(102, ey) - 12, ex, ey, (x + 12 * l + ex) / 2, min(102, ey) - 3), '#285058' if a % 2 else '#387868')
        for x in (140, 500): p.rect(x - 2, 150, 4, 46, '#a87830'); p.poly((x - 9, 144, x + 9, 144, x + 5, 153, x - 5, 153), '#d8a840')
        self.layers.append((s, .5))
        t = noise_tex('#d09870', 6, 24, 1)
        y = np.arange(TEX)[None, :]; x = np.arange(TEX * 2)[:, None]
        t *= (.94 + .07 * np.sin(y * 2 * pi / 32 + 2 * np.sin(x * 2 * pi / 128)))[..., None]
        t[166:346, :] = t[166:346, :] * .25 + np.array(rgb('#802048')) * .8                                  # the carpet
        for e in (166, 338): t[e:e + 8] = np.array(rgb('#e8b048'))
        for i in range(-2, 3):
            for j in range(4):
                d = np.abs(x - 256 - i * 32) + np.abs((y - j * 64 - (32 if i % 2 else 0) + 128) % 256 - 128); t[(d < 14) & (d > 9)] = np.array(rgb('#e8b048')); t[d < 5] = np.array(rgb('#3888a8'))
        self.tex, self.mote = t, ('#f8d8a0', .6, .05, 1)

    def reef(self):
        self.sky = gradient(SW, SH, [(0, '#48c0d8'), (.25, '#2080b8'), (.6, '#184c90'), (1, '#143468')], 26, 16)
        s, p = layer(.15)
        for x, h in ((20, 60), (110, 36), (240, 74), (360, 44), (470, 66)): p.poly((x - 70, 200, x - 30, 196 - h, x + 8, 190 - h, x + 34, 200 - h * .5, x + 80, 200), '#1c4c88')
        self.layers.append((s, .15))
        s, p = layer(.5)
        p.poly((224, 196, 206, 126, 250, 138, 420, 146, 508, 118, 486, 172, 470, 198), '#483848'); p.poly((206, 126, 250, 138, 420, 146, 508, 118, 506, 126, 420, 154, 250, 146, 209, 136), '#806058')         # the wreck
        for i in range(4): p.path((222 + i * 3, 154 + i * 11, 300, 160 + i * 10, 420, 162 + i * 10, 486 - i * 4, 150 + i * 12), 1, '#302438')
        for x in (262, 300, 338, 376, 414): p.circ(x, 166, 6, '#806058'); p.circ(x, 166, 4, '#101c38')
        p.poly((300, 146, 312, 40, 320, 40, 314, 146), '#584450'); p.line(284, 66, 344, 74, 3, '#584450'); p.poly((288, 70, 340, 77, 330, 118, 318, 108, 304, 122), '#7890a0'); p.poly((400, 148, 416, 92, 422, 94, 412, 148), '#584450')
        for i in range(5): p.line(320, 46, 420 + i * 12, 146 - i * 3, 1, '#403448')
        for i, (x, k, c, l) in enumerate(((70, 1.2, '#d84870', '#f890a8'), (150, .9, '#e08838', '#f8c070'), (540, 1.2, '#a048b8', '#d890e0'), (596, .8, '#d84870', '#f890a8'))):              # coral
            for a in range(7):
                g = -pi / 2 + (a - 3) * .32; ex, ey = x + 34 * k * np.cos(g), 196 + 50 * k * sin(g)
                p.path((x, 198, (x + ex) / 2 + (a - 3) * 2, (198 + ey) / 2, ex, ey), 5 * k, c); p.circ(ex, ey, 3.6 * k, l)
        for x, h in ((22, 90), (36, 64), (110, 76), (196, 54), (520, 80), (572, 96), (620, 70)):                                       # weed
            for j in range(h // 6): p.ell(x + 5 * sin(j * .7 + x), 196 - j * 6, 4, 5, '#208868' if j % 2 else '#38b078')
        p.poly((168, 196, 168, 180, 196, 180, 196, 196), '#784828'); p.poly((168, 180, 172, 168, 200, 168, 196, 180), '#a86838'); p.rect(170, 178, 24, 4, '#f8d850'); p.circ(182, 186, 2, '#f8d850')
        self.layers.append((s, .5))
        t = noise_tex('#5890a0', 6, 25, 1)
        y = np.arange(TEX)[None, :]; x = np.arange(TEX * 2)[:, None]
        k = np.abs(np.sin(x * 2 * pi / 128 + 1.6 * np.sin(y * 2 * pi / 64)) + np.sin(y * 2 * pi / 85.34 + 1.4 * np.sin(x * 2 * pi / 85.34)))
        t += (np.clip(.34 - k, 0, 1) * 190)[..., None] * np.array((.7, 1.0, .9))
        self.tex, self.mote = t, ('#c0f8f8', .1, -.8, 2)

    def void(self):
        """Every other stage at once, in slices."""
        parts = [Stage(n) for n in ('deck', 'bamboo', 'castle', 'lake', 'forge', 'beach', 'base', 'hall', 'keep', 'gym', 'town', 'dunes', 'reef')]
        views = []
        for q in parts:
            s = pygame.Surface((SW, SH)); q.draw(s, 0, 40)
            views.append(s)
        self.views, self.sky = views, pygame.Surface((SW, SH))
        t = np.zeros((TEX * 2, TEX, 3), np.float32) + np.array((26., 10., 44.))
        t[::32] = (220, 60, 200); t[:, ::32] = (60, 210, 230)
        self.tex, self.mote = t, ('#f040d0', .1, -.6, 3)

    def frame_layer(self):
        """Dark shapes close to the camera, at the two ends of the stage. They slide faster than the fighters."""
        n, W = self.name, SW + round(280 * 1.4)
        s = pygame.Surface((W, SH), pygame.SRCALPHA)
        p, D, L = Pen(s, 16, 0, 0, 1), '#120c1c', '#2a2038'
        for x, d in ((0, 1), (W, -1)):
            q = lambda *v: tuple(x + d * a if i % 2 == 0 else a for i, a in enumerate(v))
            if n == 'deck':
                p.poly(q(0, 150, 26, 158, 30, 270, 0, 270), D); p.poly(q(0, 150, 26, 158, 26, 163, 0, 156), L)
            elif n == 'bamboo':
                for a, w in ((4, 16), (34, 11)):
                    p.poly(q(a, 0, a + w, 0, a + w, 270, a, 270), '#000000'); p.poly(q(a + 3, 0, a + 6, 0, a + 6, 270, a + 3, 270), '#005800')
                    for y in range(20 + a, 270, 54): p.poly(q(a - 1, y, a + w + 1, y, a + w + 1, y + 4, a - 1, y + 4), '#007800')
            elif n == 'castle':
                p.path(q(0, 52, 34, 58, 70, 52, 112, 64), 5, D); p.path(q(34, 58, 52, 74, 66, 80), 3, D); p.path(q(70, 52, 88, 42, 100, 42), 3, D)
                r = np.random.default_rng(3)
                for i in range(44):                          # five-petalled blossom, in clumps along the twigs
                    a, y = ((20, 54), (48, 70), (66, 80), (84, 46), (100, 42), (112, 64), (74, 54))[i % 7]
                    a, y = a + r.uniform(-11, 11), y + r.uniform(-8, 8)
                    for k in range(5): p.circ(*q(a + 2.6 * np.cos(k * 1.257), y + 2.6 * sin(k * 1.257)), 2, ('#d86890', '#f0a0b8', '#b84878')[i % 3])
                    p.circ(*q(a, y), 1, '#f8e0a0')
            elif n == 'lake':
                for i in range(7):
                    y = 60 + i * 34; w = 26 + i * 6; p.poly(q(-20, y - 40, w, y, -20, y + 8), '#0c2030'); p.poly(q(-20, y - 40, w * .8, y - 8, w, y, w * .5, y - 7), '#88a8c8')
            elif n == 'forge':
                for i in range(12): p.ell(*q(20 + (i % 2) * 2, 44 + i * 11), 4.5, 7, D); p.ell(*q(20 + (i % 2) * 2, 44 + i * 11), 2, 4, '#582818')
                p.path(q(20, 172, 20, 186, 12, 200, 22, 208, 34, 200), 6, D)
            elif n == 'base':
                for i in range(6): p.ell(*q(8 + (i % 3) * 26, 262 - (i // 3) * 16), 17, 9, '#3c2c1c'); p.ell(*q(6 + (i % 3) * 26, 259 - (i // 3) * 16), 13, 4, '#6c5030')
            elif n == 'keep':
                p.poly(q(0, 0, 34, 0, 34, 270, 0, 270), '#28080f'); p.poly(q(26, 0, 31, 0, 31, 270, 26, 270), '#782030'); p.poly(q(0, 40, 40, 40, 40, 56, 0, 56), '#6c4818')
            elif n == 'beach':
                for i, (a, y) in enumerate(((150, 74), (130, 112), (92, 140), (44, 156), (150, 44))): p.poly(q(-10, 44, a * .5, y * .5 + 6, a, y, a * .45, y * .5 + 24), ('#0c3828', '#145038')[i % 2])
            elif n == 'gym':
                for i in range(5): p.ell(*q(6 + i * 19, 268 - (i % 2) * 7), 13, 15, '#140e20'); p.circ(*q(6 + i * 19, 248 - (i % 2) * 7), 8, '#1c1428'); p.ell(*q(4 + i * 19, 243 - (i % 2) * 7), 4, 2, L)
            elif n == 'town':
                p.poly(q(0, 40, 30, 44, 30, 50, 6, 48, 6, 270, 0, 270), D); p.line(*q(26, 50), *q(26, 62), 1, D); p.poly(q(16, 62, 44, 62, 44, 84, 16, 84), '#302018'); p.poly(q(19, 65, 41, 65, 41, 81, 19, 81), '#584028'); p.circ(*q(30, 71), 4, '#c8b888'); p.poly(q(27, 74, 33, 74, 33, 79, 27, 79), '#c8b888')
            elif n == 'dunes':
                p.poly(q(0, 0, 60, 0, 44, 60, 22, 110, 14, 170, 0, 180), '#481038'); p.poly(q(48, 0, 60, 0, 44, 60, 22, 110, 14, 170, 10, 168, 18, 106, 36, 58), '#c08038'); p.poly(q(10, 0, 18, 0, 8, 90, 2, 120), '#702050')
            elif n == 'reef':
                for i in range(4):
                    for j in range(16): p.ell(*q(4 + i * 13 + 6 * sin(j * .6 + i), 270 - j * (9 + i % 2 * 3) * (1 - i * .16)), 6, 8, ('#0c3040', '#124050')[(i + j) % 2])
            elif n == 'hall':
                p.poly(q(0, 96, 24, 104, 34, 200, 40, 270, 0, 270), '#0c0618'); p.poly(q(24, 104, 27, 104, 43, 270, 40, 270), '#a83078'); p.poly(q(2, 112, 18, 118, 22, 152, 2, 150), '#184858')
        return s

    LIGHTS = {   # x, y in the near layer, radius, colour, flicker
        'forge': [(90, 164, 74, '#a03808', 1), (520, 164, 74, '#a03808', 1), (293, 150, 30, '#804008', 1), (90, 250, 60, '#601c04', 1), (520, 250, 60, '#601c04', 1)],
        'keep': [(150, 150, 54, '#a05818', 1), (500, 150, 54, '#a05818', 1)], 'hall': [(315, 50, 120, '#381040', 0)] + [(24 + i * 57, 128, 32, ('#103828', '#302808', '#281038')[i % 3], 0) for i in range(11)],
        'deck': [(498, 112, 60, '#403018', 0)], 'base': [], 'castle': [], 'lake': [(288, 90, 40, '#403010', 1)], 'beach': [],
        'gym': [(110, 24, 80, '#504830', 0), (322, 24, 80, '#504830', 0), (534, 24, 80, '#504830', 0), (322, 236, 150, '#403c30', 0)], 'town': [(208, 102, 50, '#585020', 1), (440, 102, 50, '#585020', 1), (208, 216, 60, '#383410', 1), (440, 216, 60, '#383410', 1)],
        'dunes': [(140, 140, 44, '#a05018', 1), (500, 140, 44, '#a05018', 1), (320, 170, 40, '#603010', 0)], 'reef': [(240, 0, 150, '#184850', 0)],
    }
    SUN = {'deck': (330, 148, 130, '#704020', .4), 'castle': (140, 130, 150, '#784020', .4), 'base': (400, 30, 120, '#686040', .4), 'beach': (250, 0, 150, '#605840', .4), 'dunes': (356, 52, 90, '#403050', .4), 'town': (120, 56, 90, '#304028', .4)}

    def watch(self, names):
        """Fighters who are not in this bout stand at the back and follow it."""
        from .rig import WIN, draw_pose
        from .roster import ROSTER
        spots = {'deck': (228, 262, 420), 'castle': (180, 216, 520), 'lake': (150, 186, 420), 'forge': (196, 392, 430), 'base': (240, 470, 516), 'keep': (108, 470, 556), 'beach': (112, 262, 400, 540), 'hall': (130, 330, 448), 'gym': (170, 452), 'town': (182, 330, 458), 'dunes': (170, 250, 470), 'reef': (212, 500)}
        self.crowd = []
        for x, c in zip(spots.get(self.name, ()), names):
            cells = []
            for i in range(9):
                p = list(ROSTER[c].stance if i < 8 else WIN[c])
                for j in (1, 3, 7, 9):
                    p[j] += 1.6 * sin(i * pi / 4)
                s, ox, oy, *_ = draw_pose(tuple(p), c, None, False, .54, clock=i * 8)
                s.fill((104, 96, 128), special_flags=pygame.BLEND_RGB_MULT)          # dimmed, so they never pass for fighters
                h = pygame.Color(*self.sky.get_at((240, 190))[:3]); s.fill((h.r // 6, h.g // 6, h.b // 6, 0), special_flags=pygame.BLEND_RGBA_ADD)
                cells.append(pygame.transform.flip(s, x > 310, False))
            self.crowd.append((x, cells, s.get_width() - ox if x > 310 else ox, oy, x % 8))

    # ---- drawing ----
    def close(self, out, cam):
        """What stands between the camera and the fight."""
        if self.front:
            out.blit(self.front, (-round((cam + 140) * 1.4), 0))

    def floor(self, out, cam, drift=0):
        if self.strip is None:                               # shade every row once; after that a frame is only a lookup
            px = self.tex[:, _V] * np.clip(np.linspace(.62, 1.05, SH - HORIZON), 0, 1.05)[None, :, None]
            if not self.retro:
                px = px + (bayer(TEX * 2, SH - HORIZON) - .5)[..., None] * 10
            px = np.clip(px, 0, 255).astype(np.uint32)
            if not self.retro:
                px &= 0xF8
            self.strip = px[..., 0] << 16 | px[..., 1] << 8 | px[..., 2]
            self.ground = pygame.Surface((SW, SH - HORIZON), 0, 32)
        u = ((_U + cam + drift).astype(np.int32) + 256) % (TEX * 2)
        pygame.surfarray.blit_array(self.ground, self.strip[u, _ROW])
        out.blit(self.ground, (0, HORIZON))

    def empty(self, out, cam, clock):
        """The place without spectators, for story scenes and title cards."""
        crowd, self.crowd = self.crowd, []
        self.draw(out, cam, clock)
        self.crowd = crowd

    def draw(self, out, cam, clock, cheer=False):
        """cam: world x at the middle of the screen, about -140 to 140."""
        n = self.name
        if n == 'void':
            y, i = 0, clock // 50
            while y < HORIZON:
                h = 14 + (y * 7 + i * 13) % 26
                k = (y * 3 // 11 + i * (1 + y % 2)) % len(self.views)
                off = int(18 * sin(clock * .02 + y * .09))
                out.blit(self.views[k], (off, y), (0, y, SW, h)); out.blit(self.views[k], (off - SW, y), (0, y, SW, h)); out.blit(self.views[k], (off + SW, y), (0, y, SW, h))
                y += h
            if clock % 97 < 5:
                out.fill('#401060', (0, clock * 7 % 180, SW, 9), pygame.BLEND_RGB_ADD)
            out.fill('#606070', (0, 0, SW, HORIZON), pygame.BLEND_RGB_MULT)
            self.floor(out, cam, clock * 1.2)
        else:
            out.blit(self.sky, (0, 0))
            if n == 'lake':
                for i in range(0, SW, 4):                                   # aurora
                    a = 40 + 14 * sin(i * .021 + clock * .012) + 8 * sin(i * .05 - clock * .02)
                    h = 34 + 16 * sin(i * .033 + clock * .017)
                    out.fill((0, 60, 34), (i, a, 4, h), pygame.BLEND_RGB_ADD); out.fill((20, 50, 40), (i, a + h * .6, 4, h * .4), pygame.BLEND_RGB_ADD); out.fill((44, 0, 50), (i, a - 12, 4, 14), pygame.BLEND_RGB_ADD)
            if n in self.SUN:
                x, y, r, c, _ = self.SUN[n]
                shine(out, x, y, r + 5 * sin(clock * .03), c)
            for s, f in self.layers:
                out.blit(s, (-round((cam + 140) * f), 0))
                if n == 'deck' and f == .3: ripple(out, 162, 190, 3, clock)
                if n == 'beach' and f == .2: ripple(out, 154, 188, 3, clock, .07)
            for x, cells, ox, oy, late in self.crowd:
                img = cells[8] if cheer and (clock + late * 5) % 30 < 20 else cells[(clock // 7 + late) % 8]
                out.blit(img, (x - round((cam + 140) * .5) - ox, 201 - oy - (3 * abs(sin(clock * .2 + late)) if cheer else 0)))
            off = round((cam + 140) * .5)
            if n == 'keep' and clock % 260 < 14 and clock % 6 < 4:                # lightning in the window
                out.fill((90, 90, 120), (278 - off, 60, 88, 130), pygame.BLEND_RGB_ADD)
                pygame.draw.lines(out, '#f8f8f8', False, [(330 - off, 60), (318 - off, 92), (328 - off, 100), (308 - off, 150)], 2)
            if n == 'hall':
                for x, y, i in self.screens:                                     # attract modes
                    x -= off
                    if not -40 < x < SW: continue
                    k = clock // 8 + i * 7
                    out.fill(('#103060', '#401030', '#104028', '#302008')[i % 4], (x, y, 24, 24))
                    for j in range(3): out.fill('#58f8a0' if i % 2 else '#f8d038', (x + 2 + j * 8 + k % 4, y + 3 + (k // 4 + j) % 3, 4, 3))
                    out.fill('#f8f8f8', (x + (k * 3) % 20, y + 19, 5, 3)); out.fill('#f05050', (x + (k * 3 // 10 * 10) % 20 + 2, y + 17 - k % 9, 1, 4))
                if clock % 170 in (3, 4, 9, 10, 11): out.fill('#584868', (220 - off, 30, 200, 32), pygame.BLEND_RGB_MULT)
            if n == 'forge':
                k = int(20 + 12 * sin(clock * .11) + 6 * sin(clock * .37))
                out.fill((k, k // 3, 0), (0, 60, SW, 150), pygame.BLEND_RGB_ADD)
            if n == 'deck':
                on = clock % 50 < 25
                for x in (164, 330):
                    if on:
                        pygame.draw.circle(out, '#ff5050', (x - round((cam + 140) * .5), 177), 2)
            for x, y, r, c, flick in self.LIGHTS.get(n, ()):
                if y < HORIZON:
                    shine(out, x - off, y, r + (6 * sin(clock * .23 + x) + 4 * sin(clock * .61 + x) if flick else 0), c)
            if n == 'gym' and clock % 37 < 3:                                # somebody in the crowd has a camera
                k = clock // 37; shine(out, (k * 137) % SW, 112 + (k * 53) % 60, 24, '#c0c8e0')
            if n == 'reef':
                for i in range(4):                                           # shafts of daylight
                    x = 60 + i * 120 + 24 * sin(clock * .011 + i * 2) - cam * .1
                    pygame.draw.polygon(self.shaft, '#000000', [(0, 0), (90, 0), (90, 200), (0, 200)]); pygame.draw.polygon(self.shaft, (8, 24, 24), [(50, 0), (72, 0), (44, 200), (4, 200)]); out.blit(self.shaft, (x, 0), special_flags=pygame.BLEND_RGB_ADD)
                for i in range(9):                                           # a shoal
                    d = 1 if i < 6 else -1
                    x = (d * (clock * (.7 if i < 6 else .45) + (i * 23 if i < 6 else i * 80)) - cam * .4) % 560 - 40
                    y = (70 + (i * 29) % 34 if i < 6 else 40 + (i * 41) % 90) + 4 * sin(clock * .05 + i)
                    c = '#f8c040' if i < 6 else '#f07858'
                    pygame.draw.ellipse(out, c, (x - 7, y - 3, 14, 7)); pygame.draw.polygon(out, c, [(x - 5 * d, y), (x - 11 * d, y - 4), (x - 11 * d, y + 4)]); out.fill('#101828', (x + 4 * d, y - 1, 1, 1))
                ripple(out, 0, 200, 1.5, clock, .05, .09)
            if n in ('base', 'forge'): ripple(out, 150, 200, 1.4, clock, .13, .7)
            self.floor(out, cam)
            if self.mirror or n == 'deck': wet(out, HORIZON, self.mirror * 1.5 or 46, clock)
            for x, y, r, c, flick in self.LIGHTS.get(n, ()):
                if y >= HORIZON: shine(out, x - off, y, r + 5 * sin(clock * .23 + x), c, .5)
            if n in ('deck', 'castle'):                                      # the sun's path along the floor
                shine(out, self.SUN[n][0], 214, 120, '#50301c', .3)
        if n == 'town':                                                      # fog along the ground, in two sheets
            for i, y in enumerate((178, 208)):
                x = -((clock * (.3 + .25 * i) + cam * (.6 + .5 * i)) % 480)
                out.blit(self.fog, (x, y)); out.blit(self.fog, (x + 480, y))
        for m in self.motes[:36]:
            m[0] = (m[0] + self.mote[1] * m[2] + sin(clock * .03 + m[3]) * .5) % SW
            m[1] = (m[1] + self.mote[2] * m[2]) % SH
            if n == 'deck' and m[1] < 150 or n == 'forge' and (clock + m[3] * 9) % 40 < 12:
                continue
            c = self.mote[3] * (2 if self.retro else 1)
            out.fill(self.mote[0], (int((m[0] - cam * m[2] * .8) % SW) // (2 if self.retro else 1) * (2 if self.retro else 1), int(m[1]), c, max(1, c - (n == 'castle'))))


@lru_cache(16)
def get(name):
    return Stage(name)
