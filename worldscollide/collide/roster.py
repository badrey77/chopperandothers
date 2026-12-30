"""Who fights and how: poses, frame data and the special moves.

Everything is authored facing right, feet at (0, 0), y negative upwards, for a body about 98 px tall.
A pose is a flat tuple: hip, chest, head (relative to chest), front hand, back hand, front foot, back foot, weapon angle, body rotation.
"""
from types import SimpleNamespace as Obj


def P(hip=(-2, -45), chest=(2, -70), hf=(22, -66), hb=(12, -60), ff=(16, 0), fb=(-16, 0), w=-50, rot=0, head=(4, -16)):
    return (*hip, *chest, *head, *hf, *hb, *ff, *fb, w, rot)


def M(name, su, ac, rc, dmg, box, wind, strike, **k):
    """su/ac/rc: startup, active, recovery frames. box: x, y, w, h in front of the fighter (None: no strike of its own)."""
    m = Obj(name=name, su=su, ac=ac, rc=rc, dmg=dmg, box=box, wind=wind, strike=strike, guard='mid', stun=17, bs=12, push=3.2, kb=None, vx=None, vy=None, inv=None,
            armor=None, trail=None, keys=None, on={}, rehit=0, tier=1, snd='whiff', air=False, grab=None, catch=False, last=False, title=None, counter=None, cancel=True, wt=0, thru=False)
    m.__dict__.update(k)
    m.total = su + ac + rc
    return m


# ---- things that specials put in the world ---------------------------------------------------------
def shot(g, f, kind, x, y, vx, vy=0, **k):
    s = Obj(kind=kind, own=f, x=f.x + x * f.face, y=f.y + y, vx=vx * f.face, vy=vy, ay=0, w=16, h=12, dmg=70, guard='mid', stun=18, bs=13, push=3, kb=None, life=110,
            hits=1, wait=14, end=None, gap=0, t=0, delay=0, face=f.face, sup=False, solid=True, blast=0, pull=False, floor=False, key=f.key)
    s.__dict__.update(k)
    s.dmg *= f.power
    s.tier = 4 if s.sup else 3
    g.shots.append(s)
    return s


def flare(g, f): shot(g, f, 'flare', 34, -68, 4.6, w=16, h=12, dmg=78); g.say('flare')
def winch(g, f): shot(g, f, 'hook', 26, -66, 9, w=14, h=12, dmg=45, stun=34, life=17, pull=True, solid=False); g.say('hook')
def shuriken(g, f): shot(g, f, 'star', 26, -58, 6.4, w=12, h=10, dmg=56, stun=15); g.say('throw')
def shuriken_air(g, f): shot(g, f, 'star', 20, -40, 5.2, 3.6, w=12, h=10, dmg=45, stun=16, floor=True); g.say('throw')
def crescent(g, f): shot(g, f, 'moon', 44, -46, 3.1, w=18, h=58, dmg=80, life=48, push=4.5); g.say('moon')
def quake(g, f): shot(g, f, 'quake', 40, -8, 3.7, w=22, h=16, dmg=74, guard='low', kb='down', life=52); g.say('boom'); g.shake(6)


def feathers(g, f):
    for vy, d in ((-1.3, 0), (0, 3), (1.1, 6)):
        shot(g, f, 'feather', 26, -66, 5.0, vy, w=12, h=8, dmg=32, stun=16, delay=d, floor=True, push=1.6)
    g.say('throw')


def vanish(g, f):
    g.puff(f.x, -40)
    f.x = g.bound(f.foe.x - f.foe.face * -38 if f.foe.face == f.face else f.foe.x + f.face * 38)
    f.face = 1 if f.foe.x > f.x else -1
    f.y, f.vy = -52, 5.5
    g.puff(f.x, -80)


def air_support(g, f):
    g.fx('chopper', f.x, f.face)
    for i in range(15):
        shot(g, f, 'round', 40 + i * 19 - 30, -210 - f.y, 1.3, 9.5, w=14, h=26, dmg=42, stun=26, delay=26 + i * 3, sup=True, floor=True, solid=False, push=1.4, life=60, bs=16)
    s = shot(g, f, 'rocket', 40, -200 - f.y, 2.6, 5.6, w=30, h=30, dmg=95, kb='launch', delay=76, blast=60, sup=True, floor=True, solid=False, push=5, life=60, bs=20)
    s.x = g.bound(f.foe.x - 80 * f.face)


def clones(g, f):
    for i in range(6):
        shot(g, f, 'clone', -40 - (i % 2) * 26, 0, 9.5, w=26, h=84, dmg=52, stun=24, delay=i * 7, sup=True, solid=False, push=1.0 if i < 5 else 6, kb='launch' if i == 5 else None, life=60, bs=14).y = 0


def blizzard(g, f):
    for i in range(20):
        s = shot(g, f, 'feather', 0, 0, 1.8 + (i % 3) * .5, 6.6, w=14, h=16, dmg=38, stun=26, delay=i * 3, sup=True, floor=True, solid=False, push=.5, life=80, kb='launch' if i == 19 else None, bs=14)
        s.x, s.y = g.bound(f.foe.x + ((i * 37) % 90 - 58) * f.face), -230


def eruption(g, f):
    g.say('boom'); g.shake(14)
    for i in range(6):
        for d in ((1, -1) if i < 2 else (1,)):
            shot(g, f, 'lava', d * (34 + i * 40), 0, 0, w=34, h=150, dmg=96, stun=28, delay=i * 6, sup=True, solid=False, push=2.4 * d, kb='launch', life=24, bs=22).y = 0


def moonlight(g, f):
    f.x = g.bound(f.x + f.face * 190)
    g.fx('cut', f.x, f.face)


def grenade(g, f): shot(g, f, 'grenade', 24, -76, 3.1, -3.2, ay=.3, w=18, h=18, dmg=78, floor=True, blast=44, push=4.5, kb='down', stun=20); g.say('throw')
def ember(g, f): [shot(g, f, 'ember', 62 + i * 46, 0, 0, w=30, h=62, dmg=44, stun=22, delay=1 + i * 9, life=16, solid=False, push=2.4, kb='down' if i == 2 else None).__dict__.update(y=0) for i in range(3)]; g.say('burst')
def ray(g, f): shot(g, f, 'ray', 46, -78, 8.5, w=44, h=10, dmg=62, push=3.4, life=60); g.say('moon')


def mine(g, f):
    shot(g, f, 'mine', 34, 0, 0, w=30, h=20, dmg=92, stun=24, delay=16, life=420, solid=False, kb='launch', blast=1).y = 0
    g.say('clang')


def barrage(g, f):
    for i in range(9):
        s = shot(g, f, 'rocket', 0, 0, 1.2, 7.5, w=26, h=28, dmg=54, stun=28, delay=16 + i * 7, blast=46, sup=True, floor=True, solid=False, push=1.2, life=60, bs=16, kb='launch' if i == 8 else None)
        s.x, s.y = g.bound(f.foe.x - 36 * f.face + ((i * 29) % 60 - 26)), -230


def volley(g, f):
    g.say('swing')
    for i in range(18):
        s = shot(g, f, 'arrow', 0, 0, 5.4, 6.4, w=16, h=16, dmg=37, stun=26, delay=10 + i * 3, sup=True, floor=True, solid=False, push=.8, life=70, bs=14, kb='launch' if i == 17 else None)
        s.x, s.y = f.foe.x - (190 + (i * 31) % 70 - 30) * f.face, -225


def tetromino(g, f):
    s = shot(g, f, 'block', 0, 0, 0, 6.5, w=36, h=24, dmg=80, guard='high', stun=22, delay=8, floor=True, push=2.5, solid=False, kb='down')
    s.x, s.y, s.shape = g.bound(f.foe.x), -190, g.rng.randrange(4)
    g.say('step_ok')


def fleet(g, f):
    g.say('glitch')
    for i in range(15):
        shot(g, f, 'invader', -30 - (i // 3) * 34, -22 - (i % 3) * 32, 4.2, w=24, h=20, dmg=40, stun=30, delay=1 + (i // 3) * 2, sup=True, solid=False, push=1.6 if i < 12 else 5, life=110, bs=16, kb='launch' if i >= 12 else None)


def at_foe(g, s, f, dx=0): s.x, s.y = g.bound(f.foe.x + dx * f.face), 0


def cloud(g, f, x, delay): shot(g, f, 'cloud', x, 0, .12, w=58, h=50, dmg=19, hits=2, wait=22, stun=19, delay=delay, life=95, solid=False, push=1.2).y = 0


def vial(g, f):
    shot(g, f, 'vial', 24, -76, 3.0, -3.2, ay=.3, w=14, h=16, dmg=30, floor=True, push=1)
    cloud(g, f, 128, 34)
    g.say('throw')


def crow(g, f): shot(g, f, 'crow', 30, -84, 5.0, 1.9, ay=-.058, w=20, h=16, dmg=50, life=90); g.say('throw')
def miasma(g, f): cloud(g, f, 28, 1); g.puff(f.x, -40); g.say('smoke')


def murder(g, f):
    g.say('throw')
    for i in range(18):
        s = shot(g, f, 'crow', 0, 0, 7.4, .5 - (i % 3) * .5, w=24, h=22, dmg=20, stun=28, delay=1 + i * 3, sup=True, solid=False, push=1.1, life=110, bs=14, kb='launch' if i == 17 else None)
        s.x, s.y = f.x + 4 * f.face, -34 - (i * 23) % 52


def twister(g, f): shot(g, f, 'twister', 40, 0, 2.7, w=36, h=74, dmg=30, hits=3, wait=9, end='down', stun=20, solid=False, push=1.9, life=80).y = 0; g.say('smoke')
def hand(g, f): at_foe(g, shot(g, f, 'hand', 0, 0, 0, w=40, h=84, dmg=58, stun=22, delay=21, life=15, solid=False, push=2, kb='down', big=1), f); g.say('smoke')


def wishes(g, f):
    g.say('swap')
    for i in range(3):
        at_foe(g, shot(g, f, 'hand', 0, 0, 0, w=84, h=150, dmg=66, hits=3, wait=5, stun=34, delay=8 + i * 22, life=20, sup=True, solid=False, push=.15, bs=20, end='launch' if i == 2 else None, big=1.8), f)


def wave(g, f): shot(g, f, 'wave', 44, 0, 3.5, w=34, h=46, dmg=74, push=5.4, life=66).y = 0; g.say('smoke')
def bubble(g, f): shot(g, f, 'bubble', 40, -52, 1.7, w=36, h=36, dmg=28, stun=40, bs=16, life=130, push=.4); g.say('jump')


def whale(g, f):
    s = shot(g, f, 'whale', 0, -62, 4.8, w=120, h=130, dmg=58, hits=8, wait=6, stun=30, delay=10, life=125, sup=True, solid=False, push=2, kb='launch', bs=18)
    s.x = max(-400, min(400, f.x - 150 * f.face))
    g.shake(10); g.say('boom')


def small_mine(g, f): shot(g, f, 'mine', 26, 0, 0, w=30, h=20, dmg=60, stun=24, delay=34, life=300, solid=False, kb='launch', blast=1, key='2s').y = 0
def small_cloud(g, f): cloud(g, f, 44, 6)
def small_hand(g, f): at_foe(g, shot(g, f, 'hand', 0, 0, 0, w=40, h=84, dmg=52, stun=22, delay=11, life=15, solid=False, push=2, kb='launch', big=1), f); g.say('smoke')


LINGER_FX = dict(mine=small_mine, cloud=small_cloud, hand=small_hand)

# ---- shared poses ----------------------------------------------------------------------------------
JAB = P((-4, -44), (0, -69), hf=(10, -66)), P((2, -43), (9, -69), hf=(46, -72), hb=(10, -62))
CJAB = P((-6, -26), (0, -48), hf=(10, -44), hb=(10, -42)), P((-2, -26), (6, -47), hf=(42, -40), hb=(8, -42))
SWEEP = P((-8, -26), (-4, -48), hf=(14, -44), hb=(-10, -38), ff=(2, -4)), P((-8, -20), (-18, -40), hf=(4, -30), hb=(-36, -10), ff=(42, -4), fb=(-14, 0))
KICK = P((0, -46), (-2, -70), hf=(16, -70), hb=(2, -62), ff=(10, -30)), P((6, -49), (-8, -70), hf=(-2, -58), hb=(-22, -56), ff=(56, -72), fb=(-2, 0))
JPUNCH = P((0, -50), (4, -75), hf=(6, -70), hb=(4, -60), ff=(12, -26), fb=(-8, -20)), P((0, -50), (9, -74), hf=(38, -54), hb=(2, -64), ff=(10, -28), fb=(-12, -22))
JKICK = P((0, -50), (0, -75), ff=(12, -34), fb=(-4, -26)), P((2, -50), (-8, -73), hf=(8, -70), hb=(-22, -66), ff=(44, -24), fb=(-2, -34))
GRAB = P((-4, -44), (0, -68), hf=(14, -66), hb=(10, -64)), P((4, -43), (10, -68), hf=(36, -68), hb=(34, -60))
CAST = P((-6, -42), (-6, -67), hf=(-10, -60), hb=(-14, -58)), P((4, -42), (10, -67), hf=(44, -66), hb=(-14, -62))
SUPER = P((-4, -40), (-4, -65), hf=(16, -84), hb=(-18, -84), ff=(20, 0), fb=(-20, 0), w=-90), P((4, -44), (4, -70), hf=(30, -92), hb=(-26, -56), ff=(20, 0), fb=(-18, 0), w=-90)


def basic(**over):
    m = {
        '5l': M('jab', 4, 3, 7, 32, (6, -80, 42, 18), *JAB, stun=15, bs=10, push=2.4, trail=None),
        '2l': M('low jab', 5, 3, 8, 28, (6, -50, 38, 20), *CJAB, stun=14, bs=10, push=2.4, guard='low'),
        '5h': M('kick', 9, 4, 17, 82, (8, -86, 52, 36), *KICK, stun=21, bs=14, push=4.6, tier=2, trail='ff', snd='swing'),
        '2h': M('sweep', 9, 4, 20, 72, (6, -20, 46, 20), *SWEEP, guard='low', kb='down', bs=13, push=3.5, tier=2, trail='ff', snd='swing'),
        'jl': M('air punch', 5, 8, 6, 40, (2, -72, 36, 36), *JPUNCH, guard='high', stun=17, bs=12, push=2.2, air=True),
        'jh': M('air kick', 8, 7, 10, 76, (4, -52, 42, 40), *JKICK, guard='high', stun=22, bs=15, push=3.2, air=True, tier=2, trail='ff', snd='swing'),
        't': M('throw', 5, 3, 22, 118, (0, -70, 36, 40), *GRAB, grab='toss', tier=3, cancel=False),
    }
    for k, v in over.items():
        m[k.strip('_')] = v
    for k in ('5s', '6s', '2s', 'js'):
        if k in m:
            m[k].tier = 3
    m['5u'].tier = 4
    return m


CL, CH = dict(tier=1, stun=18, bs=10, push=2.4), dict(tier=2, snd='swing', trail='w')
UP = dict(ff=(18, 0), fb=(-18, 0))

ROSTER = {
    'ace': Obj(
        name='Ace', world='Chopper Rescue', jump=-8.8, size=1.0, wide=13, stage='deck',
        stance=P(hf=(21, -72), hb=(12, -70)), about='Good at every range. The winch turns far into near.',
        moves=basic(
            _5h=M('roundhouse', 9, 4, 17, 82, (8, -86, 52, 36), *KICK, stun=21, bs=14, push=4.6, tier=2, trail='ff', snd='swing'),
            _5s=M('Signal Flare', 13, 2, 27, 0, None, *CAST, on={13: flare}),
            _6s=M('Rotor Kick', 10, 24, 17, 42, (-6, -84, 50, 60), P((0, -46), (-4, -68), ff=(14, -20)), P((0, -58), (0, -83), hf=(14, -88), hb=(-14, -88), ff=(30, -20), fb=(-30, -20), rot=0),
                  rehit=8, vx=(8, 34, 3.6), stun=20, bs=12, push=2.6, keys='spin', snd='rotor', trail='ff', kb='last'),
            _2s=M('Winch Line', 14, 3, 25, 0, None, *CAST, on={14: winch}),
            _5u=M('AIR SUPPORT', 10, 6, 44, 0, None, *SUPER, on={8: air_support}))),
    'kage': Obj(
        name='Kage', world='Twin Spirit', jump=-9.0, size=.93, wide=11, stage='bamboo', double=True,
        stance=P((-2, -39), (6, -63), hf=(24, -56), hb=(-10, -50), ff=(20, 0), fb=(-20, 0), w=-38), about='Fast and fragile. Jumps twice, appears behind you.',
        moves=basic(
            _5h=M('back slash', 7, 4, 14, 78, (6, -80, 50, 44), P((-4, -41), (-4, -66), hf=(-12, -74), hb=(8, -60), w=200, **UP), P((6, -39), (14, -62), hf=(44, -58), hb=(-12, -54), w=20, ff=(24, 0), fb=(-22, 0)),
                  stun=20, bs=13, push=4, **CH),
            _5s=M('Shuriken', 9, 2, 17, 0, None, *CAST, on={9: shuriken}),
            _6s=M('Shadow Dash', 10, 10, 15, 100, (-4, -66, 46, 50), P((-10, -32), (-4, -54), hf=(-12, -50), hb=(-14, -42), w=200, **UP), P((8, -34), (24, -50), hf=(48, -48), hb=(-6, -52), ff=(24, 0), fb=(-34, -4), w=5),
                  vx=(10, 21, 10.5), stun=24, bs=14, push=1.5, thru=True, snd='dash', trail='w', kb='down'),
            _2s=M('Smoke Step', 27, 7, 15, 84, (-6, -56, 40, 54), P((0, -30), (0, -52), hf=(6, -60), hb=(4, -58)), P((0, -48), (6, -70), hf=(16, -36), hb=(-10, -78), ff=(4, -30), fb=(-14, -34), w=70),
                  on={17: vanish}, inv=(5, 24), guard='high', stun=22, bs=13, snd='smoke', trail='w', kb='down'),
            _js=M('Falling Star', 8, 2, 14, 0, None, P((0, -50), (0, -74), hf=(-10, -84)), JPUNCH[1], on={8: shuriken_air}, air=True),
            _5u=M('SIX SHADOWS', 8, 6, 46, 0, None, *SUPER, on={6: clones}))),
    'ren': Obj(
        name='Ren', world='Twin Spirit', jump=-8.4, size=1.02, wide=13, stage='castle', two=True,
        stance=P((-2, -44), (0, -69), hf=(20, -54), hb=(14, -52), w=-48), about='Slow, with a long reach. Can turn your attack against you.',
        moves=basic(
            _5l=M('short cut', 7, 3, 12, 32, (8, -80, 50, 24), P((-4, -44), (-2, -69), hf=(10, -66), w=-110), P((2, -43), (6, -69), hf=(30, -62), w=-8), trail='w', **CL),
            _2l=M('low poke', 8, 3, 13, 28, (8, -34, 52, 18), P((-6, -26), (0, -48), hf=(8, -34), w=0), P((-2, -26), (8, -46), hf=(32, -26), w=4), guard='low', **CL),
            _5h=M('great cut', 15, 4, 28, 84, (6, -96, 66, 84), P((-6, -44), (-6, -69), hf=(-2, -96), w=-150), P((8, -40), (16, -64), hf=(36, -44), w=18, ff=(24, 0), fb=(-22, 0)), stun=25, bs=16, push=5, **CH),
            _2h=M('reaping cut', 13, 4, 27, 74, (6, -26, 66, 26), P((-8, -26), (-8, -48), hf=(-14, -40), w=-200), P((0, -24), (10, -42), hf=(34, -18), w=6, ff=(22, 0), fb=(-22, 0)), guard='low', kb='down', bs=14, **CH),
            _jl=M('air cut', 7, 6, 8, 46, (4, -70, 50, 40), P((0, -50), (2, -75), hf=(6, -78), w=-100, ff=(12, -26), fb=(-8, -20)), P((0, -50), (6, -74), hf=(28, -58), w=15, ff=(10, -28), fb=(-12, -22)), guard='high', air=True, trail='w', **CL),
            _jh=M('helm splitter', 12, 6, 12, 80, (4, -80, 48, 74), P((0, -50), (-4, -75), hf=(-4, -98), w=-150, ff=(12, -26), fb=(-8, -20)), P((0, -50), (10, -72), hf=(28, -42), w=45, ff=(10, -28), fb=(-12, -22)), guard='high', air=True, stun=22, bs=16, **CH),
            _5s=M('Crescent', 17, 3, 27, 0, None, P((-6, -42), (-8, -66), hf=(-16, -44), w=-215), P((6, -42), (12, -66), hf=(34, -74), w=-40), on={17: crescent}, trail='w', snd='swing'),
            _6s=M('Iai Step', 21, 5, 32, 92, (-64, -74, 132, 40), P((-10, -34), (0, -56), hf=(-10, -40), w=-190, ff=(20, 0), fb=(-24, 0)), P((8, -36), (22, -56), hf=(46, -54), w=0, ff=(28, 0), fb=(-28, 0)),
                  vx=(16, 24, 12), stun=26, bs=17, push=4, kb='down', thru=True, trail='w', snd='dash'),
            _2s=M('Still Water', 4, 26, 18, 0, None, P((-4, -42), (-4, -67), hf=(14, -66), w=-90), P((-6, -40), (-6, -65), hf=(14, -64), w=-90), counter='riposte', cancel=False, snd='ring'),
            _riposte=M('Riposte', 7, 5, 18, 150, (-10, -90, 90, 80), P((-4, -42), (-8, -66), hf=(-10, -80), w=-170), P((10, -38), (20, -60), hf=(42, -46), w=10, ff=(28, 0), fb=(-26, 0)), inv=(0, 12), kb='down', push=6, stun=26, bs=18, tier=3, trail='w', snd='swing', thru=True),
            _5u=M('MOONLIGHT', 14, 5, 48, 330, (-215, -110, 250, 110), P((-10, -34), (0, -56), hf=(-10, -40), w=-190, ff=(20, 0), fb=(-24, 0)), P((8, -36), (20, -56), hf=(44, -50), w=5, ff=(28, 0), fb=(-28, 0)),
                  on={14: moonlight}, kb='launch', stun=30, bs=24, push=1, inv=(0, 15), thru=True, trail='w', snd='dash'))),
    'oyuki': Obj(
        name='Oyuki', world='Twin Spirit', jump=-9.3, size=1.0, wide=11, stage='lake', glide=True,
        stance=P((-2, -47), (0, -72), hf=(28, -80), hb=(-22, -82), ff=(10, 0), fb=(-12, 0)), about='Rules the air. Hold up to glide.',
        moves=basic(
            _5h=M('crane kick', 8, 5, 18, 78, (4, -98, 50, 50), P((0, -48), (0, -73), hf=(24, -92), hb=(-24, -92), ff=(12, -34)), P((4, -50), (-6, -73), hf=(-10, -96), hb=(-34, -78), ff=(48, -86), fb=(-2, 0)), stun=21, bs=14, push=4.4, tier=2, trail='ff', snd='swing'),
            _5s=M('Feather Fan', 12, 2, 25, 0, None, P((-6, -45), (-8, -70), hf=(-20, -86), hb=(-26, -74)), P((4, -45), (8, -70), hf=(42, -70), hb=(-26, -84)), on={12: feathers}),
            _6s=M('Heron Dive', 9, 20, 15, 88, (0, -50, 42, 46), P((0, -44), (4, -68), ff=(12, -12), fb=(-8, -8)), P((-4, -52), (-16, -72), hf=(-30, -92), hb=(-44, -80), ff=(38, -18), fb=(4, -30)),
                  vx=(5, 40, 5.2), vy=(5, -5.6), guard='high', stun=21, bs=12, push=3.4, trail='ff', snd='dash', kb='down'),
            _2s=M('Rising Wing', 5, 13, 26, 112, (-4, -104, 40, 84), P((-4, -30), (2, -52), hf=(12, -40), hb=(-10, -40)), P((0, -56), (-4, -80), hf=(-26, -92), hb=(-30, -78), ff=(42, -84), fb=(-4, -10)),
                  vx=(5, 18, 1.2), vy=(5, -7.4), inv=(0, 9), kb='launch', stun=26, bs=14, push=3, keys='flip', trail='ff', snd='swing'),
            _js=M('Heron Dive', 7, 20, 14, 80, (0, -46, 42, 46), JKICK[0], P((-4, -52), (-16, -72), hf=(-30, -92), hb=(-44, -80), ff=(38, -18), fb=(4, -30)), vx=(6, 40, 5.4), vy=(6, 4.6), guard='high', air=True, stun=21, bs=12, push=3.4, trail='ff', snd='dash', kb='down'),
            _5u=M('WHITE NIGHT', 10, 6, 46, 0, None, *SUPER, on={8: blizzard}))),
    'tetsu': Obj(
        name='Tetsu', world='Newcomer', jump=-8.0, size=1.1, wide=18, stage='forge',
        stance=P((-2, -43), (0, -68), hf=(20, -52), hb=(-16, -44), ff=(20, 0), fb=(-20, 0), w=-75), about='Huge and slow. Walks through a hit to get his hands on you.',
        moves=basic(
            _5l=M('palm', 6, 4, 9, 44, (6, -80, 42, 22), P((-4, -43), (-4, -67), hf=(14, -50), hb=(-10, -62), w=-75, ff=(20, 0), fb=(-20, 0)), P((2, -42), (10, -66), hf=(12, -46), hb=(48, -68), w=-80, ff=(20, 0), fb=(-20, 0)), **CL),
            _5h=M('hammer blow', 14, 4, 22, 118, (6, -92, 58, 88), P((-6, -43), (-8, -67), hf=(-6, -92), hb=(-16, -60), w=-140, ff=(20, 0), fb=(-20, 0)), P((8, -38), (18, -60), hf=(38, -40), hb=(-4, -44), w=35, ff=(26, 0), fb=(-22, 0)), stun=24, bs=17, push=5.4, **CH),
            _2h=M('ankle breaker', 12, 4, 22, 92, (6, -24, 58, 24), P((-8, -26), (-8, -48), hf=(-18, -40), w=-190, ff=(20, 0), fb=(-20, 0)), P((0, -24), (12, -42), hf=(34, -18), w=8, ff=(24, 0), fb=(-22, 0)), guard='low', kb='down', bs=14, **CH),
            _jh=M('falling anvil', 11, 8, 12, 98, (-6, -56, 48, 58), P((0, -50), (-4, -75), hf=(-4, -96), w=-150, ff=(12, -26), fb=(-8, -20)), P((0, -50), (10, -72), hf=(24, -38), w=60, ff=(10, -28), fb=(-12, -22)), guard='high', air=True, stun=23, bs=16, **CH),
            _5s=M('Anvil Quake', 19, 4, 25, 0, None, P((-6, -43), (-8, -67), hf=(-6, -96), hb=(0, -90), w=-120, ff=(20, 0), fb=(-20, 0)), P((6, -30), (16, -52), hf=(34, -24), hb=(20, -26), w=40, ff=(26, 0), fb=(-22, 0)), on={19: quake}, trail='w', snd='swing'),
            _6s=M('Bull Rush', 13, 16, 20, 104, (0, -76, 40, 60), P((-10, -38), (-10, -60), hf=(-12, -44), hb=(-18, -50), ff=(16, 0), fb=(-24, 0)), P((8, -36), (24, -54), hf=(20, -40), hb=(34, -54), ff=(20, 0), fb=(-28, 0), w=-120),
                  vx=(11, 29, 5.4), armor=(4, 29), stun=24, bs=16, push=6, kb='down', snd='dash'),
            _2s=M('Furnace Drop', 9, 3, 30, 205, (0, -80, 50, 60), *GRAB, grab='drop', cancel=False),
            _5u=M('MELTDOWN', 20, 6, 42, 0, None, P((-6, -43), (-8, -67), hf=(-4, -100), hb=(2, -94), w=-110, ff=(20, 0), fb=(-20, 0)), P((6, -28), (16, -50), hf=(32, -20), hb=(18, -24), w=45, ff=(26, 0), fb=(-22, 0)), on={20: eruption}, armor=(0, 26), trail='w', snd='swing'))),
    'volk': Obj(
        name='Volk', world='Chopper Rescue', jump=-8.4, size=1.04, wide=14, stage='base',
        stance=P((-2, -45), (0, -70), hf=(19, -60), hb=(-12, -48), ff=(15, 0), fb=(-15, 0)), about='Owns the ground. Mines and grenades say where you may stand.',
        moves=basic(
            _5h=M('jackboot', 9, 4, 16, 92, (6, -76, 56, 34), P((-2, -46), (-4, -70), hf=(12, -62), hb=(-14, -56), ff=(16, -34)), P((8, -47), (-8, -69), hf=(-4, -56), hb=(-24, -52), ff=(58, -58), fb=(-6, 0)), stun=22, bs=14, push=5, tier=2, trail='ff', snd='swing'),
            _5s=M('Grenade', 13, 2, 18, 0, None, P((-6, -42), (-8, -67), hf=(-22, -84), hb=(10, -60)), P((4, -42), (10, -67), hf=(42, -84), hb=(-14, -62)), on={15: grenade}),
            _6s=M('Tank Charge', 12, 14, 18, 94, (-4, -78, 44, 60), P((-10, -38), (-10, -62), hf=(4, -50), hb=(-14, -50), fb=(-26, 0)), P((8, -36), (22, -56), hf=(30, -62), hb=(6, -48), ff=(22, 0), fb=(-30, 0)), vx=(10, 26, 5.6), stun=23, bs=14, push=5, kb='down', snd='dash'),
            _2s=M('Land Mine', 12, 2, 14, 0, None, P((-6, -28), (2, -50), hf=(12, -34), hb=(-10, -40)), P((0, -24), (12, -44), hf=(34, -10), hb=(4, -30)), on={14: mine}),
            _5u=M('BARRAGE', 10, 6, 40, 0, None, *SUPER, on={8: barrage}))),
    'shogun': Obj(
        name='Shogun', world='Twin Spirit', jump=-8.0, size=1.08, wide=16, stage='keep', two=True, grip=22,
        stance=P((-2, -44), (0, -69), hf=(18, -56), hb=(0, -44), ff=(19, 0), fb=(-19, 0), w=-58), about='The longest reach of all, and the longest wait after a miss.',
        moves=basic(
            _5l=M('shaft poke', 7, 3, 13, 34, (8, -76, 64, 20), P((-4, -44), (-2, -69), hf=(8, -58), w=-12, **UP), P((2, -43), (6, -69), hf=(26, -62), w=-6, **UP), trail='w', **CL),
            _2l=M('shin poke', 8, 3, 14, 30, (8, -28, 66, 18), P((-6, -26), (0, -48), hf=(8, -30), w=4), P((-2, -26), (8, -46), hf=(28, -24), w=8), guard='low', **CL),
            _5h=M('halberd arc', 16, 4, 29, 94, (10, -108, 78, 96), P((-6, -43), (-8, -67), hf=(-2, -88), w=-165, **UP), P((8, -38), (16, -62), hf=(30, -48), w=20, ff=(24, 0), fb=(-22, 0)), stun=25, bs=17, push=5.4, **CH),
            _2h=M('scythe', 14, 4, 29, 78, (6, -26, 82, 26), P((-8, -26), (-8, -48), hf=(-12, -40), w=-205, **UP), P((0, -24), (10, -42), hf=(28, -20), w=8, ff=(22, 0), fb=(-22, 0)), guard='low', kb='down', bs=14, **CH),
            _jh=M('pole vault', 12, 7, 12, 86, (2, -70, 60, 66), P((0, -50), (-4, -75), hf=(0, -92), w=-150, ff=(12, -26), fb=(-8, -20)), P((0, -50), (10, -72), hf=(22, -46), w=48, ff=(10, -28), fb=(-12, -22)), guard='high', air=True, stun=22, bs=16, **CH),
            _5s=M('Marching Fire', 18, 3, 27, 0, None, P((-6, -42), (-6, -67), hf=(4, -80), w=-110, **UP), P((4, -36), (10, -60), hf=(24, -34), w=62, ff=(24, 0), fb=(-22, 0)), on={18: ember}, trail='w', snd='swing'),
            _6s=M('Impale', 17, 5, 30, 108, (0, -74, 108, 26), P((-12, -38), (-10, -62), hf=(0, -56), w=-3, ff=(16, 0), fb=(-26, 0)), P((10, -36), (22, -58), hf=(48, -58), w=0, ff=(32, 0), fb=(-28, 0)), vx=(13, 19, 6), stun=24, bs=17, push=6, kb='down', trail='w', snd='dash'),
            _2s=M('Tower Wind', 8, 22, 22, 36, (-46, -122, 98, 74), P((-2, -40), (0, -64), hf=(12, -70), w=-60, **UP), P((0, -44), (0, -69), hf=(10, -96), w=0, **UP), keys='whirl', rehit=7, inv=(0, 8), stun=22, bs=11, push=2.4, kb='last', trail='w', snd='rotor'),
            _5u=M('LAST COMMAND', 12, 6, 44, 0, None, *SUPER, on={8: volley}))),
    'zuri': Obj(
        name='Zuri', world='Newcomer', jump=-8.9, size=.98, wide=12, stage='beach',
        stance=P((-3, -40), (4, -64), hf=(22, -72), hb=(-6, -50), ff=(18, 0), fb=(-20, 0)), about='Never stands still. High, low, and upside down.',
        moves=basic(
            _5h=M('crescent heel', 9, 4, 16, 80, (4, -96, 54, 46), P((0, -44), (2, -68), hf=(14, -58), hb=(-12, -64), ff=(-6, -30)), P((4, -47), (-12, -64), hf=(-20, -34), hb=(-30, -58), ff=(50, -80), fb=(-2, 0)), stun=21, bs=14, push=4.2, tier=2, trail='ff', snd='swing'),
            _5s=M('Cartwheel', 6, 20, 13, 62, (-14, -70, 44, 60), P((-2, -38), (8, -58), hf=(28, -40), hb=(16, -60)), P((0, -50), (2, -76), hf=(14, -106), hb=(-14, -106), ff=(24, -10), fb=(-24, -10)), vx=(5, 27, 4.7), inv=(4, 18), keys='cart', stun=20, bs=11, push=2.6, trail='ff', snd='dash', thru=True),
            _6s=M('Half Moon', 15, 6, 18, 90, (0, -94, 54, 70), P((-4, -44), (-4, -68), hf=(-18, -56), hb=(-22, -70), ff=(-12, -30)), P((6, -52), (-8, -66), hf=(-22, -36), hb=(-34, -54), ff=(48, -52), fb=(0, -8)), vx=(6, 19, 3.8), guard='high', stun=23, bs=14, push=3, kb='down', trail='ff', snd='swing'),
            _2s=M('Handstand Spin', 9, 28, 20, 34, (-42, -104, 88, 66), P((-2, -34), (10, -46), hf=(24, -14), hb=(6, -14)), P((0, -52), (0, -77), hf=(9, -106), hb=(-9, -106), ff=(40, -18), fb=(-40, -18), rot=180), keys='spin', rehit=7, vx=(9, 36, 1.5), stun=21, bs=11, push=2, kb='last', trail='ff', snd='rotor'),
            _js=M('Falling Star Kick', 7, 16, 13, 76, (-4, -50, 40, 48), JKICK[0], P((0, -50), (-12, -72), hf=(-22, -92), hb=(-34, -76), ff=(30, -8), fb=(4, -34)), vx=(6, 40, 3.8), vy=(6, 6.2), guard='high', air=True, stun=21, bs=12, push=2.6, trail='ff', snd='dash', kb='down'),
            _5u=M('CARNIVAL', 9, 50, 26, 46, (-10, -100, 62, 96), P((-4, -38), (6, -60), hf=(26, -50), hb=(-8, -48)), P((4, -48), (-8, -68), hf=(-18, -50), hb=(-28, -66), ff=(50, -70), fb=(-2, 0)), keys='dance', rehit=5, vx=(9, 56, 2.6), inv=(0, 10), stun=24, bs=12, push=1.1, kb='last', trail='ff', snd='dash'))),
    'coin': Obj(
        name='Coin-Op', world='Newcomer', jump=-8.0, size=1.06, wide=17, stage='hall', stretch=True,
        stance=P((-2, -42), (0, -68), hf=(26, -58), hb=(-22, -50), ff=(15, 0), fb=(-15, 0)), about='Arms that stretch, and thirty years of other games inside.',
        moves=basic(
            _5l=M('spring punch', 7, 4, 14, 35, (8, -78, 64, 20), P((-3, -42), (-2, -68), hf=(8, -60), hb=(-22, -50)), P((2, -42), (4, -68), hf=(66, -66), hb=(-20, -54)), stun=17, bs=11, push=3, trail=None),
            _2l=M('low spring', 8, 4, 15, 30, (8, -34, 66, 20), P((-6, -28), (0, -50), hf=(8, -30), hb=(-20, -40)), P((-2, -28), (4, -50), hf=(72, -24), hb=(-18, -40)), stun=16, bs=11, push=3, guard='low'),
            _5h=M('long haymaker', 14, 5, 25, 86, (10, -84, 92, 30), P((-8, -42), (-10, -66), hf=(-44, -72), hb=(10, -58)), P((8, -42), (14, -66), hf=(94, -68), hb=(-22, -56)), stun=23, bs=15, push=5.4, tier=2, trail='hf', snd='swing'),
            _2h=M('cable sweep', 13, 5, 26, 74, (6, -20, 80, 20), P((-8, -28), (-8, -50), hf=(-30, -20), hb=(6, -36)), P((0, -26), (8, -46), hf=(78, -8), hb=(-18, -34)), guard='low', kb='down', bs=13, push=4, tier=2, trail='hf', snd='swing'),
            _jh=M('drop fist', 10, 8, 11, 82, (0, -50, 54, 62), P((0, -50), (0, -75), hf=(-10, -100), hb=(-20, -60), ff=(10, -26), fb=(-10, -24)), P((0, -50), (6, -73), hf=(46, -12), hb=(-20, -66), ff=(8, -28), fb=(-12, -26)), guard='high', air=True, stun=22, bs=15, push=3.2, tier=2, trail='hf', snd='swing'),
            _5s=M('Cathode Ray', 14, 3, 25, 0, None, P((-4, -42), (-6, -67), hf=(20, -50), hb=(-24, -50)), P((2, -42), (6, -68), hf=(-14, -46), hb=(-28, -56)), on={14: ray}),
            _6s=M('Pinball', 11, 24, 18, 38, (-20, -74, 46, 74), P((-4, -30), (0, -50), hf=(16, -40), hb=(-10, -40)), P((0, -34), (0, -56), hf=(14, -36), hb=(-14, -40), ff=(12, -16), fb=(-10, -14)), vx=(11, 35, 5.2), keys='roll', rehit=8, stun=20, bs=11, push=3, kb='last', snd='dash'),
            _2s=M('Falling Block', 13, 3, 25, 0, None, P((-4, -36), (0, -60), hf=(20, -50), hb=(-20, -50)), P((0, -42), (0, -68), hf=(30, -112), hb=(-22, -60)), on={13: tetromino}),
            _5u=M('INSERT COIN', 10, 6, 44, 0, None, *SUPER, on={8: fleet}))),
    'duke': Obj(
        name='Duke', world='Newcomer', jump=-8.4, size=1.05, wide=14, stage='gym',
        stance=P((-2, -43), (3, -67), hf=(20, -76), hb=(12, -74), ff=(15, 0), fb=(-16, 0), head=(4, -16)), about='Never kicks, never needs to. Slips through what you throw.',
        moves=basic(
            _5l=M('left jab', 4, 3, 7, 34, (6, -86, 46, 20), P((-4, -43), (0, -67), hf=(14, -76), hb=(10, -74)), P((4, -42), (10, -67), hf=(48, -76), hb=(10, -74)), stun=16, bs=10, push=2.6, trail=None),
            _5h=M('cross', 8, 4, 19, 80, (8, -88, 54, 32), P((-8, -42), (-6, -66), hf=(18, -76), hb=(-18, -64)), P((10, -40), (20, -64), hf=(12, -76), hb=(58, -72), ff=(22, 0), fb=(-22, 0)), stun=21, bs=14, push=4.4, tier=2, trail='hb', snd='swing'),
            _2h=M('body blow', 9, 4, 21, 74, (6, -42, 48, 34), P((-8, -28), (-4, -50), hf=(12, -48), hb=(-20, -40)), P((4, -26), (16, -44), hf=(10, -56), hb=(50, -30), ff=(20, 0), fb=(-22, 0)), guard='low', kb='down', bs=13, push=3.4, tier=2, trail='hb', snd='swing'),
            _jh=M('overhand', 9, 7, 11, 82, (0, -66, 46, 56), P((0, -50), (-2, -75), hf=(14, -74), hb=(-14, -100), ff=(12, -26), fb=(-8, -20)), P((0, -50), (10, -72), hf=(10, -70), hb=(40, -42), ff=(10, -28), fb=(-12, -22)), guard='high', air=True, stun=22, bs=15, push=3.2, tier=2, trail='hb', snd='swing'),
            _5s=M('Gazelle Hook', 14, 5, 26, 88, (0, -98, 50, 60), P((-8, -28), (0, -48), hf=(-10, -42), hb=(14, -56), ff=(12, 0), fb=(-22, 0)), P((8, -46), (18, -70), hf=(44, -82), hb=(14, -70), ff=(24, 0), fb=(-20, -6)), vx=(6, 19, 6.0), stun=24, bs=13, push=4, kb='down', trail='hf', snd='dash'),
            _6s=M('Slip and Rip', 17, 5, 20, 84, (-46, -84, 96, 60), P((2, -28), (18, -44), hf=(26, -56), hb=(22, -50), ff=(20, 0), fb=(-18, 0)), P((4, -40), (14, -62), hf=(8, -72), hb=(46, -58), ff=(20, 0), fb=(-20, 0)), vx=(3, 16, 6.6), inv=(3, 15), thru=True, stun=23, bs=13, push=3.4, kb='down', trail='hb', snd='swing'),
            _2s=M('Rising Bell', 5, 11, 29, 112, (-4, -116, 42, 90), P((-4, -26), (4, -46), hf=(8, -26), hb=(12, -56)), P((4, -52), (8, -77), hf=(24, -116), hb=(4, -66), ff=(12, -8), fb=(-10, -2)), vx=(4, 14, 1.8), vy=(5, -6.4), inv=(0, 9), kb='launch', stun=26, bs=14, push=3, trail='hf', snd='swing'),
            _5u=M('TEN COUNT', 9, 50, 28, 46, (-6, -98, 62, 78), P((-8, -40), (-4, -62), hf=(8, -70), hb=(4, -66)), P((6, -40), (16, -64), hf=(50, -76), hb=(10, -70), ff=(20, 0), fb=(-22, 0)), keys='flurry', rehit=5, vx=(9, 56, 2.6), inv=(0, 10), stun=24, bs=12, push=1.1, kb='last', trail='hf', snd='dash'))),
    'corvo': Obj(
        name='Corvo', world='Twin Spirit', jump=-8.6, size=1.02, wide=12, stage='town',
        stance=P((-2, -45), (1, -70), hf=(20, -48), hb=(-8, -58), ff=(12, 0), fb=(-13, 0), w=66, head=(5, -16)), about='Patient. Fills the floor with something you should not breathe.',
        moves=basic(
            _5l=M('cane tap', 6, 3, 10, 33, (8, -80, 50, 22), P((-4, -44), (-2, -69), hf=(10, -66), hb=(-10, -58), w=-100), P((2, -43), (6, -69), hf=(24, -66), hb=(-12, -58), w=-6), trail='w', **CL),
            _2l=M('ankle tap', 7, 3, 12, 28, (8, -32, 52, 18), P((-6, -26), (0, -48), hf=(8, -34), hb=(-10, -40), w=0), P((-2, -26), (8, -46), hf=(26, -26), hb=(-10, -40), w=6), guard='low', **CL),
            _5h=M('scourge', 12, 4, 22, 84, (6, -98, 62, 80), P((-6, -44), (-6, -69), hf=(-4, -92), hb=(12, -62), w=-150), P((8, -40), (16, -64), hf=(36, -50), hb=(-12, -58), w=16, ff=(22, 0), fb=(-20, 0)), stun=23, bs=15, push=4.8, **CH),
            _2h=M('hooked cane', 11, 4, 23, 72, (6, -26, 62, 26), P((-8, -26), (-8, -48), hf=(-14, -40), hb=(8, -44), w=-200), P((0, -24), (10, -42), hf=(32, -18), hb=(-12, -40), w=6, ff=(22, 0), fb=(-22, 0)), guard='low', kb='down', bs=13, **CH),
            _jh=M('carrion drop', 10, 7, 11, 78, (0, -72, 52, 66), P((0, -50), (-4, -75), hf=(-2, -96), hb=(-22, -84), w=-150, ff=(12, -26), fb=(-8, -20)), P((0, -50), (10, -72), hf=(26, -46), hb=(-22, -86), w=44, ff=(10, -28), fb=(-12, -22)), guard='high', air=True, stun=25, bs=15, **CH),
            _5s=M('Vial', 12, 2, 20, 0, None, P((-6, -42), (-8, -67), hf=(16, -46), hb=(-24, -86), w=66), P((4, -42), (10, -67), hf=(12, -46), hb=(40, -80), w=80), on={13: vial}),
            _6s=M('Crow Call', 9, 2, 28, 0, None, P((-6, -42), (-6, -67), hf=(14, -46), hb=(-16, -60), w=66), P((2, -45), (4, -71), hf=(14, -48), hb=(30, -98), w=74), on={9: crow}),
            _2s=M('Miasma Step', 8, 3, 21, 0, None, P((0, -36), (4, -58), hf=(20, -40), hb=(6, -50), w=70), P((-8, -40), (-16, -62), hf=(8, -52), hb=(-34, -72), ff=(14, -4), fb=(-22, 0), w=40), on={8: miasma}, vx=(6, 20, -5.0), inv=(4, 18)),
            _5u=M('MURDER OF CROWS', 6, 8, 46, 0, None, *SUPER, on={4: murder}))),
    'safira': Obj(
        name='Safira', world='???', jump=-8.8, size=1.0, wide=12, stage='dunes', glide=True, stretch=True, hover=True,
        stance=P((-2, -50), (2, -75), hf=(20, -86), hb=(-16, -66), ff=(10, -8), fb=(-6, -14), head=(3, -16)), about='No feet, no hurry. Her hands come up where you stand.',
        moves=basic(
            _5h=M('tail lash', 9, 4, 21, 74, (4, -88, 54, 40), P((0, -50), (4, -74), hf=(16, -88), hb=(-10, -70), ff=(-14, -26), fb=(-10, -20)), P((4, -52), (-10, -72), hf=(-16, -92), hb=(-32, -76), ff=(54, -68), fb=(26, -58)), stun=21, bs=14, push=4.4, tier=2, trail='ff', snd='swing'),
            _2h=M('tail sweep', 9, 4, 21, 70, (6, -22, 56, 22), P((-8, -30), (-4, -52), hf=(14, -48), hb=(-12, -42), ff=(-10, -6), fb=(-12, -8)), P((-6, -26), (-14, -46), hf=(6, -40), hb=(-34, -24), ff=(48, -6), fb=(20, -8)), guard='low', kb='down', bs=13, push=3.5, tier=2, trail='ff', snd='swing'),
            _5s=M('Dust Devil', 15, 3, 25, 0, None, *CAST, on={15: twister}),
            _6s=M('Mirage', 17, 6, 23, 78, (-56, -92, 108, 56), P((-4, -48), (-6, -72), hf=(4, -80), hb=(2, -76), ff=(-22, -14), fb=(-20, -16)), P((4, -50), (12, -74), hf=(48, -70), hb=(-40, -78), ff=(-14, -10), fb=(-16, -14)), vx=(5, 16, 9.6), inv=(4, 16), thru=True, stun=23, bs=13, push=3, kb='down', trail='hf', snd='smoke'),
            _2s=M('Grasping Smoke', 15, 3, 31, 0, None, P((-2, -46), (4, -68), hf=(24, -40), hb=(-18, -44)), P((0, -52), (0, -78), hf=(28, -112), hb=(-26, -108)), on={15: hand}),
            _5u=M('THREE WISHES', 10, 6, 46, 0, None, *SUPER, on={8: wishes}))),
    'brine': Obj(
        name='Brine', world='Chopper Rescue', jump=-7.9, size=1.08, wide=17, stage='reef',
        stance=P((-2, -43), (0, -67), hf=(21, -46), hb=(-17, -46), ff=(18, 0), fb=(-18, 0), w=50, head=(3, -17)), about='Slow as the tide and just as hard to stop. Beware the bubbles.',
        moves=basic(
            _5l=M('lead glove', 6, 4, 10, 42, (6, -80, 44, 22), P((-4, -43), (-4, -66), hf=(16, -46), hb=(-10, -60), w=50, ff=(18, 0), fb=(-18, 0)), P((2, -42), (10, -65), hf=(10, -44), hb=(50, -66), w=60, ff=(18, 0), fb=(-18, 0)), **CL),
            _5h=M('anchor blow', 14, 4, 24, 106, (6, -94, 60, 90), P((-6, -43), (-8, -66), hf=(-6, -92), hb=(-16, -58), w=-140, ff=(18, 0), fb=(-18, 0)), P((8, -38), (18, -60), hf=(38, -44), hb=(-4, -44), w=30, ff=(26, 0), fb=(-22, 0)), stun=24, bs=16, push=5.2, **CH),
            _2h=M('dredge', 12, 4, 24, 84, (6, -26, 62, 26), P((-8, -26), (-8, -47), hf=(-18, -40), w=-190, ff=(18, 0), fb=(-18, 0)), P((0, -24), (12, -42), hf=(34, -18), w=6, ff=(24, 0), fb=(-22, 0)), guard='low', kb='down', bs=14, **CH),
            _jh=M('dead weight', 11, 8, 12, 92, (-6, -58, 50, 60), P((0, -50), (-4, -74), hf=(-4, -96), w=-150, ff=(12, -26), fb=(-8, -20)), P((0, -50), (10, -72), hf=(24, -40), w=58, ff=(10, -28), fb=(-12, -22)), guard='high', air=True, stun=23, bs=16, **CH),
            _5s=M('Riptide', 17, 3, 26, 0, None, P((-6, -42), (-8, -65), hf=(-10, -60), hb=(-20, -50), w=-190, **UP), P((4, -34), (14, -56), hf=(36, -30), hb=(24, -34), w=20, ff=(24, 0), fb=(-22, 0)), on={17: wave}, trail='w', snd='swing'),
            _6s=M('Keelhaul', 15, 6, 28, 110, (0, -92, 80, 74), P((-10, -40), (-12, -62), hf=(-26, -70), hb=(-16, -54), w=-190, ff=(16, 0), fb=(-24, 0)), P((10, -38), (20, -60), hf=(46, -62), hb=(-8, -52), w=2, ff=(28, 0), fb=(-26, 0)), vx=(8, 19, 4.8), armor=(5, 18), stun=24, bs=16, push=6, kb='down', trail='w', snd='swing'),
            _2s=M('Bubble Trap', 14, 3, 23, 0, None, P((-4, -40), (-4, -63), hf=(18, -44), hb=(-10, -70), w=50, **UP), P((2, -42), (8, -66), hf=(14, -42), hb=(44, -58), w=60, **UP), on={14: bubble}),
            _5u=M('THE BIG ONE', 12, 6, 50, 0, None, *SUPER, on={8: whale}))),
}
ORDER = ['ace', 'kage', 'ren', 'oyuki', 'tetsu', 'volk', 'shogun', 'zuri', 'coin', 'duke', 'corvo', 'safira', 'brine', 'glitch']
GLITCH = Obj(name='Glitch', world='???', archetype='Wildcard', points=None, hp=1040, stage='void', about='Changes into another fighter every few seconds.')


def info(cid):
    return GLITCH if cid == 'glitch' else ROSTER[cid]


QUOTES = {
    'ace': 'Nobody gets left behind. Not even you. Need a lift?', 'kage': 'You had thirty-two thousand colours. I needed three.', 'ren': 'You swung to win. I swung to finish.',
    'oyuki': 'The heron stands still longest just before it strikes.', 'tetsu': 'Good steel gets hit a lot too. Come back tomorrow.', 'volk': 'I did not lose the last war. I ran out of helicopters to shoot at.', 'shogun': 'You climbed eight floors to kneel. The stairs were optional.',
    'zuri': 'You were counting the beat. I was the beat.', 'coin': 'GAME OVER. CONTINUE? 9... 8... 7... Take your time, I have all day.',
    'duke': 'You had a plan. Everybody has one until the bell.', 'corvo': 'Rest, fluids, and never fight me again. That will be two silver.', 'safira': 'You wished to win. You should have rubbed the lamp first.', 'brine': 'I have been hit by whales, friend. Friendly ones.',
    'glitch': 'Y0U W3RE N3VER S4VED.',
}
ENDINGS = {
    'ace': 'The two worlds come unstuck. Ace flies the others home one by one, and logs it as a routine patrol. The katana on his cabin wall is never explained.',
    'kage': 'Kage could have stayed in the world with more colours. He looked at it for one whole frame, then went back to the dark, where everyone is made of squares.',
    'ren': 'Ren bows to the place where Glitch stood. Something of him was in there, and it was not the worst part of it. He walks home. It takes eleven days.',
    'oyuki': 'The lake freezes over again, smooth this time. Oyuki dances on it alone until morning. Far off, something with rotors keeps a respectful distance.',
    'tetsu': 'Tetsu sweeps what is left of Glitch into the furnace and hammers it for a week. It makes a very good blade. It is sharp in both worlds.',
    'volk': 'Volk holds the high ground, the low ground and the sky. There is nobody left to fight for it. The next morning a distress call comes in, and the Commander answers it.',
    'shogun': 'The Shogun takes back the tower and sits down on its highest floor. It is very quiet up there. After a while the doors are left open, in case anybody would like to climb.',
    'zuri': 'The party on the beach goes on for three days and in two resolutions. Zuri teaches everyone the first step. Tetsu is, to general surprise, the best at it.',
    'coin': 'Coin-Op rolls back to its corner of the arcade and plugs itself in. A new name is at the top of its high score table. It lets the children beat it, but never by much.',
    'duke': 'Duke hangs a new belt above the gym door. It says CHAMPION OF BOTH WORLDS. On Mondays he teaches the neighbourhood children to keep their hands up, and Kage to stop biting.',
    'corvo': 'Corvo bottles the last of Glitch and labels it in a very neat hand. In the town the fog lifts, and for the first time in years nobody needs a doctor. He is delighted. He is also a little bored.',
    'safira': 'Three wishes were owed for closing the tear. Safira spends the first on the desert, the second on the lamp, which breaks, and keeps the third. She has not decided. She has time.',
    'brine': 'Brine walks back into the sea without saying much. That evening every light on the harbour goes on by itself, and something the size of a church sings until morning.',
    'glitch': 'With nobody left to copy, Glitch holds still for the first time. In the quiet it finds a shape that is not anyone else. It is small. It likes it.',
}
