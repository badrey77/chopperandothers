"""The rules of a fight. No drawing in here: 60 steps a second, two inputs in, state and events out."""
import random
from collections import deque
from types import SimpleNamespace as Obj

from . import styles                                         # fills in everybody's strings, health and speed
from .roster import GLITCH, ROSTER

WALL, APART, GRAV = 380, 420, .42
BUFFER, TECH, TIME = 7, 10, 60
FOOT = ('clone', 'lava', 'quake', 'ember', 'mine', 'cloud', 'twister', 'hand', 'wave')      # these stand on the floor: y is their base
LINGER = ('mine', 'cloud')                                  # these wait for somebody, so they are neither dodged nor counted
NEUTRAL = ('idle', 'walk', 'crouch')
SCALE = (1, 1, .85, .72, .6, .5, .42, .36, .3)
MOTIONS = {(2, 3, 6): '5s', (2, 1, 4): '2s', (6, 2, 3): '6s'}
NONE = Obj(x=0, y=0, l=False, h=False, s=False, u=False, t=False)


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def inp(x=0, y=0, keys=''):
    """x: -1 left, 1 right. y: -1 up, 1 down. keys: any of l h s u t (light, heavy, special, super, throw)."""
    return Obj(x=x, y=y, **{k: k in keys for k in 'lhsut'})


def progress(log, want):
    """How many steps of `want` the moves landed in this combo cover. Repeats of a multi-hit move are ignored; a wrong move ends it."""
    n = 0
    for i, k in enumerate(log):
        if n < len(want) and k == want[n]:
            n += 1
        elif not n or k != want[n - 1]:
            break
    return n


class Fighter:
    def __init__(self, cid, x, side):
        self.cid, self.side, self.form = cid, side, cid if cid != 'glitch' else 'ren'
        self.maxhp = GLITCH.hp if cid == 'glitch' else ROSTER[cid].hp
        self.wins, self.meter = 0, 0
        self.twin, self.log = False, []                      # twin: may change between Ren and Kage. log: moves that landed in the current combo
        self.reset(x)

    def reset(self, x):
        self.x, self.y, self.vx, self.vy, self.kx = x, 0, 0, 0, 0
        self.face, self.hp, self.lag = 1 if x < 0 else -1, self.maxhp, self.maxhp
        self.st, self.t, self.move, self.mt = 'idle', 0, None, 0
        self.stun = self.inv = self.combo = self.combo_dmg = self.juggle = self.chain = self.jumps = 0
        self.touched, self.struck, self.power, self.armored, self.landed = False, 0, 1, 0, False
        self.pup, self.guarding, self.high, self.dbl = 0, False, False, False
        self.buf, self.prev, self.dirs, self.now = None, NONE, deque(maxlen=18), NONE
        self.tap, self.tapt, self.morph, self.grabbed, self.air = 0, 99, 0, None, 0

    @property
    def d(self):
        return ROSTER[self.form]

    def set(self, st, t=0):
        self.st, self.t, self.move = st, t, None

    @property
    def ground(self):
        return self.y >= 0

    @property
    def low(self):
        return self.st == 'crouch' or (self.st == 'block' and self.now.y > 0) or (self.move is not None and self.key[0] == '2' and self.d.moves[self.key].tier < 3)

    def hurtbox(self):
        w, s = self.d.wide, self.d.size
        if self.st == 'air':
            return self.x - w - 6, self.y - 62, 2 * w + 12, 52
        if not self.ground:
            return self.x - w, self.y - 90 * s, 2 * w, 72 * s
        h = (62 if self.low else 94) * s
        return self.x - w, self.y - h, 2 * w, h

    def hitbox(self):
        m = self.move
        if not m or not m.box or m.grab or not m.su <= self.mt < m.su + m.ac:
            return None
        x, y, w, h = m.box
        s = self.d.size
        return (self.x + x * s if self.face > 0 else self.x - (x + w) * s), self.y + y * s, w * s, h * s


def overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


class Fight:
    def __init__(self, a, b, seed=0, need=2, training=False, clock=TIME, hp=(1, 1), meter=(0, 0), survive=False):
        """hp: share of full health each side starts a round with. survive: the first fighter wins if time runs out."""
        self.rng = random.Random(seed)
        self.f = [Fighter(a, -70, 0), Fighter(b, 70, 1)]
        self.f[0].foe, self.f[1].foe = self.f[1], self.f[0]
        self.need, self.training, self.round, self.events = need, training, 0, []
        self.clock, self.hp, self.survive = clock, hp, survive
        for f, m in zip(self.f, meter):
            f.meter = m
        self.next_round()

    # ---- what the moves may do to the world ----
    def say(self, name): self.events.append(('snd', name))
    def shake(self, n): self.events.append(('shake', n))
    def puff(self, x, y): self.events.append(('puff', x, y))
    def fx(self, name, x, face): self.events.append((name, x, face))
    def bound(self, x): return clamp(x, -WALL + 14, WALL - 14)

    # ---- rounds ----
    def next_round(self):
        self.round += 1
        for f, x, h in zip(self.f, (-70, 70), self.hp):
            f.reset(x)
            f.hp = f.lag = f.maxhp * h
        self.shots, self.phase, self.pt, self.time = [], 'intro', 0, self.clock * 60
        self.stop, self.flash, self.winner, self.slow = 0, 0, None, False
        self.say('round')

    def finish(self, why):
        a, b = self.f
        self.phase, self.pt, self.why = 'ko', 0, why
        self.winner = None if a.hp == b.hp or (a.hp <= 0 and b.hp <= 0) else a if a.hp > b.hp else b
        if self.survive and why == 'TIME UP':
            self.winner, why = a, 'SURVIVED'
        self.why = 'DOUBLE K.O.' if a.hp <= 0 and b.hp <= 0 else 'DRAW' if self.winner is None else 'PERFECT' if why == 'K.O.' and self.winner.hp == self.winner.maxhp else why
        for f in self.f:
            if self.winner in (f, None):
                f.wins += 1
        self.say('ko')

    @property
    def champion(self):
        a, b = self.f
        if max(a.wins, b.wins) < self.need or a.wins == b.wins:
            return None
        return a if a.wins > b.wins else b

    def step(self, i0, i1):
        self.pt += 1
        live = self.phase == 'fight'
        for f, i in zip(self.f, (i0, i1)):
            self.listen(f, i if live else NONE)
        if self.phase == 'intro' and self.pt >= 110:
            self.phase, self.pt = 'fight', 0
            self.say('fight')
        if self.phase == 'ko':
            if self.pt == 130:
                for f in self.f:
                    if f.st in NEUTRAL and f.ground:
                        f.set('win' if f is self.winner else 'lose')
            if self.pt >= 260:
                self.phase = 'over' if self.champion else 'next'
            if self.pt < 70 and self.pt % 3 and self.why != 'TIME UP':
                return                                      # slow motion
        if self.flash:
            self.flash -= 1
            return
        if self.stop:
            self.stop -= 1
            return
        for f in self.f:
            self.act(f)
        self.push()
        self.fly()
        self.strikes()
        for f in self.f:
            f.lag = max(f.hp, f.lag - 6) if f.st not in ('hit', 'air', 'thrown') else f.lag
        if live:
            if not self.training:
                self.time -= 1
            if min(self.f[0].hp, self.f[1].hp) <= 0:
                self.finish('K.O.')
            elif self.time <= 0:
                self.finish('TIME UP')

    # ---- input: edges, buffer, motions ----
    def listen(self, f, i):
        p, f.prev, f.now = f.prev, i, i
        f.tapt += 1
        if i.x and not p.x:
            f.tap, f.dbl, f.tapt = i.x, f.tap == i.x and f.tapt < 14, 0
            if f.dbl:
                f.buf = ('dash', BUFFER, i.x)
        fx = i.x * f.face
        num = 5 + fx - i.y * 3
        f.dirs.append(num)
        hit = [k for k in 'uths' + 'l' if getattr(i, k) and not getattr(p, k)]
        if ('l' in hit and i.h) or ('h' in hit and i.l):
            hit = ['t']
        if hit:
            k = hit[0]
            f.buf = (k, BUFFER, None)
            if k in 'lh':
                run = [d for n, d in enumerate(f.dirs) if n == 0 or f.dirs[n - 1] != d]
                for seq, name in MOTIONS.items():
                    if tuple(run[-3:]) == seq or tuple(run[-4:-1]) == seq:
                        f.buf = (name, BUFFER, 'motion')
        elif f.buf and not (self.stop or self.flash):
            f.buf = (f.buf[0], f.buf[1] - 1, f.buf[2]) if f.buf[1] > 1 else None

    def wanted(self, f):
        """The move the buffered button asks for right now, or None."""
        if not f.buf or f.buf[0] == 'dash':
            return None
        k, _, motion = f.buf
        mv = f.d.moves
        if not f.ground:
            key = 'js' if k in ('s', '5s', '2s', '6s') else 'j' + k
            return key if key in mv else None
        if motion:
            return k
        if k == 't':
            return 't'
        if k == 'u':
            return '5u'
        if k == 's':
            return '6s' if f.now.x == f.face else '2s' if f.now.y > 0 else '5s'
        return ('2' if f.now.y > 0 else '5') + k

    def follow(self, f):
        """The next step of a signature string, if the last blow touched and the right button was pressed."""
        ways = f.d.next.get(f.key)
        if not ways or not f.touched or not f.buf or f.buf[0] not in 'lht' or not f.ground:
            return None
        k, x, y = f.buf[0], f.now.x * f.face, f.now.y
        held = '2' if y > 0 else '8' if y < 0 else '6' if x > 0 else '4' if x < 0 else '5'
        return ways.get(held + k) or (ways.get('5' + k) if held in '46' else None)

    def try_move(self, f, cancel=False):
        if cancel and f.move:
            key = self.follow(f)
            if key:
                f.face = 1 if f.foe.x > f.x else -1          # some strings pass through to the other side
                self.start(f, key)
                return True
        key = self.wanted(f)
        if not key:
            return False
        if key == 't' and f.twin and f.now.y > 0:
            f.buf = None
            if not cancel:
                f.form = 'kage' if f.form == 'ren' else 'ren'
                f.inv = 10
                self.events.append(('morph', f.x, f.y))
                self.say('swap')
            return False
        m = f.d.moves[key]
        if m.tier == 4 and f.meter < 100:
            if f.buf[1] == BUFFER:
                self.say('nope')
            f.buf = None
            return False
        if m.tier == 3 and not m.grab and any(s.own is f and not s.sup and (s.kind not in LINGER or s.key == key) for s in self.shots) and m.box is None:
            return False                                     # one projectile at a time
        if cancel:
            now = f.move
            step = hasattr(now, 'button')                    # out of a signature string: only specials and supers
            chain = m.tier == now.tier == 1 and f.chain < 2 and f.ground and not step
            if step and m.tier < 3:
                return False
            if not (now.cancel and f.touched and not m.grab and (m.tier > now.tier or chain)):
                return False
            f.chain += chain
        else:
            f.chain = 0
        self.start(f, key, 1.15 if f.buf[2] == 'motion' else 1)
        return True

    def start(self, f, key, power=1):
        f.st, f.t, f.move, f.key, f.mt = 'move', 0, f.d.moves[key], key, 0
        f.touched, f.struck, f.buf, f.power, f.armored = False, -99, None, power, 0
        m = f.move
        if m.tier >= 3 and f.ground and f.foe.st not in ('thrown',) and key != 'riposte':
            f.face = 1 if f.foe.x > f.x else -1
        if m.tier == 4:
            f.meter -= 100
            self.flash = 44
            self.events.append(('super', f.x, f.y, f.side, m.name))
            self.say('super')
        elif m.tier == 3 and not m.grab:
            f.meter = min(300, f.meter + 3)
            if power > 1:
                self.events.append(('motion', f.x, f.y))

    # ---- one fighter, one step ----
    def act(self, f):
        f.t += 1
        f.inv = max(0, f.inv - 1)
        f.guarding = False
        o, i, d = f.foe, f.now, f.d
        if f.cid == 'glitch' and self.phase == 'fight':
            f.morph += 1
            if f.morph > 420 and f.st in NEUTRAL:
                f.morph = 0
                f.form = self.rng.choice([c for c in ROSTER if c != f.form])
                self.events.append(('morph', f.x, f.y))
                self.say('glitch')
                d = f.d
        if f.st in NEUTRAL:
            f.x += f.kx
            f.kx *= .8
            f.combo = 0
            if o.x != f.x:
                f.face = 1 if o.x > f.x else -1
            if self.phase != 'fight':
                f.st = 'idle'
                return
            if self.try_move(f):
                return
            if f.buf and f.buf[0] == 'dash' and i.y <= 0:
                f.set('dash' if f.buf[2] == f.face else 'back')
                f.buf = None
                self.say('step')
                return
            if i.y < 0:
                f.set('pre')
                f.air = i.x
            elif i.y > 0:
                f.st = 'crouch'
            elif i.x == -f.face and self.threat(f, o):
                f.st, f.guarding = 'idle', True              # stand your ground and guard
            elif i.x:
                f.st = 'walk'
                f.x += i.x * (d.walk if i.x == f.face else d.back)
            else:
                f.st = 'idle'
        elif f.st == 'pre':
            if f.t >= 4:
                f.set('jump')
                f.vy, f.vx, f.jumps = d.jump, (i.x or f.air) * d.jx, 1
                f.y = f.vy
                self.say('jump')
        elif f.st == 'jump':
            if self.try_move(f):
                return
            if getattr(d, 'double', False) and f.jumps == 1 and i.y < 0 and f.t > 14 and f.pup <= 0:
                f.jumps, f.vy, f.vx = 2, d.jump * .85, i.x * d.jx
                self.puff(f.x, f.y)
                self.say('jump')
            self.fall(f, .16 if getattr(d, 'glide', False) and f.vy > 0 and i.y < 0 else GRAV)
        elif f.st in ('dash', 'back'):
            n = 15 if f.st == 'dash' else 18
            f.x += f.face * (d.dash if f.st == 'dash' else -d.dash * .82) * max(0, 1 - f.t / n) ** .5
            if f.st == 'dash' and f.t > 6 and self.try_move(f):
                return
            if f.t >= n:
                f.set('idle')
        elif f.st == 'move':
            self.moving(f)
        elif f.st in ('hit', 'block'):
            f.x += f.kx
            f.kx *= .86
            f.stun -= 1
            if f.stun <= 0:
                f.set('idle')
        elif f.st == 'air':
            f.x += f.vx
            f.vy += GRAV
            f.y += f.vy
            if f.y >= 0:
                f.y = 0
                self.say('fall')
                self.events.append(('dust', f.x, 0))
                f.set('down')
        elif f.st == 'down':
            f.x += f.vx
            f.vx *= .8
            f.juggle = 0
            if f.t > 24 and f.hp > 0:
                f.set('rise')
                f.combo = 0
        elif f.st == 'rise':
            if f.t >= 20:
                f.set('idle')
                f.inv = 7
                if self.training:
                    f.hp = f.maxhp
        elif f.st == 'throwing':
            self.throwing(f)
        if f.st in NEUTRAL and self.training and f.t > 40 and o.st in NEUTRAL:
            f.hp = f.lag = f.maxhp
            f.meter = 300
        f.pup = i.y < 0 and 1 or 0
        f.x = clamp(f.x, -WALL + 14, WALL - 14)

    def threat(self, f, o):
        near = o.st == 'move' and o.move.box and o.mt < o.move.su + o.move.ac and abs(o.x - f.x) < 125
        return near or any(s.own is o and not s.delay and s.kind not in LINGER and abs(s.x - f.x) < 60 for s in self.shots)

    def fall(self, f, g):
        f.x += f.vx
        f.vy += g
        f.y += f.vy
        if f.y >= 0:
            f.y = f.vy = 0
            f.set('idle')
            self.say('land')
            self.events.append(('dust', f.x, 0))
            return True

    def moving(self, f):
        m = f.move
        f.mt += 1
        t = f.mt
        if t in m.on:
            m.on[t](self, f)
        if t == max(1, m.su - 3):
            self.say(m.snd)
        if m.vx and m.vx[0] <= t < m.vx[1]:
            f.x += f.face * m.vx[2]
        if m.vy and t == m.vy[0]:
            f.vy = m.vy[1]
            f.y = min(f.y, -.1)
        if m.inv and m.inv[0] <= t < m.inv[1]:
            f.inv = max(f.inv, 2)
        if m.rehit and t > f.struck + m.rehit:
            f.struck = -99
        if self.try_move(f, True):
            return
        if not f.ground:
            f.y += f.vy
            f.vy += GRAV
            if m.air and not m.vx:
                f.x += f.vx
            if f.y >= 0:
                f.y = f.vy = 0
                self.say('land')
                if m.air:
                    f.set('idle' if m.tier < 3 else 'land')
                    if f.st == 'land':
                        f.st, f.stun, f.kx = 'block', 7, 0
                    return
        if m.grab and m.su <= t < m.su + m.ac:
            self.grab(f)
        if t >= m.total:
            f.set('idle' if f.ground else 'jump')
            f.jumps = 2

    # ---- throws ----
    def grab(self, f):
        o, m = f.foe, f.move
        reach = m.box[2] * f.d.size + o.d.wide
        if abs(o.x - f.x) > reach or not o.ground or o.inv or o.st == 'hit' and not m.catch or o.st in ('block', 'air', 'down', 'rise', 'thrown', 'pre', 'throwing', 'jump') or self.phase != 'fight':
            return
        kind = m.grab
        f.st, f.t, f.grabbed, f.hold = 'throwing', 0, kind, m
        o.set('thrown')
        o.y = 0
        o.face = -f.face
        self.say('grab')

    def throwing(self, f):
        o, kind, m = f.foe, f.grabbed, f.hold
        if kind == 'toss':
            if f.t <= TECH and not m.catch and o.buf and o.buf[0] == 't':
                for a, b in ((f, o), (o, f)):
                    a.set('block')
                    a.stun, a.kx = 14, 5 if a.x > b.x or (a.x == b.x and a.side) else -5
                o.buf = None
                self.events.append(('tech', (f.x + o.x) / 2, -66))
                self.say('clang')
                return
            o.x = f.x + f.face * (30 - max(0, f.t - 10) * 3.2)
            o.y = -min(f.t, 12) * 2.2 if f.t > 3 else 0
            if f.t >= 20:
                f.face *= -1                                 # thrown over the shoulder
                self.let_go(f, o, m, 5.2, -5.2, 24)
        else:
            f.y = min(0, -78 + (f.t - 21) ** 2 * .3) if 5 < f.t < 38 else 0
            o.x, o.y = f.x + f.face * 14, f.y - 14
            if f.t >= 38:
                f.y = 0
                self.shake(12)
                self.say('boom')
                self.let_go(f, o, m, 2.2, -3.6, 30)
        o.x = clamp(o.x, -WALL + 14, WALL - 14)

    def let_go(self, f, o, m, vx, vy, wait):
        o.set('air')
        o.y = min(-1, o.y)
        o.vx, o.vy, o.juggle = f.face * vx, vy, 9
        if m.catch:                                          # the end of a string
            f.log.append(f.key)
            o.combo += 1
            self.events.append(('string', f.x, f.y, f.side, m.title))
        else:
            f.log[:] = [f.key]
        self.hurt(f, o, m.dmg * (SCALE[min(o.combo, len(SCALE)) - 1] if m.catch else 1), 1)
        self.events.append(('hit', o.x, o.y - 40, 3, f.face, f.form))
        self.say('heavy')
        self.stop = 8
        f.st, f.t, f.stun, f.kx = 'block', 0, wait, 0

    # ---- bodies ----
    def push(self):
        a, b = self.f
        solid = all(f.st not in ('air', 'down', 'thrown', 'throwing') and not (f.move and (f.move.thru and f.mt <= f.move.su + f.move.ac)) for f in self.f)
        need = a.d.wide + b.d.wide
        if solid and abs(a.x - b.x) < need and abs(a.y - b.y) < 60:
            gap = need - abs(a.x - b.x)
            s = 1 if a.x > b.x or (a.x == b.x and a.face < 0) else -1
            a.x += s * gap / 2
            b.x -= s * gap / 2
            for f, o in ((a, b), (b, a)):
                over = abs(f.x) - (WALL - 14)
                if over > 0:
                    f.x -= over * (1 if f.x > 0 else -1)
                    o.x -= over * (1 if f.x > 0 else -1)
        if abs(a.x - b.x) > APART:                           # the camera can only see so far
            mid, s = (a.x + b.x) / 2, 1 if a.x > b.x else -1
            a.x, b.x = mid + s * APART / 2, mid - s * APART / 2
        for f in self.f:
            f.x = clamp(f.x, -WALL + 14, WALL - 14)

    # ---- hits ----
    def fly(self):
        for s in self.shots:
            if s.delay > 0:
                s.delay -= 1
                if s.delay == 0 and s.kind in ('clone', 'rocket', 'lava', 'ember', 'hand', 'cloud'):
                    self.say({'hand': 'smoke', 'cloud': 'smoke', 'ember': 'burst', 'clone': 'dash', 'rocket': 'flare', 'lava': 'burst'}[s.kind])
                continue
            s.t += 1
            s.x += s.vx
            s.y += s.vy
            s.vy += s.ay
            s.gap = max(0, s.gap - 1)
            if s.t > s.life or abs(s.x) > WALL + 60 or (s.floor and s.y > -4):
                if s.hits and s.floor and s.y > -4:
                    self.events.append(('blast' if s.blast else 'spark', s.x, 0))
                    if s.blast:
                        self.say('boom')
                        self.shake(8)
                        if abs(s.own.foe.x - s.x) < s.blast and s.own.foe.y > -80:
                            s.y = s.own.foe.y - 40
                            self.land(s.own, s, s)
                s.hits = 0
                continue
            o = s.own.foe
            box = (s.x - s.w / 2, s.y - (s.h if s.kind in FOOT else s.h / 2), s.w, s.h)
            if s.solid:
                for z in self.shots:
                    if z.own is o and z.solid and z.hits and not z.delay and abs(z.x - s.x) < 18 and abs(z.y - s.y) < (z.h + s.h) / 2:
                        s.hits = z.hits = 0
                        self.events.append(('clash', (s.x + z.x) / 2, s.y))
                        self.say('clang')
            if s.hits == 1 and s.end:
                s.kb = s.end
            if s.hits and not s.gap and overlap(box, o.hurtbox()) and self.land(s.own, s, s):
                s.hits, s.gap = s.hits - 1, s.wait
                if s.blast:
                    self.events.append(('blast', s.x, s.y))
                    self.say('boom')
        self.shots = [s for s in self.shots if s.hits]

    def strikes(self):
        hits = []
        for f in self.f:
            box = f.hitbox()
            if box and f.struck < 0 and overlap(box, f.foe.hurtbox()):
                hits.append((f, f.move))
        if len(hits) == 2 and hits[0][1].tier != hits[1][1].tier:        # the heavier blow wins a clash
            hits = [max(hits, key=lambda h: h[1].tier)]
        for f, m in hits:
            if self.land(f, m, None):
                f.touched = True
                f.struck = f.mt

    def land(self, f, m, s):
        """Try to land a strike or projectile. Returns True if it touched."""
        o = f.foe
        sup = s.sup if s else m.tier == 4
        if o.inv or o.st in ('down', 'rise', 'thrown', 'throwing') or self.phase == 'intro' or (o.hp <= 0 and self.phase == 'ko' and not sup):
            return False
        if o.st == 'air' and o.juggle >= 4 and not sup:
            return False
        x = o.x + (-6 if f.x < o.x else 6)
        y = s.y - (40 if s.kind in ('clone', 'lava', 'ember', 'twister', 'hand', 'cloud') else 0) if s else clamp(f.y + (m.box[1] + m.box[3] / 2) * f.d.size, o.y - 90, o.y - 8)
        away = 1 if (s.vx if s and s.vx else o.x - f.x) >= 0 else -1
        if s and s.kind in ('lava', 'cloud'):
            away = 1 if o.x >= f.x else -1
        # a counter stance eats it
        if o.move and o.move.counter and o.move.su <= o.mt < o.move.su + o.move.ac and not sup:
            if s:
                self.events.append(('clash', x, y))
                self.say('clang')
                return True
            o.face = 1 if f.x > o.x else -1
            self.start(o, o.move.counter)
            self.stop = 14
            self.events.append(('parry', x, y))
            self.say('parry')
            f.touched = False
            return True
        holding = o.now.x == (1 if f.x < o.x else -1)
        able = o.ground and o.st in (*NEUTRAL, 'block')
        lowdown = o.now.y > 0
        height = m.guard == 'mid' or (m.guard == 'low') == lowdown
        dummy = getattr(o, 'autoblock', False)
        if able and (((holding or o.st == 'block' and o.t < 40) and height) or dummy) and self.phase == 'fight':
            o.set('block')
            o.stun = m.bs
            o.kx = away * m.push * 1.25
            if s or m.tier >= 3:
                o.hp = max(1, o.hp - m.dmg * f.d.might * .12)
            self.recoil(f, o, m, s, away)
            o.meter = min(300, o.meter + 3)
            self.stop = 5
            self.events.append(('guard', x, y, away))
            self.say('block')
            return True
        if o.move and o.move.armor and o.move.armor[0] <= o.mt < o.move.armor[1] and not o.armored and not sup:
            o.armored = 1
            self.hurt(f, o, m.dmg * .6, 0)
            o.hp = max(1, o.hp)
            self.stop = 7
            self.events.append(('armor', x, y))
            self.say('clang')
            return True
        counter = bool(o.move and o.mt < o.move.su)
        heavy = (m.tier if not s else 2) + counter
        o.combo += 1
        if o.combo == 1:
            f.log.clear()
        f.log.append(s.key if s else f.key)
        k = SCALE[min(o.combo, len(SCALE)) - 1]
        if sup:
            k = max(k, .45)
        dmg = m.dmg * k * (1.2 if counter else 1) * (1 if s else f.power)
        self.hurt(f, o, dmg, 0 if sup else 1)
        kb = m.kb
        if kb == 'last':
            kb = 'down' if f.mt + m.rehit >= m.su + m.ac else None
        was_air = not o.ground
        o.kx = away * m.push * 1.3
        if o.hp <= 0 or kb or was_air:
            o.set('air')
            o.y = min(o.y, -1)
            o.vx = away * (2.0 if kb != 'launch' else 1.3)
            o.vy = {'down': -4.4, 'launch': -8.2}.get(kb, -3.8) if o.hp > 0 or kb else -5.6
            if was_air and kb == 'launch':
                o.vy = -6.2
            o.juggle += 0 if sup else 1
        else:
            o.set('hit')
            o.high = y < o.y - 50
            o.stun = max(9, m.stun - o.combo) + (6 if counter else 0)
        if s and s.pull:
            o.set('hit')
            o.y, o.high, o.stun = 0, True, s.stun
            o.kx = -away * max(0, abs(o.x - f.x) - 46) * .15
        else:
            self.recoil(f, o, m, s, away)
        self.stop = max(self.stop, {1: 6, 2: 10, 3: 11, 4: 18}.get(min(heavy, 4), 9)) if not (s and sup) else 2
        self.events.append(('hit', x, y, heavy, away, f.form))
        if not s and m.title and o.combo > 1:
            self.events.append(('string', f.x, f.y, f.side, m.title))
        if counter:
            self.events.append(('counter', o.x, o.y - 100, f.side))
        if heavy >= 3 or m.dmg > 100:
            self.shake(5 if m.tier < 4 else 14)
        self.say('heavy' if heavy >= 2 else 'light')
        return True

    def recoil(self, f, o, m, s, away):
        """With their back to the wall, it is the attacker who slides away."""
        if not s and abs(o.x) > WALL - 26 and f.ground:
            f.x = self.bound(f.x - away * m.push * 2.6)

    def hurt(self, f, o, dmg, meter):
        dmg *= f.d.might
        o.hp = max(0, o.hp - dmg)
        o.combo_dmg = o.combo_dmg + dmg if o.combo > 1 else dmg
        if meter:
            f.meter = min(300, f.meter + dmg * .14)
        o.meter = min(300, o.meter + dmg * .09)
