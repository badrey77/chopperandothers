"""The levels. Each is a 30-unit tile grid (x right, y down) plus the people and things in it.

# stone   b timber you can hang from   - one-way platform   B bamboo   G duel gate   K locked door   X boss door
i ice that breaks under armour   r raised drawbridge (not there until its rope is cut)
"""
from types import SimpleNamespace as Obj

T, H, FLOOR = 30, 18, 14
SOLID = set('#bBGKXi')
NINJA, SAMURAI = 8, 16


class Map:
    """Tile painter: fills are inclusive."""

    def __init__(self, w):
        self.w, self.g = w, [[' '] * H for _ in range(w)]
        self(0, w - 1, FLOOR, H - 1, '#')

    def __call__(self, x0, x1, y0, y1, c):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                self.g[x][y] = c


def foe(kind, tx, face=-1, x0=None, x1=None, group='', row=FLOOR, hp=4, **kw):
    big = kind in ('lord', 'abbot', 'shogun')
    base = dict(kind=kind, x=tx * T + 15., y=row * T * 1., w=34 if big else 24, h=66 if big else 50, hp=hp, max=hp, face=face, x0=(x0 or tx) * T + 15, x1=(x1 or tx) * T + 15, group=group, state='idle', t=0., cd=.6,
                notice=0., alert=0., last=tx * T + 15., lost=9., wait=1., flash=0., passive=False, asleep=False, key=False, move='slash', walk=0., dead=False, look=0., vx=0., form='blade', form_t=0., hits=0, volley=0)
    base.update(kw)
    return Obj(**base)


def lamp(tx, row, a, b, top):
    return Obj(x=tx * T, y=row * T, x0=a * T, x1=b * T, top=top * T, lit=True)


def row_of_lamps(x0, n, gap, row, top):
    return [lamp(x0 + gap * (i + .5), row, x0 + gap * i, x0 + gap * (i + 1), top) for i in range(n)]


def post(tx, hp, work, kind='post', row=FLOOR):
    return Obj(x=tx * T, y=row * T, hp=hp, max=hp, work=work, kind=kind)


def work(key=None, how=None, smash=None, lay=None, drop=None, alarm=()):
    """What happens once every post of the set is cut: a door falls, a bridge drops or a load lands on people."""
    return Obj(key=key, how=how, smash=smash, lay=lay, drop=drop, alarm=alarm, done=False)


def level(m, **kw):
    base = dict(w=m.w, grid=m.g, foes=[], darks=[], lamps=[], rings=[], shrines=[], posts=[], works=[], rooms=[], winds=[], fires=[], perches=[], duel=None, lock=None, track=lambda g, dt, tx: None)
    base.update(kw)
    return Obj(**base)


def share(g, dt, key, tx, x0, x1, test, a, b):
    """Name a solution after whichever way took more of the time between two points."""
    if x0 < tx < x1:
        g.tally[(key, test)] = g.tally.get((key, test), 0) + dt
    if tx > x1 and key not in g.solved:
        g.solved[key] = a if g.tally.get((key, True), 0) > g.tally.get((key, False), 0) else b


# ---- 1 -----------------------------------------------------------------------------------------
def castle():
    m = Map(220)
    m(14, 14, 9, 13, 'B'); m(36, 40, FLOOR, 17, ' ')
    m(57, 62, 10, 10, '-'); m(68, 72, 4, 9, '#'); m(70, 70, 10, 13, 'G')
    m(93, 131, FLOOR, 17, ' '); m(96, 128, FLOOR, FLOOR, 'b')
    m(93, 93, 16, 17, '#'); m(94, 95, 17, 17, '#'); m(131, 131, 16, 17, '#'); m(129, 130, 17, 17, '#'); m(134, 137, 9, 9, '-')
    m(146, 146, 0, 9, '#'); m(147, 155, 7, 7, '#'); m(153, 153, 0, 5, '#')
    m(160, 160, 0, 9, '#'); m(160, 160, 10, 13, 'K')
    m(161, 186, 0, 7, '#'); m(161, 185, 8, 8, 'b'); m(186, 186, 8, 8, '#')
    m(187, 214, 0, 3, '#'); m(215, 219, 0, 17, '#'); m(191, 194, 10, 10, '-'); m(207, 210, 10, 10, '-')

    def track(g, dt, tx):
        if tx > 74:
            g.solved.setdefault('gate', 'over')
        share(g, dt, 'bridge', tx, 96, 129, g.p.hang, 'under', 'across')
    return level(
        m, id='castle', name='Castle of the Gate', theme='sunset', root=45, boss='Lord Kurogane', line='Two spirits, one grave.', track=track,
        foes=[foe('guard', 26, 1, 23, 31, 'wood'), foe('guard', 47, -1, 44, 50, 'wood2'),
              foe('captain', 66, -1, group='gate', hp=10), foe('guard', 64, -1, 62, 65, 'gate'), foe('guard', 67, -1, group='gate'), foe('guard', 77, 1, 76, 79, 'gate'), foe('guard', 82, 1, group='gate'),
              foe('archer', 108, group='bridge', hp=2), foe('archer', 121, group='bridge', hp=2), foe('archer', 135, group='bridge', hp=2, row=9),
              foe('guard', 149, 1, group='loft', row=7, asleep=True, key=True), foe('guard', 168, -1, 165, 171, 'keep'), foe('guard', 177, 1, 174, 180, 'keep'), foe('lord', 207, hp=24)],
        darks=[(18, 9, 22, 14), (43, 9, 46, 14), (57, 10, 63, 14), (73, 9, 76, 14), (147, 0, 153, 7), (161, 8, 164, 14)],
        lamps=[lamp(168, 10, 164, 172, 9), lamp(177, 10, 172, 182, 9)] + row_of_lamps(187, 5, 5.6, 8, 4),
        rings=[(67 * T, 3 * T), (38.5 * T, 9 * T), (157.5 * T, 3 * T)], shrines=[52, 90, 142, 184], rooms=[(146, 220, 0)],
        posts=[post(157.5, 2, 0), post(159.27, 2, 0)], works=[work('keep', 'cut', smash='K', alarm=('keep', 'loft'))],
        lock=Obj(x0=157.5, x1=160, key='keep', how=dict(stolen='key', taken='key')), duel=Obj(x0=55, x1=69.5, back=50, key='gate'), arena=Obj(door=186, trigger=189, x0=187, x1=215),
        goals=[('gate', 'The gate', dict(over='Crossed over the roofs', duel='Won the duel', force='Broke through by force')), ('bridge', 'The bridge', dict(under='Hung beneath it', across='Walked into the arrows')),
               ('keep', 'The keep', dict(key='Stole the key', cut='Cut the door down')), ('boss', 'The lord', dict(shadow='Struck from the dark', blade='Beaten blade to blade'))],
        hints=[(1, 9, 'One body, two spirits. TAB: become the samurai.', 'One body, two spirits. TAB: become the ninja.'),
               (9, 14, 'Jump twice, or hold toward the bamboo to climb.', 'Bamboo is only grass to a katana. ATTACK.'),
               (16, 23, 'You vanish in shadow. Strike him from behind.', 'Tap DEFEND as he strikes to parry. Then cut.'),
               (32, 36, 'Jump twice, or TECH to hook the ring.', 'Too wide to jump. TECH to dash in mid-air.'),
               (51, 56, 'The awning, then the ring. Nobody guards a roof.', 'Walk up openly. Their captain will want a duel.'),
               (88, 95, 'Archers watch the deck. Timber can be held from below.', 'DEFEND turns arrows back on the archers.'),
               (142, 147, 'A key keeper sleeps in the loft. Climb the shaft.', 'Two posts hold that door up. Not for long.'),
               (153, 157, 'Hold DOWN to crawl through.', None),
               (161, 165, 'UP + ATTACK puts out lanterns. The ceiling is timber.', 'Two guards. They will not kneel to you.'),
               (183, 187, 'He cannot fight what he cannot see. Lanterns first.', 'His guard is perfect until you parry. Red cannot be parried.')])


# ---- 2 -----------------------------------------------------------------------------------------
def harbour():
    m = Map(172)
    m(10, 14, 10, 10, '-')
    m(26, 43, FLOOR, 17, ' '); m(26, 43, FLOOR, FLOOR, 'r')
    m(53, 55, 12, 12, '-'); m(56, 84, 11, 12, '#'); m(67, 73, 12, 12, ' ')          # the ship: a deck, and a crawlspace under it
    m(95, 95, 0, 9, '#'); m(96, 117, 0, 8, '#'); m(96, 117, 9, 9, 'b'); m(118, 118, 0, 9, '#'); m(118, 118, 10, 13, 'K')
    m(119, 157, 0, 2, '#'); m(126, 126, 3, 8, '#'); m(158, 171, 0, 17, '#')
    m(130, 133, 10, 10, '-'); m(140, 144, 9, 9, '-'); m(151, 154, 10, 10, '-')

    def track(g, dt, tx):
        if tx > 45:
            g.solved.setdefault('span', 'cut' if g.works[0].done else 'hook')
        share(g, dt, 'ship', tx, 57, 85, g.p.y > 340, 'hold', 'deck')
    return level(
        m, id='harbour', name='Harbour of Shields', theme='harbour', root=43, boss='Oyuki the Heron', line='You will not reach me.', track=track,
        foes=[foe('shield', 19, -1, 17, 21, 'quay'), foe('archer', 46, group='quay2', hp=2),
              foe('guard', 65, -1, 64, 67, 'deck', 11), foe('guard', 69, -1, group='deck', row=11), foe('shield', 73, -1, group='deck', row=11), foe('guard', 80, -1, 78, 82, 'deck', 11), foe('guard', 71, 1, group='hold', asleep=True),
              foe('guard', 104, 1, 101, 108, 'store', key=True), foe('shield', 112, -1, group='store'), foe('guard', 115, -1, group='store'),
              foe('oyuki', 142, row=9, hp=16)],
        darks=[(10, 10, 15, 14), (67, 12, 74, 14), (96, 10, 100, 14), (119, 9, 122, 14)], lamps=[lamp(105, 11, 101, 109, 10), lamp(113, 11, 109, 117, 10)] + row_of_lamps(127, 5, 6.2, 6, 3),
        rings=[(30 * T, 8 * T), (35.5 * T, 8 * T), (41 * T, 8 * T)], shrines=[49, 90, 123], rooms=[(95, 172, 0)],
        posts=[post(24.5, 1, 0, 'rope'), post(60, 1, 1, 'rope', 11)], works=[work(lay='r'), work(drop=(62, 75))],
        lock=Obj(x0=115.5, x1=118, key='store', how=dict(stolen='pick', taken='crew')), arena=Obj(door=126, trigger=129, x0=127, x1=158), perches=[(131.5 * T + 15, 10 * T), (142 * T + 15, 9 * T), (152.5 * T + 15, 10 * T)],
        goals=[('span', 'The drawbridge', dict(hook='Swung over the masts', cut='Cut it down')), ('ship', 'The ship', dict(hold='Crawled through the hold', deck='Took the deck')),
               ('store', 'The warehouse', dict(pick='Picked his pocket', crew='Beat the key keeper')), ('boss', 'Oyuki', dict(shadow='Climbed up in the dark', blade='Returned her arrows'))],
        hints=[(1, 9, 'Shields stop shuriken. Get behind him.', 'Shields stop swords. TECH into him to break it.'),
               (22, 26, 'Three masts, three rings. TECH again in mid-air.', 'The rope holds the drawbridge up. ATTACK it.'),
               (50, 56, 'There is a gap under the deck. Hold DOWN to crawl.', 'Climb aboard. A rope on deck holds up the cargo.'),
               (91, 97, 'Touch the key keeper from behind to rob him.', 'One of these men has the key. Ask firmly.'),
               (120, 127, 'Put out the lanterns, then climb to her.', 'You cannot reach her. Her own arrows can.')])


# ---- 3 -----------------------------------------------------------------------------------------
def monastery():
    m = Map(174)
    m(24, 46, FLOOR, 16, ' '); m(24, 43, FLOOR, FLOOR, 'i'); m(45, 46, 16, 16, '#')
    m(55, 56, FLOOR, 15, ' '); m(57, 83, 15, 15, ' '); m(84, 85, FLOOR, 15, ' ')
    m(100, 130, 5, 5, '#'); m(110, 111, 5, 5, ' '); m(100, 100, 6, 9, '#'); m(100, 100, 10, 13, 'K'); m(107, 114, 9, 9, '-')
    m(130, 130, 0, 8, '#'); m(131, 160, 0, 3, '#'); m(161, 173, 0, 17, '#'); m(136, 139, 10, 10, '-'); m(152, 155, 10, 10, '-')

    def track(g, dt, tx):
        share(g, dt, 'lake', tx, 28, 44, g.p.y < 430, 'ice', 'cave')
        share(g, dt, 'ridge', tx, 58, 84, g.p.y > 430, 'under', 'storm')
        if tx > 102:
            g.solved.setdefault('temple', 'hatch')
    return level(
        m, id='monastery', name='Monastery of Snow', theme='snow', root=40, boss='The Blind Abbot', line='I hear only one of you.', track=track,
        foes=[foe('guard', 15, -1, 12, 18, 'steps'), foe('guard', 31, -1, 29, 34, 'cave', 17), foe('shield', 39, -1, group='cave', row=17), foe('archer', 49, group='shore', hp=2),
              foe('guard', 64, -1, 62, 67, 'ridge'), foe('archer', 72, group='ridge', hp=2), foe('shield', 78, -1, group='ridge'), foe('archer', 87, group='ridge', hp=2),
              foe('guard', 104, -1, 103, 106, 'temple'), foe('shield', 116, -1, group='temple'), foe('guard', 121, -1, 119, 123, 'temple'), foe('abbot', 150, hp=22)],
        darks=[(9, 9, 12, 14), (24, 15, 28, 17), (107, 5, 115, 14), (124, 9, 126, 14)], lamps=[lamp(104, 8, 101, 107, 6), lamp(119, 8, 115, 124, 6)], shrines=[52, 90, 127], rooms=[(100, 130, 5), (130, 174, 0)],
        winds=[(57, 84, -290)], posts=[post(94.5, 3, 0, 'bell')], works=[work('temple', 'bell', smash='K', alarm=('temple',))], arena=Obj(door=130, trigger=134, x0=131, x1=161),
        goals=[('lake', 'The lake', dict(ice='Ran across the ice', cave='Fell in and fought out')), ('ridge', 'The ridge', dict(under='Crawled below the wind', storm='Walked into the storm')),
               ('temple', 'The temple', dict(hatch='Dropped through the roof', bell='Rang the bell')), ('boss', 'The abbot', dict(shadow='Never made a sound', blade='Answered every blow'))],
        hints=[(1, 9, 'Up here the mountain itself picks sides.', 'Up here the mountain itself picks sides.'),
               (20, 25, 'The ice is thin, but so are you.', 'The ice will not hold armour. Be ready below.'),
               (52, 57, 'The wind would carry you off. Crawl under it.', 'The wind means nothing to iron. Walk.'),
               (91, 100, 'Climb the wall. There is a hatch in the roof.', 'Three blows on the bell and they must open.'),
               (124, 131, 'He is blind. Crawl. UP + ATTACK: a noise behind him.', 'He hears your armour. Parry, then cut.')])


# ---- 4 -----------------------------------------------------------------------------------------
def tower():
    m = Map(178)
    m(17, 17, 9, 13, 'B')
    m(25, 61, FLOOR, 17, ' '); m(25, 25, 16, 17, '#'); m(26, 27, 17, 17, '#'); m(28, 37, FLOOR, FLOOR, 'b'); m(38, 48, FLOOR, FLOOR, 'r'); m(49, 58, FLOOR, FLOOR, 'b'); m(59, 60, 17, 17, '#'); m(61, 61, 16, 17, '#')
    m(67, 67, 0, 9, '#'); m(68, 98, 0, 7, '#'); m(68, 98, 8, 8, 'b'); m(99, 164, 0, 3, '#')
    m(112, 127, 8, 8, '#'); m(128, 128, 4, 9, '#'); m(128, 128, 7, 7, ' '); m(128, 128, 10, 13, 'G')
    m(135, 135, 4, 8, '#'); m(165, 177, 0, 17, '#'); m(139, 142, 10, 10, '-'); m(158, 161, 10, 10, '-')

    def track(g, dt, tx):
        if tx > 62:
            g.solved.setdefault('moat', 'cut' if g.works[0].done else 'hook')
        share(g, dt, 'fire', tx, 71, 92, g.p.y < 330, 'over', 'through')
        if tx > 129:
            g.solved.setdefault('champion', 'loft')
    return level(
        m, id='tower', name="The Shogun's Tower", theme='ember', root=38, boss='The Twin Shogun', line='I, too, am two.', track=track,
        foes=[foe('shield', 12, -1, 10, 14, 'garden'), foe('guard', 21, -1, group='garden2'), foe('archer', 52, group='moat', hp=2), foe('archer', 57, group='moat', hp=2),
              foe('guard', 78, -1, 77, 79, 'fire'), foe('guard', 86, -1, 85, 87, 'fire'), foe('shield', 95, -1, group='fire'),
              foe('captain', 121, group='gate', hp=12), foe('guard', 118, -1, 116, 119, 'gate'), foe('guard', 124, group='gate'), foe('shogun', 155, hp=30)],
        darks=[(6, 9, 9, 14), (92, 9, 94, 14), (103, 9, 108, 14), (129, 9, 131, 14)], lamps=row_of_lamps(136, 5, 5.8, 8, 4), rings=[(43 * T, 10 * T), (110.5 * T, 5 * T)], shrines=[64, 100, 132], rooms=[(67, 178, 0)],
        fires=[(72, 75), (80, 83), (88, 91)], posts=[post(36.5, 1, 0, 'rope')], works=[work(lay='r')], duel=Obj(x0=107, x1=127, back=102, key='champion'), arena=Obj(door=135, trigger=138, x0=136, x1=165),
        goals=[('moat', 'The moat', dict(hook='Hooked across', cut='Dropped the bridge')), ('fire', 'The fire', dict(over='Crossed on the ceiling', through='Dashed through it')),
               ('champion', 'The champion', dict(loft='Passed above him', duel='Won the duel', force='Broke through by force')), ('boss', 'The Shogun', dict(shadow='Fell to the ninja', blade='Fell to the samurai'))],
        hints=[(1, 6, 'The last climb. Use everything you both know.', 'The last climb. Use everything you both know.'),
               (22, 29, 'Archers above, timber below, and one ring.', 'One rope holds the middle of the bridge.'),
               (66, 72, 'The ceiling is timber, and fire does not climb.', 'TECH: a dash goes through flame.'),
               (101, 107, 'Hook the ring, then crawl along the loft.', 'One more captain. One more duel.'),
               (130, 136, 'He changes as you do. In purple he throws, in gold he guards.', 'He changes as you do. In purple he is open, in gold he guards.')])


LEVELS = [castle, harbour, monastery, tower]
