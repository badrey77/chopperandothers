"""Plays every level with bots, no window: one never leaves the ninja, one never leaves the samurai.
Run:  python check.py [ninja|samurai|rules|fuzz] [level 1-4] [seed] [-v]"""
import random
import sys

from twin.game import BIG, BOSS, NINJA, SAMURAI, Game, blank
from twin.level import LEVELS, T

DT = 1 / 60


class Bot:
    def __init__(self, mode, seed, index=0, verbose=False):
        self.g, self.mode, self.v = Game(mode, seed, index), mode, verbose
        self.last = blank()
        self.react = {}

    def step(self, **kw):
        g, i = self.g, blank()
        for k, v in kw.items():
            setattr(i, k, v)
        i.jump_held, i.defend_held = kw.get('jump_held', kw.get('jump', False)), kw.get('defend_held', kw.get('defend', False))
        g.update(DT, i)
        if g.over == 'lost':
            if g.stats.deaths >= 12:
                raise SystemExit(f'{self.name()} stuck at tile {g.p.x / T:.1f}, solved {g.solved}')
            g.respawn()

    def name(self):
        return 'ninja' if self.mode == NINJA else 'samurai'

    def run(self, limit=240):
        g = self.g
        n = 0
        while g.over != 'won':
            self.play(n)
            n += 1
            if n % 600 == 0 and self.v:
                print(f'  {g.t:.0f}s tile {g.p.x / T:.1f},{g.p.y / T:.1f} hp {g.p.hp} {g.solved}', [(e.kind, e.hp, e.state) for e in g.foes if abs(e.x - g.p.x) < 300])
            if n * DT > limit:
                raise SystemExit(f'{self.name()} timed out at tile {g.p.x / T:.1f},{g.p.y / T:.1f} hang={g.p.hang} hp={g.p.hp} solved={g.solved}')
        assert g.p.mode == self.mode and g.stats.swaps == 0
        return g

    def play(self, n):
        if self.mode == SAMURAI:
            self.samurai(n)
        elif self.g.fight:
            (self.assassin, self.climber, self.whisper, self.assassin)[self.g.index](n)
        else:
            (self.ninja, self.ninja2, self.ninja3, self.ninja4)[self.g.index](n)

    # ---- samurai: straight ahead, parry, cut
    def samurai(self, n):
        g, p = self.g, self.g.p
        tx = p.x / T
        near = sorted((e for e in g.foes if abs(e.x - p.x) < 330 and abs(e.y - p.y) < 40 and not e.passive and not e.asleep), key=lambda e: abs(e.x - p.x))
        for s in g.shots:
            if not s.mine and abs(s.x - p.x) < 40 and (p.x - s.x) * s.vx > 0:
                return self.step(x=.01 if s.x > p.x else -.01, defend=not p.guard, defend_held=True)
        cut = next((q for q in g.posts if q.hp > 0 and abs(q.x - p.x) < 60 and abs(q.y - p.y) < 60), None)
        if cut and g.index:                            # ropes and bells before people
            return self.step(x=.01 if cut.x > p.x else -.01, attack=p.cd <= 0)
        if p.y > 13 * T and any(g.tile(int(tx) + k, 12) == 'B' for k in (1, 2)) and p.ground:
            return self.step(x=1 if g.tile(int(tx) + 1, 12) != 'B' else .01, attack=p.cd <= 0)
        if near and not (g.index == 0 and 35 < tx < 41.5) and not any(a - 1.5 < tx < b + .2 for a, b in g.L.fires):
            e = near[0]
            side, d = (1 if e.x > p.x else -1), abs(e.x - p.x)
            if e.kind in BIG and e.move == 'slam' and e.state in ('wind', 'strike'):
                return self.step(x=-side, tech=e.state == 'strike' and e.t < .12)
            hot = e.state == 'strike' or e.state == 'wind' and e.t < .07
            if hot and e.kind != 'archer' and d < 330:
                return self.step(x=side * .01, defend=not p.guard, defend_held=True)
            if e.kind == 'shield' and d < 120 and e.state == 'idle':
                return self.step(x=side, tech=n % 5 == 0)
            if d > (52 if e.kind not in BIG or e.state in ('stagger', 'recover') else 80):
                return self.step(x=side)
            if e.kind == 'shield' and e.state not in ('stagger', 'recover', 'wind'):
                return self.step(x=side, tech=n % 5 == 0)
            open_ = e.kind not in BIG or e.form == 'shade' or e.state in ('stagger', 'recover')
            return self.step(x=side * .01, attack=open_ and p.cd <= 0)
        if g.index == 0 and 156 < tx < 160 and g.tile(160, 12) == 'K':
            post = next(q for q in g.posts if q.hp > 0)
            if post.x - p.x > 45:
                return self.step(x=1)
            if post.x - p.x < -8:
                return self.step(x=-1)
            return self.step(x=.01, attack=p.cd <= 0)
        if g.index:
            fire = any(a - .8 < tx < a for a, b in g.L.fires)
            wall = g.solid(p.x + 20, p.y - 10) and not g.solid(p.x + 20, p.y - 100)
            gap = p.y <= 14 * T and not g.solid(p.x + 26, p.y + 5) and not g.solid(p.x + 26, p.y + 40)
            hop = g.index == 1 and (52.3 < tx < 53.5 or 55 < tx < 56 and p.y > 11 * T)
            if g.fight:                                # she is out of reach: stand and guard
                boss = next((e for e in g.foes if e.kind in BOSS), None)
                return self.step(x=.01 if boss and boss.x > p.x else -.01)
            return self.step(x=1, jump=p.ground and (wall or gap or hop) and not (g.index == 3 and tx > 62), jump_held=True, tech=fire and p.ground)
        hop = p.ground and (35.3 < tx < 36 or 92.3 < tx < 93 or 128.4 < tx < 129 or p.y > 14.5 * T)
        self.step(x=1, jump=hop, jump_held=True, tech=35 < tx < 41 and not p.ground and p.vy > 0)

    # ---- ninja: roofs, timber, shadows
    def ninja(self, n):
        g, p = self.g, self.g.p
        tx, ty = p.x / T, p.y / T
        tap = n % 14 == 0
        up = dict(jump=tap, jump_held=True)
        if tx < 56:
            near = [e for e in g.foes if 0 < e.x - p.x < 190 and abs(e.y - p.y) < 40]
            if near and p.ground:
                e = near[0]
                if e.x - p.x < 40:
                    return self.step(x=.01, attack=p.cd <= 0)
                if e.alert > 0:
                    return self.step(x=.01, attack=p.cd <= 0)
                return self.step(x=1 if e.face > 0 else 0, attack=e.face < 0 and p.cd <= 0)
            if tx > 12 and tx < 15.2 and ty > 8.5:
                return self.step(x=1, y=-1, **({} if p.cling else up))
            return self.step(x=1, jump=(35.2 < tx < 36 and p.ground) or (36 < tx < 41 and p.vy > 100 and p.jumps > 0), jump_held=True)
        if tx < 68 and ty > 4.2:                       # awning, hook, roof
            if ty > 10.2:
                return self.step(x=1 if tx < 59 else -1 if tx > 61 else 0, **(up if p.ground or p.vy > 60 else dict(jump_held=True)))
            if tx < 61.5 and p.ground:
                return self.step(x=1)
            return self.step(x=1, y=-1, tech=ty > 6 and g.ring() is not None and not p.zip, jump=p.cling == 0 and p.vy > 0 and tap, jump_held=True)
        if tx < 92.6:
            foe = [e for e in g.foes if 0 < e.x - p.x < 44 and abs(e.y - p.y) < 40]
            if foe:
                return self.step(x=.01, attack=p.cd <= 0)
            return self.step(x=1)
        if tx < 96:                                    # down to the ledge, up to the timber
            if p.hang:
                return self.step(x=1)
            if ty < 16.5:
                return self.step(x=1 if tx < 94.5 else -1 if tx > 95.2 else 0)
            return self.step(x=1, jump=tx > 95.75 and p.ground, jump_held=True)
        if tx < 129:
            if p.hang:
                return self.step(x=1)
            return self.step(x=1, jump=p.ground, jump_held=True)
        if tx < 156 and not p.key and ty > 10:
            return self.step(x=1, jump=p.ground and p.y > 14.5 * T, jump_held=True)
        if not p.key:                                  # up the shaft, through the crawlspace
            if ty > 7.05:
                if p.cling:
                    return self.step(x=1, y=-1)
                return self.step(x=1, y=-1, jump=p.ground, jump_held=True)
            if tx > 155.9:
                if p.cling:
                    return self.step(x=1, y=-1) if ty > 5.5 else self.step(x=1, jump=True)
                return self.step(x=-1, jump=p.vy > 80 and p.jumps > 0, jump_held=True)
            return self.step(x=-1, y=1 if tx < 155 else 0)
        if tx < 160 and g.tile(160, 12) == 'K':
            return self.step(x=1, y=1 if 151.8 < tx < 154.5 and ty < 7.2 else 0)
        if tx < 189:                                   # along the ceiling, over their heads
            if tx < 163 or p.hang or tx > 182:
                return self.step(x=1)
            return self.step(x=1, **(up if p.ground or p.vy > 0 else dict(jump_held=True)))
        self.assassin(n)

    def sneak(self, n, x=1):
        """Run on, vaulting anyone in the way."""
        g, p = self.g, self.g.p
        block = any(0 < e.x - p.x < 75 and abs(e.y - p.y) < 40 for e in g.foes)
        wall = g.solid(p.x + 14, p.y - 6) and p.ground
        return self.step(x=x, jump=p.ground and (block or wall) or (p.vy > 60 and p.jumps > 0 and block), jump_held=True)

    def ninja2(self, n):
        g, p = self.g, self.g.p
        tx = p.x / T
        if 24.5 < tx < 45:                             # mast to mast
            ring = g.ring()
            ahead = ring and ring[0] > p.x + 30
            return self.step(x=1, jump=p.ground and tx > 25.3 or not ahead and p.vy > 200 and p.jumps > 0, jump_held=True, tech=bool(ahead) and not p.zip and (tx > 25) and p.vy > -200)
        if 52 < tx < 85.5:                             # under the deck
            return self.step(x=1, y=1)
        if 96 < tx < 118 and not p.key:
            e = next(e for e in g.foes if e.key)
            if tx < 97.5 or p.hang:
                if p.hang and e.face > 0 and 40 < e.x - p.x < 75:
                    return self.step(y=1)
                return self.step(x=1 if e.x - p.x > 60 else -1 if e.x - p.x < 35 else 0) if p.hang else self.step(x=1, jump=p.ground, jump_held=True)
            if e.x > p.x and e.x - p.x < 120:
                return self.step(x=1)
            return self.step(x=1 if e.x > p.x else -1, jump=p.ground, jump_held=True)
        if 96 < tx < 118 and g.tile(118, 12) == 'K':   # back to the ceiling and over the rest
            return self.step(x=1, y=1 if p.hang and tx > 116.8 else 0, jump=not p.hang and p.ground and tx < 116.5, jump_held=True)
        self.sneak(n)

    def climber(self, n):
        """Oyuki: put out the lights under her, come up behind."""
        g, p = self.g, self.g.p
        e = next((e for e in g.foes if e.kind in BOSS), None)
        if not e:
            return self.step()
        d, side = abs(e.x - p.x), 1 if e.x > p.x else -1
        if abs(e.y - p.y) < 30 and d < 48:
            return self.step(x=side, attack=p.cd <= 0 and p.face == side)
        lit = sorted((l for l in g.lamps if l.lit and l.x > g.L.arena.x0 * T), key=lambda l: abs(l.x - p.x))
        if e.state in ('wind', 'recover') and not p.hidden and any(abs(s.x - p.x) < 130 for s in g.shots if not s.mine):
            return self.step(x=side, jump=p.ground, jump_held=True)
        if lit:
            l = lit[0]
            s = 1 if l.x > p.x else -1
            return self.step(x=s * (1 if p.face != s or abs(l.x - p.x) > 200 else .01), y=-1, attack=p.cd <= 0 and p.face == s)
        if d > 26 and p.ground and p.y > 13 * T:
            return self.step(x=side)
        return self.step(x=side if d > 30 else 0, jump=p.ground or (p.vy > -60 and p.jumps > 0), jump_held=True)

    def ninja3(self, n):
        g, p = self.g, self.g.p
        tx, ty = p.x / T, p.y / T
        if 54.5 < tx < 84.2:
            return self.step(x=1 if ty > 15.5 or tx < 55.6 else 0, y=1 if ty > 15.5 else 0)
        if 84 < tx < 86 and ty > 14.5:
            return self.step(x=1, jump=p.ground, jump_held=True)
        if 98 < tx < 110.3 and ty > 5.2 and tx < 100:  # up the wall, along the roof
            return self.step(x=1, y=-1, jump=p.ground, jump_held=True)
        if 107 < tx < 116 and 5 < ty < 14:
            return self.step(x=0 if tx > 110.4 and ty < 9 else 1)
        if tx > 125 and ty > 13:
            return self.step(x=1, y=0 if tx < 131 else 1)
        self.sneak(n)

    def whisper(self, n):
        """The abbot: never louder than a crawl; throw something, then come up behind."""
        g, p = self.g, self.g.p
        e = next((e for e in g.foes if e.kind in BOSS), None)
        if not e:
            return self.step()
        d, side = abs(e.x - p.x), 1 if e.x > p.x else -1
        behind = (p.x - e.x) * e.face < 0
        if behind and e.lost > .25 and d < 48 and e.state in ('idle', 'recover'):
            return self.step(x=side, y=1, attack=p.cd <= 0 and p.face == side)
        if e.state in ('wind', 'strike') and d < 200 or not e.lost and d < 160:
            away = -side
            if p.x < (g.L.arena.x0 + 3) * T and away < 0 or p.x > (g.L.arena.x1 - 3) * T and away > 0:
                away = side
            return self.step(x=away, jump=p.ground and d < 130 or p.vy > 0 and p.jumps > 0 and d < 90, jump_held=True)
        if behind and e.lost > .25:
            return self.step(x=side, y=1)
        room = (g.L.arena.x1 * T - e.x) if side > 0 else e.x - g.L.arena.x0 * T
        if 80 < d < 250 and room > 90 and p.cd <= 0 and n % 40 < 3:  # over his head: he turns round
            return self.step(x=side * .01, y=-1, attack=p.face == side)
        if d < 110:
            return self.step(x=-side, y=1)
        return self.step(x=side if d > 250 else 0, y=1)

    def ninja4(self, n):
        g, p = self.g, self.g.p
        tx, ty = p.x / T, p.y / T
        if 15.5 < tx < 18.2:
            return self.step(x=1, y=-1, jump=p.ground, jump_held=True)
        if 25 < tx < 62:
            if tx < 28 and not p.hang:
                if ty < 16.5:
                    return self.step(x=1 if tx < 26.5 else -1 if tx > 27.2 else 0)
                return self.step(x=1, jump=tx > 27.7 and p.ground, jump_held=True)
            if p.cling:
                return self.step(x=1, y=-1)
            if p.hang:
                ring = tx < 40 and g.ring()
                return self.step(x=1, tech=bool(ring) and ring[0] > p.x)
            return self.step(x=1, jump=p.ground or p.vy > 150 and p.jumps > 0, jump_held=True)
        if 68 < tx < 99:
            return self.step(x=1) if p.hang or tx > 97.6 else self.step(x=1, jump=p.ground, jump_held=True)
        if 107 < tx < 129.5 and not (tx > 128.9 and ty > 8):
            if ty > 8.2:
                return self.step(x=1 if tx < 109.5 else 0, tech=g.ring() is not None and not p.zip and tx > 107.5)
            return self.step(x=1, y=1 if tx > 126 else 0)
        self.sneak(n)

    def assassin(self, n):
        """Hall: put out the lights, wait in the dark for his back."""
        g, p = self.g, self.g.p
        e = next((e for e in g.foes if e.kind in BOSS), None)
        if e is None:
            return self.step()
        d, side = abs(e.x - p.x), 1 if e.x > p.x else -1
        if e.form == 'shade' and d < 48 and abs(e.y - p.y) < 40 and e.state in ('idle', 'recover'):
            return self.step(x=side, attack=p.cd <= 0 and p.face == side)
        if g.unaware(e) and d < 45:
            return self.step(x=side, attack=p.cd <= 0 and p.face == side)
        if e.lost > .25 and g.unaware(e) and d < 420 and e.state in ('idle', 'recover'):
            return self.step(x=side)
        away = -side
        if (p.x < (g.L.arena.x0 + 3) * T and away < 0) or (p.x > (g.L.arena.x1 - 3) * T and away > 0):
            away = side
        if d < 230 and not e.lost:                     # get clear: smoke, else leap over him
            leap = away == side and d < 130
            return self.step(x=away, defend=p.smokes > 0 and d < 150, jump=(p.ground and (leap or e.state == 'strike')) or (p.vy > 0 and p.jumps > 0 and leap), jump_held=True)
        lit = sorted((l for l in g.lamps if l.lit and l.x > g.L.arena.x0 * T), key=lambda l: abs(l.x - p.x))
        if lit and (not e.lost or d > 200) and not (p.hidden and e.lost > 1 and len(lit) < 2):
            l = lit[0]
            s = 1 if l.x > p.x else -1
            return self.step(x=s * (1 if p.face != s or abs(l.x - p.x) > 260 else .01), y=-1, attack=p.cd <= 0 and p.face == s)
        if not p.hidden:
            dark = [l for l in g.lamps if not l.lit and l.x > g.L.arena.x0 * T]
            if dark:
                l = max(dark, key=lambda l: abs(l.x - e.x))
                return self.step(x=1 if l.x > p.x else -1)
        return self.step(x=away if d < 90 else 0)


def rules():
    """Changing spirit, and the promises each class makes."""
    def at(mode, tx, row=14, index=0):
        g = Game(mode, 1, index)
        g.p.x, g.p.y, g.p.inv = tx * T, row * T, 0
        return g

    def go(g, frames, **kw):
        for _ in range(frames):
            i = blank()
            i.__dict__.update(kw)
            g.update(DT, i)
            kw = {k: v for k, v in kw.items() if k in ('x', 'y', 'jump_held', 'defend_held')}
    g = at(SAMURAI, 5); go(g, 2, swap=True)
    assert g.p.mode == NINJA; go(g, 2, swap=True); assert g.p.mode == NINJA, 'cooldown'
    go(g, 160); go(g, 1, swap=True); assert g.p.mode == SAMURAI
    g = at(NINJA, 153.5, 7); g.p.crouch = True; go(g, 1, swap=True, y=1)
    assert g.p.mode == NINJA, 'no room for armour in the crawlspace'
    g = at(SAMURAI, 153.5 + 3, 14); go(g, 200, x=-1); assert g.p.key is False
    g = at(SAMURAI, 57); go(g, 5); assert g.duel
    go(g, 1, swap=True); assert not g.duel and g.shame, 'turning ninja in a duel is dishonour'
    assert any(e.alert > 0 for e in g.foes if e.group == 'gate')
    for mode, left in ((NINJA, 3), (SAMURAI, 5)):
        g = at(mode, 5); g.hit(0, 1); assert g.p.hp == left, (mode, g.p.hp)
    g = at(SAMURAI, 5); g.p.guard, g.p.guard_t, g.p.face = True, 0, 1
    assert g.hit(200, 1) == 'parry' and g.p.hp == 6
    for tx, way in ((94.8, -1), (130.2, 1)):            # nobody gets stuck under the bridge
        g = at(SAMURAI, tx, 17)
        for n in range(400):
            i = blank(); i.x, i.jump, i.jump_held = way, g.p.ground and n % 5 == 0, True
            g.update(DT, i)
        assert g.p.y <= 14 * T and g.p.hp > 0, (tx, g.p.x / T, g.p.y / T)
    def crowdless(mode, tx, index):
        g = at(mode, tx, index=index); g.foes, g.shrine = [e for e in g.foes if e.kind in BOSS], 9
        return g
    ends = {}
    for mode in (NINJA, SAMURAI):
        g = crowdless(mode, 23, 2); go(g, 50, x=1); ends[mode] = g.p.y
    assert ends[NINJA] == 14 * T < ends[SAMURAI], 'ice holds only the ninja'
    for mode in (NINJA, SAMURAI):
        g = crowdless(mode, 60, 2); go(g, 60, x=1); ends[mode] = g.p.x
    assert ends[NINJA] < 60 * T < ends[SAMURAI], 'wind stops only the ninja'
    for mode, hp in ((NINJA, 3), (SAMURAI, 5)):
        g = crowdless(mode, 73, 3); go(g, 2); assert g.p.hp == hp, 'fire'
    g = crowdless(SAMURAI, 71.4, 3); go(g, 16, x=1, tech=True); assert g.p.hp == 6 and g.p.x > 75 * T, 'a dash clears fire'
    g = at(SAMURAI, 17.6, index=1); e = next(e for e in g.foes if e.kind == 'shield'); e.x = 18.8 * T
    g.strike(e, 2, 'blade'); assert e.hp == 4, 'shield stops the blade'
    go(g, 6, tech=True); assert e.state == 'stagger'; g.strike(e, 2, 'blade'); assert e.hp == 2
    for f in LEVELS:                                     # hints fit the 8-bit screen, and every goal has a name
        L = f()
        assert all(len(h) <= 94 for _, _, a, b in L.hints for h in (a, b) if h)
        assert L.goals[-1][0] == 'boss' and len(L.goals) == 4
    print('rules: ok')


SPOTS = [(5, 30, 53, 65, 88, 110, 140, 150, 170, 195, 205), (5, 20, 24, 48, 89, 100, 110, 121, 135, 150), (5, 15, 30, 40, 52, 60, 75, 95, 105, 118, 140, 155), (5, 13, 30, 55, 64, 70, 85, 105, 120, 132, 145, 160)]


def fuzz(runs=12):
    """Random play from every part of the level: never inside a wall, never outside the world."""
    swaps = 0
    for seed in range(runs):
        R = random.Random(seed)
        g = Game(R.choice((NINJA, SAMURAI)), seed, seed % len(LEVELS))
        i = blank()
        for n in range(60 * 60):
            if n % 600 == 0:
                g.p.x, g.p.y, g.p.zip, g.p.hang = R.choice(SPOTS[g.index]) * T, 13.9 * T, None, False
                g.p.crouch, g.p.hp = False, 6
                assert not g.blocked(g.p.x, g.p.y, *g.size())
            if n % 9 == 0:
                i.x, i.y, i.jump_held, i.defend_held = R.choice((-1, 0, 1, 1)), R.choice((-1, 0, 0, 1)), R.random() < .7, R.random() < .3
            i.jump, i.attack, i.defend, i.tech, i.swap = (R.random() < q for q in (.06, .05, .03, .03, .02))
            g.update(DT, i)
            if g.over == 'lost':
                g.respawn()
            elif g.over:
                break
            assert not g.blocked(g.p.x, g.p.y, *g.size()), (seed, n, g.p)
            assert 0 < g.p.x < g.w * T and -400 < g.p.y < 640, (seed, n, g.p.x, g.p.y)
        swaps += g.stats.swaps
    print(f'fuzz: ok, {runs} minutes of play, {swaps} changes')


WANT = [(dict(gate='over', bridge='under', keep='key'), dict(gate='duel', bridge='across', keep='cut')), (dict(span='hook', ship='hold', store='pick'), dict(span='cut', ship='deck', store='crew')),
        (dict(lake='ice', ridge='under', temple='hatch'), dict(lake='cave', ridge='storm', temple='bell')), (dict(moat='hook', fire='over', champion='loft'), dict(moat='cut', fire='through', champion='duel'))]


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '-v']
    if args[:1] in (['rules'], ['fuzz']):
        sys.exit(globals()[args[0]]())
    for w in args[:1] or ['ninja', 'samurai']:
        for index in [int(args[1]) - 1] if len(args) > 1 else range(len(LEVELS)):
            g = Bot(NINJA if w == 'ninja' else SAMURAI, int(args[2]) if len(args) > 2 else 1, index, '-v' in sys.argv).run()
            s = g.stats
            print(f'{w} {g.L.id}: won in {g.t:.0f}s, {g.solved}, deaths {s.deaths}, kills {s.kills}, spotted {s.spotted}')
            assert g.solved == dict(WANT[index][w == 'samurai'], boss='shadow' if w == 'ninja' else 'blade')
