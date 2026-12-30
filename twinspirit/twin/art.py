"""All the art. The samurai's world is a 16-bit sunset, the ninja's an 8-bit night; the level underneath is the same."""
import math
import random

import numpy as np
import pygame

from .level import FLOOR, H, T
from .pixel import SCALE, SIZE, Pen, bayer, gradient, haze, quant

DARK, STEEL, SKIN, GOLD, RED = '#20202c', '#d8e0e8', '#e8b888', '#f8c030', '#d02828'
SKY = {
    'sunset': {16: [(0, '#402858'), (.35, '#a84058'), (.6, '#f08048'), (.8, '#f8c878'), (1, '#f8e0a8')], 8: [(0, '#000000'), (.5, '#0000bc'), (.85, '#4428bc'), (1, '#6844fc')]},
    'harbour': {16: [(0, '#285078'), (.4, '#5090a8'), (.7, '#b8d0b0'), (1, '#f8e0b0')], 8: [(0, '#000000'), (.6, '#004058'), (1, '#008888')]},
    'snow': {16: [(0, '#6080b0'), (.5, '#a8c0d8'), (1, '#f0f0f0')], 8: [(0, '#000000'), (.6, '#0000bc'), (1, '#0078f8')]},
    'ember': {16: [(0, '#180818'), (.4, '#581828'), (.7, '#c03820'), (1, '#f8a030')], 8: [(0, '#000000'), (.5, '#000000'), (.75, '#940084'), (1, '#a80020')]},
}
#              far, mid, mid edge, 16-bit haze, then the same for 8-bit
HILLS = {
    'sunset': {16: ('#a05870', '#683858', '#8c4c68', '#f8c080', '#e87850'), 8: ('#0000bc', '#000000', '#4428bc')},
    'harbour': {16: ('#6890a0', '#38586c', '#5c8090', '#c8d8b8', '#80a8a8'), 8: ('#004058', '#000000', '#008888')},
    'snow': {16: ('#90a8c8', '#587090', '#e8f0f8', '#e0e8f0', '#b0c4d8'), 8: ('#0000bc', '#000000', '#a4e4fc')},
    'ember': {16: ('#702030', '#301020', '#a03828', '#d05028', '#a03020'), 8: ('#940084', '#000000', '#f83800')},
}
#         soil, dots, turf, lit edge
EARTH = {
    'sunset': {16: ('#6c4840', '#4c3038', '#58803c', '#a0b850'), 8: ('#503000', '#000000', '#00a800', '#b8f818')},
    'harbour': {16: ('#687078', '#485058', '#889098', '#c0c8c8'), 8: ('#7c7c7c', '#000000', '#bcbcbc', '#f8f8f8')},
    'snow': {16: ('#586078', '#404860', '#c8d8e8', '#f8f8f8'), 8: ('#0000bc', '#000000', '#a4e4fc', '#f8f8f8')},
    'ember': {16: ('#483040', '#302030', '#785048', '#d08850'), 8: ('#881400', '#000000', '#ac7c00', '#fca044')},
}
#          body       light      dark       hat        kind of hat
LOOK = {
    'samurai': ('#b82830', '#f0c040', '#601020', '#383848', 'horns'),
    'guard':   ('#4c6848', '#90a870', '#2c3c30', '#c8a060', 'cone'),
    'archer':  ('#806038', '#c8a068', '#483420', '#c8a060', 'band'),
    'captain': ('#3060a0', '#80b8e0', '#183058', '#d8a830', 'horns'),
    'shield':  ('#705048', '#b89078', '#40282c', '#606878', 'cone'),
    'oyuki':   ('#d8e0f0', '#d02840', '#7080a8', '#202030', 'hair'),
    'abbot':   ('#d87828', '#f8d060', '#803818', '#e8b888', 'bald'),
    'shogun':  ('#282830', '#f0b830', '#101018', '#d8a830', 'demon'),
    'shade':   ('#7038a0', '#d090f8', '#381858', '#281040', 'hood'),
    'lord':    ('#382848', '#a060c0', '#181020', '#c03030', 'demon'),
}


def fighter(p, kind, pose, step=0):
    """Armoured figure, about 52 units tall, facing right."""
    B, L, D, C, hat = LOOK[kind]
    stride = (0, 7, 0, -7)[step] if pose == 'run' else {'dash': 12, 'jump': 5, 'strike': 9, 'wind': 6, 'guard': 6}.get(pose, 3)
    lean = {'dash': 7, 'strike': 5, 'stagger': -6, 'wind': -2, 'run': 2}.get(pose, 0)
    low = 3 if pose in ('dash', 'strike', 'stagger', 'guard') else 0
    hip, sh = -20 + low, -38 + low
    if pose == 'asleep':
        p.ell(0, -8, 15, 9, B); p.rect(-10, -6, 22, 6, D); p.circ(12, -16, 6, SKIN); p.poly((2, -18, 22, -20, 12, -27), C)
        return
    p.line(-2, hip, -stride, -2, 7, D); p.line(2, hip, stride, -2, 7, D)
    p.rect(-stride - 3, -3, 9, 3, DARK); p.rect(stride - 3, -3, 9, 3, DARK)
    p.poly((-9, hip + 6, 9, hip + 6, 7 + lean, sh, -7 + lean, sh), B)
    for y in (hip + 1, hip - 5):
        p.line(-7 + lean * .4, y, 7 + lean * .4, y, 2, L)
    p.poly((-11, hip + 9, -3, hip + 9, -2, hip, -8, hip), B); p.poly((11, hip + 9, 3, hip + 9, 2, hip, 8, hip), B)
    hx, hy = lean * 1.3 + 1, sh - 6
    p.circ(hx, hy, 6, SKIN); p.rect(hx + 2, hy - 2, 4, 2, DARK)
    if hat == 'cone':
        p.poly((hx - 12, hy - 2, hx + 12, hy - 2, hx, hy - 12), C)
    elif hat == 'band':
        p.rect(hx - 6, hy - 6, 11, 3, RED); p.poly((hx - 6, hy - 6, hx + 5, hy - 6, hx, hy - 10), DARK)
    elif hat == 'hair':
        p.poly((hx - 7, hy - 6, hx + 5, hy - 7, hx - 1, hy - 1, hx - 6, hy + 20, hx - 13, hy + 18), C); p.circ(hx - 5, hy - 9, 4, C); p.line(hx - 11, hy - 12, hx + 1, hy - 8, 2, GOLD)
    elif hat == 'bald':
        p.rect(hx - 6, hy - 2, 13, 4, '#f8f8f8'); p.poly((hx - 6, hy + 2, hx - 14, hy + 9, hx - 11, hy + 11, hx - 4, hy + 5), '#f8f8f8'); p.poly((hx, hy + 5, hx + 7, hy + 3, hx + 5, hy + 14), '#e8e8e8')
        for k in range(5):
            p.circ(lean - 7 + k * 3.6, sh + 4 + (2 - abs(k - 2)) * 4, 2, '#583018')
    elif hat == 'hood':
        p.poly((hx - 9, hy + 6, hx - 8, hy - 6, hx, hy - 11, hx + 8, hy - 5, hx + 7, hy - 3, hx + 1, hy - 3, hx + 1, hy + 3, hx + 6, hy + 6), C); p.rect(hx + 3, hy - 2, 4, 2, '#f8f840')
    else:
        p.poly((hx - 9, hy + 2, hx - 7, hy - 7, hx + 1, hy - 10, hx + 7, hy - 6, hx + 7, hy - 3, hx - 4, hy - 3), C)
        p.line(hx + 3, hy - 7, hx + 10, hy - 15, 2, GOLD); p.line(hx + 1, hy - 8, hx - 3, hy - 17, 2, GOLD)
        if hat == 'demon':
            p.rect(hx + 1, hy - 2, 6, 7, RED); p.rect(hx + 3, hy - 1, 3, 2, '#f8f840')
    p.poly((lean - 12, sh + 8, lean - 9, sh - 2, lean - 2, sh - 2, lean - 3, sh + 8), L)
    # arms and weapon
    ax, ay = lean + 3, sh + 4
    if kind in ('archer', 'oyuki'):
        p.line(ax, ay, ax + 11, ay - 1, 4, B)
        p.path((ax + 9, ay - 18, ax + 16, ay - 9, ax + 17, ay, ax + 16, ay + 9, ax + 9, ay + 18), 2, '#c88040')
        back = ax - 5 if pose == 'wind' else ax + 9
        p.path((ax + 9, ay - 18, back, ay, ax + 9, ay + 18), 1, STEEL)
        if pose == 'wind':
            p.line(back, ay, ax + 20, ay, 1, STEEL)
        return
    ang = {'wind': -2.3, 'strike': .35, 'guard': -1.35, 'dash': 2.7, 'stagger': 1.2, 'jump': -.8, 'raise': -1.9}.get(pose, .9 if kind == 'samurai' else -1.1)
    gx, gy = {'wind': (-2, -7), 'strike': (14, 0), 'guard': (13, 4), 'dash': (-7, 6), 'raise': (4, -8)}.get(pose, (9, 9))
    gx, gy = ax + gx, ay + gy
    p.line(ax - 2, ay, gx, gy, 5, B); p.circ(gx, gy, 2.5, SKIN)
    n = 38 if kind in ('lord', 'shogun') else 32
    c, s = math.cos(ang), math.sin(ang)
    if kind == 'abbot':                        # a staff, held at the middle
        p.line(gx - c * 26, gy - s * 26, gx + c * 36, gy + s * 36, 4, '#a06830'); p.circ(gx + c * 36, gy + s * 36, 5, GOLD); p.circ(gx + c * 36, gy + s * 36, 2, DARK)
        return
    p.line(gx - c * 7, gy - s * 7, gx, gy, 3, DARK); p.line(gx + c * 3, gy + s * 3, gx + c * n, gy + s * n, 2.5, STEEL); p.line(gx - s * 3 + c * 2, gy + c * 3 + s * 2, gx + s * 3 + c * 2, gy - c * 3 + s * 2, 2, GOLD)


def shield(p):
    p.poly((8, -48, 17, -46, 19, -26, 17, -6, 8, -4), '#8c5c38'); p.line(17, -45, 19, -26, 3, STEEL); p.line(19, -26, 17, -7, 3, STEEL); p.circ(14, -26, 4, GOLD)


def ninja(p, pose, step=0):
    B, L, D = '#3858c8', '#80a0f8', '#182880'
    scarf = lambda x, y: p.poly((x, y, x - 14, y - 3 + step % 2 * 4, x - 13, y + 3 + step % 2 * 4, x, y + 4), RED)
    head = lambda x, y: (p.circ(x, y, 6, B), p.rect(x, y - 2, 6, 3, SKIN), p.rect(x + 3, y - 2, 2, 2, DARK))
    if pose == 'crouch':
        scarf(2, -17); p.ell(-3, -9, 11, 7, B); p.line(-8, -5, -10 - step % 2 * 3, -1, 5, D); p.line(4, -5, 6 + step % 2 * 3, -1, 5, D); head(8, -17)
        return
    if pose == 'climb':
        k = (step % 2) * 6 - 3
        p.line(-3, -17, 6, -8 + k, 5, D); p.line(-3, -17, 5, -2 - k, 5, D); p.poly((-8, -15, 1, -15, 4, -30, -5, -30), B)
        p.line(0, -28, 9, -34 - k, 4, B); p.line(0, -27, 9, -25 + k, 4, L); scarf(-1, -31); head(1, -35)
        return
    if pose == 'hang':
        k = (step % 2) * 8 - 4
        p.line(0, -28, k, -43, 4, B); p.line(0, -28, -k, -43, 4, L); p.poly((-5, -28, 5, -28, 3, -14, -6, -14), B)
        p.line(-2, -15, -7, -7, 5, D); p.line(1, -15, 4, -4, 5, D); scarf(0, -28); head(3, -31)
        return
    stride = (0, 8, 0, -8)[step] if pose == 'run' else 9 if pose in ('jump', 'throw', 'stab') else 3
    lean = {'run': 5, 'throw': 4, 'stab': 7, 'jump': 2, 'zip': 6}.get(pose, 1)
    lift = 5 if pose == 'jump' else 0
    p.line(-1, -16, -stride, -2 - lift, 5, D); p.line(1, -16, stride, -2, 5, D)
    p.poly((-6, -14, 5, -14, 6 + lean, -29, -5 + lean, -29), B); p.line(-5 + lean * .3, -17, 5 + lean * .3, -17, 3, L)
    p.line(lean - 9, -32, lean + 1, -18, 2, STEEL)
    scarf(lean - 1, -30); head(lean + 2, -34)
    if pose == 'throw':
        p.line(lean + 2, -26, lean + 17, -29, 4, L)
    elif pose == 'stab':
        p.line(lean + 2, -25, lean + 13, -23, 4, L); p.line(lean + 13, -23, lean + 27, -23, 2, STEEL)
    elif pose == 'zip':
        p.line(lean, -26, lean + 6, -42, 4, L)
    else:
        p.line(lean, -27, lean + 5, -19, 4, L)


def star(p, step):
    q = p.sub(0, 0, step * .5)
    q.rect(-6, -1.5, 12, 3, STEEL); q.rect(-1.5, -6, 3, 12, STEEL)


def arrow(p):
    p.line(-14, 0, 10, 0, 2, '#c88040'); p.poly((8, -4, 16, 0, 8, 4), STEEL); p.rect(-15, -3, 6, 6, '#f8f8f8')


# ---- backdrop ----------------------------------------------------------------------------------
def sky(mode, theme):
    w, h = SIZE[mode]
    s = gradient(w, h, SKY[theme][mode], 14 if mode == 16 else 7, mode)
    k = SCALE[mode]
    disc = lambda x, y, r, c: pygame.draw.circle(s, quant(c, mode), (int(x * k), int(y * k)), int(r * k))
    if mode == 8:
        R = random.Random(4)
        for _ in range(70):
            s.fill((248, 248, 248) if R.random() < .5 else quant('#6888fc', 8), (R.randrange(w), R.randrange(int(h * .7)), 1, 1))
    if theme == 'sunset' and mode == 16:
        for r, c in ((74, '#f0905c'), (62, '#f8d890'), (54, '#f8f0c8')):
            disc(660, 250, r, c)
    elif theme == 'harbour' and mode == 16:
        disc(240, 190, 44, '#e8e8c8'); disc(240, 190, 38, '#f8f8e8')
    elif theme == 'snow' and mode == 16:
        disc(700, 130, 34, '#d8e4f0'); disc(700, 130, 28, '#f8f8f8')
    elif theme == 'ember':
        disc(480, 210, 90, '#a02020' if mode == 16 else '#a80020'); disc(480, 210, 78, '#e05028' if mode == 16 else '#f83800')
    else:
        disc(700, 120, 50, '#fce0a8'); disc(690, 112, 10, '#f8d878')
    return s


def layers(mode, theme):
    """Parallax strips, each wide enough to repeat: [(surface, speed), ...]"""
    s, h = SCALE[mode], SIZE[mode][1]
    span = 1920
    R = random.Random(9)
    out = []
    pal = HILLS[theme][mode]
    far = pygame.Surface((int(span * s), h), pygame.SRCALPHA)
    p = Pen(far, mode)
    for x, y, w in ((200, 200, 420), (640, 260, 380), (1080, 170, 500), (1600, 240, 440)):
        for off in (-span, 0, span):
            p.poly((x - w + off, 540, x - 40 + off, y, x + 40 + off, y, x + w + off, 540), pal[0])
            p.poly((x - 40 + off, y, x + 40 + off, y, x + 78 + off, y + 56, x + 30 + off, y + 38, x + off, y + 62, x - 36 + off, y + 36, x - 76 + off, y + 54), '#f8f8f8' if theme == 'snow' else '#e08048' if theme == 'ember' else '#f8d0b0' if mode == 16 else '#bcbcbc')
    if mode == 16:
        haze(far, pal[3], 230 * s, 440 * s, .8)
    out.append((far, .12))
    mid = pygame.Surface((int(span * s), h), pygame.SRCALPHA)
    p = Pen(mid, mode)
    c, edge = pal[1], pal[2]
    if theme == 'harbour':                                        # sea, and ships riding on it
        p.rect(0, 430, span, 110, '#4880a0' if mode == 16 else '#0000bc')
        for _ in range(90):
            p.rect(R.uniform(0, span), R.uniform(434, 530), R.uniform(14, 40), 2, '#a8d0d0' if mode == 16 else '#0078f8')
        for cx, k in ((420, 1.2), (1050, .8), (1560, 1.1)):
            p.poly((cx - 110 * k, 420, cx + 120 * k, 420, cx + 90 * k, 456, cx - 80 * k, 456), c)
            for m, t in ((-40, 190), (40, 150)):
                p.rect(cx + m * k - 3, 420 - t * k, 6, t * k, c)
                for q in range(3):
                    p.poly((cx + (m - 34) * k, 420 - (t - 12 - q * 40) * k, cx + (m + 34) * k, 420 - (t - 12 - q * 40) * k, cx + (m + 38) * k, 420 - (t - 46 - q * 40) * k, cx + (m - 30) * k, 420 - (t - 46 - q * 40) * k), edge)
        out.append((mid, .3))
        return out
    for cx, base, tiers in {'sunset': ((520, 440, 4), (1460, 440, 3)), 'snow': ((900, 440, 3),), 'ember': ((480, 440, 5), (1100, 440, 3), (1600, 440, 4))}[theme]:       # pagodas
        w = 60 + tiers * 14
        y = base
        for n in range(tiers):
            p.rect(cx - w * .6, y - 50, w * 1.2, 52, c)
            p.poly((cx - w - 20, y - 46, cx - w * .55, y - 70, cx + w * .55, y - 70, cx + w + 20, y - 46, cx + w + 8, y - 42, cx - w - 8, y - 42), c); p.line(cx - w - 18, y - 47, cx + w + 18, y - 47, 2, edge)
            for k in (-1, 0, 1):
                p.rect(cx + k * w * .35 - 5, y - 34, 10, 14, '#f8c050')
            y -= 62; w -= 17
        p.line(cx, y, cx, y - 36, 4, c)
    for off in (0,):
        for x in range(0, span, 40):
            r = R.uniform(30, 58)
            for d in (-span, 0, span):
                if theme == 'snow':                               # firs under snow
                    for q in range(3):
                        p.poly((x + d - r * (.8 - q * .2), 470 - q * r * .8, x + d + r * (.8 - q * .2), 470 - q * r * .8, x + d, 470 - (q + 1.6) * r * .8), c)
                    p.poly((x + d - r * .2, 470 - 2.5 * r * .8, x + d + r * .2, 470 - 2.5 * r * .8, x + d, 470 - 3.6 * r * .8), edge)
                else:
                    p.circ(x + d, 460, r, c)
    p.rect(0, 455, span, 90, c)
    if mode == 16:
        haze(mid, pal[4], 330 * s, 540 * s, .55)
    out.append((mid, .3))
    return out


def timber(p, X, Y, hi):
    dark = '#5c3424' if hi else '#503000'
    p.rect(X, Y, 30, 30, '#8c5838' if hi else '#ac7c00'); p.rect(X, Y, 30, 5, '#d09860' if hi else '#fca044'); p.rect(X, Y + 21, 30, 9, dark); p.rect(X + 14, Y + 5, 2, 16, dark)


def gatehouse(p, hi):
    p.poly((66.8 * T, 4 * T, 68.2 * T, 2.7 * T, 72.8 * T, 2.7 * T, 74.2 * T, 4 * T), '#403848' if hi else '#0000bc'); p.rect(66.8 * T, 4 * T - 4, 7.4 * T, 7, '#706078' if hi else '#6888fc')
    for dx in (45, 90):                                           # gatehouse windows
        p.rect(68 * T + dx - 8, 200, 32, 26, '#583828' if hi else '#503000'); p.rect(68 * T + dx - 5, 203, 26, 20, '#f8c050')
        p.rect(68 * T + dx + 6, 200, 4, 26, '#583828' if hi else '#503000')


def bamboo(p, R, hi, xs):
    leaf, stalk = ('#4c7040', '#80a050') if hi else ('#005800', '#00a800')
    for x in xs:
        x += R.uniform(-12, 12); top = R.uniform(60, 190)
        p.rect(x, top, 7, 420 - top, leaf)
        for y in range(int(top), 420, 34):
            p.rect(x - 1, y, 9, 2, stalk)
        for _ in range(5):
            a, b = x + R.uniform(-30, 30), top + R.uniform(-10, 60)
            p.poly((x + 3, b, a, b + 10, a + (6 if a > x else -6), b + 4), stalk)


def bridge(p, R, hi, a, b, x0, x1):
    """Depths of a chasm, and rope rails between two points."""
    for x in range(a, b):
        p.rect(x * T, 520 + R.uniform(-14, 8), 30, 40, '#2c1c38' if hi else '#0000bc')
    for x in range(x0 * T, x1 * T, 240):
        p.rect(x, 372, 7, 50, '#a04030' if hi else '#a80020')
        p.path([v for k in range(9) for v in (min(x + k * 30, x1 * T), 376 + math.sin(k / 8 * math.pi) * 18)], 2, '#e0b070' if hi else '#ac7c00')


def castle(p, R, hi):
    bamboo(p, R, hi, list(range(20, 1080, 46)) + list(range(1240, 1640, 58)))
    for a, b in ((540, 660), (1290, 1380)):                       # thicket to hide in
        for x in range(a, b, 14):
            p.circ(x, 412 - R.uniform(0, 20), 17, '#4c7040' if hi else '#005800')
    for x in range(2180, 2740, 60):                               # courtyard wall behind the gate
        p.rect(x, 330, 60, 90, '#c8a888' if hi else '#bcbcbc'); p.rect(x, 330, 5, 90, '#583828' if hi else '#503000'); p.rect(x, 322, 60, 9, '#403848' if hi else '#0000bc')
    bridge(p, R, hi, 93, 132, 97, 129)


def harbour(p, R, hi):
    wood, dark, sail, sea = ('#7c5038', '#50301f', '#e0d0a8', '#38709c') if hi else ('#881400', '#503000', '#fce0a8', '#0058f8')
    for x in range(24 * T, 45 * T, 34):
        p.rect(x, 478, 40, 70, sea); p.rect(x + R.uniform(0, 14), 478, 18, 3, '#b8e0e0' if hi else '#a4e4fc')
    for x in (30, 35.5, 41):                                      # masts with the rings
        p.rect(x * T - 4, 150, 8, 340, wood); p.rect(x * T - 40, 176, 80, 5, dark); p.poly((x * T - 34, 181, x * T + 34, 181, x * T + 26, 226, x * T - 26, 226), sail)
    for x in range(2 * T, 24 * T, 130):                           # barrels and crates on the quay
        h = R.choice((26, 40))
        p.rect(x, 420 - h, 34, h, wood); p.rect(x, 420 - h, 34, 3, '#c08858' if hi else '#ac7c00'); p.line(x + 2, 418, x + 32, 422 - h, 3, dark)
    p.poly((54.6 * T, 300, 56 * T, 330, 56 * T, 420, 55.4 * T, 380), wood); p.poly((85 * T, 330, 87 * T, 290, 86 * T, 390, 85 * T, 420), wood)
    p.rect(56 * T, 390, 29 * T, 30, '#24181c' if hi else '#000000'); p.rect(67 * T, 360, 7 * T, 30, '#24181c' if hi else '#000000')
    for x in (62.5, 77):
        p.rect(x * T, 30, 12, 300, dark); p.poly((x * T - 110, 60, x * T + 118, 60, x * T + 96, 200, x * T - 88, 200), sail)
        for k in range(1, 4):
            p.line(x * T - 108 + k * 5, 60 + k * 35, x * T + 116 - k * 5, 60 + k * 35, 2, '#b09870' if hi else '#ac7c00')


def monastery(p, R, hi):
    trunk, snow, needle = ('#503830', '#f0f4f8', '#48687c') if hi else ('#503000', '#f8f8f8', '#004058')
    for x in list(range(40, 690, 96)) + list(range(1420, 1620, 90)) + list(range(2620, 2760, 70)):
        x += R.uniform(-16, 16); k = R.uniform(.8, 1.3)
        p.rect(x - 4, 380, 8, 40, trunk)
        for q in range(3):
            y = 390 - q * 42 * k
            p.poly((x - (52 - q * 13) * k, y, x + (52 - q * 13) * k, y, x, y - 62 * k), needle); p.poly((x - (20 - q * 4) * k, y - 38 * k, x + (20 - q * 4) * k, y - 38 * k, x, y - 62 * k), snow)
    p.rect(24 * T, 450, 23 * T, 66, '#304058' if hi else '#000000')
    for x in range(24 * T, 44 * T, 38):                           # icicles
        p.poly((x, 450, x + 9, 450, x + 4, 450 + R.uniform(8, 24)), '#a8d0e8' if hi else '#a4e4fc')
    p.rect(55 * T, 420, 31 * T, 66, '#283048' if hi else '#000000')
    p.poly((97.6 * T, 156, 100 * T, 118, 130 * T, 118, 130 * T, 152), '#506078' if hi else '#004058'); p.poly((99.4 * T, 126, 100 * T, 112, 130 * T, 112, 130 * T, 126), snow)
    p.rect(110 * T, 112, 2 * T, 68, '#241c24' if hi else '#000000')
    for x in (92.6, 96.2):                                        # bell frame
        p.rect(x * T - 5, 290, 10, 130, '#a04030' if hi else '#a80020')
    p.rect(92 * T, 284, 4.9 * T, 10, '#a04030' if hi else '#a80020')


def tower(p, R, hi):
    bamboo(p, R, hi, range(30, 740, 62))
    for x in range(180, 270, 14):
        p.circ(x, 412 - R.uniform(0, 20), 17, '#4c7040' if hi else '#005800')
    bridge(p, R, hi, 25, 62, 28, 38); bridge(p, R, hi, 25, 26, 49, 59)
    for x in range(1910, 2010, 50):
        p.rect(x, 330, 50, 90, '#805058' if hi else '#7c7c7c'); p.rect(x, 322, 50, 9, '#302030' if hi else '#940084')


DECOR = dict(castle=castle, harbour=harbour, monastery=monastery, tower=tower)


def ground(mode, L):
    """The whole level drawn once. Bamboo, doors and lanterns move, so they are drawn live."""
    s = SCALE[mode]
    grid, W = L.grid, L.w
    room = lambda x, y=17: any(a <= x < b and y >= top for a, b, top in L.rooms)
    surf = pygame.Surface((int(W * T * s), SIZE[mode][1]), pygame.SRCALPHA)
    p, R = Pen(surf, mode), random.Random(3)
    at = lambda x, y: grid[x][y] if 0 <= x < W and 0 <= y < H else '#' if y >= H or room(x) else ' '
    hi = mode == 16
    DECOR[L.id](p, R, hi)
    # indoor back walls
    wall, plank, beam, paper = ('#6c5044', '#483028', '#38241c', '#e8c890') if hi else ('#000000', '#0000bc', '#503000', '#ac7c00')
    if L.theme == 'ember':
        wall, plank = ('#5c3038', '#40202c') if hi else ('#000000', '#940084')
    for a, b, top in L.rooms:
        p.rect(a * T, top * T, (b - a) * T, 540, wall)
        for x in range(a * T, b * T, 30):
            p.rect(x, top * T, 1.5, 540, plank)
        for x in range(a * T, b * T, 150):
            p.rect(x, top * T, 12, 540, beam)
        p.rect(a * T, 398, (b - a) * T, 4, beam)
    x0, x1 = L.arena.x0 * T, L.arena.x1 * T
    for x in range(x0 + 30, x1 - 100, 150):                       # paper screens in the boss's hall
        p.rect(x, 210, 100, 210, beam); p.rect(x + 5, 216, 90, 198, paper)
        for k in range(1, 4):
            p.rect(x + 5, 216 + k * 50, 90, 3, beam)
        p.rect(x + 48, 216, 3, 198, beam)
    for x in range(x0 + 175, x1 - 40, 300):
        p.rect(x, 130, 26, 180, {'harbour': '#204878', 'snow': '#c87820'}.get(L.theme, '#a02030') if hi else {'harbour': '#0058f8', 'snow': '#ac7c00'}.get(L.theme, '#a80020')); p.circ(x + 13, 190, 9, GOLD)
    # tiles
    for x in range(W):
        for y in range(H):
            c, X, Y = grid[x][y], x * T, y * T
            if c == '#':
                inside, gate = room(x, y), L.id == 'castle' and 68 <= x <= 72 and y < FLOOR
                hull = L.id == 'harbour' and 56 <= x <= 84 and y in (11, 12)
                if gate:
                    p.rect(X, Y, 30, 30, '#e0d0b8' if hi else '#bcbcbc')
                    if y == 9 or x in (68, 72):
                        p.rect(X, Y + (22 if y == 9 else 0), 30 if y == 9 else 6, 8 if y == 9 else 30, '#583828' if hi else '#503000')
                elif hull:
                    p.rect(X, Y, 30, 30, '#7c4c34' if hi else '#881400'); p.rect(X, Y + 14, 30, 2, '#50301f' if hi else '#000000')
                    if y == 11:
                        p.rect(X, Y, 30, 6, '#d0a068' if hi else '#fca044')
                elif inside and y < FLOOR:
                    p.rect(X, Y, 30, 30, '#38302c' if hi else '#503000'); p.rect(X, Y + 13, 30, 3, '#241c1c' if hi else '#000000'); p.rect(X + (8 if y % 2 else 22), Y, 2, 14, '#241c1c' if hi else '#000000')
                    if at(x, y - 1) != '#':
                        p.rect(X, Y, 30, 4, '#8c6848' if hi else '#ac7c00')
                else:
                    top = at(x, y - 1) != '#'
                    soil, dot, turf, lit = (('#7c5c4c', '#5c4038', '#b08858', '#e0b880') if hi else ('#881400', '#503000', '#ac7c00', '#fca044')) if inside else EARTH[L.theme][mode]
                    p.rect(X, Y, 30, 30, soil)
                    for _ in range(3):
                        p.rect(X + R.uniform(0, 24), Y + R.uniform(8, 26), R.uniform(4, 9), 3, dot)
                    if top:
                        p.rect(X, Y, 30, 8, turf); p.rect(X, Y, 30, 3, lit)
                        if not inside:
                            for k in range(3):
                                p.rect(X + k * 10 + R.uniform(0, 5), Y + 8, 4, R.uniform(2, 7), turf)
                    for side, dx in ((-1, 0), (1, 26)):
                        if at(x + side, y) not in '#':
                            p.rect(X + dx, Y, 4, 30, dot)
            elif c == 'b':
                timber(p, X, Y, hi)
            elif c == '-':
                p.rect(X, Y, 30, 9, '#a04838' if hi else '#a80020'); p.rect(X, Y, 30, 3, '#e08860' if hi else '#f87858')
    for x in range(1, W - 1):                                     # posts under platforms
        for y in range(H):
            if grid[x][y] == '-' and '-' in (grid[x - 1][y] + grid[x + 1][y]) and grid[x - 1][y] + grid[x + 1][y] != '--' and x < L.arena.x0:
                foot = next((k for k in range(y + 1, H) if grid[x][k] in '#b'), y)
                p.rect(x * T + 11, y * T + 9, 7, (foot - y) * T - 9, '#583828' if hi else '#503000')
    if L.id == 'castle':
        gatehouse(p, hi)
    # shrines
    for tx in L.shrines:
        X, Y = tx * T, FLOOR * T
        for dx in (-22, 16):
            p.rect(X + dx, Y - 62, 6, 62, '#d04030' if hi else '#f83800')
        p.poly((X - 34, Y - 74, X + 34, Y - 74, X + 30, Y - 64, X - 30, Y - 64), '#d04030' if hi else '#f83800'); p.rect(X - 24, Y - 54, 48, 5, '#d04030' if hi else '#f83800')
    return surf


def shade(w, h, mode, amount):
    """A dithered patch of darkness, fading out towards the top and sides."""
    s = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
    s.fill((8, 4, 24, 255))
    a = pygame.surfarray.pixels_alpha(s)
    x, y = np.arange(w)[:, None], np.arange(h)[None, :]
    edge = np.clip(np.minimum(x, w - 1 - x) / (w * .2), 0, 1) * np.clip(y / (h * .6), 0, 1)
    if mode == 16:
        a[:] = np.floor(edge * amount * 8 + bayer(w, h)) / 8 * 255
    else:
        a[:] = (bayer(w, h) < edge * amount) * 255
    del a
    return s
