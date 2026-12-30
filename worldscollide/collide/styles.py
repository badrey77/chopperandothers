"""What makes each fighter their own kind of fighter: an archetype, a budget of qualities, and three signature strings.

Every fighter spends the same BUDGET on health, strength, mobility and range. Health, damage and speed are worked out from the points;
range is what their moves and projectiles already have. A signature string is a fixed run of buttons whose follow-ups exist nowhere else.
"""
from .roster import LINGER_FX as FX
from .roster import M, P, ROSTER

BUDGET = 22
# archetype, (health, strength, mobility, range), how the computer plays it, what to do with it
STYLES = {
    'ace': ('All-rounder', (6, 5, 6, 5), 'even', 'No weakness and no miracle. Adapt.'),
    'kage': ('Assassin', (3, 5, 9, 5), 'rush', 'Fastest of all, and easy to break. Get in, get out.'),
    'ren': ('Duelist', (4, 7, 4, 7), 'even', 'Let them come, then answer once.'),
    'oyuki': ('Aerialist', (5, 4, 8, 5), 'rush', 'Knock them up. The air is yours.'),
    'tetsu': ('Grappler', (9, 9, 2, 2), 'grab', 'Walk through it. Every string ends in a throw.'),
    'volk': ('Trapper', (6, 5, 4, 7), 'zone', 'Mine the floor, then push them onto it.'),
    'shogun': ('Spacer', (7, 6, 1, 8), 'zone', 'Hold them at the end of the blade.'),
    'zuri': ('Mix-up', (5, 5, 8, 4), 'rush', 'Same start, high or low finish. Make them guess.'),
    'coin': ('Zoner', (5, 5, 3, 9), 'zone', 'Win from the other side of the screen.'),
    'duke': ('Rushdown', (6, 7, 7, 2), 'rush', 'Longest strings, shortest arms. Stay close.'),
    'corvo': ('Poisoner', (4, 5, 4, 9), 'zone', 'Leave a cloud, step back, wait.'),
    'safira': ('Trickster', (3, 3, 8, 8), 'zone', 'Never be where they are looking.'),
    'brine': ('Juggernaut', (10, 6, 2, 4), 'grab', 'Take one hit to land a bigger one.'),
}
QUALITIES = ('Health', 'Strength', 'Mobility', 'Range')

U = dict(ff=(20, 0), fb=(-18, 0))
MID, LOW, HIGH, LONG = (4, -86, 56, 38), (4, -34, 58, 34), (0, -112, 54, 66), (8, -82, 78, 30)
# name: wind-up, strike, box, trail, how it must be guarded
SHAPES = {
    'cross': (P((-4, -44), (-2, -68), hf=(14, -70), hb=(-14, -64)), P((6, -42), (14, -67), hf=(6, -66), hb=(50, -70), **U), MID, 'hb', 'mid'),
    'hook': (P((-4, -44), (-4, -68), hf=(-12, -68), hb=(10, -64)), P((6, -42), (14, -67), hf=(38, -76), hb=(4, -62), **U), MID, 'hf', 'mid'),
    'body': (P((-4, -36), (0, -58), hf=(12, -60), hb=(-16, -48)), P((4, -34), (15, -53), hf=(12, -60), hb=(47, -44), **U), MID, 'hb', 'mid'),
    'upper': (P((-4, -30), (2, -52), hf=(8, -28), hb=(10, -58)), P((4, -48), (8, -73), hf=(26, -110), hb=(-2, -62), ff=(18, 0), fb=(-12, -4)), HIGH, 'hf', 'mid'),
    'elbow': (P((-4, -44), (-4, -68), hf=(8, -74), hb=(2, -60)), P((8, -41), (20, -64), hf=(28, -58), hb=(8, -56), **U), MID, None, 'mid'),
    'knee': (P((-2, -45), (0, -70), ff=(6, -18)), P((8, -48), (0, -72), hf=(18, -84), hb=(10, -82), ff=(26, -34), fb=(-6, 0)), MID, None, 'mid'),
    'high': (P((0, -46), (-4, -69), ff=(8, -30)), P((4, -49), (-12, -68), hf=(-6, -60), hb=(-28, -58), ff=(46, -92), fb=(-2, 0)), HIGH, 'ff', 'mid'),
    'shin': (P((0, -44), (-2, -68), ff=(6, -20)), P((4, -44), (-6, -67), hf=(0, -58), hb=(-20, -56), ff=(52, -22), fb=(-4, 0)), LOW, 'ff', 'low'),
    'axe': (P((0, -48), (-6, -71), ff=(20, -104), hf=(-4, -62), hb=(-24, -62)), P((6, -46), (2, -70), hf=(-8, -60), hb=(-24, -64), ff=(46, -24), fb=(-4, 0)), (4, -92, 54, 80), 'ff', 'high'),
    'back': (P((-2, -44), (4, -66), hf=(6, -56), hb=(-4, -56), ff=(-8, -24), fb=(4, 0)), P((8, -50), (-10, -60), hf=(-20, -44), hb=(-34, -56), ff=(60, -60), fb=(0, 0)), (4, -82, 62, 40), 'ff', 'mid'),
    'sweep': (P((-8, -26), (-4, -48), hf=(14, -44), hb=(-10, -38), ff=(2, -4)), P((-8, -20), (-18, -40), hf=(4, -30), hb=(-36, -10), ff=(46, -4), fb=(-14, 0)), LOW, 'ff', 'low'),
    'palms': (P((-8, -42), (-8, -66), hf=(4, -60), hb=(0, -56)), P((8, -40), (16, -64), hf=(50, -66), hb=(48, -58), ff=(24, 0), fb=(-22, 0)), MID, 'hf', 'mid'),
    'head': (P((-6, -43), (-10, -66), hf=(10, -54), hb=(-4, -54), head=(-2, -16)), P((8, -40), (24, -58), hf=(6, -46), hb=(-6, -48), head=(14, -10), **U), MID, None, 'mid'),
    'stomp': (P((0, -46), (-2, -70), ff=(18, -40)), P((6, -42), (10, -66), hf=(-4, -56), hb=(-20, -56), ff=(38, -2), fb=(-10, 0)), LOW, 'ff', 'low'),
    'spring': (P((-3, -42), (-2, -68), hf=(-20, -60), hb=(10, -56)), P((2, -42), (6, -68), hf=(80, -64), hb=(-22, -54)), LONG, 'hf', 'mid'),
    'spring2': (P((-3, -42), (-2, -68), hf=(12, -58), hb=(-30, -56)), P((4, -42), (8, -68), hf=(-6, -56), hb=(84, -66)), LONG, 'hb', 'mid'),
    'grab': (P((-4, -44), (0, -68), hf=(14, -66), hb=(10, -64)), P((6, -43), (12, -68), hf=(38, -68), hb=(36, -60)), (0, -80, 72, 60), None, 'mid'),
    # with something in the hand
    'chop': (P((-4, -44), (-4, -69), hf=(0, -94), w=-150), P((6, -40), (14, -64), hf=(35, -46), w=22, **U), (4, -98, 62, 84), 'w', 'mid'),
    'rise': (P((-6, -30), (2, -52), hf=(-6, -28), w=150), P((2, -46), (4, -71), hf=(24, -94), w=-68, ff=(18, 0), fb=(-14, 0)), (0, -122, 60, 104), 'w', 'mid'),
    'thrust': (P((-10, -42), (-8, -66), hf=(0, -60), hb=(-12, -56), w=-4), P((10, -38), (20, -60), hf=(46, -60), hb=(-6, -54), w=0, ff=(28, 0), fb=(-26, 0)), (6, -80, 74, 30), 'w', 'mid'),
    'reap': (P((-8, -26), (-8, -48), hf=(-14, -40), w=-200), P((0, -24), (10, -42), hf=(33, -18), w=6, ff=(22, 0), fb=(-22, 0)), (4, -30, 68, 30), 'w', 'low'),
    'turn': (P((-2, -44), (4, -66), hf=(-16, -62), hb=(8, -58), w=190), P((6, -42), (10, -66), hf=(36, -66), hb=(-12, -58), w=8, **U), (0, -90, 68, 46), 'w', 'mid'),
    'butt': (P((-4, -44), (-4, -68), hf=(6, -60), w=-100), P((8, -42), (16, -65), hf=(34, -68), w=-125, **U), MID, None, 'mid'),
}
TALL = {'shogun': 16}                                        # longer weapon, longer box


def go(button, shape, name, **k):
    """A follow-up in the middle of a string: quick, light, and it steps in."""
    return button, shape, name, {**dict(su=6, ac=3, rc=15, dmg=34, stun=21, bs=12, push=1.2, vx=(1, 7, 2.8), tier=1), **k}


def end(button, shape, name, **k):
    """The last blow of a string."""
    return button, shape, name, {**dict(su=9, ac=4, rc=23, dmg=74, stun=24, bs=14, push=4.6, vx=(1, 10, 2.6), tier=2, snd='swing', last=True), **k}


def throw(button, name, kind='toss', **k):
    """Grapplers only: a throw that catches somebody who is still reeling."""
    return button, 'grab', name, {**dict(su=7, ac=5, rc=26, dmg=112, grab=kind, catch=True, tier=3, cancel=False, vx=(1, 8, 3.4), last=True), **k}


# title, first move, follow-ups. Buttons: l light, h heavy, t throw; 6 forward, 4 back, 2 down, 8 up, 5 nothing held.
STRINGS = {
    'ace': [('Pre-flight check', '5l', [go('5l', 'cross', 'cross-check'), end('5h', 'high', 'wheels up', kb='down')]),
            ('Low pass', '2l', [go('5h', 'shin', 'skid', guard='low'), end('6h', 'palms', 'all clear', kb='down', push=6)]),
            ('Hoist away', '5h', [end('6h', 'knee', 'hoist', kb='launch', cancel=False)])],
    'kage': [('Five squares', '5l', [go('5l', 'turn', 'two', dmg=26), go('5l', 'thrust', 'three', dmg=26), go('5l', 'rise', 'four', dmg=26), end('5h', 'chop', 'five', kb='down')]),
             ('Through and behind', '5l', [go('6l', 'thrust', 'slip through', vx=(1, 9, 9.5), thru=True, box=(-46, -84, 100, 40), stun=26), end('5h', 'turn', 'from behind', kb='down')]),
             ('Under the floor', '2l', [go('5l', 'reap', 'floorboard', dmg=28), end('2h', 'sweep', 'trapdoor', kb='down')])],
    'ren': [('Three moons', '5l', [go('5h', 'chop', 'second moon', su=8, dmg=48, tier=2, stun=24), end('5h', 'rise', 'third moon', kb='launch', cancel=False)]),
            ('Reed cutter', '2l', [end('6h', 'thrust', 'cut the reed', push=8, dmg=84)]),
            ('Falling leaf', '5h', [go('2h', 'reap', 'leaf', su=8, dmg=44, tier=2, stun=24), end('6h', 'turn', 'wind', kb='down')])],
    'oyuki': [('Take wing', '5l', [end('8h', 'high', 'take wing', kb='launch', cancel=False)]),
              ('Twin fans', '5h', [go('5l', 'hook', 'left fan'), go('5l', 'cross', 'right fan'), end('8h', 'upper', 'open sky', kb='launch', cancel=False)]),
              ('Skimming the ice', '2l', [go('2l', 'shin', 'skim', dmg=28), go('6l', 'palms', 'glide', vx=(1, 7, 4)), end('5h', 'axe', 'crack the ice', kb='down', guard='high')])],
    'tetsu': [('Tongs', '5l', [throw('5t', 'tongs')]),
              ('Hammer and anvil', '5l', [go('5h', 'chop', 'hammer', su=9, dmg=56, tier=2, stun=27, vx=(1, 10, 2.4)), throw('5t', 'anvil', 'drop', dmg=130)]),
              ('Bellows', '2l', [go('6l', 'head', 'bellows', stun=25), throw('6t', 'furnace', 'drop', dmg=126)])],
    'volk': [('Fall back', '5l', [end('4h', 'back', 'fall back', push=9, vx=(10, 20, -3.4))]),
             ('Boot drill', '5h', [go('5h', 'stomp', 'left boot', dmg=40, stun=25, tier=2), end('4h', 'back', 'right boot', push=9, kb='down', vx=(12, 20, -3))]),
             ('Left a present', '2l', [go('4l', 'elbow', 'look here'), end('2h', 'stomp', 'not there', kb='down', on={10: FX['mine']}, rc=26)])],
    'shogun': [('Keep your distance', '5l', [go('6l', 'thrust', 'one step', push=2.4), end('6h', 'thrust', 'ten steps', push=9)]),
               ('Harvest', '2l', [go('2h', 'reap', 'cut', su=8, dmg=44, tier=2, stun=25), end('5h', 'turn', 'gather', kb='down')]),
               ('Raise the banner', '5h', [end('4h', 'rise', 'raise the banner', kb='launch', cancel=False)])],
    'zuri': [('Guess high', '5l', [go('5h', 'high', 'and turn', dmg=42, stun=25, su=7), end('5l', 'axe', 'up here', guard='high', kb='down', su=10)]),
             ('Guess low', '5l', [None, end('2l', 'sweep', 'down here', guard='low', kb='down', su=10)]),
             ('Samba step', '5h', [go('6h', 'back', 'step', dmg=44, stun=25, vx=(1, 7, 4)), end('6h', 'high', 'and step', kb='launch', cancel=False)])],
    'coin': [('High score', '5l', [go('5l', 'spring2', 'ten', push=2), go('5l', 'spring', 'one hundred', push=2), end('6h', 'spring2', 'one thousand', kb='down', push=6)]),
             ('Two credits', '5h', [end('5h', 'spring2', 'second credit', push=8)]),
             ('Tilt', '2l', [go('5h', 'upper', 'tilt', su=7, dmg=42, stun=25), end('5l', 'spring', 'game over', kb='down')])],
    'duke': [('Combination one', '5l', [go('5h', 'cross', 'two', dmg=34), go('5l', 'hook', 'three', dmg=30), end('5h', 'upper', 'four', kb='launch', cancel=False)]),
             ('To the body', '2l', [go('6l', 'body', 'ribs', dmg=28), go('6l', 'body', 'ribs again', dmg=28), end('5h', 'hook', 'lights out', kb='down')]),
             ('Off the ropes', '5h', [go('5l', 'hook', 'off'), go('5l', 'body', 'the'), end('6h', 'cross', 'ropes', kb='down', push=6)])],
    'corvo': [('Prescription', '5l', [go('5l', 'butt', 'say ah'), end('2h', 'reap', 'twice daily', kb='down', on={10: FX['cloud']}, guard='low')]),
              ('Bleed the patient', '2l', [go('6l', 'thrust', 'lancet'), end('5h', 'rise', 'bloodletting', kb='launch', cancel=False)]),
              ('Keep them in bed', '5h', [end('4l', 'turn', 'bed rest', push=8, vx=(11, 21, -3.6), on={11: FX['cloud']})])],
    'safira': [('Now behind you', '5l', [go('4l', 'palms', 'vanish', vx=(1, 9, 9.5), thru=True, inv=(1, 6), box=(-46, -86, 100, 44), stun=26), end('5h', 'back', 'appear', kb='down')]),
               ('Handful of smoke', '5h', [end('2h', 'palms', 'handful', guard='mid', push=2, on={9: FX['hand']}, dmg=50, stun=30)]),
               ('Seven veils', '2l', [go('4l', 'hook', 'a veil', dmg=28), go('6l', 'cross', 'another', dmg=28), end('4h', 'high', 'the last', kb='down', push=6)])],
    'brine': [('Man overboard', '5l', [go('5l', 'head', 'bell'), throw('4t', 'overboard')]),
              ('Heave, ho', '5h', [end('8h', 'turn', 'heave, ho', su=11, dmg=96, armor=(1, 11), kb='down', push=6, stun=26, vx=(1, 12, 2.6))]),
              ('Low tide', '2l', [go('5h', 'chop', 'ebb', su=8, dmg=48, tier=2, stun=25), end('2h', 'reap', 'flood', kb='down')])],
}
# Fine tuning from thousands of computer matches: how hard the strings of a fighter hit.
EDGE = dict(ace=1.5, kage=1.5, ren=1.15, oyuki=1.4, tetsu=1, volk=1.6, shogun=1.35, zuri=1.05, coin=1, duke=.65, corvo=.6, safira=.6, brine=.6)
MOVELIST = {}                                                # fighter: [(title, [move keys])]


def build():
    for c, d in ROSTER.items():
        kind, points, plan, tip = STYLES[c]
        assert sum(points) == BUDGET, c
        h, s, m, _ = points
        d.archetype, d.points, d.plan, d.tip = kind, points, plan, tip
        d.hp, d.might = 760 + 40 * h, .86 + .028 * s
        d.walk, d.dash, d.jx = 1.4 + .2 * m, 4.6 + .32 * m, 1.8 + .16 * m
        d.back = d.walk * .87
        d.next, MOVELIST[c] = {}, []                         # next: move key -> {button: move key}
        for n, (title, first, steps) in enumerate(STRINGS[c]):
            at, keys = first, [first]
            for i, st in enumerate(steps):
                if st is None:                               # shares its middle with the string before
                    at = MOVELIST[c][n - 1][1][i + 1]
                    keys.append(at)
                    continue
                button, shape, name, k = st
                k = dict(k)
                wind, strike, box, trail, guard = SHAPES[shape]
                x, y, w, h = box
                key = f'{"2" if shape in ("reap", "sweep", "stomp") else "5"}{"abc"[n]}{i + 1}'
                mv = M(name, k.pop('su'), k.pop('ac'), k.pop('rc'), k.pop('dmg'), k.pop('box', (x, y, w + TALL.get(c, 0), h)), wind, strike, **{'trail': trail, 'guard': guard, 'snd': 'whiff', **k})
                mv.dmg = round(mv.dmg * EDGE[c])
                mv.button, mv.title = button, title if k.get('last') else None
                d.moves[key] = mv
                assert button not in d.next.setdefault(at, {}), (c, title)
                d.next[at][button] = key
                at = key
                keys.append(key)
            MOVELIST[c].append((title, keys))


build()
WAYS = {'2': 'down + ', '4': 'back + ', '6': 'forward + ', '8': 'up + ', '5': ''}


def press_for(c, key):
    """The button for a step of a string, in words."""
    b = getattr(ROSTER[c].moves[key], 'button', key)
    return WAYS[b[0]] + {'l': 'J', 'h': 'K', 't': 'U'}[b[1]]
