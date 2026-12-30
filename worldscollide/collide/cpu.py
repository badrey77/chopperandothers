"""The computer opponent. It plays through the same inputs as a person and sees the fight late, by an amount that depends on its level."""
import random
from collections import deque

from .fight import LINGER, NEUTRAL, NONE, inp


class Cpu:
    def __init__(self, level=.5, seed=None):
        self.level, self.rng = level, random.Random(seed)
        self.plan, self.seen, self.judged, self.guard, self.rest = deque(), deque(), None, None, 0

    def do(self, *steps):
        """Queue (frames, input) pairs."""
        self.plan.clear()
        for n, i in steps:
            self.plan.extend([i] * n)

    def __call__(self, g, me):
        o, r, lv = me.foe, self.rng, self.level
        f = me.face if me.st in NEUTRAL else (1 if o.x > me.x else -1)
        self.seen.append((o.st, o.key if o.move else None, o.mt if o.move else 0, o.x, o.y, o.move, o.t))
        late = round(20 - 13 * lv)
        while len(self.seen) > late:
            self.seen.popleft()
        st, key, mt, ox, oy, move, _ = self.seen[0]
        dist = abs(o.x - me.x)
        if g.phase != 'fight':
            self.plan.clear()
            return NONE

        # ---- defence comes first ----
        incoming = [s for s in g.shots if s.own is o and s.kind not in LINGER and s.t + 1 > late * .3 and abs(s.x - me.x) < 95 and (s.vx * (me.x - s.x) >= 0)]
        danger = (move and move.box and mt < move.su + move.ac and dist < move.box[0] + move.box[2] + 40 + (move.vx[2] * 14 if move.vx else 0)) or incoming
        if danger and me.st in (*NEUTRAL, 'block', 'dash'):
            tag = (id(move), o.t - o.mt if move else 0) if not incoming else id(incoming[0])
            if tag != self.judged:
                self.judged = tag
                x = r.random()
                self.guard = 'block' if x < .22 + .62 * lv else None
                if incoming and incoming[0].kind in ('flare', 'star', 'moon', 'quake', 'hook', 'grenade', 'ray', 'vial', 'wave', 'bubble', 'twister') and r.random() < .2 + .3 * lv and dist > 90:
                    self.guard = None
                    self.do((4, inp(f, -1)), (22, NONE))
                elif oy < -20 and r.random() < lv * .55 and dist < 80:
                    self.guard = None
                    self.do((1, inp(0, 1)), (3, inp(0, 1, 's' if me.form in ('oyuki', 'ren', 'shogun', 'duke') else '')), (3, inp(0, 0, 'h')), (8, NONE))
            if self.guard == 'block':
                self.plan.clear()
                g2 = move.guard if move and not incoming else incoming[0].guard if incoming else 'mid'
                if r.random() > .55 + lv * .45:
                    g2 = 'mid'
                return inp(1 if me.x > o.x else -1, 0 if g2 == 'high' else 1)

        # ---- finish what was started ----
        if self.plan:
            return self.plan.popleft()
        if me.st == 'move' and me.touched and (me.move.cancel or me.key in me.d.next) and o.st in ('hit', 'air') and r.random() < .1 + lv * .5:
            ways = me.d.next.get(me.key)
            if ways and r.random() < .35 + .4 * lv:          # carry on with a signature string
                self.do((1, NONE), (3, press('5', me.face, r.choice(list(ways)))), (1, NONE))
            elif me.meter >= 100 and r.random() < .1 + .3 * lv:
                self.do((2, inp(0, 0, 'u')), (2, NONE))
            elif me.move.tier == 1:
                self.do((2, NONE), (2, inp(0, r.choice((0, 1)), r.choice('lhh'))), (1, NONE))
            elif me.move.tier == 2:
                self.do((2, inp(*r.choice(((f, 0), (0, 0), (0, 1))), 's')), (2, NONE))
            return self.plan.popleft() if self.plan else NONE
        if me.st == 'thrown':
            return inp(keys='t') if g.pt % 9 == 0 and r.random() < lv * .5 else NONE
        if me.st == 'jump':
            if dist < 75 and me.vy > -1.5 and r.random() < .1 + .2 * lv:
                self.do((2, inp(f, 0, r.choice('hhls'))), (6, NONE))
                return self.plan.popleft()
            return inp(f if dist > 20 else 0, 0)
        if me.st not in NEUTRAL:
            return NONE

        # ---- make a decision ----
        if self.rest > 0:
            self.rest -= 1
            return inp(getattr(self, 'drift', 0), 0)
        self.rest = r.randint(2, round(30 - 24 * lv))
        self.drift = f if r.random() < .62 else -f
        reach = me.d.moves['5h'].box
        reach = (reach[0] + reach[2]) * me.d.size + o.d.wide - 6
        x, plan = r.random(), me.d.plan
        if st in ('down', 'rise'):
            self.drift = f if dist > 60 else 0
            if dist > 130 and x < .5:
                self.do((2, inp(keys='s')), (10, NONE))
            return NONE
        open_ = move and mt > move.su + move.ac and r.random() < lv
        if dist < reach:
            near = dist < 46
            if open_:
                self.do((2, inp(0, 1 if x < .5 else 0, 'l' if near else 'h')), (3, NONE))
            elif near and x < (.3 if plan == 'grab' else .2):
                self.do((2, inp(keys='t') if me.form != 'tetsu' or x < .06 else inp(0, 1, 's')), (8, NONE))
            elif x < .42:
                self.do((2, inp(0, r.choice((0, 0, 1)), 'l')), (3, NONE))
            elif x < .62:
                self.do((2, inp(0, r.choice((0, 1)), 'h')), (6, NONE))
            elif x < .72:
                self.do((2, inp(*r.choice(((f, 0), (0, 1))), 's')), (8, NONE))
            elif x < .80:
                self.do((6, inp(f, -1)), (2, NONE))
            else:
                self.drift, self.rest = -f, 12
        elif dist < 150:
            if me.meter >= 100 and x < .05 + .08 * lv:
                self.do((2, inp(keys='u')), (10, NONE))
            elif x < .2:
                self.do((2, inp(f, 0, 's')), (8, NONE))
            elif x < .32:
                self.do((2, inp(0, 0, 's')), (8, NONE))
            elif x < .5:
                self.do((5, inp(f, -1)), (1, NONE))
            elif x < .62:
                self.do((2, inp(f)), (2, NONE), (2, inp(f)), (8, NONE))
            elif x < .66 and me.form == 'ace':
                self.do((2, inp(0, 1, 's')), (8, NONE))
            else:
                self.drift = f if r.random() < {'zone': .42, 'even': .7}.get(plan, .85) else -f
        else:
            if me.form == 'corvo' and x < .2:
                self.do((2, inp(f, 0, 's')), (12, NONE))
            elif x < (.16 if me.form == 'tetsu' else .08 if me.form == 'duke' else {'zone': .42, 'even': .3}.get(plan, .2)):
                self.do((2, inp(0, 0, 's')), (12, NONE))
            elif x < .42:
                self.do((2, inp(f)), (2, NONE), (2, inp(f)), (8, NONE))
            elif x < .47 and me.form in ('kage', 'ace', 'coin', 'volk', 'safira', 'brine'):
                self.do((2, inp(0, 1, 's')), (8, NONE))
            elif x < .55:
                self.do((5, inp(f, -1)), (1, NONE))
            else:
                self.drift, self.rest = f if plan != 'zone' or r.random() < .5 else 0, 14
        return self.plan.popleft() if self.plan else inp(self.drift, 0)


# ---- combo demonstrations ----------------------------------------------------------------------------
def press(key, face, button=None):
    """The input that asks for a move."""
    if key[0] == 'j':
        return inp(0, 0, key[1])
    if key == 't':
        return inp(0, 0, 't')
    if button:                                               # a step of a signature string
        key = button
        return inp({'4': -face, '6': face}.get(key[0], 0), {'2': 1, '8': -1}.get(key[0], 0), key[1])
    return inp(face if key[0] == '6' else 0, 1 if key[0] == '2' else 0, key[1])


class Performer:
    """Plays a known combo: each step is (move, frames to wait after the last hit). Starts from `gap` pixels away."""

    def __init__(self, steps, gap):
        self.steps, self.gap, self.i, self.t, self.seen, self.sent, self.over = steps, gap, 0, 0, 0, False, False

    @staticmethod
    def button(me, key):
        return getattr(me.d.moves.get(key), 'button', None)

    def __call__(self, g, me):
        if g.stop or g.flash:
            return NONE if not self.sent or me.touched else press(self.steps[self.i][0], me.face, self.button(me, self.steps[self.i][0]))
        self.t += 1
        key, wait = self.steps[self.i]
        if self.sent:
            if key in me.log and me.foe.combo and len(me.log) > self.seen or me.st == 'throwing':
                self.seen, self.i, self.t, self.sent = len(me.log), self.i + 1, 0, False
                if self.i == len(self.steps):
                    self.i, self.over = self.i - 1, True
                return NONE                                  # let go, so that the same button can be pressed again
            elif self.t > 90:
                self.over = True
            return press(key, me.face, self.button(me, key)) if self.t < 5 and not self.over else NONE
        if self.over:
            return NONE
        if self.i == 0 and key[0] == 'j' and me.ground and me.st != 'jump':
            return inp(me.face, -1)
        if self.i and key[0] == 'j' and me.ground:           # jump after them, and count from the moment of leaving the ground
            self.t = 0
            return inp(me.face, -1)
        if self.t > wait:
            self.sent, self.t = True, 0
            return press(key, me.face, self.button(me, key))
        return NONE
