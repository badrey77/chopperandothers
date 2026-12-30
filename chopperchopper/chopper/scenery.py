"""Skies, parallax layers and the pre-rendered ground, in both graphics modes."""
import math
import random

import numpy as np
import pygame

from .data import H, STEP
from .pixel import SCALE, SIZE, Pen, bayer, gradient, haze, quant, rgb

PERIOD = 1440
SKY16 = {'jungle': ['#0d3436', '#3f7f68', '#e0d488'], 'desert': ['#b03c28', '#f09848', '#ffe8a8'], 'mountain': ['#203c78', '#80a8e0', '#ffdcd0'],
         'sea': ['#0c1822', '#3b626c', '#c0d0b0'], 'city': ['#0c0820', '#501c44', '#f0602c']}
SKY8 = {'jungle': ['#004058', '#004058', '#008888', '#58d854'], 'desert': ['#f83800', '#e45c10', '#fca044', '#fce0a8'], 'mountain': ['#0058f8', '#3cbcfc', '#a4e4fc', '#f8f8f8'],
        'sea': ['#000000', '#004058', '#004058', '#7c7c7c'], 'city': ['#000000', '#000000', '#940084', '#f83800']}
SUN = {'jungle': ('#fff3bd', .62, 285, 44), 'desert': ('#fff7da', .3, 150, 38), 'mountain': ('#fff1e6', .74, 230, 30), 'sea': ('#eaf2d8', .5, 200, 32), 'city': ('#ffd9a0', .82, 120, 26)}
PARALLAX = (.1, .26, .5)


def waves(R, base, amps):
    ph = [R.uniform(0, 6.28) for _ in amps]
    return lambda x: base + sum(a * math.sin(math.tau * (k + 1) * x / PERIOD + ph[k]) for k, a in enumerate(amps))


class Layer:
    """A transparent strip PERIOD units wide; shapes near an edge are drawn on both sides so it tiles."""

    def __init__(self, mode):
        self.mode, self.s = mode, SCALE[mode]
        self.surf = pygame.Surface((round(PERIOD * self.s), SIZE[mode][1]), pygame.SRCALPHA)
        self.pen = Pen(self.surf, mode)

    def at(self, x, y, fn, reach=260):
        for o in (-PERIOD, 0, PERIOD):
            if -reach < x + o < PERIOD + reach:
                fn(self.pen.sub(x + o, y))

    def hill(self, f, col):
        self.pen.poly([0, H] + [v for x in range(0, PERIOD + 8, 8) for v in (x, f(x))] + [PERIOD, H], col)

    def haze(self, col, y0, y1, amount):
        if self.mode == 16:
            haze(self.surf, col, y0 * self.s, y1 * self.s, amount)


def palm(p, s, lean, leaf, trunk):
    p.path((0, 4, lean * .25, -45 * s, lean * .6, -90 * s, lean, -130 * s), 8 * s, trunk)
    for i in range(9):
        a = -math.pi + i * math.pi / 8
        ex, ey = math.cos(a) * 64 * s, math.sin(a) * 34 * s + 26 * s
        q = p.sub(lean, -130 * s)
        q.poly((0, -4 * s, ex * .55, ey * .6 - 24 * s, ex, ey, ex * .5, ey * .6 - 10 * s, 0, 5 * s), leaf)


def pine(p, s, col, snow=None):
    for i in range(4):
        y, w = (-60 + i * 18) * s, (9 + i * 6) * s
        p.poly((0, y - 20 * s, w, y, -w, y), col)
        if snow:
            p.poly((0, y - 20 * s, w * .4, y - 11 * s, -w * .8, y - 3 * s), snow)
    p.rect(-3 * s, -6 * s, 6 * s, 9 * s, col)


def rig(p, s, col):
    p.rect(-60 * s, -60 * s, 120 * s, 12 * s, col); p.rect(-46 * s, -84 * s, 34 * s, 26 * s, col); p.rect(20 * s, -76 * s, 30 * s, 18 * s, col); p.poly((-8 * s, -60 * s, 3 * s, -138 * s, 14 * s, -60 * s), col)
    for x in (-52, -18, 14, 46):
        p.rect(x * s, -50 * s, 6 * s, 80 * s, col)


def peaks(L, R, count, hi, lo, foot, lit, shade, snow, snow_dark):
    for y, x, seed in sorted((R.uniform(hi, lo), (i + R.uniform(.1, .9)) * PERIOD / count, R.random()) for i in range(count)):
        def draw(p, y=y, seed=seed):
            S, h = random.Random(seed), foot - y
            wl, wr, m = h * S.uniform(.85, 1.2), h * S.uniform(.85, 1.2), h * .1
            p.poly((0, 0, -wl * .45, h * .5, -wl, h, m, h, m * 2, h * .5), lit); p.poly((0, 0, m * 2, h * .5, m, h, wr, h, wr * .55, h * .5), shade)
            p.poly((0, 0, -wl * .34, h * .38, -wl * .2, h * .31, -wl * .12, h * .46, 0, h * .33, m * 1.3, h * .4), snow); p.poly((0, 0, m * 1.3, h * .4, wr * .2, h * .3, wr * .28, h * .42, wr * .38, h * .35), snow_dark)
        L.at(x, y, draw, 420)


def towers(L, R, count, hi, lo, wall, glow, lit):
    gap = PERIOD / count
    L.pen.rect(0, lo + 20, PERIOD, H, wall)
    for i in range(count):
        w, y, seed, broken = gap * R.uniform(.62, 1.1), R.uniform(hi, lo), R.random(), R.random() < .5

        def draw(p, w=w, y=y, seed=seed, broken=broken):
            S = random.Random(seed)
            top = [v for k in range(1, 6) for v in (w * k / 5, S.uniform(-16, 30))] if broken else [w * .45, 0, w * .45, -26, w * .55, -26, w * .55, 0, w, 0]
            p.poly([0, H, 0, 0] + top + [w, H], wall)
            for wy in range(36, int(470 - y), 15):
                for wx in range(8, int(w - 9), 13):
                    if S.random() < lit:
                        p.rect(wx, wy, 5, 7, glow)
        L.at(i * gap, y, draw)


def dunes(L, f, lit, shade):
    L.hill(f, lit)
    for x in range(0, PERIOD, 6):
        s = f(x + 6) - f(x)
        if s > 0:
            L.pen.rect(x, f(x) + 3, 6, 10 + s * 40, shade)


def swell(L, f, body, crest):
    L.hill(f, body)
    for k in range(4):
        step = 44 + k * 22
        for x in range(k * 13, PERIOD - 30, step):
            L.pen.line(x, f(x) + k * 14 + 2, x + 22, f(x + 22) + k * 14 + 2, 2, crest)


def build_layers(level, mode):
    lid, full = level['id'], mode == 16
    out = []
    for i in range(3):
        if mode == 8 and i == 1:               # an 8-bit machine only manages two background planes
            continue
        L, R = Layer(mode), random.Random(level['seed'] * 31 + i)
        if lid == 'jungle':
            if i == 0:
                def temple(p):
                    for k in range(6):
                        p.rect(-120 + k * 20, -k * 22, 240 - k * 40, 60, '#4a846c')
                    p.rect(-22, -144, 44, 40, '#4a846c'); p.rect(-9, -130, 18, 150, '#86b98c')
                L.at(520, 330, temple); L.hill(waves(R, 330, [28, 34, 16, 12]), '#5d977b'); L.haze('#b8cc8c', 250, 460, .8)
            else:
                f = waves(R, 385 if i == 1 else 440, [12, 12, 8, 6]); a, b, c = ('#2f6650', '#4a8a64', '#285a48') if i == 1 else ('#17402f', '#246044', '#12362a')
                for _ in range(9 if i == 1 else 10):
                    x, s, lean = R.uniform(0, PERIOD), R.uniform(.6, .95) * (1 if i == 1 else 1.4), R.uniform(-30, 30); L.at(x, f(x) + 12, lambda p: palm(p, s, lean, c, c))
                L.hill(f, a)
                for x in range(0, PERIOD, 17):
                    r, dy = R.uniform(14, 28), R.uniform(-10, 8); L.at(x, f(x % PERIOD) + dy, lambda p: (p.circ(0, 0, r, a), p.circ(-r * .25, -r * .35, r * .5, b)), 40)
                if i == 1:
                    L.haze('#90b080', 350, 520, .6)
        elif lid == 'desert':
            if i == 0:
                for k in range(7):
                    x, w, top = k * 205 + R.uniform(0, 80), R.uniform(50, 120), R.uniform(215, 310); h = 430 - top

                    def mesa(p):
                        p.poly((-w - 45, h, -w, 45, -w * .92, 0, w * .9, 4, w, 50, w + 50, h), '#d8743c'); p.poly((w * .25, 2, w * .9, 4, w, 50, w + 50, h, w * .4, h), '#b85830')
                        for q in range(3):
                            p.rect(-w * .93, 14 + q * 17, w * 1.1, 4, '#f0985c')
                    L.at(x, top, mesa)
                L.hill(waves(R, 400, [10, 12, 6]), '#e39a58'); L.haze('#f8d090', 240, 450, .7)
            else:
                if i == 2:
                    def arch(p):
                        p.poly((-130, 180, -118, 60, -80, 12, -20, 0, 60, 8, 112, 60, 130, 180, 72, 180, 62, 90, 30, 56, -10, 50, -44, 64, -60, 100, -66, 180), '#9c4a2a'); p.poly((-130, 180, -118, 60, -80, 12, -20, 0, -60, 24, -92, 70, -100, 180), '#c06a3c')
                    L.at(900, 290, arch)
                dunes(L, waves(R, 405 if i == 1 else 442, [18, 18, 9]), *(('#e8a860', '#c87c40') if i == 1 else ('#d38c48', '#a9602f')))
        elif lid == 'mountain':
            if i == 0:
                peaks(L, R, 8, 160, 290, 480, '#93a6cc', '#6c80b0', '#fbfcff', '#c0d0ec'); L.haze('#dce4f4', 230, 450, .75)
            elif i == 1:
                peaks(L, R, 10, 285, 380, 520, '#61779f', '#465a88', '#eef3ff', '#a8bcdc'); L.haze('#b9c6de', 340, 500, .5)
            else:
                f = waves(R, 440, [18, 16, 10, 6])
                for x in range(0, PERIOD, 16):
                    s, col = R.uniform(.7, 1.4), R.choice(['#263a56', '#2d4563', '#1f3049']); L.at(x, f(x) + 12, lambda p: pine(p, s, col, '#dfe8f6' if full or R.random() < .3 else None), 60)
                L.hill(f, '#dce6f6')
        elif lid == 'sea':
            if i == 0:
                for k in range(22):
                    x, y, r = R.uniform(0, PERIOD), R.uniform(130, 320), R.uniform(50, 120); L.at(x, y, lambda p: (p.ell(0, 0, r, r * .26, '#2c4a56' if k % 2 else '#426672'), p.ell(-r * .2, -r * .1, r * .6, r * .1, '#587c84')))
                L.at(300, 412, lambda p: rig(p, .8, '#56797c')); L.at(1120, 412, lambda p: rig(p, .55, '#56797c')); L.hill(lambda x: 420, '#4f7579'); L.haze('#90a8a0', 380, 470, .4)
            elif i == 1:
                L.at(760, 440, lambda p: (rig(p, 1.35, '#2b4d56'), p.ell(4, -196, 6, 14, '#ff9d4a'))); swell(L, waves(R, 440, [3, 4, 3, 2, 3, 4]), '#30575f', '#6f979a')
            else:
                swell(L, waves(R, 462, [4, 4, 4, 3, 5, 5]), '#224750', '#5b878b')
        else:
            if i == 0:
                towers(L, R, 36, 230, 370, '#5d2444', '#ff9a5a', .12); L.haze('#f0602c', 280, 500, .7)
            elif i == 1:
                towers(L, R, 24, 250, 410, '#33183a', '#ffb765', .18); L.haze('#a53a30', 370, 530, .5)
            else:
                towers(L, R, 16, 330, 440, '#1b1226', '#ffd08a', .12)
                for k in range(4):
                    pts = [v for q in range(9) for v in (k * 360 + q * 45, 372 + 40 * math.sin(q * math.pi / 8))]; L.pen.path(pts, 2, '#0c0814'); L.at(k * 360, 360, lambda p: (p.rect(-3, 0, 6, 180, '#0c0814'), p.rect(-18, 8, 36, 4, '#0c0814')))
        out.append((PARALLAX[i], L.surf.convert_alpha()))
    return out


def build_sky(level, mode):
    w, h = SIZE[mode]
    lid, s = level['id'], SCALE[mode]
    cols = (SKY16 if mode == 16 else SKY8)[lid]
    stops = [(k / (len(cols) - 1) * .82, c) for k, c in enumerate(cols)] + [(1, cols[-1])]
    sky = gradient(w, h, stops, 26 if mode == 16 else 9, mode)
    col, fx, y, r = SUN[lid]
    if mode == 16:                             # stepped, dithered glow
        px = pygame.surfarray.pixels3d(sky)
        X, Y = np.meshgrid(np.arange(w), np.arange(h), indexing='ij')
        d = np.hypot(X - w * fx, Y - y * s) / (r * s)
        t = np.clip(np.floor(np.clip(1 - (d - 1) / 4.5, 0, 1) ** 1.6 * 6 + bayer(w, h)) / 6, 0, 1)[..., None] * .5
        px[:] = (px * (1 - t) + np.array(rgb(col)) * t).astype(np.uint8) & 0xF8
        del px
    pygame.draw.circle(sky, quant(col, mode), (w * fx, y * s), r * s)
    if lid == 'city':
        R = random.Random(4)
        for _ in range(60):
            sky.set_at((R.randrange(w), R.randrange(h // 3)), quant('#f8f8f8', mode))
    return sky.convert()


GROUND = {   # (depth below the surface, colour)
    'jungle': [(4, '#b0d850'), (9, '#68a030'), (17, '#386820'), (34, '#584428'), (60, '#40301c'), (999, '#281c12')],
    'desert': [(4, '#ffe8a8'), (10, '#f4c070'), (26, '#d89448'), (52, '#b06c34'), (999, '#804828')],
    'mountain': [(10, '#ffffff'), (17, '#c4d8f4'), (23, '#8ca4d0'), (50, '#66749a'), (90, '#4c5878'), (999, '#343e5c')],
    'city': [(3, '#a894b0'), (7, '#58486a'), (999, '#221a30')],
}
GROUND8 = {'jungle': [(7, '#58d854'), (14, '#00a800'), (999, '#503000')], 'desert': [(6, '#fce0a8'), (999, '#e45c10')], 'mountain': [(14, '#f8f8f8'), (999, '#7c7c7c')], 'city': [(4, '#bcbcbc'), (999, '#000000')]}
SPECK8 = {'jungle': '#881400', 'desert': '#ac7c00', 'mountain': '#000000', 'city': '#000000'}


def prop(p, kind, s, flip, lid):
    if kind == 'palm':
        palm(p, s * .72, 18 * flip, '#4c8c34', '#6a5238'); palm(p.sub(0, -3), s * .6, 15 * flip, '#78b844', '#6a5238')
    elif kind == 'fern':
        for i in range(7):
            a = -2.8 + i * .42; p.path((0, 2, math.cos(a) * 14 * s, math.sin(a) * 22 * s, math.cos(a) * 27 * s, math.sin(a) * 18 * s), 4, '#58a038' if i % 2 else '#3c7c2c')
    elif kind == 'cactus':
        for a in ((0, 2, 0, -46), (0, -18, -13, -18, -13, -33), (0, -25, 12, -25, 12, -41)):
            p.path([v * s for v in a], 9 * s, '#4c8048'); p.path([v * s - (2 if k % 2 == 0 else 0) for k, v in enumerate(a)], 3 * s, '#80b468')
    elif kind == 'rock':
        a, b = ('#4b5a78', '#f7fbff') if lid == 'mountain' else ('#a0542e', '#e09058'); p.poly([v * s for v in (-20, 3, -13, -15, 3, -21, 17, -9, 22, 3)], a); p.poly([v * s for v in (-13, -15, 3, -21, 8, -16, -8, -9)], b)
    elif kind == 'bones':
        for i in range(5):
            p.path((i * 7 - 14, 2, i * 7 - 18, -7, i * 7 - 12, -13), 2, '#fff4d8')
    elif kind == 'pine':
        pine(p, s, '#284460', '#f0f6ff')
    elif kind == 'lamp':
        p.rect(-2, -58, 4, 60, '#584c68'); p.rect(-2 if flip > 0 else -18, -58, 20, 4, '#584c68'); p.rect(10 if flip > 0 else -18, -55, 8, 4, '#ffe098')
    elif kind == 'car':
        p.rect(-22, -13, 44, 9, '#5c3c50'); p.rect(-12, -22, 22, 10, '#483048'); p.circ(-13, -3, 5, '#100b16'); p.circ(13, -3, 5, '#100b16')
    else:
        for i in range(6):
            p.rect(i * 8 - 24, -5 - i * 5 % 9, 9, 16, '#54445f')


def build_ground(world, mode):
    """The whole level's terrain as one wide transparent surface."""
    s, lid = SCALE[mode], world.id
    w, h = round(world.width * s), SIZE[mode][1]
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pen = Pen(surf, mode)
    for x, y, kind, size, flip in world.props:
        if kind != 'fern':
            prop(pen.sub(x, y + 3), kind, size, flip, lid)
    for x0, x1, y, seed in world.blocks:
        (deck if lid == 'sea' else building)(pen, x0, x1, y, seed)
    if lid != 'sea':
        ys = np.full(world.n, 478.0) if lid == 'city' else np.array(world.h)
        xs = np.arange(w) / s
        depth = (np.arange(h) / s)[None, :] - np.interp(xs, np.arange(world.n) * STEP, ys)[:, None]
        ramp = (GROUND if mode == 16 else GROUND8)[lid]
        soft = depth + (bayer(w, h) - .5) * np.clip(depth * .5, 0, 16) if mode == 16 else depth
        idx = np.searchsorted([d for d, _ in ramp], soft, side='right').clip(0, len(ramp) - 1)
        cols = np.array([quant(c, mode) for _, c in ramp], np.uint8)[idx]
        X, Y = np.meshgrid(np.arange(w), np.arange(h), indexing='ij')
        rng = np.random.default_rng(world.level['seed'])
        if mode == 16:                         # pebbles and strata
            tex = np.kron(rng.random((w // 3 + 1, h // 2 + 1)), np.ones((3, 2)))[:w, :h]
            f = cols.astype(np.float32); f[tex > .94] *= 1.22; f[tex < .07] *= .78
            if lid == 'mountain':
                f[((X + Y * 2) // 9 % 7 == 0) & (depth > 30)] *= .82
            cols = np.clip(f, 0, 255).astype(np.uint8) & 0xF8
        elif lid != 'city':                    # a repeating 8x8 brick-like tile
            cols[(((X + (Y // 8 % 2) * 4) % 8 == 0) | (Y % 8 == 0)) & (depth > 18)] = quant(SPECK8[lid], 8)
        solid = depth >= 0
        px, al = pygame.surfarray.pixels3d(surf), pygame.surfarray.pixels_alpha(surf)
        px[solid] = cols[solid]
        al[solid] = 255
        del px, al
    if lid == 'city':
        for x in range(0, world.width, 70):
            pen.rect(x, 508, 34, 4, '#d8a848')
    for x, y, kind, size, flip in world.props:
        if kind == 'fern':
            prop(pen.sub(x, y + 3), kind, size, flip, lid)
    return surf.convert_alpha()


def deck(p, x0, x1, y, seed):
    w = x1 - x0
    leg, brace, slab = ('#2c3c44', '#3c525c', '#3c4c54') if p.mode == 16 else ('#000000', '#000000', '#7c7c7c')
    for i in range(4):
        x = x0 + 22 + i * (w - 44) / 3; p.rect(x - 5, y, 10, H, leg)
        if i < 3:
            e = x + (w - 44) / 3; p.line(x, y + 14, e, 494, 3, brace); p.line(e, y + 14, x, 494, 3, brace)
    p.rect(x0, y, w, 18, slab)
    for i in range(int(w // 24) + 1):
        p.rect(x0 + i * 24, y, min(12, x1 - x0 - i * 24), 6, '#f0b030')


def building(p, x0, x1, y, seed):
    S, w = random.Random(seed), x1 - x0
    p.rect(x0, y, w, 482 - y, '#443854'); p.rect(x0, y, 8, 482 - y, '#584a6c'); p.rect(x1 - 8, y, 8, 482 - y, '#6c3848')
    for yy in range(int(y) + 22, 460, 27):
        for xx in range(int(x0) + 16, int(x1) - 20, 24):
            k = S.random(); p.rect(xx, yy, 12, 15, '#ffc870' if k < .12 else '#ff7a35' if k < .18 else '#181020')
    p.rect(x0 - 4, y, w + 8, 6, '#a090b0'); p.rect(x0 - 4, y + 6, w + 8, 4, '#2c2338')
