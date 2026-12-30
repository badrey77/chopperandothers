"""One mission attempt: pure simulation, no drawing. Sounds are queued in self.sounds."""
import math
import random
from types import SimpleNamespace as Obj

from .data import BOSS_SIZE, CHOPPERS, DIFFS, FOES, LEVELS, RADAR_REACH, WATER
from .world import World, clamp

SKID, GRAV = 22, 480
rnd, hypot, sin, cos, atan2, pi = random.uniform, math.hypot, math.sin, math.cos, math.atan2, math.pi


def ang_diff(a, b):
    return (b - a + pi) % (2 * pi) - pi


def sign(v):
    return -1 if v < 0 else 1


class Game:
    def __init__(self, index, diff, chopper):
        self.index, self.L, self.diff, self.ch = index, LEVELS[index], DIFFS[diff], CHOPPERS[chopper]
        self.w, self.width = World(self.L), self.L['width']
        self.t = self.score = self.kills = self.saved = self.lost = 0
        self.lives = self.diff['lives']
        self.foes, self.shots, self.eshots, self.parts, self.civs, self.crates, self.timers, self.sounds = ([] for _ in range(8))
        self.camps = [Obj(x=x, y=self.w.at(x), n=n, hp=8, open=False) for x, n, _ in self.L['camps']]
        self.total = sum(k.n for k in self.camps)
        self.pads = [Obj(x=x, y=self.w.at(x), home=i == 0) for i, x in enumerate(self.L['pads'])]
        c = self.ch
        self.p = Obj(x=self.pads[0].x, y=self.pads[0].y - SKID, vx=0, vy=0, face=1, turn=1, tilt=0, hull=100, load=0, missiles=c['missiles'], bombs=c['bombs'],
                     gun=0, gun_cd=0, m_cd=0, b_cd=0, landed=True, safe=0, dead=0, crashed=False, unload=0, rearm=0)
        self.cam = self.shake = self.wind = self.down = self.flash = self.hurt_t = 0
        self.boss = self.over = self.target = self.jet_warn = None
        self.over_t, self.air_next, self.tips, self.msg, self.msg_t, self.on_pad = 0, self.L['air']['every'] * .8, set(), '', 0, False
        self.lightning = 6
        self.place_foes()
        self.say(f"Free the hostages. Bring at least {self.L['quota']} home.", 6)
        self.follow(None)

    # ---- setup -------------------------------------------------------------------------------
    def place_foes(self):
        R = random.Random(self.L['seed'] * 13 + 5)
        for k in self.camps:
            for kind, count in self.L['guards'].items():
                for _ in range(count):
                    near = 105 if kind == 'mine' else 70
                    self.spawn(kind, k.x + R.choice([-1, 1]) * R.uniform(near, 165))
        for kind, count in self.L['roam'].items():
            for i in range(count):
                for tries in range(80):
                    x = self.width * (i + R.uniform(.15, .95)) / count
                    hi, lo = self.w.span(x, 32)
                    wide = self.w.span(x, 104)
                    if x < 850 or any(abs(p.x - x) < 480 for p in self.pads):
                        continue
                    if any(abs(e.x - x) < 70 for e in self.foes if e.kind not in ('soldier', 'mine')):
                        continue
                    if (hi < WATER - 1) if kind in ('boat', 'sub') else (lo - hi > 20):
                        continue
                    if self.L['id'] == 'city' and wide[1] - wide[0] > 20 and tries < 60:   # not hidden against a wall
                        continue
                    if any(abs(k.x - x) < 60 for k in self.camps):
                        continue
                    self.spawn(kind, x)
                    break

    def spawn(self, kind, x, y=None):
        F = FOES[kind]
        e = Obj(kind=kind, x=x, y=self.w.at(x) if y is None else y, hp=F['hp'], cool=rnd(1, F['cool'] + 1), aim=pi, face=-1, home=x, dir=random.choice([-1, 1]),
                t=rnd(0, 9), vx=0, vy=0, flash=0, moving=False, queue=0, qt=0, laser=0, up=0, done=False, gone=False, n=-1, art=None)
        self.foes.append(e)
        return e

    def say(self, text, secs=4):
        self.msg, self.msg_t = text, secs

    def tip(self, key, text, secs):
        if key not in self.tips:
            self.tips.add(key)
            self.say(text, secs)

    def snd(self, name, x=None):
        if x is None or abs(x - self.p.x) < 900:
            self.sounds.append(name)

    # ---- frame -------------------------------------------------------------------------------
    def update(self, dt, inp):
        self.t += dt
        self.wind = self.L['gust'] * sin(self.t * .55) * sin(self.t * .21 + 1)
        self.down = self.L.get('downdraft', 0) * max(0, sin(self.t * .4 + self.p.x * .004))
        self.update_player(dt, inp)
        self.update_foes(dt)
        self.update_shots(dt)
        self.update_eshots(dt)
        self.update_crates(dt)
        self.update_civs(dt)
        self.update_parts(dt)
        self.update_air(dt)
        self.update_goal(dt)
        self.msg_t -= dt
        self.hurt_t -= dt
        self.shake = max(0, self.shake - dt * 26)
        self.flash = max(0, self.flash - dt * 3)
        if self.L['storm']:
            self.lightning -= dt
            if self.lightning < 0:
                self.lightning, self.flash = rnd(7, 16), 1
                self.snd('thunder')
        self.follow(dt)

    def follow(self, dt):
        p = self.p
        want = clamp(p.x - 480 + p.face * 134 + p.vx * .16, 0, self.width - 960)
        self.cam = want if dt is None else self.cam + (want - self.cam) * (1 - math.exp(-dt * 3.2))

    def roof(self, x):
        return self.w.span(x, 24)[0]

    def update_player(self, dt, inp):
        p, w, spd = self.p, self.w, self.ch['speed']
        for k in ('safe', 'gun_cd', 'm_cd', 'b_cd'):
            setattr(p, k, getattr(p, k) - dt)
        if p.dead > 0:
            p.dead -= dt
            if not p.crashed:
                p.vy += 420 * dt
                p.x = clamp(p.x + p.vx * dt, 40, self.width - 40)
                p.y += p.vy * dt
                p.tilt += dt * 5 * p.face
                self.puff(p.x, p.y, 'dark', 9, .9)
                if p.y > w.at(p.x) - 14:
                    p.crashed = True
                    self.boom(p.x, p.y, 90)
            if p.dead <= 0:
                self.respawn()
            return
        if self.over:
            inp = Obj(x=0, y=0, fire=False, missile=False, bomb=False)
        if not inp.fire and abs(inp.x) > .3:
            p.face = sign(inp.x)
        p.turn += clamp(p.face - p.turn, -dt * 7, dt * 7)
        if p.landed:
            if inp.y < -.25:
                p.landed, p.vy = False, -60
            else:
                p.vx = p.vy = 0
                p.tilt *= 1 - min(1, dt * 10)
        if not p.landed:
            p.vx = (p.vx + (inp.x * 720 * spd + self.wind) * dt) * math.exp(-dt * 2.15)
            p.vy = (p.vy + (inp.y * 640 * spd + self.down) * dt) * math.exp(-dt * 2.5)
            top = self.roof(p.x)
            gap = top - (p.y + SKID)
            if p.vy > 0 and gap < 70:
                p.vy = min(p.vy, 60 + max(0, gap) * 2.4)
            nx = clamp(p.x + p.vx * dt, 50, self.width - 50)
            ntop = self.roof(nx)
            if ntop < p.y + SKID - 11 and ntop < top - 2:
                if abs(p.vx) > 130:
                    self.hurt((abs(p.vx) - 90) * .09)
                    self.sparks(p.x + sign(p.vx) * 34, p.y, 8)
                p.vx *= -.4
            else:
                p.x = nx
            p.y = max(34, p.y + p.vy * dt)
            top, low = w.span(p.x, 24)
            if p.y + SKID >= top:
                p.y = top - SKID
                if w.wet(p.x):
                    p.vy = -170
                    self.hurt(9)
                    self.splash(p.x, 14)
                else:
                    p.vy = min(0, p.vy)
                    if inp.y >= -.1 and abs(p.vx) < 170 and low - top < 15:
                        p.landed, p.vx = True, 0
                        for _ in range(8):
                            self.puff(p.x + rnd(-40, 40), top, 'dust', 6, .5)
            want = clamp(p.vx / 330 * .34, -.4, .4)
            p.tilt += (want - p.tilt) * (1 - math.exp(-dt * 7))
        if w.at(p.x) - p.y < 95 and random.random() < .3:
            self.splash(p.x + rnd(-50, 50), 1) if w.wet(p.x) else self.puff(p.x + rnd(-60, 60), w.at(p.x), 'dust', 5, .4)
        if p.hull < 35 and random.random() < .3:
            self.puff(p.x - p.face * 20, p.y - 14, 'dark', 6, .8)
        self.player_guns(dt, inp)
        self.player_pad(dt)

    def cy(self, e):
        return BOSS_SIZE[e.art][1] if e.kind == 'boss' else FOES[e.kind]['cy']

    def radius(self, e):
        return BOSS_SIZE[e.art][0] if e.kind == 'boss' else FOES[e.kind]['r']

    @staticmethod
    def hittable(e):
        return e.hp > 0 and (e.kind != 'sub' or e.up > .5)

    def clear(self, x0, y0, x1, y1):
        """True if no terrain blocks the line; the last stretch is ignored because targets sit on the ground."""
        return all(y0 + (y1 - y0) * k / 9 < self.w.at(x0 + (x1 - x0) * k / 9) for k in range(1, 9))

    def find_target(self):
        p, best, score = self.p, None, 1e9

        def test(o, x, y, bias):
            nonlocal best, score
            dx, dy = (x - p.x) * p.face, y - p.y
            if dx < -6 or dx > 540:
                return
            d = hypot(dx, dy)
            a = atan2(dy, dx)
            if d > 540 or not -.85 <= a <= 1.35:
                return
            s = d + abs(a) * 90 + bias
            if s < score and self.clear(p.x, p.y + 10, x, y):
                best, score = Obj(o=o, x=x, y=y, a=a), s
        for e in self.foes:
            if self.hittable(e):
                test(e, e.x, e.y + self.cy(e), 60 if e.kind == 'mine' else 0)
        for s in self.eshots:
            if s.kind == 'missile':
                test(s, s.x, s.y, -160)
        for k in self.camps:
            if not k.open:
                test(k, k.x, k.y - 20, 120)
        return best

    def player_guns(self, dt, inp):
        p, c = self.p, self.ch
        self.target = None if self.over else self.find_target()
        if self.over:
            return
        tg = self.target
        p.gun += ((tg.a if tg else p.tilt * p.face + .06) - p.gun) * (1 - math.exp(-dt * 16))
        if inp.fire and p.gun_cd <= 0:
            p.gun_cd = .095
            a = p.gun + rnd(-.022, .022)
            x, y, dx, dy = p.x + p.face * 26, p.y + 13, cos(a) * p.face, sin(a)
            self.shots.append(Obj(kind='gun', x=x + dx * 16, y=y + dy * 16, vx=dx * 980, vy=dy * 980, t=.62, dmg=c['gun'], dead=False, lock=None))
            self.add('flash', x + dx * 24, y + dy * 24, 0, 0, 8, .05)
            self.snd('gun')
        if inp.missile and p.m_cd <= 0:
            if p.missiles > 0:
                p.missiles -= 1
                p.m_cd = .5
                self.snd('rocket')
                guided = c['weapon'] == 'guided'
                for i in range(1 if guided else 3):
                    a = p.gun + (0 if guided else (i - 1) * .07)
                    ang = a if p.face > 0 else pi - a
                    self.shots.append(Obj(kind='missile', x=p.x, y=p.y + 14 + i * 4, vx=cos(ang) * 260, vy=sin(ang) * 260, t=2.6 if guided else 1.4, dmg=13 if guided else 7,
                                          ang=ang, lock=tg.o if tg and guided else None, dead=False))
            else:
                p.m_cd = .6
                self.say('No missiles left. Land on a pad to rearm.', 2.5)
        if inp.bomb and p.b_cd <= 0 and not p.landed:
            if p.bombs > 0:
                p.bombs -= 1
                p.b_cd = .38
                self.shots.append(Obj(kind='bomb', x=p.x, y=p.y + 20, vx=p.vx, vy=max(40, p.vy), t=6, dmg=20, lock=None, dead=False))
                self.snd('drop')
            else:
                p.b_cd = .6
                self.say('No bombs left. Land on a pad to rearm.', 2.5)

    def player_pad(self, dt):
        p, c = self.p, self.ch
        pad = next((k for k in self.pads if abs(k.x - p.x) < 95), None) if p.landed else None
        self.on_pad = bool(pad)
        if not pad:
            return
        p.hull = min(100, p.hull + 24 * dt)
        p.rearm += dt
        if p.rearm > .35:
            p.rearm = 0
            p.missiles, p.bombs = min(c['missiles'], p.missiles + 1), min(c['bombs'], p.bombs + 1)
        p.unload -= dt
        if p.load and p.unload <= 0:
            p.unload = .24
            p.load -= 1
            self.saved += 1
            self.score += 500
            self.civs.append(Obj(x=p.x, y=pad.y, st='home', to=pad.x - 138, t=0, safe=9, moving=True))
            self.text(p.x, p.y - 40, '+500')
            self.snd('saved')

    def hurt(self, n):
        p = self.p
        if p.safe > 0 or p.dead > 0 or self.over:
            return
        p.hull -= n * self.diff['dmg'] / self.ch['armor']
        self.shake, self.hurt_t = max(self.shake, 3 + n * .3), .2
        self.snd('hit')
        if p.hull <= 0:
            p.hull, p.dead, p.crashed, p.landed, p.vy = 0, 3, p.landed, False, -60
            self.lives -= 1
            self.boom(p.x, p.y, 70)
            self.lost += p.load
            self.say(f'Chopper down. {p.load} hostages lost with it.' if p.load else 'Chopper down.', 4)
            p.load = 0

    def respawn(self):
        p = self.p
        if self.over:
            return
        if self.lives <= 0:
            self.finish(False, 'You are out of choppers.')
            return
        pad = min(self.pads, key=lambda k: abs(k.x - p.x))
        p.__dict__.update(x=pad.x, y=pad.y - SKID, vx=0, vy=0, tilt=0, hull=100, missiles=self.ch['missiles'], bombs=self.ch['bombs'], landed=True, crashed=False, dead=0, safe=3, face=1)

    # ---- enemies -----------------------------------------------------------------------------
    def update_foes(self, dt):
        p, w = self.p, self.w
        alive = p.dead <= 0
        radars = [e.x for e in self.foes if e.kind == 'radar' and e.hp > 0]
        for e in list(self.foes):
            F = FOES[e.kind]
            e.t += dt
            e.flash -= dt
            cy = self.cy(e)
            dx, dy = p.x - e.x, p.y - (e.y + cy)
            d = hypot(dx, dy)
            if e.kind == 'boss':
                self.update_boss(e, dt, dx, dy, d, alive)
                continue
            if d > 1600 and e.kind != 'jet':
                continue
            if e.kind == 'mine':
                if alive and abs(dx) < 44 and dy > -58 and e.hp > 0:
                    e.hp = 0
                    self.hurt(24)
                    self.hit_civs(e.x, e.y, 34)
                continue
            if not F.get('air'):
                self.move_ground(e, F, dt, dx, d)
            elif e.kind == 'heli':
                tx, ty = p.x + sign(e.x - p.x) * 300, clamp(p.y - 30 + sin(e.t * .9) * 90, 60, w.at(e.x) - 70)
                e.vx = (e.vx + clamp(tx - e.x, -220, 220) * 1.5 * dt) * math.exp(-dt * 1.3)
                e.vy = (e.vy + clamp(ty - e.y, -160, 160) * 1.5 * dt) * math.exp(-dt * 1.6)
                e.x += e.vx * dt
                e.y = min(e.y + e.vy * dt, w.span(e.x, 40)[0] - 34)
                e.face = sign(dx)
            elif e.kind == 'jet':
                e.x += e.face * 560 * dt
                if (e.x - p.x) * e.face > 1300:
                    e.hp, e.gone = 0, True
            elif e.kind == 'drone':
                a = atan2(dy, dx)
                drag = math.exp(-dt * 1.35)
                e.vx, e.vy = (e.vx + cos(a) * 330 * dt) * drag, (e.vy + sin(a) * 330 * dt) * drag
                e.x += e.vx * dt
                e.y = min(e.y + e.vy * dt, w.at(e.x) - 14)
                if alive and d < 34:
                    e.hp = 0
                    self.hurt(14)
            aim = atan2(dy, dx)
            if not F.get('air') and aim > 0:           # ground guns cannot point into the ground
                aim = 0 if dx > 0 else -pi
            e.aim += ang_diff(e.aim, aim) * min(1, dt * 6)
            if e.queue > 0 and alive:
                e.qt -= dt
                if e.qt <= 0:
                    e.queue -= 1
                    self.queued(e, dx, dy)
            if e.laser > 0:                            # tower sniper: track, freeze, fire
                e.laser -= dt
                if e.laser > .35:
                    e.lock = atan2(dy, dx)
                if e.laser <= 0 and alive:
                    self.snd('snipe', e.x)
                    if abs(sin(ang_diff(e.lock, atan2(dy, dx))) * d) < 26:
                        self.hurt(13)
                        self.sparks(p.x, p.y, 6)
            if d > F['range'] or not alive or self.over:
                continue
            fast = 1.7 if e.kind in ('aa', 'sam', 'grad') and any(abs(x - e.x) < RADAR_REACH for x in radars) else 1
            e.cool -= dt * fast
            if e.cool <= 0:
                e.cool = F['cool'] * rnd(.8, 1.25)
                self.attack(e, dx, dy, d)
        for e in self.foes:
            if e.hp <= 0 and not e.done:
                self.kill(e)
        self.foes = [e for e in self.foes if not e.done]

    def move_ground(self, e, F, dt, dx, d):
        w, speed = self.w, F.get('speed', 0)
        if e.kind == 'sub':                            # cycle: 5 s under, 5 s on the surface
            phase = e.t % 10
            was, e.up = e.up, clamp(phase - 5, 0, 1) if phase < 9 else clamp(10 - phase, 0, 1)
            if was < .5 <= e.up:
                self.splash(e.x, 14)
                if d < F['range'] and self.p.dead <= 0:
                    e.queue, e.qt = 2, .7
            e.y = WATER + 3 + (1 - e.up) * 62
            return
        chase = e.kind == 'technical' and d < 750
        hold = d < F['range'] * .6 and not chase
        if chase and abs(dx) > 90:
            e.dir = sign(dx)
        nx = e.x + e.dir * speed * dt
        e.moving = False
        if speed and not hold and not (chase and abs(dx) < 60):
            leash = 520 if e.kind == 'technical' else 130
            if (abs(nx - e.home) > leash and abs(nx - e.home) > abs(e.x - e.home)) or abs(w.at(nx + e.dir * 22) - w.at(e.x)) > 13:
                e.dir *= -1
            else:
                e.x, e.moving = nx, True
        e.y = WATER + 3 + sin(e.t * 1.7) * 3 if e.kind == 'boat' else w.at(e.x)
        e.face = sign(dx) if hold else e.dir

    def attack(self, e, dx, dy, d):
        x, y, k, p = e.x, e.y + self.cy(e), e.kind, self.p
        a = atan2(dy, dx)
        if k == 'soldier':
            c = random.random() < .3 and next((c for c in self.civs if c.st in ('wait', 'run') and abs(c.x - x) < 190 and abs(c.y - e.y) < 20), None)
            if c:
                self.bullet(x, y, atan2(c.y - 10 - y, c.x - x), 330, 3, True)
            else:
                self.bullet(x, y, a + rnd(-.09, .09), 340, 3)
            self.snd('shot', x)
        elif k == 'rpg':
            T = d / 380
            a = atan2(dy + p.vy * T * .6, dx + p.vx * T * .6)
            self.eshots.append(self.shot('rpg', x, y - 4, cos(a) * 370, sin(a) * 370, 1.9, 13))
            self.snd('rocket', x)
        elif k == 'technical':
            e.queue, e.qt = 4, 0
        elif k == 'bunker':
            e.queue, e.qt = 6, 0
        elif k == 'tank':
            self.lob(x + cos(e.aim) * 34, y - 10, 14)
        elif k == 'mortar':
            if self.w.at(p.x) - p.y < 210:             # only reaches choppers that fly low or sit on the ground
                T = 1.9
                self.eshots.append(self.shot('shell', x, y - 8, (p.x + rnd(-30, 30) - x) / T, (p.y - y) / T - GRAV * T / 2, 5, 15))
                self.puff(x, y - 10, 'light', 8, .5)
                self.snd('thump', x)
                self.tip('mortar', 'Mortar fire. Do not sit still for long.', 3.5)
        elif k == 'grad':
            e.queue, e.qt = 6, 0
            self.tip('grad', 'Rocket barrage. Climb over it or run.', 3.5)
        elif k == 'tower':
            e.laser, e.lock = 1.25, a
            self.tip('tower', 'Sniper laser. Break away before it stops moving.', 3.5)
        elif k == 'aa':
            T = clamp(d / 430, .35, 1.4)
            tx, ty = p.x + p.vx * T * .8 + rnd(-34, 34), p.y + p.vy * T * .8 + rnd(-34, 34)
            self.eshots.append(self.shot('flak', x, y, (tx - x) / T, (ty - y) / T, T, 8))
            self.snd('shot', x)
        elif k == 'sam':
            self.homing(x, y - 24, -pi / 2 + e.face * .5)
            self.tip('sam', 'Missile inbound. Shoot it down or outrun it.', 3.5)
        elif k == 'boat':
            for i in range(3):
                self.bullet(x + 16 * e.face, y - 4, a + (i - 1) * .1, 330, 5)
            self.snd('shot', x)
        elif k == 'heli':
            for i in range(3):
                self.bullet(x + e.face * (30 + i * 16), y + 12, a + rnd(-.06, .06), 380, 4)
            self.snd('shot', x)
        elif k == 'jet' and abs(dx) < 420:
            self.eshots.append(self.shot('bomb', x, y + 10, e.face * 230, 20, 6, 16))

    def queued(self, e, dx, dy):
        x, y, a = e.x, e.y + self.cy(e), atan2(dy, dx)
        if e.kind == 'sub':
            e.qt = .5
            self.homing(x, y - 20, -pi / 2 + rnd(-.3, .3))
        elif e.kind == 'grad':
            e.qt = .2
            T, tx = rnd(1.1, 1.5), self.p.x + self.p.vx * .5 + (e.queue - 2.5) * 62
            self.eshots.append(self.shot('rocket', x, y - 16, (tx - x) / T, (self.p.y - y) / T - GRAV * T / 2, 5, 10))
            self.snd('rocket', x)
        else:
            e.qt = .11
            self.bullet(x + e.face * 18, y - 8, a + rnd(-.07, .07), 390, 3)
            self.snd('shot', x)

    @staticmethod
    def shot(kind, x, y, vx, vy, t, dmg):
        return Obj(kind=kind, x=x, y=y, vx=vx, vy=vy, t=t, dmg=dmg, civ=False, hp=1, dead=False, ang=0, v=0)

    def bullet(self, x, y, a, v, dmg, civ=False):
        s = self.shot('bullet', x, y, cos(a) * v, sin(a) * v, 2.2, dmg)
        s.civ = civ
        self.eshots.append(s)

    def homing(self, x, y, ang):
        s = self.shot('missile', x, y, 0, 0, 4.2, 18)
        s.ang, s.v = ang, 190
        self.eshots.append(s)
        self.snd('rocket', x)

    def lob(self, x, y, dmg):
        dx = self.p.x + self.p.vx * .4 - x
        T = .8 + abs(dx) / 520
        self.eshots.append(self.shot('shell', x, y, dx / T, (self.p.y - y) / T - GRAV * T / 2, 5, dmg))
        self.puff(x, y, 'light', 8, .5)
        self.snd('thump', x)

    def update_boss(self, e, dt, dx, dy, d, alive):
        B, p, w = self.L['boss'], self.p, self.w
        side, k4 = sign(e.x - p.x), min(1, dt * 4)
        e.face = sign(dx)
        lo, hi = B.get('arena', (500, self.width - 120))
        if e.art == 'kestrel':
            roof = w.span(e.x, 80)[0]
            tx, ty = p.x + side * (330 + sin(e.t * .6) * 90), clamp(p.y - 20 + sin(e.t * .8) * 120, 80, roof - 60)
            e.vx += (clamp((tx - e.x) * .9, -230, 230) - e.vx) * dt * 1.8
            e.vy += (clamp((ty - e.y) * 1.2, -130, 130) - e.vy) * dt * 2
            e.x += e.vx * dt
            e.y = min(e.y + e.vy * dt, roof - 40)
        elif e.art == 'behemoth':
            tx = p.x + sin(e.t * .22) * 420
            e.vx += (clamp((tx - e.x) * .5, -110, 110) - e.vx) * dt
            e.x += e.vx * dt
            e.y += (128 + sin(e.t * .5) * 34 - e.y) * dt
            e.dir = -1 if e.vx < -8 else 1 if e.vx > 8 else e.dir
            e.face = e.dir
        else:
            tx = clamp(p.x + side * 400, lo, hi)
            e.vx += (clamp(tx - e.x, -1, 1) * (190 if d > 900 and 'arena' not in B else 62) - e.vx) * dt * 2
            if abs(tx - e.x) > 6:
                e.x += e.vx * dt
            e.y = WATER + 4 + sin(e.t) * 3 if e.art == 'leviathan' else (w.at(e.x - 60) + w.at(e.x) + w.at(e.x + 60)) / 3
        e.aim += ang_diff(e.aim, atan2(dy, dx)) * k4
        rage = e.hp < B['hp'] * .4
        if rage and random.random() < .2:
            self.puff(e.x + rnd(-70, 70), e.y + self.cy(e) + rnd(-30, 20), 'dark', 11, 1)
        e.qt -= dt
        if e.queue > 0 and alive and e.qt <= 0:
            e.queue -= 1
            e.qt = .13
            self.boss_shot(e, 'round')
        if d > 950 or not alive or self.over:
            return
        e.cool -= dt
        if e.cool <= 0:
            e.cool = B['pace'] * (.75 if rage else 1) * rnd(.9, 1.2)
            e.n = (e.n + 1) % len(B['attacks'])
            self.boss_shot(e, B['attacks'][e.n])

    def boss_shot(self, e, what):
        p, x, y = self.p, e.x + e.face * 60, e.y + self.cy(e)
        a = atan2(p.y - y, p.x - x)
        if what == 'burst':
            e.queue, e.qt = 7, 0
        elif what == 'round':
            self.bullet(x, y, a + rnd(-.05, .05), 400, 4)
            self.snd('shot')
        elif what == 'shell':
            self.lob(x, y - 20, 17)
        elif what == 'fan':
            for i in range(-3, 4):
                self.bullet(x, y, a + i * .17, 290, 5)
            self.snd('shot')
        elif what == 'missile':
            for o in (-.4, .4):
                self.homing(e.x, y - 20, (pi / 2 if e.art == 'behemoth' else -pi / 2) + o)
        elif what == 'bombs':
            for i in range(-2, 3):
                self.eshots.append(self.shot('bomb', e.x + i * 46, e.y + 60, e.vx * .5 + i * 16, 10 + abs(i) * 25, 6, 16))
            self.snd('drop')
        elif what == 'drones' and sum(f.kind == 'drone' for f in self.foes) < 4:
            for o in (-90, 90):
                self.spawn('drone', e.x + o, e.y + 50)

    def kill(self, e):
        e.done = True
        if e.gone:
            return
        F, y, big = FOES[e.kind], e.y + self.cy(e), self.radius(e)
        self.kills += 1
        self.score += F['pts']
        if e.kind in ('soldier', 'rpg'):
            self.puff(e.x, y, 'blood', 6, .4)
            self.snd('thump', e.x)
            return
        self.text(e.x, y - 26, f"+{F['pts']}")
        if e.kind == 'boss':
            for i in range(14):
                self.later(i * .13, lambda: self.boom(e.x + rnd(-110, 110), y + rnd(-50, 40), rnd(50, 120)))
            return
        self.boom(e.x, y, 40 if e.kind == 'mine' else big * 1.7)
        if e.kind == 'radar':
            self.tip('radar', 'Radar down. Their gunners are firing slower.', 3.5)
        if e.kind != 'mine' and random.random() < .28:
            self.crates.append(Obj(x=clamp(e.x, 60, self.width - 60), y=y - 12, kind='repair' if self.p.hull < 60 else random.choice(['repair', 'ammo']), t=16))

    def later(self, t, fn):
        self.timers.append([t, fn])

    def update_air(self, dt):
        for k in list(self.timers):
            k[0] -= dt
            if k[0] <= 0:
                self.timers.remove(k)
                k[1]()
        if self.jet_warn:
            self.jet_warn[0] -= dt
            if self.jet_warn[0] <= 0:
                self.jet_warn = None
        if self.over or self.p.dead > 0 or self.p.x < 850:
            return
        self.air_next -= dt
        if self.air_next > 0:
            return
        A = self.L['air']
        self.air_next = A['every'] * rnd(.75, 1.2)
        if sum(1 for e in self.foes if FOES[e.kind].get('air')) >= (1 if self.boss else A['max']):
            return
        kind, side = random.choice(A['kinds']), random.choice([-1, 1])
        if kind == 'jet':
            self.jet_warn = [1.3, side]
            self.snd('alarm')

            def launch():
                self.spawn('jet', self.p.x + side * 950, clamp(self.p.y - 110, 60, 260)).face = -side
            self.later(1.3, launch)
        else:
            for i in range(2 if kind == 'drone' else 1):
                self.spawn(kind, self.p.x + side * 950 + i * 60, rnd(80, 220))

    # ---- projectiles -------------------------------------------------------------------------
    def update_shots(self, dt):
        w = self.w
        for s in self.shots:
            s.t -= dt
            if s.kind == 'missile':
                o = s.lock
                if o and (o.hp <= 0 or getattr(o, 'open', False)):
                    o = s.lock = None
                if o:
                    ty = o.y + self.cy(o) if getattr(o, 'kind', None) in FOES else o.y if hasattr(o, 'kind') else o.y - 20
                    s.ang += clamp(ang_diff(s.ang, atan2(ty - s.y, o.x - s.x)), -5 * dt, 5 * dt)
                v = min(620, hypot(s.vx, s.vy) + 700 * dt)
                s.vx, s.vy = cos(s.ang) * v, sin(s.ang) * v
                self.puff(s.x, s.y, 'light', 4, .4)
            elif s.kind == 'bomb':
                s.vy += GRAV * dt
            steps = 2 if s.kind == 'gun' else 1
            for _ in range(steps):
                s.x += s.vx * dt / steps
                s.y += s.vy * dt / steps
                if self.shot_hits(s):
                    s.dead = True
                    break
                if s.y > w.at(s.x):
                    s.dead = True
                    if s.kind == 'gun':
                        self.splash(s.x, 2) if w.wet(s.x) else self.sparks(s.x, w.at(s.x), 2)
                    else:
                        self.blast(s, 88 if s.kind == 'bomb' else 48)
                    break
            if s.t <= 0:
                if s.kind == 'missile' and not s.dead:
                    self.blast(s, 48)
                s.dead = True
        self.shots = [s for s in self.shots if not s.dead]

    def shot_hits(self, s):
        for e in self.foes:
            r = self.radius(e)
            if abs(s.x - e.x) < r and self.hittable(e) and abs(s.y - e.y - self.cy(e)) < (46 if e.kind == 'boss' else max(13, r * .62)):
                if s.kind == 'gun':
                    self.harm(e, s.dmg)
                    self.sparks(s.x, s.y, 2)
                else:
                    self.blast(s, 88 if s.kind == 'bomb' else 48, e)
                return True
        for m in self.eshots:
            if m.kind == 'missile' and hypot(m.x - s.x, m.y - s.y) < 15:
                m.hp -= s.dmg + 1
                return True
        for k in self.camps:
            if not k.open and abs(s.x - k.x) < 44 and k.y - 54 < s.y < k.y:
                if s.kind == 'gun':
                    self.sparks(s.x, s.y, 3)
                else:
                    self.blast(s, 48)
                self.breach(k, s.dmg)
                return True
        return False

    @staticmethod
    def harm(e, n):
        e.hp -= n
        e.flash = .07

    def blast(self, s, r, direct=None):
        self.boom(s.x, s.y, r)
        if direct:
            self.harm(direct, s.dmg)
        for e in self.foes:
            if e is not direct and self.hittable(e):
                gap = hypot(e.x - s.x, e.y + self.cy(e) - s.y) - self.radius(e) * .6
                if gap < r:
                    self.harm(e, s.dmg * (.8 if gap < r * .5 else .45))
        for k in self.camps:
            if not k.open and hypot(k.x - s.x, k.y - 20 - s.y) < r + 20:
                self.breach(k, s.dmg)
        self.hit_civs(s.x, s.y, r * .55)

    def breach(self, k, n):
        k.hp -= n
        if k.hp > 0 or k.open:
            return
        k.open = True
        self.score += 200
        self.boom(k.x, k.y - 20, 34)
        for i in range(k.n):
            self.civs.append(Obj(x=k.x + rnd(-6, 6), y=k.y, st='wait', to=k.x + (1 if i % 2 else -1) * rnd(48, 95), t=rnd(0, 6), safe=1.6, moving=True))
        self.tip('open', 'They are out. Land beside them and hold still.', 5)

    def update_eshots(self, dt):
        p, w = self.p, self.w
        size = self.ch.get('size', 1)
        for s in self.eshots:
            s.t -= dt
            if s.hp <= 0:
                s.dead = True
                self.boom(s.x, s.y, 24)
                self.score += 75
                continue
            if s.kind == 'missile':
                s.v = min(345, s.v + 160 * dt)
                if p.dead <= 0:
                    s.ang += clamp(ang_diff(s.ang, atan2(p.y - s.y, p.x - s.x)), -2.1 * dt, 2.1 * dt)
                s.vx, s.vy = cos(s.ang) * s.v, sin(s.ang) * s.v
            elif s.kind in ('shell', 'bomb', 'rocket'):
                s.vy += GRAV * dt
            if s.kind in ('missile', 'rpg', 'rocket'):
                self.puff(s.x, s.y, 'light', 4, .5)
            s.x += s.vx * dt
            s.y += s.vy * dt
            near = p.dead <= 0 and abs(s.x - p.x) < 40 * size and abs(s.y - p.y) < 21 * size
            under = s.y > w.at(s.x)
            if s.kind == 'flak':
                if s.t <= 0 or near:
                    s.dead = True
                    self.boom(s.x, s.y, 30, True)
                    if hypot(s.x - p.x, s.y - p.y) < 58 * size:
                        self.hurt(s.dmg)
            elif s.kind == 'bullet':
                if near:
                    s.dead = True
                    self.hurt(s.dmg)
                    self.sparks(s.x, s.y, 4)
                elif s.civ:
                    c = next((c for c in self.civs if c.st in ('wait', 'run') and abs(c.x - s.x) < 7 and abs(c.y - 11 - s.y) < 14), None)
                    if c:
                        self.lose_civ(c)
                        s.dead = True
                s.dead = s.dead or s.t <= 0 or under
            elif near or under or s.t <= 0:
                s.dead = True
                r = {'bomb': 62, 'rocket': 36}.get(s.kind, 46)
                self.boom(s.x, s.y, r)
                if hypot(s.x - p.x, s.y - p.y) < r + 22 * size:
                    self.hurt(s.dmg)
                self.hit_civs(s.x, s.y, r * .5)
        self.eshots = [s for s in self.eshots if not s.dead]

    def update_crates(self, dt):
        p, c = self.p, self.ch
        for k in self.crates:
            k.t -= dt
            k.y = min(self.w.at(k.x) - 12, k.y + 48 * dt)
            if p.dead <= 0 and abs(k.x - p.x) < 52 and abs(k.y - 10 - p.y) < 44:
                k.t = 0
                self.snd('pickup')
                if k.kind == 'repair':
                    p.hull = min(100, p.hull + 30)
                else:
                    p.missiles, p.bombs = min(c['missiles'], p.missiles + 3), min(c['bombs'], p.bombs + 3)
                self.text(k.x, k.y - 30, 'HULL +30' if k.kind == 'repair' else 'AMMO +3')
        self.crates = [k for k in self.crates if k.t > 0]

    # ---- hostages ----------------------------------------------------------------------------
    def hit_civs(self, x, y, r):
        for c in self.civs:
            if c.st in ('wait', 'run') and c.safe <= 0 and hypot(c.x - x, c.y - 10 - y) < r:
                self.lose_civ(c)

    def lose_civ(self, c):
        c.st = 'gone'
        self.lost += 1
        self.puff(c.x, c.y - 10, 'light', 6, .5)
        self.say('Hostage hit. Keep fire away from them.', 3)

    def update_civs(self, dt):
        p, w = self.p, self.w
        for c in self.civs:
            c.t += dt
            c.safe -= dt
            to, speed = c.to, 80 if c.st == 'home' else 46
            if c.st in ('wait', 'run'):
                call = p.landed and p.dead <= 0 and p.load < self.ch['seats'] and not self.over and abs(p.x - c.x) < 340 and abs(p.y + SKID - c.y) < 60
                c.st = 'run' if call else 'wait'
                if call:
                    to, speed = p.x, 92
                    if abs(p.x - c.x) < 15:
                        c.st = 'gone'
                        p.load += 1
                        self.snd('board')
                        if p.load == self.ch['seats']:
                            self.say('Cabin full. Fly them to a pad.', 3.5)
                        else:
                            self.tip('load', 'Bring them to a pad with the red cross tent.', 4.5)
                        continue
            dx = to - c.x
            c.moving = abs(dx) > 4
            if c.moving:
                nx = c.x + sign(dx) * min(abs(dx), speed * dt)
                if abs(w.at(nx) - c.y) < 14:
                    c.x, c.y = nx, w.at(nx)
                else:
                    c.moving = False
            elif c.st == 'home':
                c.st = 'gone'
        self.civs = [c for c in self.civs if c.st != 'gone']

    def update_goal(self, dt):
        if self.over:
            self.over_t += dt
            return
        quota, B = self.L['quota'], self.L['boss']
        held = sum(k.n for k in self.camps if not k.open) + sum(c.st != 'home' for c in self.civs)
        if self.saved + self.p.load + held < quota:
            self.finish(False, 'Too many hostages were lost.')
            return
        if self.saved >= quota and not self.boss:
            x = sum(B['arena']) / 2 if 'arena' in B else min(self.width - 150, self.p.x + 1050)
            b = self.boss = self.spawn('boss', x, 120 if B['kind'] in ('kestrel', 'behemoth') else None)
            b.art, b.hp, b.cool = B['kind'], B['hp'], 2.5
            self.say(f"Quota met. {B['name']} incoming: destroy it to win.", 6)
            self.snd('alarm')
        if self.boss and self.boss.hp <= 0:
            self.finish(True, f"The {B['name']} is down.")

    def finish(self, won, why):
        if self.over:
            return
        self.over, self.over_t = Obj(won=won, why=why), 0
        if won:
            self.score += round(self.p.hull) * 10 + self.lives * 1000 + (5000 if self.saved == self.total else 0)
        self.snd('win' if won else 'lose')

    # ---- effects -----------------------------------------------------------------------------
    def add(self, k, x, y, vx, vy, r, t, col=None):
        if len(self.parts) < 380:
            self.parts.append(Obj(k=k, x=x, y=y, vx=vx, vy=vy, r=r, t=t, T=t, col=col))

    def puff(self, x, y, col, r, t):
        self.add('smoke', x, y, rnd(-14, 14) + self.wind * .1, rnd(-34, -8), r, t * rnd(.7, 1.2), col)

    def sparks(self, x, y, n):
        for _ in range(n):
            self.add('spark', x, y, rnd(-190, 190), rnd(-220, 40), 2, rnd(.12, .35))

    def splash(self, x, n):
        for _ in range(n):
            self.add('drop', x, WATER, rnd(-60, 60), rnd(-190, -50), 3, rnd(.4, .8))

    def text(self, x, y, s):
        self.add('text', x, y, 0, -34, 0, 1.1, s)

    def boom(self, x, y, r, soft=False):
        if self.w.wet(x) and y > WATER - 16:
            self.splash(x, 14)
        for _ in range(int(4 + r / 10)):
            a, v = rnd(0, 6.28), rnd(0, r * 1.5)
            self.add('fire', x, y, cos(a) * v, sin(a) * v - 16, rnd(.22, .42) * r, rnd(.25, .6))
        for _ in range(int(2 + r / 20)):
            self.puff(x + rnd(-r, r) * .4, y + rnd(-r, r) * .3, 'dark', r * rnd(.18, .34), 1.2)
        for _ in range(0 if soft else int(r / 12)):
            self.add('chunk', x, y, rnd(-220, 220), rnd(-320, -60), 4, rnd(.6, 1.2))
        near = abs(x - self.p.x)
        if near < 800:
            self.snd('flak' if soft else 'boom' if r < 60 else 'bigboom')
            if not soft:
                self.shake = min(14, max(self.shake, r * .11 * (1 - near / 900)))

    def update_parts(self, dt):
        for q in self.parts:
            q.t -= dt
            q.x += q.vx * dt
            q.y += q.vy * dt
            if q.k in ('spark', 'drop', 'chunk'):
                q.vy += 520 * dt
        self.parts = [q for q in self.parts if q.t > 0]
