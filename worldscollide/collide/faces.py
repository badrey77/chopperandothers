"""Heads seen from the front, for the select screen. turn runs from -1 (looking left) to 1 (looking right); 0 looks straight at you."""
from math import cos, sin


def q_of(p, r):
    c, s = cos(r), sin(r)
    return lambda x, y: (p[0] + x * c - y * s, p[1] + x * s + y * c)


def visage(b, q, t, skin, iris, brow, lips='#803828', y=0.0, frown=0.0, size=1.0):
    """Eyes, nose and mouth. Simple marks when small, drawn out when large."""
    m = t * 3.6
    big = b.k > 1.4
    for side in (-1, 1):
        k = (1 - .28 * max(0, side * t)) * size                  # the far eye is narrower
        x = m + side * 3.7 * (1 - .22 * max(0, side * t))
        e = lambda i, j: q(x + i * k, y + j * size)
        inner = -side
        if big:
            b.poly([e(-2, .1), e(-.8, -1.2), e(.9, -1.2), e(2, .1), e(.7, 1), e(-.8, 1)], '#f8f4ec', 2, False)
            b.dot(e(t * .5, -.1), 1.05 * size, iris); b.dot(e(t * .5, -.1), .5 * size, '#140c18')
            b.line(e(-2.1, -.1), e(-.8, -1.4), .8, '#20141c'); b.line(e(-.8, -1.4), e(.9, -1.4), .9, '#20141c'); b.line(e(.9, -1.4), e(2.1, -.1), .8, '#20141c')
        else:
            b.line(e(-1.6, -.9), e(1.6, -.9), 1.1, '#20141c'); b.dot(e(t * .5, .2), 1, iris)
        b.line(e(inner * 2, -2.7 + frown), e(-inner * 2.2, -3.1), 1.1, brow)
    s = 1 if t >= 0 else -1
    dark = '#%02x%02x%02x' % tuple(int(int(skin[i:i + 2], 16) * .62) for i in (1, 3, 5))
    b.line(q(m + s * .9, y + .6), q(m + s * 1.7, y + 3.2), .9, dark); b.line(q(m + s * 1.7, y + 3.4), q(m - s * .6, y + 3.6), .9, dark)
    b.line(q(m - 2.1, y + 6.1), q(m + 2.1, y + 5.9), 1.1, lips)
    if big:
        b.line(q(m - 1, y + 7.4), q(m + 1, y + 7.4), .8, dark)


def ace(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    b.limb([q(m * .4, 1), q(m * .6, 4)], [7.4, 6], C['skin'])
    b.limb([q(0, -3.4), q(m * .2, -2.4)], [10.4, 10], C['helmet'])
    b.poly([q(m - 7.4, -.4), q(m + 7.4, -.4), q(m + 6.2, 6), q(m + 3, 9.4), q(m - 3, 9.4), q(m - 6.2, 6)], C['skin'], 1, False)
    b.poly([q(m - 8.4, -5.6), q(m + 8.4, -5.6), q(m + 8.8, -.6), q(m + 5, 2.2), q(m, .8), q(m - 5, 2.2), q(m - 8.8, -.6)], '#e8a020')
    b.line(q(m - 6.4, -4), q(m - 1.6, -4), 1.6, '#fff0b0'); b.line(q(m - 7, -2.4), q(m - 5, -2.4), 1.2, '#fff0b0')
    b.line(q(m - 1.6, -13), q(m - 1.6, -7), 2.4, C['stripe']); b.line(q(m + 1.6, -13), q(m + 1.6, -7), 2.4, C['stripe'])
    for s in (-1, 1):
        if s * t < .7:
            b.limb([q(s * 9.6, 1), q(s * 9.6, 4)], [2.8, 2.6], C['helmet']); b.dot(q(s * 9.8, 2.4), 1.6, '#404050')
    b.line(q(m - 2.6, 6), q(m + 2.8, 5.4), 1.2, '#803830'); b.line(q(m + 1, 3), q(m + 1.4, 3.8), .9, '#a06848')


def kage(b, p, r, C, t):
    q, m = q_of(p, r), t * 3
    b.ball(p, 9.8, C['suit'])
    b.poly([q(m - 7, -4), q(m + 7, -4), q(m + 7, 2), q(m - 7, 2)], C['skin'], 0, False)
    for s in (-1, 1):
        b.poly([q(m + s * 3.6 - 1.6, -3), q(m + s * 3.6 + 1.6, -3), q(m + s * 3.6 + 1.6, 1), q(m + s * 3.6 - 1.6, 1)], '#000000', 0, False)
    b.poly([q(-9.4, -8), q(9.4, -8), q(9.4, -4), q(-9.4, -4)], C['belt'], 0, False)


def ren(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    b.limb([q(-m * .4, -10), q(-m * .8, -16)], [3.4, 4], C['hair'])
    b.ball(q(-m * .2, -2), 9.8, C['hair'])
    b.limb([q(m * .5, 0), q(m * .8, 4)], [7.8, 5.6], C['skin'])
    visage(b, q, t, C['skin'], '#583420', C['hair'], frown=.9)
    for x, w in ((-9, 3.6), (9, -3.6)):
        b.poly([q(x, -6), q(x + w * (1.1 + t * w * .12), -5), q(x + w * .35, 5), q(x, 4)], C['hair'], 0, False)
    b.poly([q(-9.6, -7.4), q(9.6, -7.4), q(9.6, -4), q(-9.6, -4)], C['band'], 1); b.dot(q(m, -5.7), 1.5, C['sash'])
    b.line(q(m - 3.4, 8.6), q(m - 1, 9.4), .7, '#805038')


def oyuki(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    for s in (-1, 1):
        b.limb([q(s * 7.4 - m * .4, 0), q(s * 8.4 - m * .4, 13)], [3.6, 2.4], C['hair'])
    for i, l in ((-.5, 14), (0, 18), (.5, 14)):
        c, s = sin(i), -cos(i)
        o = (-m * .5, -9)
        b.poly([q(*o), q(o[0] + c * l * .6 - 2, o[1] + s * l * .6), q(o[0] + c * l, o[1] + s * l), q(o[0] + c * l * .6 + 2, o[1] + s * l * .6)], C['feather'], 2)
    b.ball(q(-m * .2, -2), 9.6, C['hair'])
    b.limb([q(m * .5, 0), q(m * .8, 4)], [7.6, 4.6], C['skin'])
    visage(b, q, t, C['skin'], '#3868c0', '#282040', '#c02040', size=1.12)
    b.poly([q(-9, 6), q(-9.4, -6), q(-4, -10.6), q(m * .8, -8), q(m * .5 - 3, -4.6), q(-6.6 + m * .4, -1), q(-6.6 + m * .3, 7)], C['hair'], 1, False)
    b.poly([q(9, 6), q(9.4, -6), q(4, -10.6), q(m * .8, -8), q(m * .5 + 4, -4.4), q(6.8 + m * .3, -1), q(6.8 + m * .3, 7)], C['hair'], 1, False)
    b.dot(q(-m * .5 - 5, -8), 2.4, C['trim']); b.dot(q(-m * .5 - 5, -8), 1, '#f8d8a0')


def tetsu(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    for s in (-1, 1):
        b.ball(q(s * 9.6 - m * .5, 1), 2.4, C['skin'])
    b.limb([q(0, -1), q(m * .6, 3)], [9.8, 8.6], C['skin'])
    visage(b, q, t, C['skin'], '#402818', C['beard'], y=.4, frown=.8)
    b.poly([q(-9.4, 1), q(-5, 4.6), q(m, 4.2), q(5, 4.6), q(9.4, 1), q(9, 9), q(4, 17), q(m * .6, 19), q(-4, 17), q(-9, 9)], C['beard'])
    b.poly([q(m - 5.4, 5.6), q(m, 3.8), q(m + 5.4, 5.6), q(m, 6.6)], C['beard'], 2); b.line(q(m - 2, 7.6), q(m + 2, 7.6), 1.4, '#602820')
    for x in (-4, 0, 4):
        b.line(q(x + m * .5, 10), q(x * .8 + m * .5, 15), .9, '#78707c')
    b.poly([q(-10, -3), q(-8, -9), q(-3, -12), q(3, -12), q(8, -9), q(10, -3), q(0, -4.6)], C['cloth']); b.line(q(-8, -6), q(8, -6), .9, '#f08870')


def volk(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    b.ball(q(0, 1), 9.2, C['hair'])
    b.limb([q(m * .5, 0), q(m * .8, 4)], [8, 6.2], C['skin'])
    visage(b, q, t, C['skin'], '#506878', C['hair'], '#703830', y=.6)
    x = m - 3.7 if t <= 0 else m + 3.7
    b.line(q(-8.4, -3.4), q(8.4, 1.8 if x > m else -3.4), 1, '#181420'); b.poly([q(x - 2.8, -2), q(x + 2.8, -2), q(x + 2, 3), q(x - 2, 3)], '#181420', 0, False)
    b.line(q(m - (x - m) * .9, 3), q(m - (x - m) * .6, 6.4), .9, '#b07060')
    b.poly([q(-9.6, -3.6), q(-13, -10), q(-6, -15), q(6, -15), q(13, -10), q(9.6, -3.6)], C['cap'])
    b.poly([q(-9.8, -6.6), q(9.8, -6.6), q(9.8, -3.6), q(-9.8, -3.6)], C['band']); b.poly([q(m - 8.4, -3.6), q(m + 8.4, -3.6), q(m + 5.4, -.8), q(m - 5.4, -.8)], C['boot'], 0)
    b.dot(q(m * .8, -10), 2.6, C['trim']); b.dot(q(m * .8, -10), 1.1, '#a82830')


def shogun(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    for s in (-1, 1):
        b.poly([q(s * 7, -4), q(s * 15, 7), q(s * 8, 11), q(s * 4, 4)], C['plate']); b.line(q(s * 13, 6.6), q(s * 8, 9.4), 1.4, C['lace']); b.line(q(s * 11, 2.6), q(s * 6.6, 5.6), 1.2, C['lace'])
    b.limb([q(m * .4, 0), q(m * .7, 4)], [8.6, 7], C['mask'])
    for s in (-1, 1):
        x = m + s * 3.8
        b.poly([q(x - s * 2.4, .6), q(x + s * 2.6, -2.2), q(x + s * 2.2, .8)], '#180c18', 0, False); b.dot(q(x, -.2), 1, '#f8e868')
        b.line(q(m + s * 1.6, -1.4), q(m + s * 6, -4.2), 1.3, '#701820'); b.line(q(m + s * 2.4, 3), q(m + s * 5.4, 6.4), .9, '#701820')
    b.line(q(m, 0), q(m, 3), 1.6, '#e06050'); b.poly([q(m - 4, 5.4), q(m + 4, 5.4), q(m + 3, 8), q(m - 3, 8)], '#28080c', 0, False)
    b.line(q(m - 3.4, 5.8), q(m + 3.4, 5.8), 1, '#f8f0e0')
    b.poly([q(m - 3, 8.6), q(m + 3, 8.6), q(m, 16)], '#e8e0e0', 1, False)
    b.poly([q(-11, -2.4), q(-9.6, -9), q(-4, -13), q(4, -13), q(9.6, -9), q(11, -2.4), q(0, -4.6)], C['plate']); b.line(q(-10.6, -3), q(0, -5), 2, C['gold']); b.line(q(10.6, -3), q(0, -5), 2, C['gold'])
    for s in (-1, 1):
        b.poly([q(m * .6 + s * 1, -7), q(m * .6 + s * 5, -9), q(m * .6 + s * 11, -17), q(m * .6 + s * 10, -27), q(m * .6 + s * 6, -17)], C['gold'], 2)
    b.dot(q(m * .6, -8), 2.8, C['gold']); b.dot(q(m * .6, -8), 1.3, C['mask'])


def zuri(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    for x, y, k in ((-10, 1, 6), (10, 1, 6), (-11, -6, 6.6), (11, -6, 6.6), (-7, -12, 6.8), (7, -12, 6.8), (0, -14, 7)):
        b.ball(q(x - m * .4, y), k, C['hair'])
    b.dot(q(0, -6), 9.4, '#3c2834')
    b.limb([q(m * .5, 0), q(m * .8, 4)], [7.8, 5.4], C['skin'])
    visage(b, q, t, C['skin'], '#683818', C['hair'], '#e87868', size=1.12)
    b.poly([q(-8.4, -7.6), q(8.4, -7.6), q(8.8, -4.4), q(-8.8, -4.4)], C['band'])
    for s in (-1, 1):
        if s * t < .8:
            b.dot(q(s * 8 - m * .1, 5.4), 2, C['gold'])
    if b.k > 1.4:
        for x, y in ((-13, -8), (-9, -15), (-2, -18), (5, -16), (11, -10), (-12, 0), (10, 0)):
            b.line(q(x, y), q(x + 2.4, y - 1.2), .9, '#604050')


def coin(b, p, r, C, t):
    q, m = q_of(p, r), t * 2
    b.poly([q(-14, -11), q(14, -11), q(14, 9), q(-14, 9)], C['case'])
    b.poly([q(-11, -7), q(11, -7), q(11, 7), q(-11, 7)], C['screen'])
    for s in (-1, 1):
        b.poly([q(m + s * 4 - 1.6, -4.4), q(m + s * 4 + 1.6, -4.4), q(m + s * 4 + 1.6, .6), q(m + s * 4 - 1.6, .6)], C['glow'], 1, False)
        b.line(q(m + s * 6, 2), q(m + s * 4.4, 4.2), 1.4, C['glow'])
    b.line(q(m - 4.6, 4.4), q(m + 4.6, 4.4), 1.5, C['glow'])
    b.poly([q(-16, -20), q(16, -20), q(15, -11), q(-15, -11)], C['sign']); b.line(q(-10, -15.6), q(10, -15.6), 2.6, C['glove']); b.line(q(-14, -18.2), q(14, -18.2), 1, '#fff8d0')


def duke(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    for s in (-1, 1):
        b.ball(q(s * 8.8 - m * .5, 1), 2.2, C['skin'])
    b.limb([q(m * .3, -1), q(m * .7, 4.4)], [9, 7.2], C['skin'])
    visage(b, q, t, C['skin'], '#402010', C['hair'], '#6c2c28', frown=1)
    b.poly([q(-9, -3), q(-10, -13), q(10, -13), q(9, -3), q(6.6 + m * .3, -6), q(-6.6 + m * .3, -6)], C['hair'])
    b.line(q(m - 2.4, 1.4), q(m + 2.8, 2), 2, '#f0e8d8')


def corvo(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    s = 1 if t >= 0 else -1
    b.limb([q(0, 0), q(0, 5)], [9.6, 9], C['cape'])
    b.poly([q(m - 7, -5), q(m + 7, -5), q(m + 6, 3), q(m + s * 5, 9), q(m + s * 9, 17), q(m + s * 1, 11), q(m - s * 4, 6), q(m - 6.4, 2)], C['mask'])
    b.line(q(m + s * 1.4, 0), q(m + s * 6.4, 13), 1, '#806848')
    for i in (-1, 1):
        k = 1 - .2 * max(0, i * t)
        b.dot(q(m + i * 3.9, -1.2), 3.3 * k, C['brass']); b.dot(q(m + i * 3.9, -1.2), 2.2 * k, C['lens']); b.dot(q(m + i * 3.9 - .7, -1.9), .8, '#ffe0c0')
    b.poly([q(-8.6, -7), q(-7, -20), q(7, -20), q(8.6, -7)], C['hat']); b.poly([q(-8.6, -7), q(-8.2, -10.4), q(8.2, -10.4), q(8.6, -7)], C['band'], 1, False)
    b.limb([q(-16, -5), q(0, -6.6), q(16, -5)], [1.7, 2.2, 1.7], C['hat'])


def safira(b, p, r, C, t):
    q, m = q_of(p, r), t * 3.6
    b.limb([q(-m * .4, -10), q(-m * .8, -15)], [4, 5], C['hair']); b.limb([q(-m * .4 - 3, -10), q(-m * .4 + 3, -10)], [2, 2], C['gold'])
    b.ball(q(-m * .2, -2), 9.8, C['hair'])
    b.limb([q(m * .5, 0), q(m * .8, 4)], [7.6, 5], C['skin'])
    visage(b, q, t, C['skin'], '#e0a020', C['hair'], size=1.14)
    b.poly([q(m - 7.4, 2), q(m, 3.2), q(m + 7.4, 2), q(m + 5.6, 8), q(m, 12), q(m - 5.6, 8)], C['veil'])
    for s in (-1, 1):
        b.poly([q(s * 9, 4), q(s * 9.4, -6), q(s * 4, -10.6), q(m * .5, -8.6), q(s * 6.6 + m * .4, -2)], C['hair'], 1, False)
        if s * t < .8:
            b.dot(q(s * 8.4 - m * .1, 5), 1.9, C['gold'])
    b.line(q(-8, -5.4), q(m, -6.8), 1.6, C['gold']); b.line(q(8, -5.4), q(m, -6.8), 1.6, C['gold']); b.dot(q(m, -6.4), 2.2, C['gem'])


def brine(b, p, r, C, t):
    q, m = q_of(p, r), t * 4
    b.ball(q(0, -1), 13.4, C['brass']); b.limb([q(0, -14), q(0, -17)], [2.8, 2.2], C['brass'])
    b.dot(q(m, -.6), 9.4, '#583010'); b.dot(q(m, -.6), 8, C['glass']); b.dot(q(m, .8), 6.6, C['skin'])
    visage(b, lambda x, y: q(x * .82 + m * .5, y * .82 - .4), t * .5, C['skin'], '#385070', '#c8c8c8', size=.9)
    b.poly([q(m - 6, 2.4), q(m, 1.8), q(m + 6, 2.4), q(m + 3.6, 7), q(m - 3.6, 7)], C['beard'], 1, False); b.line(q(m - 1.6, 4), q(m + 1.6, 4), 1, '#803828')
    b.line(q(m - 5.4, -5), q(m - 2, -7), 1.5, '#f0ffff')
    for s in (-1, 1):
        if s * t < .5:
            b.dot(q(s * 12 - m * .4, -1), 2.6, '#583010'); b.dot(q(s * 12 - m * .4, -1), 1.6, C['glass'])
    for x, y in ((-7, 8.6), (7, 8.6), (-8, -9), (8, -9)):
        b.dot(q(x + m * .2, y), 1.1, '#fff0b0')


FACES = dict(duke=duke, corvo=corvo, safira=safira, brine=brine, ace=ace, kage=kage, ren=ren, oyuki=oyuki, tetsu=tetsu, volk=volk, shogun=shogun, zuri=zuri, coin=coin)
