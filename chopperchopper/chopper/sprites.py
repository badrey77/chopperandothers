"""Sprite drawings in world units, nose to the right. Ground units have their origin at ground level."""
from math import cos, pi, sin

DARK, RED, GLASS = '#16161e', '#d81e3c', '#f0a03c'
STEEL = {16: ('#5a6072', '#7a8296', '#343846'), 8: ('#7c7c7c', '#bcbcbc', '#503000')}     # hostile body, light, metal


def barrel(p, x, y, ang, length, w, col=DARK):
    b = p.sub(x, y, ang)
    b.rect(0, -w / 2, length, w, col)
    b.rect(length - 6, -w / 2 - 1.5, 6, w + 3, col)


def wheels(p, x0, x1, n, r, roll=0):
    p.rect(x0 - r, -r * 2 - 2, x1 - x0 + r * 2, r * 2 + 2, DARK)
    for i in range(n):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        p.circ(x, -r - 1, r * .7, '#8c92a0' if (i + int(roll)) % 2 else '#646a78')


# ---- player choppers ---------------------------------------------------------------------------
# body, light, dark, accent, glass
LIVERY = {
    'blackhawk': ('#5f7a3c', '#86a458', '#34461f', '#f4f4f4', '#7fe0f0'), 'apache': ('#a88a50', '#cfb27a', '#5e4a28', '#f8d838', '#58d0f0'),
    'tiger': ('#4a9080', '#74bca4', '#24504a', '#f8d838', '#a0f0f8'), 'nh90': ('#5a7ab0', '#88a8d8', '#2c406c', '#f8d838', '#a8f0f8'),
    'hind': ('#b0a050', '#5c8c40', '#4a4420', '#e02828', '#70d8f8'), 'mi8': ('#e07828', '#f8b058', '#7a3a10', '#2850b8', '#a8e8f8'),
    'lynx': ('#b8c0c8', '#e8f0f4', '#5c6470', '#d82838', '#50b8e0'), 'ninja': ('#4c6c48', '#7c9c60', '#26382a', '#f03030', '#90e8d8'),
}
LIVERY8 = {   # hand-picked from the 54 console colours
    'blackhawk': ('#00a800', '#b8f818', '#005800', '#fcfcfc', '#a4e4fc'), 'apache': ('#ac7c00', '#f8d878', '#503000', '#fcfcfc', '#3cbcfc'),
    'tiger': ('#008888', '#58f898', '#004058', '#f8b800', '#a4e4fc'), 'nh90': ('#0058f8', '#6888fc', '#0000bc', '#f8b800', '#a4e4fc'),
    'hind': ('#f0d0b0', '#00a800', '#503000', '#f83800', '#3cbcfc'), 'mi8': ('#e45c10', '#fca044', '#881400', '#0058f8', '#a4e4fc'),
    'lynx': ('#d8d8d8', '#fcfcfc', '#7c7c7c', '#f83800', '#0078f8'), 'ninja': ('#58d854', '#b8f8b8', '#006800', '#f83800', '#a4e4fc'),
}
ROTOR = {'blackhawk': (0, -31, 58), 'apache': (0, -31, 56), 'tiger': (0, -33, 54), 'nh90': (0, -33, 62), 'hind': (-2, -31, 64), 'mi8': (-4, -33, 70), 'lynx': (0, -30, 50), 'ninja': (0, -30, 46)}
TAIL = {'blackhawk': (-86, -26), 'apache': (-82, -26), 'tiger': (-82, -18), 'nh90': (-84, -24), 'hind': (-88, -28), 'mi8': (-92, -22), 'lynx': (-80, -22), 'ninja': (-76, -9)}


def chopper(p, kind, spin):
    B, L, D, A, G = (LIVERY if p.mode == 16 else LIVERY8)[kind]
    if kind == 'blackhawk':
        p.poly((-30, -11, -78, -11, -80, -3, -30, 6), B); p.poly((-74, -10, -92, -31, -83, -31, -64, -10), B); p.rect(-90, -8, 22, 3, D)
        p.line(-70, -4, -74, 17, 3, D); p.circ(-74, 18, 4, DARK); p.line(16, 10, 18, 17, 4, D); p.circ(18, 17, 5, DARK)
        p.poly((-36, -11, -22, -17, 14, -17, 30, -9, 42, 2, 40, 11, 28, 14, -26, 14, -36, 6), B); p.poly((-26, -16, -16, -26, 12, -26, 20, -16), D)
        p.poly((17, -15, 28, -9, 38, 1, 20, 1), G); p.rect(-12, -12, 24, 17, D); p.rect(-9, -9, 8, 7, G); p.rect(2, -9, 8, 7, G); p.circ(-24, -1, 5, A); p.rect(-30, 8, 66, 3, L)
    elif kind == 'apache':
        p.poly((-26, -9, -76, -10, -78, -4, -26, 6), B); p.poly((-68, -9, -86, -33, -78, -33, -60, -9), B); p.line(-72, -5, -76, 17, 3, D); p.circ(-76, 18, 4, DARK)
        p.line(4, 8, 10, 17, 4, D); p.circ(11, 17, 5, DARK); p.line(22, 12, 34, 17, 3, DARK)
        p.poly((-30, -8, -12, -17, 8, -16, 20, -7, 34, -3, 46, 5, 42, 12, 20, 13, -28, 9), B); p.poly((-6, -15, 4, -23, 14, -20, 18, -8, -4, -6), G); p.poly((18, -7, 23, -13, 32, -9, 36, -2, 20, -1), G)
        p.rect(-28, -17, 24, 10, D); p.rect(-26, -14, 6, 5, A); p.rect(-12, 1, 24, 4, D); p.rect(-14, 6, 24, 7, L); p.rect(8, 7, 5, 5, RED); p.circ(45, 7, 5, D); p.circ(0, -36, 6, L)
    elif kind == 'tiger':
        p.poly((-26, -9, -78, -8, -80, -3, -26, 6), B); p.poly((-70, -8, -84, -30, -77, -30, -62, -8), B); p.poly((-72, -4, -80, 10, -75, 10, -64, -4), B); p.rect(-74, -16, 12, 3, D)
        p.line(6, 9, 8, 17, 4, D); p.circ(9, 17, 5, DARK); p.line(-68, -3, -70, 16, 2, D); p.circ(-70, 17, 3, DARK)
        p.poly((-32, -8, -14, -19, 6, -19, 26, -7, 44, 5, 38, 12, -26, 10), B); p.poly((-6, -17, 6, -21, 16, -12, 16, -5, -4, -5), G); p.poly((18, -10, 28, -9, 37, 1, 20, 1), G)
        p.rect(-26, -20, 22, 9, D); p.rect(-10, 3, 20, 4, D); p.rect(-12, 7, 22, 6, L); p.circ(6, -26, 5, D); p.rect(-46, -8, 8, 11, A)
    elif kind == 'nh90':
        p.poly((-34, -13, -80, -12, -82, -5, -36, 4), B); p.poly((-72, -11, -90, -31, -80, -31, -62, -11), B); p.rect(-88, -9, 16, 3, D)
        p.line(26, 12, 28, 17, 4, D); p.circ(28, 18, 4, DARK); p.line(-22, 12, -22, 17, 4, D); p.circ(-22, 18, 5, DARK)
        p.poly((-42, -9, -26, -19, 16, -19, 32, -11, 46, 3, 42, 13, -26, 15, -38, 4), B); p.poly((-28, -18, -20, -28, 12, -28, 20, -18), D); p.poly((18, -17, 30, -11, 42, 1, 22, 1), G)
        for x in (-26, -14, -2):
            p.rect(x, -11, 8, 8, G)
        p.rect(8, -13, 9, 20, D); p.rect(-34, 6, 76, 3, L); p.circ(-56, -7, 3, A)
    elif kind == 'hind':
        p.poly((-30, -12, -82, -13, -84, -5, -30, 6), B); p.poly((-74, -12, -94, -34, -84, -34, -62, -12), L); p.rect(-86, -9, 18, 3, D)
        p.line(28, 12, 30, 17, 4, D); p.circ(30, 18, 4, DARK); p.line(-16, 12, -16, 17, 4, D); p.circ(-16, 18, 5, DARK)
        p.poly((-38, -10, -22, -18, 10, -18, 24, -10, 38, 1, 48, 9, 42, 15, -28, 15, -38, 6), B); p.poly((-20, -18, -6, -18, -14, 2, -30, 0), L); p.poly((0, 2, 12, -2, 10, 14, -6, 14), L)
        p.poly((-24, -17, -16, -27, 14, -27, 20, -17), D); p.circ(17, -26, 4, L); p.circ(20, -10, 9, G); p.circ(35, -1, 8, G); p.rect(12, -6, 14, 6, B); p.rect(28, 3, 16, 6, B)
        p.poly((-14, -4, 6, -4, 10, 8, -20, 8), D); p.rect(-20, 7, 28, 7, '#8a8a78'); p.rect(6, 8, 4, 5, RED); p.circ(-52, -6, 5, A); p.rect(42, 11, 10, 3, DARK)
    elif kind == 'mi8':
        p.poly((-36, -13, -88, -13, -90, -6, -38, 5), B); p.poly((-82, -12, -98, -30, -88, -30, -72, -12), A); p.line(34, 12, 36, 17, 3, D); p.circ(36, 18, 4, DARK); p.line(-20, 12, -20, 17, 4, D); p.circ(-20, 18, 5, DARK)
        p.poly((-48, -8, -38, -15, 28, -16, 42, -8, 47, 3, 41, 14, -34, 15, -44, 6), B); p.poly((-26, -15, -18, -28, 18, -28, 26, -15), D); p.circ(20, -23, 4, L); p.rect(-46, 3, 92, 5, A)
        p.poly((28, -14, 40, -7, 45, 2, 30, 2), G); p.rect(35, -14, 2, 16, B)
        for x in range(-34, 24, 11):
            p.circ(x, -6, 3.6, G)
        p.rect(-30, 9, 34, 6, L)
    elif kind == 'lynx':
        p.poly((-22, -9, -74, -10, -76, -4, -22, 6), B); p.poly((-68, -9, -86, -30, -78, -30, -58, -9), A); p.line(18, 11, 20, 17, 3, D); p.circ(20, 18, 4, DARK); p.line(-14, 11, -14, 17, 3, D); p.circ(-14, 18, 4, DARK)
        p.poly((-28, -9, -14, -18, 14, -18, 32, -5, 41, 5, 34, 13, -22, 13), B); p.poly((-18, -17, -12, -26, 10, -26, 16, -17), D); p.poly((14, -16, 24, -10, 33, -1, 15, 0), G); p.rect(-12, -12, 22, 16, L); p.rect(-9, -9, 16, 8, G)
        p.poly((30, 1, 41, 5, 34, 13, 26, 13), A); p.rect(-26, 6, 52, 3, A)
    else:   # ninja
        p.poly((-22, -8, -70, -10, -70, -4, -22, 5), B); p.poly((-66, -9, -84, -26, -76, -27, -60, -9), B); p.circ(-76, -8, 11, B); p.circ(-76, -8, 7, D); p.line(8, 9, 10, 17, 3, D); p.circ(10, 18, 4, DARK); p.line(-66, -3, -68, 16, 2, D)
        p.poly((-28, -8, -14, -17, 8, -17, 26, -7, 42, 4, 36, 11, -22, 9), B); p.poly((-6, -15, 6, -20, 16, -12, 16, -5, -4, -5), G); p.poly((18, -10, 26, -8, 34, 0, 20, 0), G); p.rect(-24, -17, 18, 8, D); p.circ(-4, 3, 4.5, A); p.rect(-16, 9, 24, 4, L); p.circ(4, -23, 4, D)
    x, y, r = ROTOR[kind]
    p.rect(x - 2, y, 4, 9, DARK)
    k = r * (1, .72, .3, .72)[spin]
    p.line(x - k, y, x + k, y, 3, '#e8e8f0' if spin % 2 else '#303440')
    x, y = TAIL[kind]
    a, r = spin * pi / 4, 6 if kind == 'ninja' else 12
    p.line(x - r * cos(a), y - r * sin(a), x + r * cos(a), y + r * sin(a), 2, '#e8e8f0')


# ---- people and camps --------------------------------------------------------------------------
def person(p, step, pose, col, skin, hat=None):
    """pose: 'wave0', 'wave1', 'walk', 'gun' or 'tube' (RPG on the shoulder)."""
    s = (0, 4, 0, -4)[step]
    p.line(0, -8, s, 0, 4, DARK); p.line(0, -8, -s, 0, 4, DARK); p.rect(-4, -17, 8, 10, col); p.circ(0, -21, 4, skin)
    if pose[:4] == 'wave':
        d = 3 if pose[-1] == '1' else -2
        p.line(-3, -16, -8 + d, -25, 3, col); p.line(3, -16, 8 + d, -25, 3, col)
    if hat:
        p.rect(-4, -26, 8, 4, hat)
    if pose == 'gun':
        p.rect(0, -15, 16, 3, DARK)
    if pose == 'tube':
        p.poly((-12, -16, 14, -22, 15, -18, -11, -12), '#4c5430'); p.circ(16, -21, 3.5, RED)


CAMP = {'jungle': ('#8a6a3c', '#d0a850', '#5c4526'), 'desert': ('#d9a566', '#f0c888', '#a56c38'), 'mountain': ('#7a5846', '#f0f8ff', '#4c372c'), 'sea': ('#b04a32', '#d07050', '#73301f'), 'city': ('#6d6478', '#a094ac', '#433b4d')}


def camp(p, lid, is_open, n):
    wall, roof, dark = CAMP[lid]
    p.rect(-42, -36, 84, 36, wall)
    for i in range(7):
        p.rect(-42 + i * 14, -36, 2, 36, dark)
    if lid in ('jungle', 'mountain'):
        p.poly((-52, -34, -34, -56, 34, -56, 52, -34), roof)
    else:
        p.rect(-46, -42, 92, 8, roof)
    p.rect(-15, -29, 30, 29, '#100c14')
    if is_open:
        p.poly((-14, 0, -31, -3, -27, -30, -14, -28), '#8c92a0')
    else:
        for i in range(3):
            p.circ(-9 + i * 9, -13, 4, '#f0c8a0'); p.rect(-13 + i * 9, -9, 7, 9, '#f8c830')
        for x in (-14, -5, 4, 12):
            p.rect(x, -29, 2.5, 29, '#c0c4d0')
    p.rect(46, -74, 3, 74, dark); p.poly((49, -73, 74, -67, 49, -58), '#f4f4f4' if is_open else RED)


def pad(p, home):
    p.rect(-72, -5, 144, 8, '#4c5260'); p.rect(-72, -5, 144, 3, '#f0ecd8')
    for x in (-72, 56):
        p.rect(x, -5, 16, 3, RED)
    p.poly((-168, 0, -168, -30, -138, -48, -108, -30, -108, 0), '#f0ecd8'); p.rect(-152, -33, 8, 20, RED); p.rect(-158, -27, 20, 8, RED); p.rect(-130, -20, 14, 20, DARK)
    if home:
        p.rect(118, -74, 4, 74, '#8c92a0'); p.poly((122, -73, 156, -65, 122, -54), '#38a048')
    else:
        p.rect(100, -18, 26, 18, '#8a7040'); p.rect(110, -32, 20, 14, '#a88a50')


def crate(p, kind):
    p.line(-10, -9, -15, -26, 1, '#f0ecd8'); p.line(10, -9, 15, -26, 1, '#f0ecd8'); p.poly((-17, -26, -13, -37, 0, -43, 13, -37, 17, -26), '#f0ecd8'); p.poly((-6, -26, 0, -43, 6, -26), RED)
    p.rect(-11, -10, 22, 20, '#28a050' if kind == 'repair' else '#e0a020')
    if kind == 'repair':
        p.rect(-2, -7, 4, 14, '#ffffff'); p.rect(-7, -2, 14, 4, '#ffffff')
    else:
        for x in (-7, -1.5, 4):
            p.rect(x, -6, 3, 12, '#ffffff')


# ---- hostile units -----------------------------------------------------------------------------
def foe(p, kind, aim, frame, level):
    """aim is already mirrored so that units always face right."""
    B, L, M = STEEL[p.mode]
    if kind == 'soldier':
        person(p, frame, 'gun', '#48506a', '#d8a078', RED)
    elif kind == 'rpg':
        person(p, frame, 'tube', '#6a5a38', '#d8a078', '#8c1430')
    elif kind == 'tank':
        barrel(p, 0, -27, aim, 36, 5); p.poly((-32, -11, -26, -21, 26, -21, 35, -11), B); p.poly((-15, -20, -11, -34, 10, -34, 16, -20), L); p.rect(-8, -30, 10, 4, RED); wheels(p, -24, 24, 5, 6, frame)
    elif kind == 'technical':
        barrel(p, -14, -31, aim, 24, 4); p.rect(-17, -30, 5, 14, M); person(p.sub(-20, -13), 0, 'walk', '#48506a', '#d8a078', RED)
        p.poly((-34, -8, -34, -18, 2, -18, 6, -29, 18, -29, 24, -18, 35, -15, 35, -8), '#c09858'); p.poly((8, -27, 16, -27, 21, -18, 7, -18), GLASS); p.rect(-34, -13, 68, 2, RED)
        for x in (-21, 22):
            p.circ(x, -6, 7, DARK); p.circ(x, -6, 3, '#8c92a0' if frame % 2 else '#5a6072')
    elif kind == 'aa':
        barrel(p, 0, -21, aim - .06, 33, 4); barrel(p, 0, -15, aim + .06, 33, 4); p.poly((-22, 0, -13, -14, 13, -14, 22, 0), M); p.poly((-11, -10, -11, -26, 7, -26, 11, -10), B); p.rect(-8, -22, 8, 4, RED)
    elif kind == 'sam':
        t = p.sub(-10, -20, -.75); t.rect(-6, -7, 42, 14, M)
        if frame:
            t.rect(0, -5, 38, 4, '#f0ecd8'); t.rect(0, 1, 38, 4, '#f0ecd8'); t.rect(35, -5, 6, 4, RED); t.rect(35, 1, 6, 4, RED)
        p.poly((-34, -8, -34, -16, 14, -16, 16, -27, 28, -27, 35, -14, 35, -8), B); p.rect(20, -24, 8, 7, GLASS); wheels(p, -25, 25, 3, 6)
    elif kind == 'grad':
        t = p.sub(-18, -20, -.5); t.rect(-12, -14, 44, 22, M)
        for i in range(3):
            for j in range(2):
                t.rect(28, -12 + i * 7, 5, 4, RED if j else DARK)
        t.rect(-12, -7, 40, 1, DARK); t.rect(-12, 0, 40, 1, DARK)
        p.poly((-38, -8, -38, -15, 14, -15, 16, -29, 32, -29, 38, -15, 38, -8), '#6c7c4c'); p.rect(22, -26, 9, 8, GLASS); wheels(p, -28, 28, 4, 6); p.rect(-36, -14, 48, 2, RED)
    elif kind == 'mortar':
        t = p.sub(2, -4, -1.2); t.rect(0, -3.5, 25, 7, M); t.rect(20, -4.5, 6, 9, DARK)
        for x, y in ((-18, -7), (-6, -7), (8, -7), (-12, -13), (-24, 0), (14, 0), (-10, 0), (2, 0)):
            p.ell(x, y - 3, 7, 4, '#c0a068')
        person(p.sub(-24, 0), 0, 'walk', '#48506a', '#d8a078', RED)
    elif kind == 'bunker':
        barrel(p, 14, -19, aim, 26, 5); p.poly((-44, 0, -36, -26, -20, -34, 22, -34, 36, -26, 44, 0), '#8c8878'); p.poly((-36, -26, -20, -34, 22, -34, 36, -26), '#aca890'); p.rect(-24, -23, 52, 7, '#0c0c10'); p.rect(-10, -31, 16, 4, RED)
        for x in (-34, -20, -6, 8, 22, 34):
            p.ell(x, -2, 8, 4, '#c0a068')
    elif kind == 'tower':
        for a, b in ((-15, -10), (15, 10)):
            p.line(a, 0, b, -52, 4, '#7a5a34')
        p.line(-14, -8, 11, -46, 2, '#7a5a34'); p.line(14, -8, -11, -46, 2, '#7a5a34'); barrel(p, 0, -66, aim, 24, 3); person(p.sub(0, -54), 0, 'walk', '#48506a', '#d8a078', RED)
        p.rect(-18, -64, 36, 12, '#9a7444'); p.rect(-18, -64, 36, 2, '#c89c60'); p.rect(-16, -86, 2, 24, '#7a5a34'); p.rect(14, -86, 2, 24, '#7a5a34'); p.poly((-23, -84, 0, -97, 23, -84), '#9a7444')
    elif kind == 'radar':
        k = (1, .6, .15, .6)[frame]
        p.rect(-24, -14, 48, 14, B); p.rect(-20, -11, 14, 6, GLASS); p.rect(8, -10, 10, 3, RED); p.rect(-3, -34, 6, 22, M); p.poly((-26 * k, -52, 26 * k, -52, 20 * k, -32, -20 * k, -32), L); p.line(0, -42, 14 * k + 4, -46, 2, RED)
    elif kind == 'mine':
        p.ell(0, -2, 11, 5, M); p.rect(-2, -10, 4, 5, RED if frame % 2 else '#701020')
    elif kind == 'boat':
        barrel(p, 16, -16, aim, 24, 4); p.poly((-46, -10, 50, -13, 38, 8, -40, 8), B); p.poly((-24, -11, -20, -28, 4, -28, 10, -11), L); p.rect(-14, -24, 14, 6, GLASS); p.rect(-42, -4, 82, 3, RED); p.rect(-16, -42, 2, 14, DARK); p.circ(16, -14, 5, DARK)
    elif kind == 'sub':
        p.ell(0, 2, 62, 13, B); p.poly((-14, -8, -10, -32, 14, -32, 18, -8), L); p.rect(-6, -46, 3, 15, DARK); p.rect(-6, -46, 9, 3, DARK); p.rect(4, -40, 2, 9, DARK); p.rect(-6, -26, 14, 5, RED); p.poly((-54, 0, -68, -13, -60, 4), M)
        for x in (24, 34, 44):
            p.rect(x, -9, 6, 3, DARK)
    elif kind == 'heli':
        p.poly((-12, -8, -56, -10, -64, -24, -70, -23, -66, -2, -14, 6), M); p.poly((-20, -12, 10, -15, 24, -8, 38, 2, 34, 10, 8, 14, -18, 11), B); p.poly((10, -13, 22, -8, 34, 1, 14, 1), GLASS); p.rect(-14, -4, 18, 5, RED); p.rect(-10, 11, 26, 6, DARK); p.rect(24, 10, 16, 3, DARK); p.rect(-2, -24, 4, 11, DARK)
        k = 48 * (1, .72, .3, .72)[frame]; p.line(-k, -24, k, -24, 3, '#c8c8d0' if frame % 2 else DARK)
    elif kind == 'jet':
        p.poly((-44, -3, -58 - frame * 6, 1, -44, 5), '#f8b040'); p.poly((-44, -4, -52, -24, -38, -24, -18, -7, 30, -5, 56, 2, 28, 6, -40, 6), B); p.poly((10, -6, 22, -11, 34, -4), GLASS); p.poly((-20, 1, 14, 1, -26, 13, -36, 13), M); p.rect(-46, -18, 8, 5, RED)
    elif kind == 'drone':
        p.rect(-18, -7, 36, 3, M); p.poly((-9, -7, 9, -7, 6, 8, -6, 8), B); p.circ(0, 1, 3.6, RED if frame % 2 else '#701020')
        for x in (-17, 17):
            k = (12, 8, 3, 8)[frame]; p.line(x - k, -10, x + k, -10, 2, '#c8c8d0')


def boss(p, kind, aim, frame):
    B, L, M = STEEL[p.mode]
    if kind == 'warhog':
        barrel(p, 6, -78, aim, 82, 12); barrel(p, 34, -48, aim, 38, 6); p.poly((-96, -24, -86, -52, 70, -52, 100, -24), B); p.poly((-54, -52, -44, -94, 26, -94, 42, -52), L); p.rect(-36, -82, 30, 9, RED); p.poly((70, -50, 98, -26, 112, -30, 84, -56), M)
        for i in range(4):
            p.circ(-72 + i * 18, -38, 4, DARK)
        p.rect(-88, -76, 8, 26, M); wheels(p, -78, 78, 8, 11, frame)
    elif kind == 'scarab':
        for i in range(4):
            x, s = -66 + i * 44, sin(frame * pi / 2 + i * 1.6) * 9
            p.path((x, -42, x + 18 + s, -28, x + 10 + s, 0), 9, DARK)
        t = p.sub(-22, -78, -.55); t.rect(-32, -16, 78, 32, M)
        for i in range(3):
            t.circ(46, -11 + i * 11, 4.5, RED)
        p.poly((-96, -34, -80, -60, -44, -76, 12, -80, 60, -72, 88, -54, 104, -34), '#a06838'); p.path((-40, -76, -26, -56, -30, -35), 3, DARK); p.path((24, -79, 36, -56, 34, -35), 3, DARK); p.poly((-90, -46, -44, -76, 12, -80, 8, -72, -44, -66), '#c89058')
        p.rect(-92, -42, 188, 5, RED); p.circ(82, -50, 7, GLASS); barrel(p, 72, -40, aim, 44, 7)
    elif kind == 'kestrel':
        p.poly((-92, -14, -80, -34, -58, -34, -46, -20, 44, -24, 78, -12, 98, 6, 84, 20, -70, 22, -92, 8), B); p.poly((54, -21, 76, -12, 92, 3, 58, 3), GLASS); p.rect(-64, -6, 96, 8, RED)
        for i in range(4):
            p.circ(-46 + i * 24, 11, 5, DARK)
        p.poly((-24, 16, 26, 16, 34, 34, -32, 34), M)
        for x in (-20, 0, 20):
            p.circ(x, 28, 4, '#f0ecd8')
        p.rect(-74, -50, 6, 18, DARK); p.rect(42, -44, 6, 22, DARK); barrel(p, 74, 20, aim, 34, 6)
        for x, y, f in ((-71, -50, frame), (45, -44, (frame + 1) % 4)):
            k = 72 * (1, .72, .3, .72)[f]; p.line(x - k, y, x + k, y, 4, '#c8c8d0' if f % 2 else DARK)
    elif kind == 'leviathan':
        barrel(p, -112, -48, aim, 46, 8); barrel(p, 104, -44, aim, 50, 9); p.poly((-176, -36, 188, -44, 156, 14, -164, 14), B); p.rect(-164, -8, 322, 7, RED); p.poly((-74, -38, -66, -76, 38, -76, 52, -41), L); p.poly((-36, -76, -30, -106, 14, -106, 22, -76), B)
        for i in range(5):
            p.rect(-26 + i * 9, -98, 6, 7, GLASS)
        p.rect(-10, -146, 5, 40, DARK); p.rect(-26, -134, 36, 4, DARK); p.rect(-56, -96, 16, 22, DARK); p.poly((-126, -38, -120, -56, -98, -56, -92, -38), M); p.poly((88, -42, 94, -58, 118, -58, 124, -42), M); p.circ(-8, -150, 4, RED if frame % 2 else '#701020')
    else:
        p.poly((-150, -26, -196, -66, -176, -4, -196, 48, -150, 20), M); p.ell(0, -8, 172, 54, '#4c4660'); p.ell(0, -22, 158, 36, '#6a6284'); p.rect(-168, -5, 336, 9, RED)
        for x in (-96, -48, 0, 48, 96):
            p.line(x, -58 + abs(x) * .11, x, 44 - abs(x) * .11, 2, '#2c2840')
        p.poly((-72, 42, 80, 42, 62, 68, -56, 68), B)
        for i in range(7):
            p.rect(-48 + i * 16, 49, 9, 7, GLASS)
        for x in (-104, 108):
            p.rect(x - 16, 34, 32, 12, M); k = 20 * (1, .6, .2, .6)[frame]; p.line(x - 20, 40 - k, x - 20, 40 + k, 4, '#c8c8d0')
        barrel(p, 34, 68, aim, 36, 7)


def missile(p, col):
    p.rect(-11, -2.5, 20, 5, '#f0ecd8'); p.rect(7, -2.5, 5, 5, col); p.rect(-13, -5, 5, 10, col); p.rect(-20, -1.5, 7, 3, '#f8b040')


def bomb(p):
    p.ell(0, 0, 10, 5, '#3c4050'); p.poly((-7, 0, -15, -6, -15, 6), RED)
