"""Headless checks:  python check.py [rules|trials|fuzz|balance] [matches per pairing]"""
import random
import sys
from collections import Counter
from multiprocessing import Pool

from collide.cpu import Cpu, Performer
from collide.fight import APART, NONE, WALL, Fight, inp, progress
from collide.modes import STORY, TRIALS
from collide.roster import ORDER, ROSTER
from collide.styles import BUDGET, MOVELIST, STRINGS

KINDS = Counter()


def sane(g):
    a, b = g.f
    assert abs(a.x - b.x) <= APART + 14 and len(g.shots) < 60
    for f in g.f:
        assert abs(f.x) <= WALL and f.y <= 0 and f.y > -260 and 0 <= f.hp <= f.maxhp and 0 <= f.meter <= 300, vars(f)


def match(a, b, seed, la=.6, lb=.6):
    g, ca, cb, n, most, why = Fight(a, b, seed), Cpu(la, seed), Cpu(lb, seed + 999), 0, 0, []
    used = Counter()
    while not g.champion:
        was = [f.move for f in g.f]
        g.step(ca(g, g.f[0]), cb(g, g.f[1]))
        for f, w in zip(g.f, was):
            if f.move and f.move is not w:
                used[f.form, f.key] += 1
            most = max(most, f.combo_dmg if f.combo else 0)
        g.events.clear()
        sane(g)
        n += 1
        if g.phase == 'next':
            why.append(g.why)
            g.next_round()
        assert n < 60 * 60 * 12, 'match never ends'
    return a, b, g.champion.side, n, most, why + [g.why], used


def balance(n):
    jobs = [(a, b, s) for i, a in enumerate(ORDER) for b in ORDER[i + 1:] for s in range(n)]
    with Pool(6) as p:
        out = p.starmap(match, jobs, chunksize=4)
    win, used, why = Counter(), Counter(), Counter()
    for a, b, side, _, _, w, u in out:
        win[(a, b) if side == 0 else (b, a)] += 1
        used += u
        why.update(w)
    print('       ' + ' '.join(f'{b:>6}' for b in ORDER) + '   total %')
    for a in ORDER:
        print(f'{a:>6} ' + ' '.join('     -' if a == b else f'{win[a, b] * 100 // n:6}' for b in ORDER) + f'{sum(win[a, b] for b in ORDER) * 100 / n / (len(ORDER) - 1):9.0f}')
    print('average round', round(sum(o[3] / len(o[5]) for o in out) / len(out) / 60, 1), 's; biggest combo', round(max(o[4] for o in out)), dict(why))
    for c in ROSTER:
        print(c, 'never used:', [k for k in ROSTER[c].moves if not used[c, k] and k != 'riposte'])
    with Pool(6) as p:
        o = p.starmap(match, [(a, a, s, .15, .9) for a in ORDER for s in range(4)])
    print('hard beats easy', sum(x[2] for x in o), 'of', len(o))


def run(g, frames, a=NONE, b=NONE):
    for _ in range(frames):
        g.step(a, b)


def ready(a, b, gap=50):
    g = Fight(a, b)
    run(g, 112)
    g.f[0].x, g.f[1].x = -gap / 2, gap / 2
    return g


def rules():
    ok = lambda c, s: print('  ok  ' if c else '  FAIL', s) or c
    res = []
    for c in ROSTER:
        for key, i in {'5l': inp(keys='l'), '2l': inp(0, 1, 'l'), '5h': inp(keys='h'), '2h': inp(0, 1, 'h')}.items():
            g = ready(c, 'ren')
            run(g, 1, i); run(g, 40, inp(0, i.y))
            res.append(ok(g.f[1].hp < g.f[1].maxhp, f'{c} {key} hits a standing target'))
            low = ROSTER[c].moves[key].guard == 'low'
            for down in (0, 1):
                g = ready(c, 'ren')
                run(g, 1, i, inp(1, down)); run(g, 40, inp(0, i.y), inp(1, down))
                if g.f[1].x > 75 and g.f[1].hp == g.f[1].maxhp and not low: continue
                hit = g.f[1].maxhp - g.f[1].hp > 20
                res.append(ok(hit == (low and not down), f'{c} {key} against {"low" if down else "high"} guard'))
        for key, i, gap in (('5s', inp(keys='s'), 110), ('6s', inp(1, 0, 's'), 70), ('2s', inp(0, 1, 's'), 44), ('5u', inp(keys='u'), 100), ('t', inp(keys='t'), 34)):
            if (c, key) == ('ren', '2s'): continue
            g = ready(c, 'ace', gap)
            g.f[0].meter = 100
            hp = g.f[1].hp
            run(g, 1, i); run(g, 230)
            res.append(ok(g.f[1].hp < hp, f'{c} {key} connects, {hp - g.f[1].hp:.0f} damage'))
        g = ready(c, 'ace', 125 if c == 'kage' else 110 if c in ('zuri', 'oyuki') else 95)
        run(g, 5, inp(1, -1)); hp = g.f[1].hp
        while g.f[0].vy < 0.5: run(g, 1)
        run(g, 1, inp(keys='h')); run(g, 40)
        res.append(ok(g.f[1].hp < hp, f'{c} jump-in connects'))
    g = ready('ace', 'ren', 40)
    run(g, 1, NONE, inp(0, 1, 's')); run(g, 5); run(g, 1, inp(keys='l')); run(g, 60)
    res.append(ok(g.f[0].hp < g.f[0].maxhp and g.f[1].hp == g.f[1].maxhp, 'Still Water turns a jab into a riposte'))
    g = ready('ace', 'tetsu', 60)
    run(g, 1, NONE, inp(-1, 0, 's')); run(g, 4); run(g, 1, inp(keys='l')); run(g, 40)
    res.append(ok(g.f[0].hp < g.f[0].maxhp - 80 and g.f[1].hp < g.f[1].maxhp, 'Bull Rush walks through one jab'))
    g = ready('ace', 'ren', 34)
    run(g, 1, inp(keys='t')); run(g, 8); run(g, 1, NONE, inp(keys='t')); run(g, 40)
    res.append(ok(g.f[1].hp == g.f[1].maxhp, 'a throw can be escaped'))
    g = ready('ace', 'ace', 220)
    run(g, 1, inp(keys='s'), inp(keys='s')); run(g, 70)
    res.append(ok(all(f.hp == f.maxhp for f in g.f) and not g.shots, 'projectiles cancel each other'))
    for seq, name in (((inp(0, 1), inp(1, 1), inp(1)), '5s'), ((inp(1), inp(0, 1), inp(1, 1)), '6s'), ((inp(0, 1), inp(-1, 1), inp(-1)), '2s')):
        g = ready('oyuki', 'ace', 200)
        for i in seq: run(g, 3, i)
        run(g, 1, inp(seq[-1].x, seq[-1].y, 'l'))
        res.append(ok(g.f[0].move and g.f[0].key == name and g.f[0].power > 1, f'the {name} motion works'))
    g = ready('ren', 'ace', 60)
    g.f[1].hp = 20
    run(g, 1, inp(keys='h')); run(g, 400)
    res.append(ok(g.phase == 'next' and g.f[0].wins == 1, 'a knockout ends the round'))
    runs = {}
    for c, ss in MOVELIST.items():
        res.append(ok(sum(ROSTER[c].points) == BUDGET, f'{c} spends exactly {BUDGET} points'))
        for title, keys in ss:
            seq = tuple(getattr(ROSTER[c].moves[k], 'button', k) for k in keys)
            res.append(ok(seq not in runs, f'{c} {title}: nobody else has {" ".join(seq)}'))
            runs[seq] = c
    print('rules:', 'ok' if all(res) else f'{res.count(False)} FAILED', len(res))


def perform(cid, gap, steps):
    """Let the demonstrator play a trial. Returns how many steps landed as one combo."""
    g = Fight(cid, 'ace' if cid != 'ace' else 'ren', training=True)
    run(g, 111)
    a, b = g.f
    a.x, b.x, a.meter = -gap / 2, gap / 2, 300
    p, best, starts, was, want = Performer(steps, gap), 0, Counter(), (None, 0), Counter(k for k, _ in steps)
    for _ in range(700):
        g.step(p(g, a), NONE)
        now = (a.key if a.move else None, a.mt)
        if now[0] and (now[0] != was[0] or now[1] < was[1]):
            starts[now[0]] += 1
        was = now
        best = max(best, progress(a.log, [k for k, _ in steps]))
    if best == len(steps) and any(starts[k] < n for k, n in want.items()):
        return best - 1                                      # one move with two hits is not two steps
    return best


def trials():
    bad = [(c, name, perform(c, gap, steps), len(steps)) for c in TRIALS for name, gap, steps in TRIALS[c] if perform(c, gap, steps) < len(steps)]
    seen = set()
    for c in TRIALS:
        assert len(TRIALS[c]) == 15, c
        for i, (name, gap, steps) in enumerate(TRIALS[c]):
            keys = c, *(k for k, _ in steps)
            if keys in seen:
                bad.append((c, name, 'twice'))
            seen.add(keys)
            late = (0, 2, 1)[i // 5]                         # every press this many frames late must still work
            if late and perform(c, gap, [(k, w + late * (n > 0)) for n, (k, w) in enumerate(steps)]) < len(steps):
                bad.append((c, name, 'too strict'))
    print('trials:', 'ok' if not bad else bad, sum(map(len, TRIALS.values())))
    assert not bad
    g = Fight('ren', 'ace')
    g.f[0].twin = True
    run(g, 112); run(g, 1, inp(0, 1, 't')); run(g, 2)
    assert g.f[0].form == 'kage' and g.f[0].maxhp == ROSTER['ren'].hp
    g = Fight('ace', 'ren', need=1, clock=5, survive=True, hp=(.5, 1))
    run(g, 112 + 5 * 60 + 270)
    assert g.champion is g.f[0] and g.why == 'SURVIVED'
    print('twin and survive: ok;', len(STORY), 'chapters')


def mash(seed):
    r = random.Random(seed)
    g, held = Fight(r.choice(ORDER), r.choice(ORDER), seed, training=seed % 4 == 0), [NONE, NONE]
    g.f[0].twin = g.f[0].cid == 'ren'
    for n in range(12000):
        for i in (0, 1):
            if r.random() < .22:
                held[i] = inp(r.choice((-1, 0, 1)), r.choice((-1, 0, 0, 1)), r.choice(('', '', 'l', 'h', 's', 'u', 't', 'lh')))
        g.step(*held)
        g.events.clear()
        sane(g)
        if g.phase == 'next' or g.phase == 'over':
            g.next_round()
    return 1


def fuzz():
    with Pool(6) as p:
        print('fuzz: ok,', sum(p.map(mash, range(48))) * 200 // 60, 'minutes of random play')


if __name__ == '__main__':
    what, n = (sys.argv + ['', ''])[1:3]
    for name, fn in (('rules', rules), ('trials', trials), ('fuzz', fuzz), ('balance', lambda: balance(int(n or 20)))):
        if what in ('', name):
            fn()
