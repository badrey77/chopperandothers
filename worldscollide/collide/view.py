"""Draws a fight: camera, fighters, projectiles, sparks and the score display."""
import random
from functools import lru_cache
from math import cos, pi, sin

import pygame

from . import stage
from .fight import Fight
from .guest import chopper
from .light import rays, relight, shadow, shine, vignette
from .pixel import Pen, finish, gradient, quant, text
from .rig import Body, draw_pose, portrait
from .roster import ORDER, P, ROSTER, info

SW, SH, FLOOR = 480, 270, 244
GOLD = ((0, '#fff8d0'), (.45, '#f8d038'), (.55, '#e87818'), (1, '#a02818'))
ICE = ((0, '#ffffff'), (.45, '#a8e0f8'), (.55, '#4890e0'), (1, '#283890'))
BLOOD = ((0, '#ffe0c0'), (.45, '#f85838'), (.55, '#c81838'), (1, '#580c30'))
GLOW = {'twister': ('#503818', 40), 'hand': ('#283070', 60), 'wave': ('#104050', 40), 'bubble': ('#184858', 30), 'cloud': ('#183808', 34), 'vial': ('#305010', 16), 'flare': ('#a04818', 34), 'moon': ('#204880', 52), 'ember': ('#883810', 40), 'lava': ('#a04010', 66), 'ray': ('#187048', 38), 'rocket': ('#a05018', 34), 'round': ('#804010', 18), 'feather': ('#283858', 20), 'invader': ('#282848', 20), 'quake': ('#803010', 30)}
SIDE = ('#58c8f8', '#f87058')
CLONE = P((6, -36), (22, -54), hf=(46, -54), hb=(-6, -54), ff=(26, -2), fb=(-32, -6), w=5)


@lru_cache(200)
def fancy(s, size=3, stops=GOLD):
    """Lettering with a metal gradient and a thick outline."""
    t = text(s, '#ffffff', size, None)
    g = gradient(*t.get_size(), list(stops), 24, 16).convert_alpha()
    g.blit(t, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    e = text(s, '#180c20', size, None)
    out = pygame.Surface((t.get_width() + 4, t.get_height() + 5), pygame.SRCALPHA)
    for x in (0, 1, 2, 3, 4):
        for y in (0, 1, 2, 3, 4, 5):
            if (x, y) not in ((0, 0), (4, 0)):
                out.blit(e, (x, y))
    out.blit(g, (2, 2))
    return out


def center(out, s, y, x=SW // 2):
    out.blit(s, (x - s.get_width() // 2, y))


@lru_cache(4)
def heli(spin):
    big = pygame.Surface((420, 220), pygame.SRCALPHA)
    chopper(Pen(big, 16, 220, 130, .8, .1), 'blackhawk', spin)
    return finish(big, 16)[0]


@lru_cache(1)
def whale():
    """An anglerfish the size of a bus. Nobody argues with Brine about the word whale."""
    s = pygame.Surface((230, 150), pygame.SRCALPHA)
    p = Pen(s, 16, 105, 80, 1)
    p.poly((-62, -6, -100, -34, -92, 0, -102, 30, -60, 12), '#284060'); p.poly((-20, -40, 6, -62, 26, -44), '#284060')
    p.ell(0, 0, 72, 46, '#385880'); p.ell(4, 16, 60, 30, '#a8b8c0'); p.ell(-6, -14, 56, 26, '#507ca0'); p.poly((-24, 20, -44, 48, -8, 34), '#284060')
    p.poly((20, 2, 76, -14, 82, 6, 70, 34, 30, 40, 14, 24), '#481028'); p.poly((26, 8, 72, -4, 70, 26, 34, 34), '#a02840')
    for i in range(6):
        p.poly((24 + i * 9, 3 - i * 2.6, 33 + i * 9, 0 - i * 2.6, 30 + i * 9, 15 - i * 2), '#f8f8e8'); p.poly((26 + i * 7.6, 39 - i, 35 + i * 7.6, 37 - i, 30 + i * 8, 24 - i), '#f8f8e8')
    p.circ(34, -20, 9, '#101828'); p.circ(35, -20, 6.4, '#f8e060'); p.circ(37, -20, 2.8, '#101828'); p.line(24, -32, 44, -27, 3, '#284060')
    p.path((14, -42, 40, -66, 74, -62, 86, -44), 3, '#284060'); p.circ(87, -40, 8, '#58d8a0'); p.circ(86, -42, 4, '#f0fff0')
    for x, y in ((-34, -20), (-18, -30), (-44, -4), (2, -34)): p.circ(x, y, 3, '#385880')
    return finish(s, 16)[0]


@lru_cache(4)
def clone(alt):
    return draw_pose(CLONE, 'kage', None, alt)[:3]


class View:
    def __init__(self, g, place, label=''):
        self.label = label                                   # what the intro says instead of the round number
        self.g, self.place, self.cam, self.clock, self.quake = g, place, 0, 0, 0
        same = g.f[0].cid == g.f[1].cid
        self.body = [Body(g.f[0]), Body(g.f[1], same)]
        self.parts, self.words, self.fx, self.cut, self.white, self.dark = [], [], [], None, 0, 0
        self.ghosts, self.struck = [], 0
        used = {g.f[0].cid, g.f[1].cid, 'glitch', 'kage'}
        rest = [c for c in ORDER if c not in used]
        stage.get(place).watch(random.sample(rest, 4))
        self.tally = [[0, 0, 0], [0, 0, 0]]                  # hits, damage, frames left to show

    # ---- events from the rules ----
    def burst(self, x, y, n, cols, speed=3, life=16, grav=.12):
        for _ in range(n):
            a, v = random.uniform(0, 2 * pi), random.uniform(.3, 1) * speed
            self.parts.append([x, y, cos(a) * v, sin(a) * v - .5, random.randint(life // 2, life), random.choice(cols), random.choice((1, 2, 2, 3)), grav])

    def consume(self, sound):
        g = self.g
        for e in g.events:
            k = e[0]
            if k == 'snd':
                sound.play(e[1])
            elif k == 'hit':
                _, x, y, heavy, away, form = e
                self.struck = 3
                self.fx.append(['star', x, y, 0, 9 + heavy * 2, heavy, away])
                blade = form in ('ren', 'kage', 'shogun') and heavy < 4
                self.burst(x, y, 5 + heavy * 5, ('#ffffff', '#f8f0a0', '#f8b030') if not blade else ('#ffffff', '#f85048', '#f8c0b0'), 2 + heavy, 14 + heavy * 3)
                o = g.f[0] if g.f[0].combo else g.f[1]
                for i, f in enumerate(g.f):
                    if f.combo:
                        self.tally[1 - i] = [f.combo, f.combo_dmg, 62 if self.tally[1 - i][2] and f.combo > 2 else 70]
            elif k == 'guard':
                self.fx.append(['ring', e[1], e[2], 0, 10, 1, e[3]]); self.burst(e[1], e[2], 5, ('#a8e0f8', '#ffffff'), 2, 10)
            elif k in ('clash', 'tech', 'armor', 'spark', 'done'):
                self.fx.append(['ring', e[1], e[2], 0, 12, 2, 1]); self.burst(e[1], e[2], 8, ('#ffffff', '#f8e070', '#a8e0f8'), 2.5, 14)
                if k in ('tech', 'armor'):
                    self.words.append([k.upper() if k == 'armor' else 'ESCAPE', e[1], e[2] - 30, 40, '#a8e0f8'])
            elif k == 'parry':
                self.fx.append(['ring', e[1], e[2], 0, 20, 4, 1]); self.words.append(['STILL WATER', e[1], e[2] - 40, 50, '#f8e070']); self.white = 5
            elif k == 'counter':
                self.words.append(['COUNTER!', e[1], e[2], 45, '#f8a040'])
            elif k == 'string':
                self.words = [w for w in self.words if len(w) < 6] + [[e[4].upper(), e[1], e[2] - 112, 70, SIDE[e[3]], True]]
            elif k == 'motion':
                self.burst(e[1], e[2] - 50, 10, ('#f8f0a0', '#58f8d8'), 3, 14, 0)
            elif k == 'puff':
                self.burst(e[1], e[2], 26, ('#7c7c7c', '#bcbcbc', '#fcfcfc'), 2.6, 22, -.02)
            elif k == 'dust':
                self.burst(e[1], -2, 7, ('#d8c8b0', '#a89888'), 1.6, 12, 0)
            elif k == 'blast':
                self.fx.append(['boom', e[1], min(-20, e[2]), 0, 24, 3, 1]); self.burst(e[1], min(-10, e[2]), 34, ('#ffffff', '#f8d040', '#f07020', '#702820'), 5, 30)
            elif k == 'morph':
                self.fx.append(['ring', e[1], e[2] - 48, 0, 18, 4, 1]); self.burst(e[1], e[2] - 50, 30, ('#f040d0', '#40f0f0', '#ffffff'), 4, 24, 0)
            elif k == 'shake':
                self.quake = max(self.quake, e[1])
            elif k == 'super':
                self.cut = [e[3], e[4], 0]
            elif k == 'chopper':
                self.fx.append(['heli', e[1], -196, 0, 120, e[2], e[2]])
            elif k == 'cut':
                self.fx.append(['slash', e[1], -52, 0, 26, 1, e[2]]); self.white = 6
        g.events.clear()

    def tick(self, sound):
        g = self.g
        self.clock += 1
        frozen = g.stop > 0 or g.flash > 0
        self.consume(sound)
        for b in self.body:
            b.update(self.clock, frozen)
        want = max(-140, min(140, (g.f[0].x + g.f[1].x) / 2))
        self.cam += (want - self.cam) * .18
        self.quake = max(0, self.quake - .8)
        self.white, self.struck = max(0, self.white - 1), max(0, self.struck - 1)
        self.dark += ((1 if g.flash or any(s.sup for s in g.shots) or any(f.move and f.move.tier == 4 for f in g.f) else 0) - self.dark) * .2
        if self.cut:
            self.cut[2] += 1
            if self.cut[2] > 50:
                self.cut = None
        if g.flash:
            return
        for p in self.parts:
            p[0] += p[2]; p[1] += p[3]; p[3] += p[7]; p[4] -= 1
            p[2] *= .95
            if p[1] > 0:
                p[1], p[3] = 0, -p[3] * .4
        self.parts = [p for p in self.parts if p[4] > 0][-260:]
        for f in self.fx:
            if f[0] != 'heli' or not frozen:
                f[3] += 1
        self.fx = [f for f in self.fx if f[3] < f[4]]
        for w in self.words:
            w[3] -= 1; w[2] -= .5
        self.words = [w for w in self.words if w[3] > 0]
        for t in self.tally:
            t[2] = max(0, t[2] - 1)

    # ---- drawing ----
    def at(self, x, y=0):
        return x - self.cam + SW / 2 + self.ox, FLOOR + y + self.oy

    def shot(self, out, s):
        if s.delay > 0:
            if s.kind == 'hand' and s.delay < 24:            # smoke gathers on the floor first: time to move or guard
                x, y = self.at(s.x)
                for i in range(3):
                    w = (24 - s.delay) * s.big * (1.1 - i * .3)
                    pygame.draw.ellipse(out, ('#282060', '#5058c8', '#98a8f0')[i], (x - w, y - w * .16 + 2, w * 2, max(2, w * .32)), 0 if i < 2 else 1)
            return
        x, y = self.at(s.x, s.y)
        d, t, C = s.face, s.t, pygame.draw.circle
        if s.kind == 'flare':
            for i, (r, c) in enumerate(((11, '#c02828'), (8, '#f87830'), (5, '#f8e080'), (3, '#ffffff'))):
                C(out, c, (x + d * i * 1.2, y), r + (t // 2 + i) % 2)
            if t % 2: self.parts.append([s.x - d * 8, s.y, -d * random.random(), random.uniform(-.8, .4), 16, random.choice(('#f8a040', '#f85030', '#a0a0a8')), 2, -.02])
        elif s.kind == 'hook':
            hx, hy = self.at(s.own.x + 34 * s.own.face, s.own.y - 66)
            pygame.draw.line(out, '#282430', (hx, hy + 1), (x, y + 1), 3); pygame.draw.line(out, '#d8d0c0', (hx, hy), (x, y))
            C(out, '#282430', (x, y), 6); C(out, '#f0b030', (x, y), 4); C(out, '#282430', (x + d * 2, y), 2)
        elif s.kind == 'star':
            a = t * .7
            pts = [(round((x + cos(a + i * pi / 4) * (9 if i % 2 == 0 else 3)) / 2) * 2, round((y + sin(a + i * pi / 4) * (9 if i % 2 == 0 else 3)) / 2) * 2) for i in range(8)]
            pygame.draw.polygon(out, '#fcfcfc', pts); pygame.draw.polygon(out, '#000000', pts, 1); C(out, '#000000', (x, y), 2)
        elif s.kind == 'moon':
            grow = min(1, t / 6)
            for r, c, o in ((34, '#2848a0', 0), (31, '#58a8f0', 2), (27, '#e0f8ff', 5)):
                pts = [(x + d * (cos(a / 10) * r - 20), y + sin(a / 10) * r * grow) for a in range(-13, 14, 2)] + [(x + d * (cos(a / 10) * r * .62 - 14 + o), y + sin(a / 10) * r * .8 * grow) for a in range(13, -14, -2)]
                pygame.draw.polygon(out, c, pts)
        elif s.kind == 'quake':
            for i in range(4):
                h = (9, 20, 14, 6)[i] + (t + i) % 3 * 2
                bx = x + d * (i * 8 - 16)
                pygame.draw.polygon(out, '#301820', [(bx - 7, y + 9), (bx + d * 3, y + 8 - h - 2), (bx + 7, y + 9)]); pygame.draw.polygon(out, ('#f87028', '#f8c050')[(t // 2 + i) % 2], [(bx - 5, y + 8), (bx + d * 3, y + 8 - h), (bx + 5, y + 8)])
            if t % 3 == 0: self.parts.append([s.x, -2, random.uniform(-1, 1), -2.5, 18, '#806058', 3, .16])
        elif s.kind == 'feather':
            v = max(1, (s.vx ** 2 + s.vy ** 2) ** .5)
            a, b = s.vx / v, s.vy / v
            q = lambda l, n: (x + a * l - b * n, y + b * l + a * n)
            pygame.draw.polygon(out, '#283058', [q(-13, 0), q(-3, -6), q(12, 0), q(-3, 6)]); pygame.draw.polygon(out, '#f0f8ff', [q(-11, 0), q(-3, -4), q(10, 0), q(-3, 4)]); pygame.draw.line(out, '#80a8d8', q(-10, 0), q(8, 0))
        elif s.kind in ('round', 'rocket'):
            r = s.kind == 'rocket'
            q = (s.vx * (3 if r else 2), s.vy * (3 if r else 2))
            pygame.draw.line(out, '#f87020', (x - q[0], y - q[1]), (x, y), 7 if r else 4); pygame.draw.line(out, '#fff0a0', (x - q[0] * .6, y - q[1] * .6), (x, y), 4 if r else 2)
            if r: C(out, '#e0e0e8', (x, y), 5); self.parts.append([s.x, s.y, random.uniform(-.5, .5), -.4, 20, '#a8a0a8', 3, -.01])
        elif s.kind == 'clone':
            img, ox, oy = clone(self.g.f[s.own.side] is self.g.f[1] and self.body[1].alt)
            if s.face < 0:
                img = pygame.transform.flip(img, True, False)
            if t % 3:
                out.blit(img, (x - ox, y - oy))
        elif s.kind == 'grenade':
            a = t * .35
            C(out, '#181c14', (x, y), 7); C(out, '#587040', (x, y), 5); C(out, '#98b068', (x - 2, y - 2), 2); pygame.draw.line(out, '#d8c060', (x, y), (x + cos(a) * 9, y + sin(a) * 9), 2)
            if t % 3 == 0: self.parts.append([s.x, s.y, 0, -.3, 14, '#b0b0a8', 2, -.01])
        elif s.kind == 'mine':
            out.fill('#181c14', (x - 11, y - 6, 22, 7)); out.fill('#607048', (x - 10, y - 5, 20, 3)); out.fill('#384028', (x - 10, y - 2, 20, 2)); out.fill('#181c14', (x - 3, y - 9, 6, 3))
            out.fill('#f84038' if t % 24 < 8 else '#702020', (x - 2, y - 8, 4, 2))
        elif s.kind == 'arrow':
            q = (s.vx * 3.4, s.vy * 3.4)
            pygame.draw.line(out, '#281820', (x - q[0], y - q[1]), (x, y), 3); pygame.draw.line(out, '#d8b078', (x - q[0], y - q[1]), (x, y)); C(out, '#e8f0f8', (x, y), 2); C(out, '#e04040', (x - q[0], y - q[1]), 2)
        elif s.kind == 'ember':
            h = 74 * sin(min(1, (t + 2) / s.life) * pi) ** .6
            for w, c in ((14, '#902020'), (10, '#e85828'), (6, '#f8b840'), (3, '#fff0b0')):
                pygame.draw.polygon(out, c, [(x - w, y + 3), (x - w * .9, y - h * .45), (x + (t % 4 - 2) * 2, y - h * (.8 + w / 70)), (x + w * .9, y - h * .5), (x + w, y + 3)])
        elif s.kind == 'ray':
            for h, c in ((6, '#107848'), (4, '#58f8a0'), (2, '#f0fff0')):
                out.fill(c, (x - 24, y - h + t % 2, 48, h * 2 - 1))
            for i in range(4): out.fill('#58f8a0', (x - d * (30 + i * 8), y - 5 + (i * 5 + t) % 10, 4, 2))
        elif s.kind == 'block':
            c, dark = (('#38c8f0', '#1878a0'), ('#f8d038', '#a87818'), ('#c060e8', '#682890'), ('#f07038', '#983818'))[s.shape]
            for i, j in (((0, 0), (1, 0), (2, 0), (3, 0)), ((1, 0), (2, 0), (1, 1), (2, 1)), ((0, 0), (1, 0), (2, 0), (1, 1)), ((0, 0), (1, 0), (2, 0), (2, 1)))[s.shape]:
                q = (int(x - 24 + i * 12), int(y - 12 + j * 12))
                out.fill('#100818', (*q, 13, 13)); out.fill(dark, (q[0] + 1, q[1] + 1, 11, 11)); out.fill(c, (q[0] + 1, q[1] + 1, 9, 9)); out.fill('#ffffff', (q[0] + 2, q[1] + 2, 3, 2))
            mx, my = self.at(s.x); out.fill(c, (mx - 20, my, 40, 1 + t % 2))
        elif s.kind == 'invader':
            rows = (('00100100', '00011000', '00111100', '01011010', '11111111', '10111101', '10100101', '00100100'), ('00100100', '10011001', '10111101', '11011011', '11111111', '00111100', '00100100', '01000010'))[t // 8 % 2]
            c = ('#58f8a0', '#f860a8', '#58c8f8')[int(-s.y - 20) // 32 % 3]
            for j, r in enumerate(rows):
                for i, b in enumerate(r):
                    if b == '1': out.fill(c, (int(x) - 12 + i * 3, int(y) - 12 + j * 3, 3, 3))
        elif s.kind == 'vial':
            a = t * .4
            q = lambda l, n: (x + cos(a) * l - sin(a) * n, y + sin(a) * l + cos(a) * n)
            C(out, '#182018', q(2, 0), 7); C(out, '#70d850', q(2, 0), 5); C(out, '#d8f8b0', q(1, -2), 2); pygame.draw.line(out, '#182018', q(-3, 0), q(-10, 0), 5); pygame.draw.line(out, '#c89058', q(-7, 0), q(-10, 0), 3)
        elif s.kind == 'cloud':
            k = min(1, t / 8, (s.life - t) / 14)
            sw = pygame.Surface((92, 66), pygame.SRCALPHA)
            for r0, c in ((1, (40, 88, 40, 120)), (.74, (96, 168, 56, 120)), (.42, (184, 232, 104, 110))):
                for i in range(7):
                    C(sw, c, (46 + 25 * cos(i * 2.4 + t * .03), 44 - 13 * abs(sin(i * 1.7 + t * .04)) - i), max(1, (15 - i % 3 * 3) * r0 * k))
            out.blit(sw, (x - 46, y - 56))
            if t % 9 == 0: self.parts.append([s.x + random.uniform(-24, 24), -8, 0, -.5, 30, random.choice(('#a8e068', '#589838')), 2, -.01])
        elif s.kind == 'crow':
            f, u = (t // 3 + int(s.y)) % 4, 1.25 if s.sup else 1.1
            q = lambda i, j: (x + d * i * u, y + j * u)
            up = (-13, -5, 9, 0)[f]
            pygame.draw.polygon(out, '#100c18', [q(-14, -3), q(-6, -3), q(4, -4), q(9, -3), q(15, 0), q(8, 2), q(-4, 4), q(-15, 2)]); pygame.draw.polygon(out, '#2c2840', [q(-6, -2), q(5, -2), q(-1, up), q(-10, up * .9)]); pygame.draw.line(out, '#6c6890', q(5, -2), q(-1, up)); pygame.draw.polygon(out, '#e0b040', [q(10, -2), q(16, 0), q(10, 1)])
            out.fill('#f04030', (*q(8, -2), 2, 2))
            if t % 8 == 0: self.parts.append([s.x, s.y, -d * .4, .3, 26, '#201c30', 2, .02])
        elif s.kind == 'twister':
            for i in range(11):
                w, yy = 5 + i * 2.5, y - i * 7.4
                xx = x + sin(t * .35 + i * .7) * (2 + i * .4)
                pygame.draw.ellipse(out, ('#805038', '#a87048')[i % 2], (xx - w, yy - 6, w * 2, 9)); pygame.draw.ellipse(out, ('#d8a068', '#f0c890')[(i + t // 3) % 2], (xx - w + 2, yy - 5, w * 2 - 5, 4))
            if t % 2: self.parts.append([s.x + random.uniform(-14, 14), -random.uniform(0, 60), random.uniform(-2, 2), -.8, 18, '#e8c088', 2, .04])
        elif s.kind == 'hand':
            z = s.big
            h = sin(min(1, (t + 1) / s.life) * pi) ** .5
            top = y - 82 * z * h
            for w, c in ((15, '#282060'), (12, '#5058c8'), (6, '#98a8f0')):
                w *= z
                pygame.draw.polygon(out, c, [(x - w * .5, y + 3), (x - w * .9, (y + top) / 2 + 6), (x - w, top + 14 * z), (x + w, top + 14 * z), (x + w * .9, (y + top) / 2 - 6), (x + w * .5, y + 3)])
            for w, c in ((3, '#282060'), (0, '#5058c8')):                      # palm, fingers, thumb
                C(out, c, (x, top + 14 * z), 13 * z + w)
                for i in range(4): pygame.draw.line(out, c, (x + (i - 1.5) * 6.4 * z, top + 8 * z), (x + (i - 1.5) * 8.4 * z, top - (8 + (i in (1, 2)) * 4) * z * h), int(5 * z + w * 1.6))
                pygame.draw.line(out, c, (x - d * 9 * z, top + 16 * z), (x - d * 19 * z, top + 6 * z), int(5 * z + w * 1.6))
            C(out, '#98a8f0', (x - 3 * z, top + 11 * z), 6 * z); pygame.draw.line(out, '#f0c048', (x - 13 * z, top + 27 * z), (x + 13 * z, top + 27 * z), int(5 * z))
        elif s.kind == 'wave':
            g = min(1, t / 7, (s.life - t + 4) / 12)
            for w, k, c in ((0, 0, '#0c4878'), (3, 4, '#2890c0'), (7, 10, '#78d8e8')):
                pts = [(-26 + w, 3), (-18 + w, -14 + k * .6), (-4, -36 + k), (12 - w * .4, -46 + k), (22 - w, -38 + k), (12 - w * .6, -32 + k), (10 - w * .4, -16 + k * .4), (20 - w, 3)]
                pygame.draw.polygon(out, c, [(x + d * i, y + j * g) for i, j in pts])
            for i in range(4): C(out, '#f0ffff', (x + d * (8 + i * 5), y + (-44 + i * 3 + (t + i) % 3) * g), 3)
            self.parts.append([s.x + d * 14, -40 * g, -d * random.random() * 2, -1.4, 18, random.choice(('#f0ffff', '#78d8e8')), 2, .14])
        elif s.kind == 'bubble':
            r = 17 + 1.5 * sin(t * .2)
            yy = y + 3 * sin(t * .09)
            sw = pygame.Surface((44, 44), pygame.SRCALPHA)
            C(sw, (96, 208, 232, 70), (22, 22), r); C(sw, (200, 248, 255, 210), (22, 22), r, 2); C(sw, (255, 255, 255, 230), (15, 14), 4); C(sw, (255, 255, 255, 160), (29, 30), 2)
            out.blit(sw, (x - 22, yy - 22))
        elif s.kind == 'whale':
            a = -.55 + 1.1 * t / s.life
            up = 64 * sin(min(1, t / s.life) * pi)
            img = pygame.transform.rotate(whale(), -a * 57)
            img = img if d > 0 else pygame.transform.flip(img, True, False)
            keep = out.get_clip()
            out.set_clip((0, 0, SW, FLOOR + 5 + self.oy)); out.blit(img, (x - img.get_width() / 2, FLOOR + 6 - up - img.get_height() / 2)); out.set_clip(keep)
            for i in range(3): self.parts.append([s.x + random.uniform(-70, 70), -2, random.uniform(-2.5, 2.5), random.uniform(-6, -2), 28, random.choice(('#f0ffff', '#78d8e8', '#2890c0')), 3, .2])
            for i in range(8):
                w = 12 + (i * 7 + t) % 9; pygame.draw.ellipse(out, ('#2890c0', '#a8e8f0')[i % 2], (x - 92 + i * 23, FLOOR - 4 + self.oy, w * 2, 9))
        elif s.kind == 'lava':
            h = 170 * sin(min(1, t / s.life) * pi) ** .6
            for w, c in ((17, '#a02018'), (13, '#f05820'), (8, '#f8b038'), (4, '#fff8c0')):
                w += (t % 4) / 2
                pygame.draw.polygon(out, c, [(x - w, y + 4), (x - w * .8, y - h * .8), (x + (t % 3 - 1) * 3, y - h * (.92 + w / 200)), (x + w * .8, y - h * .8), (x + w, y + 4)])
            self.parts.append([s.x + random.uniform(-12, 12), -h * random.random(), random.uniform(-2, 2), -3, 20, random.choice(('#f8d060', '#f06020')), 2, .15])

    def effect(self, out, f):
        kind, x, y, t, n, big, away = f
        if kind == 'heli':
            hx, hy = self.at(x + big * (-154 + t * 6.33), y + sin(t * .1) * 3)
            img = heli(t // 2 % 4)
            img = img if big > 0 else pygame.transform.flip(img, True, False)
            out.blit(img, (hx - img.get_width() / 2, hy - 34))
            return
        x, y = self.at(x, y)
        k = t / n
        if kind == 'star':
            r = (12 + big * 7) * (1 - k * .55)
            for q, c in ((1.25, '#f05820'), (1, '#f8d848'), (.6, '#ffffff')):
                m = 8 if big > 1 else 6
                pts = [(x + cos(i * pi / m + big + away) * r * q * (1 if i % 2 == 0 else .34), y + sin(i * pi / m + big + away) * r * q * (1 if i % 2 == 0 else .34)) for i in range(m * 2)]
                pygame.draw.polygon(out, c, pts)
        elif kind == 'ring':
            pygame.draw.circle(out, '#a8e8f8', (x, y), 5 + k * 13 * big, max(1, int(4 * (1 - k)) + 1)); pygame.draw.circle(out, '#ffffff', (x, y), 3 + k * 9 * big, 1)
        elif kind == 'boom':
            for i, c in enumerate(('#702020', '#e85020', '#f8b840', '#fff8d0')):
                r = (44 - i * 9) * sin(min(1, k * 1.2) * pi) ** .5 if k < .83 else 0
                if r > 1: pygame.draw.circle(out, c, (x + sin(i * 2 + t) * 3, y - k * 16), r)
        elif kind == 'slash':
            w = 7 * (1 - k)
            y -= 8
            pygame.draw.polygon(out, '#58a8f0', [(0, y + 26 * away), (SW / 2, y - w - 1), (SW, y - 26 * away), (SW / 2, y + w + 1)]); pygame.draw.polygon(out, '#ffffff', [(0, y + 26 * away), (SW / 2, y - w * .5), (SW, y - 26 * away), (SW / 2, y + w * .5)])

    def draw(self, out, hud=True):
        g, st = self.g, stage.get(self.place)
        self.ox = random.uniform(-1, 1) * self.quake * .5
        self.oy = random.uniform(-1, 1) * self.quake * .6
        st.draw(out, self.cam - self.ox, self.clock, g.phase in ('ko', 'over', 'next'))
        if self.dark > .05:
            v = int(255 - 175 * self.dark)
            out.fill((v, v, min(255, v + 24)), special_flags=pygame.BLEND_RGB_MULT)
            if g.flash and self.cut:
                out.blit(rays(SIDE[self.cut[0]], self.clock // 3 % 6), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        order = [1, 0] if g.f[0].move or g.f[0].st == 'throwing' else [0, 1]
        if g.f[0].st == 'throwing': order = [0, 1] if g.f[0].grabbed == 'toss' else [1, 0]
        sprites = {}
        for i in order:
            f, b = g.f[i], self.body[i]
            s, ox, oy = b.sprite(self.clock)
            box = s.get_bounding_rect()
            s, ox, oy = s.subsurface(box).copy(), ox - box.x, oy - box.y
            if f.form != 'kage' or f.cid == 'glitch':        # the 8-bit world has no lighting
                relight(s, self.place)
            jig = ((self.clock % 2) * 4 - 2) if g.stop and f.st in ('hit', 'air', 'block') and not g.flash else 0
            x, y = self.at(f.x + jig, f.y)
            hidden = f.move and (f.form == 'kage' and f.key == '2s' and 9 <= f.mt < 18 or f.form == 'safira' and f.key == '6s' and 6 <= f.mt < 15)
            sprites[i] = (s, x - ox, y - oy, hidden)
            if hidden: continue
            if f.form == 'kage' and st.retro:
                w = 26 + f.y / 10
                pygame.draw.ellipse(out, '#000000', (x - w, FLOOR - 3 + self.oy, w * 2, 7))
            else:
                shadow(out, s, x - ox, y, oy, -f.y, FLOOR + self.oy, {'deck': -.9, 'castle': 1.1, 'base': -1.2, 'beach': .4}.get(self.place, .5))
            if st.mirror:
                m = pygame.transform.flip(s, False, True)
                m.set_alpha(st.mirror)
                out.blit(m, (x - ox, FLOOR - (s.get_height() - oy) - f.y + self.oy))
        for gh in self.ghosts:
            gh[3] -= not g.stop and not g.flash
            gh[0].set_alpha(gh[3] * 11)
            out.blit(gh[0], (gh[1] - self.cam, gh[2]))
        self.ghosts = [gh for gh in self.ghosts if gh[3] > 0]
        for i in order:
            s, x, y, hidden = sprites[i]
            if hidden: continue
            f, b = g.f[i], self.body[i]
            if len(b.trail) > 1:
                tr = [(self.at(*p[0]), self.at(*p[1])) for p in b.trail]
                cols = ('#fcfcfc', '#3cbcfc') if f.form == 'kage' else ('#ffffff', '#a8d8f8') if f.form in ('ren', 'oyuki', 'shogun') else ('#fff8d0', '#f8b850')
                sw = pygame.Surface((SW, SH), pygame.SRCALPHA)
                for j in range(len(tr) - 1):
                    pygame.draw.polygon(sw, (*quant(cols[1], 16), 60 + 30 * j), [tr[j][0], tr[j + 1][0], tr[j + 1][1], tr[j][1]])
                    pygame.draw.line(sw, (*quant(cols[0], 16), 90 + 30 * j), tr[j][0], tr[j + 1][0], 2)
                out.blit(sw, (0, 0))
            m = f.move
            if not g.stop and not g.flash and m and self.clock % 3 == 0 and (m.tier == 4 or m.vx and m.vx[0] <= f.mt < m.vx[1] and m.vx[2] > 4) or f.st == 'dash' and self.clock % 4 == 0:
                gh = s.copy(); gh.fill((*pygame.Color('#3858c8' if m is None or m.tier < 4 else '#c86820')[:3], 0), special_flags=pygame.BLEND_RGBA_ADD)
                self.ghosts.append([gh, x + self.cam, y, 12])
            if self.struck and f.st in ('hit', 'air') and not g.flash:
                s.fill((84, 76, 66), special_flags=pygame.BLEND_RGB_ADD)                    # struck: a flash of white
            if f.inv and f.st in ('idle', 'walk', 'crouch') and self.clock % 4 < 2: s.set_alpha(150)
            if f.move and f.move.counter and f.mt < f.move.su + f.move.ac and self.clock % 6 < 3 or (f.move and f.move.armor and not f.armored and f.move.armor[0] <= f.mt < f.move.armor[1] and self.clock % 6 < 3):
                s.fill((50, 60, 90), special_flags=pygame.BLEND_RGB_ADD)
            out.blit(s, (x, y))
            if g.flash and self.cut and self.cut[0] == i:
                q = self.at(f.x, f.y - 60)
                pygame.draw.circle(out, '#f8f0a0', q, 6 + (44 - g.flash) * 3, 2); pygame.draw.circle(out, '#ffffff', q, max(1, 40 - (44 - g.flash) * 2), 1)
        for s in g.shots:
            if s.delay <= 0 and s.kind in GLOW:
                c, r = GLOW[s.kind]
                x, y = self.at(s.x, s.y)
                r += 3 * (self.clock % 3)
                shine(out, x, FLOOR + 4, r * 1.2, c, .28)
                self.shot(out, s)
                shine(out, x, y - (45 if s.kind in ('lava', 'ember') else 34 if s.kind in ('twister', 'hand', 'cloud', 'wave') else 0), r, c)
            else:
                self.shot(out, s)
        for f in self.fx:
            k = 1 - f[3] / f[4]
            x, y = self.at(f[1], f[2])
            if f[0] in ('star', 'boom') and k > .15:
                shine(out, x, y, (26 + 13 * f[5]) * k + 10, '#a05820' if f[0] == 'star' else '#c05818'); shine(out, x, FLOOR + 4, (30 + 14 * f[5]) * k + 8, '#603410', .26)
            elif f[0] == 'ring':
                shine(out, x, y, 16 + 9 * f[5], '#205878')
            self.effect(out, f)
        for p in self.parts:
            x, y = self.at(p[0], p[1])
            v = abs(p[2]) + abs(p[3])
            if v > 2.2 and p[7] >= 0:                        # fast sparks stretch out along their path
                pygame.draw.line(out, p[5], (x, y), (x - p[2] * 2.4, y - p[3] * 2.4), max(1, p[6] - 1))
            else:
                out.fill(p[5], (x, y, p[6], p[6]))
        st.close(out, self.cam - self.ox)
        out.blit(vignette(), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        if self.white:
            v = self.white * 22
            out.fill((v, v, v), special_flags=pygame.BLEND_RGB_ADD)
        for w in self.words:
            t = text(w[0], w[4], 1)
            x, y = self.at(w[1], w[2])
            out.blit(t, (max(2, min(SW - t.get_width() - 2, x - t.get_width() / 2)), y))
        if self.cut:
            self.cutin(out)
        if hud:
            self.hud(out)

    def cutin(self, out):
        side, name, t = self.cut
        slide = min(1, t / 7) if t < 42 else max(0, 1 - (t - 42) / 8)
        f = self.g.f[side]
        img = portrait(f.cid if f.cid == 'glitch' else f.form, 84, bool(side) and self.body[1].alt)
        band = pygame.Surface((SW, 58), pygame.SRCALPHA)
        band.fill((16, 8, 28, 215)); band.fill(SIDE[side], (0, 0, SW, 2)); band.fill(SIDE[side], (0, 56, SW, 2))
        for i in range(16):
            band.fill((255, 255, 255, 70), ((i * 97 + t * 23 * (1 if side else -1)) % SW, 5 + i * 13 % 48, 40, 1))
        x = -SW + SW * slide if side == 0 else SW - SW * slide
        out.blit(band, (x, 54))
        img2 = pygame.transform.flip(img, True, False) if side else img
        out.blit(img2, (x + (20 if side == 0 else SW - 104), 54 - 14 + 0), (0, 0, 84, 70))
        n = fancy(name, 3 if len(name) < 13 else 2, GOLD if side == 0 else BLOOD)
        out.blit(n, (x + (120 if side == 0 else SW - 120 - n.get_width()), 70))

    def hud(self, out):
        g = self.g
        for i, f in enumerate(g.f):
            w, x = 186, 30 if i == 0 else SW - 30 - 186
            pygame.draw.rect(out, '#180c20', (x - 3, 11, w + 6, 15)); pygame.draw.rect(out, '#f8f0e0', (x - 2, 12, w + 4, 13), 1); pygame.draw.rect(out, '#501828', (x, 14, w, 9))
            for v, cols in ((f.lag, ('#e84030', '#c02028')), (f.hp, ('#f8f088', '#f8c030', '#e89020') if f.hp > f.maxhp * .28 or self.clock % 16 < 8 else ('#f8a088', '#f86030', '#c83020'))):
                n = round(w * v / f.maxhp)
                for r, c in enumerate(cols):
                    h = 9 // len(cols)
                    out.fill(c, (x + (w - n if i == 0 else 0), 14 + r * h, n, 9 - r * h))
                if n > 2:
                    bx = x + (w - n if i == 0 else 0)
                    out.fill('#fffce0' if v == f.hp else '#f8a090', (bx, 15, n, 1)); out.fill(cols[-1] if v != f.hp else '#a85010', (bx, 22, n, 1)); out.fill('#ffffff', (bx if i == 0 else bx + n - 2, 14, 2, 9))
            q = portrait(f.form if f.twin else f.cid, 26, i == 1 and self.body[1].alt)
            pygame.draw.rect(out, '#180c20', (2 if i == 0 else SW - 28, 8, 26, 26)); pygame.draw.rect(out, '#384878', (3 if i == 0 else SW - 27, 9, 24, 24))
            out.blit(pygame.transform.flip(q, bool(i), False), (3 if i == 0 else SW - 27, 9), (1, 1, 24, 24)); pygame.draw.rect(out, SIDE[i], (2 if i == 0 else SW - 28, 8, 26, 26), 1)
            nm = text(info(f.cid).name + (' - ' + f.d.name if f.cid == 'glitch' else ''), '#ffffff') if not f.twin else text('Ren + Kage: ' + f.d.name, '#ffffff')
            out.blit(nm, (x if i == 0 else x + w - nm.get_width(), 28))
            for r in range(g.need):
                cx = x + w - 6 - r * 12 if i == 0 else x + 6 + r * 12
                pygame.draw.circle(out, '#180c20', (cx, 32), 5); pygame.draw.circle(out, '#f8d038' if f.wins > r else '#504058', (cx, 32), 3)
            mw, mx = 110, 26 if i == 0 else SW - 136
            pygame.draw.rect(out, '#180c20', (mx - 2, 257, mw + 4, 8)); part = f.meter % 100 / 100 if f.meter < 300 else 1
            out.fill('#283060', (mx, 259, mw, 4))
            n, full = int(mw * part), int(f.meter // 100)
            c = ('#38a0e8', '#48e0c0', '#f8d038', '#f880d0')[full]
            if full: out.fill(('#38a0e8', '#48e0c0', '#f8d038')[full - 1], (mx, 259, mw, 4))
            out.fill(c, (mx + (0 if i == 0 else mw - n), 259, n, 4))
            lv = text(str(full), '#f8f8f8' if not full or self.clock % 20 < 10 else '#f8d038', 2)
            out.blit(lv, (mx - 18 if i == 0 else mx + mw + 7, 252))
            h, dmg, left = self.tally[i]
            if left and h > 1:
                s = min(0, (left - 62) * -8) if left > 62 else 0
                a, b = fancy(str(h), 3), text('hits', '#f8f0d0'); c2 = text(f'{dmg:.0f}', '#f8a060')
                bx = 14 + s if i == 0 else SW - 66 - s
                out.blit(a, (bx, 60)); out.blit(b, (bx + a.get_width() + 2, 64)); out.blit(c2, (bx + a.get_width() + 2, 75))
        t = 'oo' if g.training else str(-(-g.time // 60)).zfill(2)
        center(out, fancy(t, 2, GOLD if g.time > 600 or g.training else BLOOD), 9)
        if g.phase == 'intro':
            last = g.need > 1 and g.f[0].wins == g.f[1].wins == g.need - 1
            if 14 < g.pt < 78:
                center(out, fancy(self.label if self.label else 'PRACTICE' if g.training else 'FINAL ROUND' if last else f'ROUND {g.round}', 4 if len(self.label) < 14 else 3), 96 - max(0, 22 - g.pt) * 6)
        elif g.phase == 'fight' and g.pt < 38 and not self.cut:
            center(out, fancy('FIGHT!', 5 if g.pt < 32 else 6, BLOOD), 88)
        elif g.phase in ('ko', 'next', 'over'):
            if g.pt < 128:
                center(out, fancy(g.why if g.why != 'PERFECT' else 'K.O.', 6 if len(g.why) < 8 else 4, BLOOD), 84)
            elif g.winner:
                center(out, fancy(info(g.winner.cid).name + ' WINS', 4), 78)
                if g.why == 'PERFECT': center(out, fancy('PERFECT', 3, ICE), 118)
            else:
                center(out, fancy('DRAW', 4, ICE), 84)
