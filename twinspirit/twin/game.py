"""Simulation: two bodies, guards that see and hear. No drawing here. Units: 30 per tile, y down, seconds."""
import copy
import math
import random
from types import SimpleNamespace as Obj

from .level import FLOOR, H, LEVELS, NINJA, SAMURAI, SOLID, T

BODY = {NINJA: Obj(w=18, h=40, run=235, jump=645), SAMURAI: Obj(w=24, h=52, run=175, jump=530)}
GRAV, CRAWL_H, HEALTH, SWAP_CD, SMOKES = 1700, 26, 6, 2.5, 2
PARRY = .2
BOSS = ('lord', 'oyuki', 'abbot', 'shogun')
BIG = ('captain',) + BOSS


def clamp(v, a, b):
    return max(a, min(b, v))


def blank():
    return Obj(x=0, y=0, jump=False, attack=False, defend=False, tech=False, swap=False, defend_held=False, jump_held=False)


class Game:
    KEEP_OUT = ('sounds', 'saved', 'L')

    def __init__(self, mode=SAMURAI, seed=1, index=0):
        self.rng, self.index = random.Random(seed), index
        L = self.L = LEVELS[index]()           # fixed facts; everything that changes is copied out of it
        self.w = L.w
        self.grid, self.foes, self.lamps, self.posts, self.works = L.grid, L.foes, L.lamps, L.posts, L.works
        self.darks, self.rings, self.shrines = L.darks, L.rings, L.shrines
        self.shots, self.parts, self.sounds, self.msgs = [], [], [], []
        self.t, self.freeze, self.shake, self.over, self.over_t = 0., 0., 0., None, 0.
        self.duel, self.shame, self.fight, self.shrine = False, False, False, -1
        self.solved, self.tally, self.stats = {}, {}, Obj(kills=0, spotted=0, swaps=0, deaths=0)
        self.p = Obj(x=4 * T, y=FLOOR * T * 1., vx=0., vy=0., face=1, mode=mode, hp=HEALTH, ground=True, crouch=False, hang=False, cling=0, zip=None, zip_t=0., jumps=1, lock=0., coyote=0., regrab=0.,
                     atk=0., atk_t=9., cd=0., guard=False, guard_t=9., dash=0., dash_cd=0., inv=0., hurt=0., swap=0., smokes=SMOKES, smoke_t=0., smoke=0., key=False, walk=0., safe=(4 * T, FLOOR * T), noise=0., swing=0, stab=False, loud=0., ice=0., key_how='taken', hidden=False, air=True)
        self.saved = None
        self.save()

    # ---- checkpoints -------------------------------------------------------------------------
    def save(self):
        self.saved = copy.deepcopy({k: v for k, v in self.__dict__.items() if k not in self.KEEP_OUT})

    def respawn(self):
        t, stats = self.t, self.stats
        self.__dict__.update(copy.deepcopy(self.saved))
        self.t, self.stats = t, stats
        self.stats.deaths += 1
        self.over, self.p.hp, self.p.inv = None, HEALTH, 1.2

    # ---- world queries -----------------------------------------------------------------------
    def tile(self, tx, ty):
        if tx < 0 or tx >= self.w:
            return '#'
        if ty < 0:
            return '#' if any(a <= tx < b and top == 0 for a, b, top in self.L.rooms) else ' '
        return self.grid[tx][ty] if ty < H else ' '

    def solid(self, x, y):
        return self.tile(math.floor(x / T), math.floor(y / T)) in SOLID

    def blocked(self, x, y, w, h):
        """Does a body with its feet centred on (x, y) overlap anything solid?"""
        x0, x1 = math.floor((x - w / 2) / T), math.ceil((x + w / 2) / T)
        y0, y1 = math.floor((y - h) / T), math.ceil(y / T)
        return any(self.tile(i, j) in SOLID for i in range(x0, x1) for j in range(y0, y1))

    def clear(self, x0, y0, x1, y1):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 12))
        return not any(self.solid(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1))

    def in_dark(self, x, y):
        if any(a * T <= x <= c * T and b * T <= y <= d * T for a, b, c, d in self.darks):
            return True
        return any(not l.lit and l.x0 <= x <= l.x1 and y > l.top for l in self.lamps)

    def size(self):
        b = BODY[self.p.mode]
        return b.w, CRAWL_H if self.p.crouch else b.h

    # ---- effects -----------------------------------------------------------------------------
    def snd(self, name):
        self.sounds.append(name)

    def say(self, text, x, y, col='#f8f8f8', t=1.6):
        self.msgs.append(Obj(text=text, x=x, y=y, col=col, t=t))

    def burst(self, x, y, n, col, speed=160, life=.5, size=4, grav=500):
        R = self.rng
        for _ in range(n):
            a, v = R.uniform(0, math.tau), R.uniform(.3, 1) * speed
            self.parts.append(Obj(x=x, y=y, vx=math.cos(a) * v, vy=math.sin(a) * v, t=life * R.uniform(.5, 1), life=life, col=col, size=size, grav=grav))

    def fill(self, c, to):
        """Swap every tile of one kind, returning where they were."""
        got = [(x, y) for x in range(self.w) for y in range(H) if self.grid[x][y] == c]
        for x, y in got:
            self.grid[x][y] = to
        return got

    def smash(self, c, col):
        for x, y in self.fill(c, ' '):
            self.burst(x * T + 15, y * T + 15, 7, col, 220, .8, 6)

    # ---- frame -------------------------------------------------------------------------------
    def update(self, dt, i):
        self.shake = max(0, self.shake - dt * 3)
        for m in self.msgs:
            m.t -= dt; m.y -= 14 * dt
        self.msgs = [m for m in self.msgs if m.t > 0]
        for q in self.parts:
            q.t -= dt; q.x += q.vx * dt; q.y += q.vy * dt; q.vy += q.grav * dt
        self.parts = [q for q in self.parts if q.t > 0][-400:]
        if self.over:
            self.over_t += dt
            return
        if self.freeze > 0:                    # hit-stop
            self.freeze -= dt
            return
        self.t += dt
        self.player(dt, i)
        for e in self.foes:
            if not e.dead:
                (self.heron if e.kind == 'oyuki' else self.big if e.kind in BIG else self.guard)(e, dt)
        self.foes = [e for e in self.foes if not e.dead]
        self.missiles(dt)
        self.triggers(dt)

    # ---- player ------------------------------------------------------------------------------
    def swap(self):
        p = self.p
        new = SAMURAI if p.mode == NINJA else NINJA
        b = BODY[new]
        if p.swap > 0:
            self.snd('nope')
            return
        spot = next(((dx, dy) for dy in (0, b.h - self.size()[1], 12) for dx in (0, -4, 4, -8, 8) if not self.blocked(p.x + dx, p.y + dy, b.w, b.h)), None)
        if spot is None:
            self.snd('nope'); self.say('No room', p.x, p.y - 50)
            return
        p.x += spot[0]; p.y += spot[1]
        p.mode, p.swap, p.crouch, p.hang, p.cling, p.zip, p.guard, p.dash, p.atk = new, SWAP_CD, False, False, 0, None, False, 0, 0
        self.stats.swaps += 1
        self.snd('swap')
        self.burst(p.x, p.y - 25, 18, '#f8d838' if new == SAMURAI else '#6888fc', 200, .4, 4, 0)
        if self.duel and new == NINJA:
            self.duel, self.shame = False, True
            self.say('Dishonour! Seize him!', p.x, p.y - 90, '#f83800', 2.5)
            for e in self.foes:
                if e.group == 'gate':
                    e.passive, e.alert, e.last = False, 5, p.x

    def player(self, dt, i):
        p = self.p
        for k in ('swap', 'cd', 'inv', 'hurt', 'lock', 'regrab', 'dash_cd', 'smoke', 'noise', 'atk', 'coyote', 'loud'):
            setattr(p, k, max(0, getattr(p, k) - dt))
        p.atk_t += dt; p.guard_t += dt
        if p.smokes < SMOKES:
            p.smoke_t += dt
            if p.smoke_t > 10:
                p.smokes, p.smoke_t = p.smokes + 1, 0
        if i.swap:
            self.swap()
        b, ninja = BODY[p.mode], p.mode == NINJA
        if i.attack and p.cd <= 0 and p.hurt <= 0:
            (self.ninja_attack if ninja else self.slash)(i)
        # defend: smoke or guard
        if ninja and i.defend and p.smokes:
            p.smokes -= 1; p.smoke = 2.6
            self.snd('smoke'); self.burst(p.x, p.y - 20, 40, '#bcbcbc', 130, 1.4, 12, -40)
            for e in self.foes:
                if abs(e.x - p.x) < 170 and abs(e.y - p.y) < 120 and not e.passive:
                    e.notice, e.alert, e.lost = 0, 0, 1
                    if e.kind not in BIG:
                        e.state, e.t = 'stagger', 1.6
        if not ninja:
            if i.defend and p.atk <= .2:
                p.guard, p.guard_t = True, 0
            if not i.defend_held or p.dash > 0:
                p.guard = False
        # tech: hook or dash
        if i.tech and ninja and not p.zip:
            ring = self.ring()
            if ring:
                p.zip, p.zip_t, p.hang, p.cling, p.crouch = ring, 0, False, 0, False
                self.snd('hook')
            else:
                self.snd('nope')
        if i.tech and not ninja and p.dash_cd <= 0 and p.air:
            p.dash, p.dash_cd, p.air = .22, .7, p.ground
            if i.x:
                p.face = 1 if i.x > 0 else -1
            self.snd('dash')
        if p.zip:
            self.reel(dt)
        elif p.hang:
            self.hanging(dt, i)
        else:
            self.moving(dt, i, b, ninja)
        self.ground_effects(dt)
        p.hidden = ninja and (p.smoke > 0 or (p.noise <= 0 and self.in_dark(p.x, p.y - 15)))
        if p.y > H * T + 60:                   # fell
            p.x, p.y = p.safe
            p.vx = p.vy = p.dash = 0
            p.zip, p.hang = None, False
            self.damage(2, True)

    def ring(self):
        p = self.p
        best = [(math.hypot(x - p.x, y - p.y + 30), x, y) for x, y in self.rings if (x - p.x) * p.face > -20 and self.clear(p.x, p.y - 30, x, y)]
        best = [r for r in best if 44 < r[0] < 310]     # not the one he is already at
        return min(best)[1:] if best else None

    def reel(self, dt):
        p = self.p
        dx, dy = p.zip[0] - p.x, p.zip[1] - (p.y - 34)
        d = math.hypot(dx, dy)
        p.zip_t += dt
        w, h = self.size()
        nx, ny = p.x + dx / max(d, 1) * 640 * dt, p.y + dy / max(d, 1) * 640 * dt
        if self.blocked(nx, ny, w, h):         # slide round an edge rather than let go
            if not self.blocked(nx, p.y, w, h) and abs(dx) > 8:
                nx, ny = p.x + math.copysign(min(abs(dx), 400 * dt), dx), p.y
            elif not self.blocked(p.x, ny, w, h):
                nx = p.x
        if d < 16 or p.zip_t > .8 or self.blocked(nx, ny, w, h):
            p.zip, p.vx, p.vy, p.jumps, p.lock = None, p.face * 240, -400, 1, .12
            return
        p.x, p.y, p.vx, p.vy, p.ground = nx, ny, 0, 0, False

    def hanging(self, dt, i):
        p = self.p
        nx = p.x + i.x * 130 * dt
        if i.x:
            p.face = 1 if i.x > 0 else -1
            p.walk += dt * 6
        if not self.blocked(nx, p.y, *self.size()):
            p.x = nx
        if self.tile(math.floor(p.x / T), math.floor((p.y - 44) / T)) != 'b' or i.jump or i.y > .5:
            p.hang, p.regrab, p.vy, p.vx, p.jumps = False, .3, 0, i.x * 130, 1

    def moving(self, dt, i, b, ninja):
        p = self.p
        # crouch
        if ninja and i.y > .5 and p.ground:
            p.crouch = True
        elif p.crouch and not self.blocked(p.x, p.y, b.w, b.h):
            p.crouch = False
        w, h = self.size()
        speed = 110 if p.crouch else b.run
        if not ninja and p.guard:
            speed *= .4
        if p.lock <= 0:
            want = (i.x * speed if p.hurt <= 0 else p.vx * .9) + self.wind()
            k = 14 if p.ground else 8
            p.vx += (want - p.vx) * min(1, k * dt)
            if i.x and not p.guard and p.atk <= 0 and p.dash <= 0:
                p.face = 1 if i.x > 0 else -1
        if p.ground:
            p.coyote, p.jumps, p.air = .09, 1, True
        # wall climbing
        p.cling = 0
        if ninja and i.x and p.lock <= 0 and not p.crouch:
            side = 1 if i.x > 0 else -1
            wall = lambda dy: self.solid(p.x + side * (w / 2 + 3), p.y - dy)
            if (wall(4) or wall(h / 2)) and (not p.ground or i.y < -.5) and p.vy > -260:
                p.cling, p.jumps, p.face = side, 1, side
                p.vy = -330 if not wall(h / 2) and i.y < .5 else i.y * 165
                if i.y < -.5 or i.y > .5:
                    p.walk += dt * 6
        if i.jump and p.hurt <= 0:
            if p.cling and wall(h / 2):
                p.vx, p.vy, p.lock, p.face, p.cling = -p.cling * 250, -560, .16, -p.cling, 0
                self.snd('jump'); p.loud = .25
            elif p.ground and i.y > .5 and self.tile(math.floor(p.x / T), math.floor((p.y + 5) / T)) == '-':
                p.y += 6; p.ground = False; p.coyote = 0
            elif p.coyote > 0 and not p.crouch:
                p.vy, p.coyote, p.ground = -b.jump, 0, False
                self.snd('jump'); p.loud = .25
            elif ninja and p.jumps > 0 and not p.crouch:
                p.vy, p.jumps, p.loud = -540, 0, .25
                self.snd('jump'); self.burst(p.x, p.y, 6, '#bcbcbc', 80, .25, 4)
        if not i.jump_held and p.vy < -220 and not p.cling and p.lock <= 0:
            p.vy += 2200 * dt                  # let go early for a short hop
        if p.dash > 0:
            p.dash -= dt
            p.vx, p.vy = p.face * 640, 0
            if p.dash <= 0:
                p.vx = p.face * b.run
        elif not p.cling:
            p.vy = min(760, p.vy + GRAV * dt)
        # move, one axis at a time
        nx = p.x + p.vx * dt
        if self.blocked(nx, p.y, w, h):
            step = 1 if p.vx > 0 else -1
            while not self.blocked(p.x + step, p.y, w, h) and abs(p.x + step - nx) > 1:
                p.x += step
            p.vx = 0
        else:
            p.x = nx
        ny, was, p.ground = p.y + p.vy * dt, p.vy, False
        if p.vy >= 0:
            row = math.floor((ny - .001) / T)
            top = row * T
            over = [self.tile(k, row) for k in range(math.floor((p.x - w / 2) / T), math.ceil((p.x + w / 2) / T))]
            if any(c in SOLID for c in over) or ('-' in over and p.y <= top + 1):
                if p.y <= top + 1 or any(c in SOLID for c in over):
                    ny, p.vy, p.ground = top, 0, True
                    if was > 420:
                        p.loud = .25
                        self.burst(p.x, top, 5, '#bcbcbc', 70, .3, 4)
            elif self.tile(math.floor(p.x / T), math.floor((ny + 2) / T)) in SOLID | {'-'} and ny + 2 >= math.floor((ny + 2) / T) * T and p.y <= math.floor((ny + 2) / T) * T and p.vy < 60:
                ny, p.vy, p.ground = math.floor((ny + 2) / T) * T, 0, True
        elif self.blocked(p.x, ny, w, h):
            row = math.floor((ny - h) / T)
            ny = (row + 1) * T + h
            if self.blocked(p.x, ny, w, h):
                ny = p.y
            p.vy = 0
            if ninja and i.y < .5 and p.regrab <= 0 and self.tile(math.floor(p.x / T), row) == 'b':
                p.hang, p.vx = True, 0
        p.y = ny
        if p.ground:
            if abs(p.vx) > 20:
                p.walk += dt * abs(p.vx) / 22
            if all(self.solid(p.x + d, p.y + 5) for d in (-30, 0, 30)):
                p.safe = (p.x, p.y)

    def wind(self):
        p = self.p
        if p.mode == SAMURAI or p.y > FLOOR * T + 1:
            return 0
        return sum(push for a, b, push in self.L.winds if a * T < p.x < b * T)

    def ground_effects(self, dt):
        """Ice under armour, fire, and shields met at a dash."""
        p = self.p
        tx = math.floor(p.x / T)
        p.ice = p.ice + dt if p.mode == SAMURAI and p.ground and self.tile(tx, math.floor((p.y + 5) / T)) == 'i' else 0
        if p.ice > .28:
            for x in range(tx - 2, tx + 3):
                if self.tile(x, FLOOR) == 'i':
                    self.grid[x][FLOOR] = ' '
                    self.burst(x * T + 15, FLOOR * T + 10, 8, '#a4e4fc', 200, .7, 6)
            self.snd('crack'); self.snd('boom'); self.shake = .7
        if p.dash <= 0 and p.y > 325 and any(a * T < p.x < b * T for a, b in self.L.fires):
            self.damage(1)
        if p.dash > 0:
            for e in self.foes:
                if e.kind == 'shield' and e.state != 'stagger' and 0 < (e.x - p.x) * p.face < 44 and abs(e.y - p.y) < 40:
                    e.state, e.t, e.alert, e.last, self.freeze = 'stagger', 1.5, 5, p.x, .06
                    e.vx, p.dash, p.vx = p.face * 160, 0, 0
                    self.snd('crack'); self.burst(e.x, e.y - 28, 14, '#c89840', 220, .5, 5)

    def reach(self, dist, tall=60):
        p = self.p
        out = [e for e in self.foes if not e.dead and -12 < (e.x - p.x) * p.face < dist + e.w / 2 and p.y - tall - 10 < e.y and e.y - e.h < p.y + 12]
        return sorted(out, key=lambda e: abs(e.x - p.x))

    def unaware(self, e):
        """Can this one be struck from behind?"""
        if e.asleep or e.state == 'stagger':
            return True
        behind = (self.p.x - e.x) * e.face < 0
        return behind and (e.lost > .25 if e.kind in BIG else e.alert <= 0 or self.p.hidden)

    def ninja_attack(self, i):
        p = self.p
        near = self.reach(40)
        p.atk_t = 0
        if near and i.y > -.5:
            e = near[0]
            p.cd, p.atk, p.stab = .3, .16, True
            if self.unaware(e):
                self.snd('stab')
                self.strike(e, 4 if e.kind in BIG else 99, 'back')
                if e.kind in BIG and not e.dead:       # he spins round; get out
                    e.last, e.lost = p.x, 0
                    if e.kind == 'oyuki':
                        self.leap(e)
                    else:
                        e.face, e.state, e.move, e.t = (1 if p.x > e.x else -1), 'wind', 'slash', .55
                p.noise = p.loud = .3
            else:
                self.strike(e, 1, 'stab')
            return
        p.cd, p.atk, p.stab, p.noise = .34, .16, False, .15
        x, y = p.x + p.face * 10, p.y - (16 if p.crouch else 28)
        vx, vy = p.face * 620, 0
        if i.y < -.5:                          # aim up: at a lantern if one is there
            vx, vy = p.face * 440, -440
            lit = [(math.hypot(l.x - x, l.y - y), l) for l in self.lamps if l.lit and (l.x - x) * p.face > -30 and math.hypot(l.x - x, l.y - y) < 420]
            if lit:
                d, l = min(lit, key=lambda v: v[0])
                vx, vy = (l.x - x) / d * 620, (l.y - y) / d * 620
        self.shots.append(Obj(kind='star', x=x, y=y, vx=vx, vy=vy, mine=True, back=False, t=1.2, src=None))
        self.snd('throw')

    def slash(self, i):
        p = self.p
        p.cd, p.atk, p.atk_t, p.guard, p.swing = .36, .2, 0, False, 1 - p.swing
        self.snd('slash')
        for e in self.reach(62, 70):
            self.strike(e, 3 if not p.ground else 2, 'blade')
        for s in self.shots:
            if not s.mine and 0 < (s.x - p.x) * p.face < 74 and abs(s.y - p.y + 30) < 44:
                s.t = 0; self.snd('clang')
        for x in (p.x + p.face * d for d in (14, 34, 54)):
            tx = math.floor(x / T)
            if self.tile(tx, math.floor((p.y - 20) / T)) == 'B':
                self.smash('B', '#58d854'); self.snd('crack')
        for q in self.posts:
            if q.hp > 0 and -14 < (q.x - p.x) * p.face < 66 and abs(p.y - q.y) < 60:
                q.hp -= 1
                self.snd('parry' if q.kind == 'bell' else 'crack')
                self.burst(q.x, p.y - 30, 10, '#f8d838' if q.kind == 'bell' else '#ac7c00', 180, .5, 5)
                if all(o.hp <= 0 for o in self.posts if o.work == q.work):
                    self.release(self.works[q.work])
                break

    def release(self, k):
        p, k.done, self.shake = self.p, True, 1
        self.snd('boom')
        if k.key:
            self.solved.setdefault(k.key, k.how)
        if k.smash:
            self.smash(k.smash, '#ac7c00')
        if k.lay:
            for x, y in self.fill(k.lay, 'b'):
                self.burst(x * T + 15, y * T, 3, '#bcbcbc', 90, .6, 5)
        for e in list(self.foes):
            if k.drop and k.drop[0] * T < e.x < k.drop[1] * T and e.y < FLOOR * T:
                self.kill(e)
            elif e.group in k.alarm:
                e.asleep, e.alert, e.last = False, 6, p.x
        if k.drop:
            self.burst((k.drop[0] + k.drop[1]) / 2 * T, 11 * T, 60, '#ac7c00', 420, .9, 7)

    def strike(self, e, dmg, how):
        """The player hits e."""
        p = self.p
        front = (p.x - e.x) * e.face > 0
        open_ = ('stagger', 'recover', 'wind') if e.kind == 'shield' else ('stagger', 'recover')
        blocks = e.kind == 'shield' or e.kind in BIG and e.kind != 'oyuki' and e.form == 'blade'
        if blocks and how not in ('back', 'home') and front and e.state not in open_:
            self.snd('clang'); self.burst((p.x + e.x) / 2, e.y - 36, 6, '#f8d838', 160, .25, 3)
            p.vx = -p.face * 160
            return
        if e.passive:
            e.passive, e.alert, e.last = False, 5, p.x
        if e.kind in BOSS and how == 'blade':
            dmg = 2 if e.state == 'stagger' else 1
        e.hp -= dmg
        e.flash, self.freeze = .12, .05
        self.snd('hit'); self.burst(e.x, e.y - 30, 8, '#f83800', 180, .4, 4)
        if e.kind in BOSS:
            by = 'shadow' if p.mode == NINJA else 'blade'
            self.tally[by] = self.tally.get(by, 0) + dmg
            if e.kind == 'oyuki' and how in ('blade', 'stab') and e.state != 'stagger' and e.hp > 0:
                self.leap(e)
        elif e.kind != 'captain' and e.hp > 0:
            e.alert, e.last, e.asleep = 5, p.x, False
            e.vx = p.face * 120
            if how == 'blade':
                e.state, e.t = 'stagger', .3
        if e.hp <= 0:
            self.kill(e)

    def kill(self, e):
        p = self.p
        e.dead = True
        self.stats.kills += 1
        self.snd('kill'); self.burst(e.x, e.y - 25, 22, '#e40058' if e.kind in BOSS else '#bcbcbc', 220, .7, 5)
        if e.key and not p.key:
            self.take_key(e, 'taken')
        if e.kind == 'captain':
            self.solved[self.L.duel.key] = 'duel' if self.duel else 'force'
            self.smash('G', '#ac7c00'); self.snd('boom')
            if self.duel:
                self.say('He fought with honour. Let him pass.', e.x, e.y - 90, '#f8d838', 3)
            self.duel = False
            for o in self.foes:
                if o.group == 'gate' and self.solved[self.L.duel.key] == 'duel':
                    o.passive, o.alert, o.state = True, 0, 'idle'
        if e.kind in BOSS:
            self.solved['boss'] = 'shadow' if self.tally.get('shadow', 0) > self.tally.get('blade', 0) else 'blade'
            self.over, self.over_t, self.shake = 'won', 0, 1.5
            self.snd('win')

    def take_key(self, e, how='stolen'):
        e.key, self.p.key, self.p.key_how = False, True, how
        self.snd('key'); self.say('You have the key', self.p.x, self.p.y - 50, '#f8d838')

    def damage(self, n, pure=False):
        """Hurt the player: the ninja has no armour, so anything that lands costs half a life."""
        p = self.p
        if p.inv > 0 and not pure:
            return
        p.hp -= n if pure or p.mode == SAMURAI else 3
        p.inv, p.hurt, self.freeze, self.shake = 1., .25, .07, .5
        p.hang, p.zip = False, None
        self.snd('hurt'); self.burst(p.x, p.y - 25, 12, '#f83800', 200, .5, 4)
        if p.hp <= 0:
            p.hp, self.over, self.over_t = 0, 'lost', 0
            self.snd('lose')

    def hit(self, src_x, n, heavy=False, unblockable=False):
        """An attack arrives from src_x. Returns 'parry', 'block', 'miss' or 'hit'."""
        p = self.p
        if p.dash > 0 or (p.inv > 0 and not p.guard):
            return 'miss'
        if p.guard and not unblockable and (src_x - p.x) * p.face > -8:
            if p.guard_t < PARRY:
                self.snd('parry'); self.freeze = .09
                self.burst(p.x + p.face * 22, p.y - 34, 16, '#f8f8f8', 260, .3, 3)
                p.inv = .25
                return 'parry'
            self.snd('clang'); p.vx = -p.face * 200
            self.burst(p.x + p.face * 22, p.y - 34, 6, '#f8d838', 160, .25, 3)
            if heavy:
                self.damage(1, True)
            return 'block'
        self.damage(n)
        p.vx = 220 if src_x < p.x else -220
        return 'hit'

    # ---- enemies -----------------------------------------------------------------------------
    def sees(self, e, dist, tall=75):
        p = self.p
        dx = p.x - e.x
        if e.kind == 'abbot':                  # blind: he goes by sound, from any side
            loud = p.mode == SAMURAI or p.loud > 0 or p.ground and abs(p.vx) > 125
            return loud or abs(p.y - e.y) < 50 and 0 < dx * e.face < 34
        if abs(dx) > dist or abs(p.y - e.y) > tall or p.hang and e.kind != 'archer':
            return False
        front = dx * e.face > 0
        if p.hidden and not (front and abs(dx) < 42 and p.smoke <= 0):
            return False
        if not front and (p.mode == NINJA or abs(dx) > 110) and not (e.kind in BIG and p.mode == SAMURAI):
            return False
        return self.clear(e.x, e.y - 38, p.x, p.y - 20)

    def walk(self, e, to, speed, dt):
        d = to - e.x
        if abs(d) < 3:
            return False
        s = 1 if d > 0 else -1
        nx = e.x + s * min(abs(d), speed * dt)
        if self.solid(nx + s * e.w / 2, e.y - 10) or self.tile(math.floor((nx + s * 8) / T), math.floor((e.y + 5) / T)) not in SOLID | {'-'}:
            return False
        e.x, e.walk = nx, e.walk + speed * dt / 20
        return True

    def notice(self, e, dist, dt):
        """Spotting takes a moment, then the whole group knows."""
        p = self.p
        if self.sees(e, dist, 300 if e.kind == 'archer' else 75):
            e.notice = min(1, e.notice + dt * (6 if abs(p.x - e.x) < 90 else 2.6))
            if e.notice >= 1:
                if e.alert <= 0:
                    self.snd('alert'); self.stats.spotted += 1
                for o in self.foes:
                    if o.group == e.group and abs(o.x - e.x) < 330 and not o.asleep and not o.passive and (o is e or o.kind in ('guard', 'shield')):
                        o.alert, o.last = 3.5, p.x
                return True
        else:
            e.notice = max(0, e.notice - dt * .8)
        return False

    def guard(self, e, dt):
        p = self.p
        e.flash = max(0, e.flash - dt)
        if abs(e.vx) > 5:
            self.walk(e, e.x + e.vx, abs(e.vx), dt); e.vx *= .85
        if e.passive:
            e.face = 1 if p.x > e.x else -1
            return
        if e.key and p.mode == NINJA and abs(p.x - e.x) < 30 and abs(p.y - e.y) < 40 and self.unaware(e):
            self.take_key(e)
        if e.asleep:
            if p.mode == SAMURAI and abs(p.x - e.x) < 110 and abs(p.y - e.y) < 60:
                e.asleep, e.alert, e.last = False, 5, p.x
                self.snd('alert')
            return
        if e.state == 'stagger':
            e.t -= dt
            if e.t <= 0:
                e.state, e.cd = 'idle', .3
            return
        archer = e.kind == 'archer'
        if e.state == 'wind':
            e.t -= dt
            if e.t <= 0:
                e.state, e.t = 'recover', .5 if not archer else .3
                if archer:
                    x, y = e.x + e.face * 14, e.y - 32
                    d = max(1, math.hypot(p.x - x, p.y - 30 - y))
                    self.shots.append(Obj(kind='arrow', x=x, y=y, vx=(p.x - x) / d * 430, vy=(p.y - 30 - y) / d * 430, mine=False, back=False, t=2.2, src=e))
                    self.snd('arrow')
                else:
                    self.snd('slash')
                    if -10 < (p.x - e.x) * e.face < 58 and abs(p.y - e.y) < 50:
                        if self.hit(e.x, 1) == 'parry':
                            e.state, e.t = 'stagger', 1.3
            return
        if e.state == 'recover':
            e.t -= dt
            if e.t <= 0:
                e.state = 'idle'
            return
        seen = self.notice(e, 480 if archer else 250, dt)
        e.cd = max(0, e.cd - dt)
        if e.alert > 0:
            e.alert -= dt
            e.face = 1 if e.last > e.x else -1
            if archer:
                if seen and e.cd <= 0:
                    e.state, e.t, e.cd = 'wind', .5, 1.3
            elif abs(p.x - e.x) < 46 and abs(p.y - e.y) < 50 and seen:
                if e.cd <= 0:
                    e.state, e.t, e.cd = 'wind', .45, .8
                    self.snd('wind')
            else:
                self.walk(e, e.last, 130, dt)
            return
        # patrol
        if archer:
            return
        e.wait -= dt
        if e.wait <= 0:
            goal = e.x1 if e.face > 0 else e.x0
            if not self.walk(e, goal, 55, dt):
                e.wait = 1.4
                if e.x1 != e.x0:
                    e.face = -e.face

    def big(self, e, dt):
        """Swordsmen: they block from the front, so parry them or come from behind. The Shogun is one of these half the time."""
        p, lord = self.p, e.kind in BOSS
        e.flash = max(0, e.flash - dt)
        if not (self.fight if lord else self.duel or not e.passive):
            return
        rage = lord and e.hp <= e.max / 2
        e.lost = 0 if self.sees(e, 900 if lord else 280, 260 if lord else 75) else e.lost + dt
        if not e.lost:
            e.last = p.x
        if e.state in ('stagger', 'recover'):
            e.t -= dt
            if e.t <= 0:
                e.state, e.cd = 'idle', .35 if rage else .6
            return
        shade, e.form_t = e.form == 'shade', e.form_t + dt
        if e.kind == 'shogun' and e.state == 'idle' and e.form_t > 9:
            e.form, e.form_t, e.cd, shade = 'blade' if shade else 'shade', 0, .7, not shade
            self.snd('swap'); self.burst(e.x, e.y - 30, 26, '#9878f8' if shade else '#f8d838', 220, .5, 5, 0)
        if e.state == 'blink':                 # gone, then behind you
            e.t -= dt
            if e.t <= 0:
                x = clamp(p.x - p.face * 58, (self.L.arena.x0 + 1) * T, (self.L.arena.x1 - 1) * T)
                self.burst(e.x, e.y - 30, 14, '#9878f8', 140, .4, 6, 0)
                e.x, e.face = x, 1 if p.x > x else -1
                self.burst(e.x, e.y - 30, 14, '#9878f8', 140, .4, 6, 0)
                e.state, e.move, e.t = 'wind', 'slash', .5
                self.snd('wind')
            return
        if e.state == 'wind':
            e.t -= dt
            if e.t <= 0 and e.move == 'stars':
                self.volley(e, 'star', 520)
                e.state, e.t = 'recover', .5
                return
            if e.t <= 0:
                e.state, e.t, e.vx = 'strike', {'slash': .1, 'lunge': .42, 'slam': .5}[e.move], 0
                if e.move == 'slam':
                    e.vx = clamp((e.last - e.x) / .5, -500, 500)
                self.snd('slash')
            return
        if e.state == 'strike':
            e.t -= dt
            got = None
            if e.move == 'lunge':
                self.walk(e, e.x + e.face * 99, 620, dt)
            if e.move == 'slam':
                self.walk(e, e.x + e.vx, abs(e.vx), dt)
                if e.t <= 0:
                    self.snd('boom'); self.shake = .8
                    self.burst(e.x, e.y, 24, '#fca044', 300, .4, 5)
                    if p.ground and abs(p.x - e.x) < 135 and p.y > e.y - 20:
                        self.hit(e.x, 2, unblockable=True)
            elif abs(p.y - e.y) < 62 and -14 < (p.x - e.x) * e.face < (88 if e.move == 'slash' else 54):
                got = self.hit(e.x, 1, heavy=lord)
            if got == 'parry':
                e.state, e.t = 'stagger', 1.5
            elif got or e.t <= 0:
                e.state, e.t = 'recover', .55 if rage else .8
            return
        d, e.cd = abs(p.x - e.x), e.cd - dt
        if not e.lost:
            e.face = 1 if p.x > e.x else -1
            if e.cd <= 0 and d < (340 if lord else 230):
                r = self.rng.random()
                move = 'slam' if lord and r < .25 else 'lunge' if d > 100 else 'slash'
                if shade:
                    move = 'stars' if d > 110 and r < .65 else 'blink'
                if move == 'blink':
                    e.state, e.t = 'blink', .45
                    self.snd('smoke')
                    return
                if move == 'lunge' and r > .8 and d < 200:
                    move = None
                if move:
                    e.state, e.move, e.t = 'wind', move, {'slash': .5, 'lunge': .62, 'slam': .7, 'stars': .5}[move] * (.82 if rage else 1)
                    self.snd('wind')
                    return
            if d > 66:
                self.walk(e, p.x, 105 if rage else 85, dt)
            return
        # lost him: go and look, then relight a lantern
        dark = [l for l in self.lamps if not l.lit and l.x > self.L.arena.x0 * T] if lord else []
        if dark and e.lost > 5:
            l = min(dark, key=lambda l: abs(l.x - e.x))
            e.face = 1 if l.x > e.x else -1
            if not self.walk(e, l.x, 95, dt) or abs(l.x - e.x) < 6:
                e.look += dt
                if e.look > 1:
                    l.lit, e.look, e.lost = True, 0, 1.5
                    self.snd('select'); self.burst(l.x, l.y, 10, '#fca044', 90, .4, 4)
            return
        if abs(e.last - e.x) > 8:
            e.face = 1 if e.last > e.x else -1
        if abs(e.last - e.x) <= 8 or not self.walk(e, e.last, 58 if e.kind == 'abbot' else 90, dt):
            e.look += dt
            if e.look > 1.3:
                e.look, e.face = 0, -e.face
                if lord:
                    e.last = clamp(e.x + e.face * self.rng.uniform(60, 200), (self.L.arena.x0 + 2) * T, (self.L.arena.x1 - 2) * T)

    def volley(self, e, kind, speed, n=3):
        p = self.p
        x, y = e.x + e.face * 14, e.y - 34
        a = math.atan2(p.y - 26 - y, (p.x if e.lost < .3 else e.last) - x)
        for k in range(n):
            b = a + (k - (n - 1) / 2) * .17
            self.shots.append(Obj(kind=kind, x=x, y=y, vx=math.cos(b) * speed, vy=math.sin(b) * speed, mine=False, back=False, t=2.4, src=e))
        self.snd('arrow' if kind == 'arrow' else 'throw')

    def leap(self, e):
        """Oyuki leaves for the perch furthest from the player."""
        spots = [q for q in self.L.perches if abs(q[0] - e.x) > 60]
        e.to, e.frm = max(spots, key=lambda q: abs(q[0] - self.p.x)), (e.x, e.y)
        e.state, e.t, e.volley, e.hits = 'leap', .65, 0, 0
        self.snd('jump')

    def heron(self, e, dt):
        """Oyuki: volleys from high perches. Two returned arrows bring her down; in the dark she loses you."""
        p, rage = self.p, e.hp <= e.max / 2
        e.flash = max(0, e.flash - dt)
        if not self.fight:
            return
        e.lost = 0 if self.sees(e, 900, 400) else e.lost + dt
        if not e.lost:
            e.last = p.x
        if e.state == 'leap':
            e.t -= dt
            k = 1 - max(0, e.t) / .65
            e.x, e.y = e.frm[0] + (e.to[0] - e.frm[0]) * k, e.frm[1] + (e.to[1] - e.frm[1]) * k - math.sin(k * math.pi) * 90
            e.face = 1 if e.to[0] > e.frm[0] else -1
            if e.t <= 0:
                (e.x, e.y), e.state, e.cd, e.face = e.to, 'idle', .5, 1 if e.last > e.to[0] else -1
            return
        if e.state == 'stagger':
            e.t -= dt
            e.y = min(FLOOR * T, e.y + 420 * dt)
            if e.t <= 0:
                self.leap(e)
            return
        if e.state in ('wind', 'recover'):
            e.t -= dt
            if e.t <= 0:
                if e.state == 'wind':
                    self.volley(e, 'arrow', 460)
                    e.volley += 1
                    e.state, e.t = 'recover', .4
                else:
                    e.state, e.cd = 'idle', .5 if rage else .9
            return
        e.cd -= dt
        if not e.lost:
            e.face = 1 if p.x > e.x else -1
            if e.cd <= 0:
                if e.volley >= 3 or abs(p.x - e.x) < 90 and abs(p.y - e.y) < 60:
                    self.leap(e)
                else:
                    e.state, e.t = 'wind', .45 if rage else .6
                    self.snd('wind')
            return
        e.look += dt
        if e.look > 1.5:
            e.look, e.face = 0, -e.face
        dark = [l for l in self.lamps if not l.lit and l.x > self.L.arena.x0 * T]
        if dark and e.lost > 7:
            l = min(dark, key=lambda l: abs(l.x - e.x))
            l.lit, e.lost = True, 2
            self.snd('arrow'); self.burst(l.x, l.y, 14, '#fca044', 110, .5, 4)

    # ---- projectiles -------------------------------------------------------------------------
    def missiles(self, dt):
        p = self.p
        w, h = self.size()
        for s in self.shots:
            s.t -= dt; s.x += s.vx * dt; s.y += s.vy * dt
            if self.solid(s.x, s.y):
                s.t = 0
                self.burst(s.x, s.y, 3, '#bcbcbc', 90, .2, 3)
                for e in self.foes:            # the abbot turns to wherever it landed
                    if s.mine and e.kind == 'abbot' and self.fight and e.lost:
                        e.last, e.look, e.lost = clamp(s.x, (self.L.arena.x0 + 1) * T, (self.L.arena.x1 - 1) * T), 0, .3
                continue
            if s.mine:
                for l in self.lamps:
                    if s.kind == 'star' and l.lit and math.hypot(l.x - s.x, l.y - s.y) < 24:
                        l.lit, s.t = False, 0
                        self.snd('crack'); self.burst(l.x, l.y, 12, '#fca044', 140, .5, 4)
                        for e in self.foes:
                            if e.kind in BOSS:
                                e.last = p.x
                for e in self.foes:
                    if s.t > 0 and not e.dead and abs(s.x - e.x) < e.w / 2 + 6 and e.y - e.h < s.y < e.y:
                        s.t = 0
                        if s.back and e.kind in BOSS:
                            self.strike(e, 2, 'home')
                            e.hits += 1
                            if e.hits >= 2 and e.hp > 0:
                                e.state, e.t, e.hits = 'stagger', 2.4 if e.kind == 'oyuki' else 1.3, 0
                        elif e.passive or e.kind in BIG:
                            self.snd('clang'); self.burst(s.x, s.y, 5, '#f8d838', 140, .25, 3)
                            e.last = p.x
                        else:
                            self.strike(e, 4 if s.back else 2 if e.alert <= 0 else 1, 'star')
            elif abs(s.x - p.x) < w / 2 + 6 and p.y - h < s.y < p.y:
                got = self.hit(s.x - s.vx * .05, 1)
                if got in ('parry', 'block') and s.src and not s.src.dead:      # any guarded arrow goes home
                    d = max(1, math.hypot(s.src.x - s.x, s.src.y - 28 - s.y))
                    s.vx, s.vy, s.mine, s.t = (s.src.x - s.x) / d * 620, (s.src.y - 28 - s.y) / d * 620, True, 2
                    s.back = True
                elif got != 'miss':
                    s.t = 0
        self.shots = [s for s in self.shots if s.t > 0]

    # ---- level events ------------------------------------------------------------------------
    def triggers(self, dt):
        p, tx = self.p, self.p.x / T
        L = self.L
        cap = next((e for e in self.foes if e.kind == 'captain'), None)
        if cap and not self.duel and not self.shame and p.mode == SAMURAI and L.duel.x0 < tx < L.duel.x1 and p.y > 11 * T:
            self.duel = True
            self.snd('start')
            self.say('Samurai! Face me alone.', cap.x, cap.y - 90, '#f8d838', 2.6)
            for e in self.foes:
                if e.group == 'gate' and e is not cap:
                    e.passive, e.alert, e.notice, e.state = True, 0, 0, 'idle'
        if self.duel and tx < L.duel.back:
            self.duel = False
            for e in self.foes:
                if e.group == 'gate':
                    e.passive = False
        if p.key and L.lock and L.lock.x0 < tx < L.lock.x1 and p.y > 11 * T and self.fill('K', ' '):
            self.snd('key')
            self.solved.setdefault(L.lock.key, L.lock.how[p.key_how])
        L.track(self, dt, tx)
        for n, s in enumerate(self.shrines):
            if n > self.shrine and tx > s and p.ground:
                self.shrine, p.hp, p.smokes = n, HEALTH, SMOKES
                self.snd('shrine'); self.say('Shrine: spirit restored', p.x, p.y - 70, '#58d854')
                self.burst(s * T, p.y - 30, 16, '#58d854', 120, .8, 4, -60)
                self.save()
        if not self.fight and tx > L.arena.trigger:
            self.fight = True
            for y in range(9, FLOOR):
                self.grid[L.arena.door][y] = 'X'
            self.snd('boom'); self.shake = .6
            boss = next(e for e in self.foes if e.kind in BOSS)
            self.say(L.line, boss.x, boss.y - 90, '#f83800', 3)
