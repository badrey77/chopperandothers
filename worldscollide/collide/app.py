"""Window, input, menus and the way through a tournament."""
import json
import random
import sys
from math import cos, pi, sin
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pygame

from . import stage
from .cpu import Cpu, Performer
from .fight import NEUTRAL, NONE, Fight, inp, progress
from .icon import icon
from .combos import RANKS
from .modes import COUNT, KEYNAMES, OLD_CHAPTERS, STORY, TRIALS
from .styles import MOVELIST, QUALITIES, press_for
from .pixel import bayer, gradient, text, wrap
from .rig import FRONT, WIN, draw_pose, portrait
from .roster import ENDINGS, ORDER, QUOTES, ROSTER, info
from .sound import Sound
from .stage import MUSIC, NAMES
from .view import BLOOD, GOLD, ICE, SH, SIDE, SW, View, center, fancy

SAVE = (Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent.parent) / 'save.json'
Q = pygame
WASD, ARROWS = (Q.KSCAN_A, Q.KSCAN_D, Q.KSCAN_W, Q.KSCAN_S), (Q.KSCAN_LEFT, Q.KSCAN_RIGHT, Q.KSCAN_UP, Q.KSCAN_DOWN)   # physical keys, so ZQSD works too
LEFTH = dict(l=Q.KSCAN_F, h=Q.KSCAN_G, s=Q.KSCAN_H, u=Q.KSCAN_T, t=Q.KSCAN_R)
RIGHTH = dict(l=Q.KSCAN_J, h=Q.KSCAN_K, s=Q.KSCAN_L, u=Q.KSCAN_I, t=Q.KSCAN_U)
PAD = {0: 'l', 1: 'h', 2: 'l', 3: 's', 4: 't', 5: 'u'}
LEVELS = ('Easy', 'Normal', 'Hard')
MENU = {
    'Story': 'Fourteen chapters. Two worlds, one tear in the sky.', 'Arcade': 'Six fighters, then the thing behind it all. Score points.', 'Survival': 'One health bar against an endless line.',
    'Time attack': 'Five fighters and Glitch, one round each, on the clock.', 'Team battle': 'Three against three. The winner stays on.', 'Combo trials': 'Fifteen combos for each fighter: basic, advanced, expert.',
    'Two players': 'One keyboard, or gamepads.', 'Practice': 'No clock and endless health.', 'Watch': 'The computer against itself.', 'Level': 'Left and right to change.', 'Sound': 'M also works during a fight.', 'Quit': '',
}
ALONE = ('Arcade', 'Survival', 'Time attack', 'Combo trials', 'Team battle')          # you choose only your own side
HEAL, REST = .2, .35                                         # health back after a win: team battle, survival


def clock(frames):
    return f'{frames // 3600}:{frames // 60 % 60:02}.{frames % 60 * 100 // 60:02}'

DUMMY = ('stands', 'crouches', 'jumps', 'guards', 'fights')
KEYS1 = (('Move', 'WASD or arrows (ZQSD on AZERTY)'), ('Light', 'J'), ('Heavy', 'K'), ('Special', 'L, alone, forward or down'), ('Super', 'I, with a full bar'), ('Throw', 'U, or J and K together'), ('Guard', 'hold back; down-back for low'), ('Dash', 'tap forward or back twice'))


class App:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 2, 512)
        pygame.init()
        self.save = dict(level=1, muted=False, cleared=[], story=0, arcade=None, survival=None, times={}, trials={}, chapters=len(STORY))
        try:
            old = json.loads(SAVE.read_text())
            self.save.update(old)
            if 'chapters' not in old:                        # saved when the story had ten chapters
                self.save['story'] = OLD_CHAPTERS[min(int(self.save['story']), 9)]
        except (OSError, ValueError):
            pass
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except (pygame.error, IndexError):
            dw, dh = 1280, 720
        k = max(1, min((dw - 40) // SW, (dh - 90) // SH))
        pygame.display.set_icon(icon(64))
        self.win = pygame.display.set_mode((SW * k, SH * k), pygame.RESIZABLE)
        pygame.display.set_caption('Worlds Collide')
        self.out = pygame.Surface((SW, SH))
        self.sound = Sound()
        self.sound.muted = bool(self.save['muted'])
        self.pads = {}
        self.held, self.fresh, self.acts = set(), set(), []
        self.clock, self.t, self.running, self.paused, self.full = pygame.time.Clock(), 0, True, False, False
        self.cursor, self.pick, self.done, self.choice = 0, [0, 1], [False, False], 0
        self.rank = 0                                        # combo trials: basic, advanced or expert
        self.combos = False                                  # the page of the pause menu
        self.team, self.view, self.g, self.solved, self.demo = [], None, None, 0, None
        self.go('title')

    def go(self, name):
        self.at, self.t, self.paused = name, 0, False
        if name == 'title':
            self.tally, self.again = [0, 0], False           # matches won in this sitting (two players)
        if name in ('title', 'select'):
            self.sound.music((45, 'menu', .125))

    def store(self):
        try:
            SAVE.write_text(json.dumps(self.save))
        except OSError:
            pass

    # ---- input ----
    def events(self):
        self.fresh.clear()
        self.acts = []                                       # (player, action) pairs for menus
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.WINDOWFOCUSLOST:
                self.held.clear()
                if self.at == 'fight':
                    self.paused = True
            elif e.type == pygame.KEYDOWN:
                c = e.scancode
                self.held.add(c); self.fresh.add(c)
                if e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                    self.full = not self.full
                    pygame.display.toggle_fullscreen()
                    continue
                if e.key == pygame.K_m:
                    self.mute()
                for p, dirs, btn in ((0, WASD, LEFTH), (1, ARROWS, RIGHTH)):
                    if c in dirs:
                        self.acts.append((p, ('left', 'right', 'up', 'down')[dirs.index(c)]))
                    elif c in (btn['l'], btn['h']):
                        self.acts.append((p, 'ok'))
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self.acts.append((0, 'ok'))
                elif e.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self.acts.append((0, 'back'))
                elif e.key == pygame.K_TAB:
                    self.acts.append((0, 'tab'))
            elif e.type == pygame.KEYUP:
                self.held.discard(e.scancode)
            elif e.type == pygame.JOYDEVICEADDED:
                j = pygame.joystick.Joystick(e.device_index)
                self.pads[j.get_instance_id()] = j
            elif e.type == pygame.JOYDEVICEREMOVED:
                self.pads.pop(e.instance_id, None)
            elif e.type == pygame.JOYBUTTONDOWN:
                p = list(self.pads).index(e.instance_id) if e.instance_id in self.pads else 0
                self.acts.append((min(p, 1), {0: 'ok', 1: 'back', 7: 'back', 6: 'tab'}.get(e.button, '')))
            elif e.type == pygame.JOYHATMOTION and any(e.value):
                p = list(self.pads).index(e.instance_id) if e.instance_id in self.pads else 0
                x, y = e.value
                self.acts.append((min(p, 1), 'left' if x < 0 else 'right' if x > 0 else 'up' if y > 0 else 'down'))

    def pad(self, i):
        """Input from the i-th gamepad, or None."""
        js = list(self.pads.values())
        if i >= len(js):
            return None
        j = js[i]
        x, y = (j.get_axis(0), j.get_axis(1)) if j.get_numaxes() > 1 else (0, 0)
        if j.get_numhats():
            hx, hy = j.get_hat(0)
            x, y = hx or x, -hy or y
        keys = ''.join({PAD[b] for b in range(min(j.get_numbuttons(), 6)) if j.get_button(b)})
        return inp((x > .45) - (x < -.45), (y > .5) - (y < -.5), keys)

    def read(self, sets, pad):
        on = lambda c: c in self.held or c in self.fresh
        x = y = 0
        keys = ''
        for dirs, btn in sets:
            x += on(dirs[1]) - on(dirs[0])
            y += on(dirs[3]) - on(dirs[2])
            keys += ''.join(k for k, c in btn.items() if on(c))
        g = self.pad(pad)
        if g:
            x, y, keys = x or g.x, y or g.y, keys + ''.join(k for k in 'lhsut' if getattr(g, k))
        return inp(max(-1, min(1, x)), max(-1, min(1, y)), keys)

    def mute(self):
        self.save['muted'] = self.sound.muted = not self.sound.muted
        self.sound.playing = self.sound.playing if not self.sound.muted else None
        if self.sound.ok and self.sound.muted:
            pygame.mixer.stop()
        if not self.sound.muted:
            self.sound.music(MUSIC[self.view.place] if self.at in ('fight', 'versus', 'quote') and self.view else (45, 'menu', .125))
        self.store()

    # ---- starting fights ----
    def start(self, a, b, mode, place=None, twin=False, label='', splash=True, announce=False, **rules):
        self.mode, self.pair, self.twin = mode, (a, b), twin
        self.g = Fight(a, b, random.random(), training=mode in ('Practice', 'Combo trials'), **rules)
        self.g.f[0].twin = twin
        self.view = View(self.g, place or info(b).stage, label)
        lv = (.12, .42, .72)[self.save['level']]
        if mode in ('Arcade', 'Time attack'):
            lv = min(1, lv + self.rung * .055)
        elif mode == 'Survival':                             # starts gently, on weakened opponents
            lv = min(1, lv * .7 + self.rung * .035)
        elif mode == 'Story':
            lv = min(1, lv + self.chapter * .018)
        self.cpu = [Cpu(max(lv, .55)), Cpu(max(lv, .55) if mode == 'Watch' else lv)]
        self.dummy, self.points, self.hit = 0, 0, 0
        self.g.events.clear()
        self.sound.music(MUSIC[self.view.place])
        if announce:                                         # say who is next before anything else
            self.after = 'versus' if splash else 'fight'
            self.go('next')
            self.sound.play('pick')
            return
        self.go('versus' if splash else 'fight')
        if not splash:
            self.sound.play('round')

    def ladder(self, me):
        """Set up a run through several opponents."""
        rest = [c for c in ORDER if c not in (me, 'glitch')]
        random.shuffle(rest)
        self.rung, self.route, self.score, self.frames, self.record = 0, rest[:{'Arcade': 6, 'Time attack': 5}.get(self.mode, 9)] + ['glitch'], 0, 0, False

    def challenge(self, hp=1, meter=0, foe_hp=1, foe_meter=0, splash=True):
        """The next fight of the current run."""
        m = self.mode
        if m == 'Arcade':
            self.start(self.me, self.route[self.rung], m, announce=True)
        elif m == 'Time attack':
            self.start(self.me, self.route[self.rung], m, need=1, label=f'{self.rung + 1} of {len(self.route)}', splash=splash, announce=True)
        elif m == 'Survival':
            if self.rung >= len(self.route):
                self.route += random.sample([c for c in ORDER if c != self.route[-1]], 5)
            self.start(self.me, self.route[self.rung], m, need=1, clock=99, hp=(hp, min(1, .5 + .07 * self.rung)), meter=(meter, 0), label=f'Opponent {self.rung + 1}', splash=splash, announce=True)
        elif m == 'Team battle':
            self.start(self.mine[0], self.theirs[0], m, need=1, hp=(hp, foe_hp), meter=(meter, foe_meter), label=f'{len(self.mine)} against {len(self.theirs)}', splash=splash, announce=True)

    def begin(self):
        """Everything has been chosen."""
        self.me = ORDER[self.pick[0]]
        if self.mode in ('Practice', 'Two players', 'Watch'):
            self.start(self.me, ORDER[self.pick[1]], self.mode, announce=self.mode == 'Two players' and sum(self.tally) > 0)
        elif self.mode == 'Combo trials':
            done = self.save['trials'].get(self.me, [])
            self.trial(next((i for i in range(self.rank * 5, self.rank * 5 + 5) if i not in done), self.rank * 5))
        else:
            self.ladder(self.me)
            if self.mode == 'Team battle':
                self.mine, self.theirs = list(self.team), random.sample(ORDER, 3)
                self.foes = list(self.theirs)
            self.challenge()

    def trial(self, i):
        self.step_i, self.solved, self.demo = i % 15, 0, None
        self.rank = self.step_i // 5
        self.start(self.me, 'ace' if self.me != 'ace' else 'ren', 'Combo trials', 'void' if self.me == 'kage' else info(self.me).stage, label=f'{RANKS[self.rank]} {self.step_i % 5 + 1}', splash=False)
        self.place_trial()

    def place_trial(self):
        gap = TRIALS[self.me][self.step_i][1]
        for f, x in zip(self.g.f, (-gap / 2, gap / 2)):
            f.reset(x)
            f.meter = 300
        self.g.shots.clear()
        self.g.f[0].log.clear()
        self.best = 0

    def tell(self, i, part):
        """Show one side of a story chapter."""
        self.chapter, self.part, self.line = i, part, 0
        self.sound.music(MUSIC[STORY[i][2]])
        self.after = 'scene'
        self.go('next' if part == 0 else 'scene')

    def story_fight(self):
        a, b, place, _, rule, *_ = STORY[self.chapter]
        self.start('ren' if a == 'twin' else a, b, 'Story', place, a == 'twin', **(rule[1] if rule else {}))

    def finish_run(self, title, lines, record):
        self.report, self.record = (title, lines), record
        self.store()
        self.sound.music((45, 'menu', .125))
        self.go('results')

    # ---- one frame of each screen ----
    def frame(self):
        self.events()
        self.t += 1
        getattr(self, 'do_' + self.at)()

    def do_title(self):
        for _, a in self.acts:
            if a in ('up', 'down'):
                self.cursor = (self.cursor + (1 if a == 'down' else -1)) % len(MENU)
                self.sound.play('move')
            item = list(MENU)[self.cursor]
            if item == 'Level' and a in ('left', 'right', 'ok'):
                self.save['level'] = (self.save['level'] + (-1 if a == 'left' else 1)) % 3
                self.store(); self.sound.play('move')
            elif item == 'Sound' and a in ('left', 'right', 'ok'):
                self.mute()
            elif a == 'ok' and item == 'Quit':
                self.running = False
            elif a == 'ok':
                self.mode, self.done, self.team = item, [False, False], []
                self.sound.play('pick')
                if item == 'Story':
                    self.chapter = min(self.save['story'], len(STORY) - 1)
                self.go('chapters' if item == 'Story' else 'select')
                break

    def do_chapters(self):
        for _, a in self.acts:
            if a == 'back':
                self.sound.play('back')
                self.go('title')
            elif a in ('up', 'down'):
                self.chapter = max(0, min(self.save['story'], len(STORY) - 1, self.chapter + (1 if a == 'down' else -1)))
                self.sound.play('move')
            elif a == 'ok':
                self.sound.play('pick')
                self.tell(self.chapter, 0)
                break

    def do_scene(self):
        lines = STORY[self.chapter][5 + self.part]
        for _, a in self.acts:
            if a == 'back':
                self.line = len(lines)                       # skip the talking
            elif a == 'ok' and self.t < len(lines[self.line][1]) // 2:
                self.t = 999                                 # finish the sentence first
                return
            elif a == 'ok':
                self.line, self.t = self.line + 1, 0
                self.sound.play('move')
            if self.line >= len(lines):
                if self.part == 0:
                    self.story_fight()
                elif self.chapter + 1 < len(STORY):
                    self.tell(self.chapter + 1, 0)
                else:
                    self.finish_run('The End', ['Two worlds, back where they belong.', 'Mostly.', '', 'Every chapter stays open: play any of them again', 'from the Story menu.'], False)
                return

    def do_results(self):
        if self.t > 40 and any(a in ('ok', 'back') for _, a in self.acts):
            self.done, self.team = [False, False], []
            self.go('title' if self.mode == 'Story' else 'select')

    def do_select(self):
        duel = self.mode == 'Two players'
        for p, a in self.acts:
            if a == 'back':
                if self.team:
                    self.team.pop()
                    self.sound.play('back')
                elif any(self.done) and self.mode not in ALONE:
                    self.done = [False, False]
                    self.sound.play('back')
                else:
                    self.sound.play('back')
                    self.go('title')
                return
            if not duel:                                     # one person chooses for both sides
                p = 0 if not self.done[0] else 1
            if self.done[p]:
                continue
            if a == 'tab' and self.mode == 'Combo trials':
                self.rank = (self.rank + 1) % 3
                self.sound.play('move')
            elif a in ('left', 'right', 'up', 'down'):
                self.pick[p] = (self.pick[p] + {'left': -1, 'right': 1, 'up': -5, 'down': 5}[a]) % (len(ORDER) + 1)
                self.sound.play('move')
            elif a == 'ok':
                if self.pick[p] == len(ORDER):               # the last square: let chance decide
                    self.pick[p] = random.choice([i for i, c in enumerate(ORDER) if c not in self.team and not (self.mode == 'Combo trials' and c == 'glitch')])
                c = ORDER[self.pick[p]]
                if (self.mode == 'Combo trials' and c == 'glitch') or c in self.team:
                    self.sound.play('nope')
                    continue
                self.sound.play('pick')
                if self.mode == 'Team battle':
                    self.team.append(c)
                    if len(self.team) < 3:
                        continue
                self.done[p] = True
                if self.mode in ALONE:
                    self.done = [True, True]
                self.t = 0
                if not duel:
                    break
        if all(self.done) and self.t > 34:
            self.begin()

    def do_next(self):
        if any(a == 'back' for _, a in self.acts):
            if self.mode == 'Two players':
                self.done = [False, False]
                self.go('select')
            else:
                self.leave()
        elif self.t > 230 or (self.t > 20 and any(a == 'ok' for _, a in self.acts)):
            self.again = False
            self.go(self.after)
            if self.at == 'fight':
                self.sound.play('round')

    def do_versus(self):
        if self.t > 170 or (self.t > 30 and any(a == 'ok' for _, a in self.acts)):
            self.go('fight')
            self.sound.play('round')

    def options(self):
        """The pause menu for the current mode."""
        return ['Continue', 'Controls' if self.combos else 'Combos'] + (['Next trial', 'Previous trial', f'Level: {RANKS[self.rank]}'] if self.mode == 'Combo trials' else []) + ['Leave the fight']

    def do_fight(self):
        g = self.g
        for _, a in self.acts:
            if a == 'back':
                self.paused = not self.paused
                self.choice, self.combos = 0, False
                self.sound.play('back')
            elif a == 'tab' and self.mode == 'Practice':
                self.dummy = (self.dummy + 1) % len(DUMMY)
            elif a == 'tab' and self.mode == 'Combo trials' and not self.paused and g.phase == 'fight':
                self.place_trial()
                _, gap, steps = TRIALS[self.me][self.step_i]
                self.demo = Performer(steps, gap)
            elif self.paused and a in ('up', 'down'):
                self.choice = (self.choice + (1 if a == 'down' else -1)) % len(self.options())
                self.sound.play('move')
            elif self.paused and a == 'ok':
                what = self.options()[self.choice]
                if self.choice == 1:
                    self.combos = not self.combos
                    self.sound.play('move')
                    continue
                self.paused = False
                self.held.clear(); self.fresh.clear()
                if what == 'Leave the fight':
                    self.leave()
                elif what.startswith('Level'):
                    self.rank = (self.rank + 1) % 3
                    self.begin()
                elif what != 'Continue':
                    self.trial(self.step_i + (1 if what == 'Next trial' else -1))
                return
        if self.paused:
            return
        both = ((WASD, LEFTH), (ARROWS, RIGHTH))
        i0 = self.read(both[:1] if self.mode == 'Two players' else both, 0)
        i1 = self.read(both[1:], 1) if self.mode == 'Two players' else NONE
        if self.mode == 'Watch':
            i0 = self.cpu[0](g, g.f[0])
            if any(a == 'ok' for _, a in self.acts):
                self.go('title')
                return
        if self.mode == 'Practice':
            o, d = g.f[1], DUMMY[self.dummy]
            o.autoblock = d == 'guards'
            i1 = self.cpu[1](g, o) if d == 'fights' else inp(0, 1 if d == 'crouches' else -1 if d == 'jumps' and self.t % 70 < 5 else 0)
        elif self.mode == 'Combo trials':
            i0 = self.coach(i0)
        elif self.mode != 'Two players':
            i1 = self.cpu[1](g, g.f[1])
        if self.mode == 'Time attack' and g.phase == 'fight':
            self.frames += 1
        g.step(i0, i1)
        if self.mode == 'Arcade':
            o = g.f[1]
            if o.combo and o.combo_dmg != self.hit:
                self.score += round(max(0, o.combo_dmg - (self.hit if o.combo > 1 else 0))) * 10
            self.hit = o.combo_dmg if o.combo else 0
            if g.phase == 'ko' and g.pt == 129 and g.winner is g.f[0]:
                self.score += g.time // 60 * 100 + round(g.f[0].hp / g.f[0].maxhp * 50) * 100 + (10000 if g.why == 'PERFECT' else 0)
                self.sound.play('pick')
        self.view.tick(self.sound)
        if self.mode == 'Combo trials':
            self.view.tally[0][2] = 0                        # the step list replaces the hit counter
        if g.phase == 'next':
            g.next_round()
        elif g.phase == 'over':
            self.over()

    def leave(self):
        if self.mode == 'Survival' and self.rung:
            self.end_survival()
        elif self.mode == 'Story':
            self.go('chapters')
        else:
            self.go('title')

    def coach(self, i0):
        """Combo trials: watch the player, or play the demonstration."""
        g, me = self.g, self.g.f[0]
        name, gap, steps = TRIALS[self.me][self.step_i]
        want = [k for k, _ in steps]
        if self.solved:
            self.solved += 1
            if self.solved > 110:
                self.trial(self.step_i + 1)
            return NONE
        if self.demo:
            i0 = self.demo(g, me)
        n = progress(me.log, want) if g.f[1].combo or g.f[1].st == 'thrown' else 0
        if n > self.best and not self.demo:
            self.sound.play('step_ok')
        self.best = max(n, self.best) if g.f[1].combo else 0
        calm = g.f[1].st in NEUTRAL and me.st in NEUTRAL and g.phase == 'fight'
        if self.demo and self.demo.over and calm:
            self.demo = None
            self.place_trial()
        elif not self.demo and n == len(want):
            self.solved = 1
            done = self.save['trials'].setdefault(self.me, [])
            if self.step_i not in done:
                done.append(self.step_i)
                self.store()
            self.sound.play('win')
        return i0

    def end_survival(self):
        n, old = self.rung, self.save['survival']
        new = n > (old['n'] if old else 0)
        if new:
            self.save['survival'] = dict(n=n, who=self.me)
        self.finish_run('Survival', [f'{info(self.me).name} beat {n} opponent{"s" * (n != 1)}.', '', f'Best: {self.save["survival"]["n"]}, by {info(self.save["survival"]["who"]).name}' if self.save['survival'] else ''], new)

    def over(self):
        """Somebody won the match: what that means depends on the mode."""
        g, m = self.g, self.mode
        self.won = g.champion.side
        w = g.champion
        if m == 'Survival':
            if self.won:
                self.end_survival()
            else:
                self.rung += 1
                self.challenge(min(1, w.hp / w.maxhp + REST), w.meter, splash=False)
        elif m == 'Time attack':
            self.rung += self.won == 0                       # lose, and the same opponent is waiting
            self.again = self.won != 0
            if self.rung < len(self.route):
                self.challenge(splash=False)
                return
            old = self.save['times'].get(self.me)
            new = old is None or self.frames < old
            if new:
                self.save['times'][self.me] = self.frames
            self.finish_run('Time attack', [f'{info(self.me).name}: {clock(self.frames)}', '', f'Best with {info(self.me).name}: {clock(self.save["times"][self.me])}'], new)
        elif m == 'Team battle':
            (self.theirs if self.won == 0 else self.mine).pop(0)
            if self.mine and self.theirs:
                keep, bar = min(1, w.hp / w.maxhp + HEAL), w.meter
                lost = g.f[1 - self.won].meter
                self.challenge(*((keep, bar, 1, lost) if self.won == 0 else (1, lost, keep, bar)), splash=False)
            else:
                left = self.mine or self.theirs
                self.finish_run('Your team wins' if self.won == 0 else 'Your team is out', ['Still standing: ' + ', '.join(info(c).name for c in left) + '.'], False)
        elif m == 'Story' and self.won == 0:
            self.save['story'] = max(self.save['story'], min(self.chapter + 1, len(STORY) - 1))
            self.store()
            self.tell(self.chapter, 1)
        else:
            if m == 'Two players':
                self.tally[self.won] += 1
            self.sound.music(None)
            self.sound.play('win' if self.won == 0 or m not in ('Arcade', 'Story') else 'lose')
            self.go('quote')

    def do_quote(self):
        if self.t < 40:
            return
        ok, back = any(a == 'ok' for _, a in self.acts), any(a == 'back' for _, a in self.acts)
        if back:
            self.leave()
        elif ok and self.mode == 'Story':
            self.story_fight()
        elif ok and self.mode == 'Arcade' and self.won == 0:
            self.rung += 1
            if self.rung == len(self.route):
                if self.me not in self.save['cleared']:
                    self.save['cleared'].append(self.me)
                self.record = self.score > (self.save['arcade'] or {'score': 0})['score']
                if self.record:
                    self.save['arcade'] = dict(score=self.score, who=self.me)
                self.store()
                self.sound.music(MUSIC['lake'])
                self.go('ending')
            else:
                self.challenge()
        elif ok and self.mode == 'Arcade':
            self.score, self.again = 0, True                 # a continue costs your score
            self.challenge()
        elif ok:
            self.done = [False, False]
            self.go('select')

    def do_ending(self):
        if self.t > 90 and any(a in ('ok', 'back') for _, a in self.acts):
            self.go('title')

    # ---- drawing ----
    def backdrop(self, turn, horizon=110, tint=(1, 1, 1)):
        """A spinning, receding floor: the trick everybody showed off with in 1991."""
        out = self.out
        if not hasattr(self, 'sky'):
            self.sky = gradient(SW, SH, [(0, '#100828'), (.25, '#40186c'), (.42, '#c03880'), (.47, '#f8a060'), (1, '#100828')], 26, 16)
            t = np.zeros((128, 128, 3), np.float32)
            t[:] = (44, 20, 84); t[:64, :64] = (70, 32, 118); t[64:, 64:] = (70, 32, 118)
            t[::64] = t[:, ::64] = (240, 90, 190)
            self.tile = t
        out.fill('#100828')
        out.blit(self.sky, (0, horizon - 122))
        rows = np.arange(horizon + 6, SH)
        z = 5200 / (rows - horizon)
        x = (np.arange(SW)[:, None] - SW / 2) * z[None] / 130
        c, s = cos(turn), sin(turn)
        u, v = x * c - z * s, x * s + z * c + turn * 300
        px = self.tile[u.astype(int) % 128, v.astype(int) % 128] * np.clip((rows - horizon) / 90, .25, 1)[None, :, None] * np.array(tint)
        px += (bayer(SW, len(rows)) - .5)[..., None] * 10
        out.blit(pygame.surfarray.make_surface(np.clip(px, 0, 255).astype(np.uint8) & 0xF8), (0, horizon + 6))
        out.fill('#f8a060', (0, horizon + 4, SW, 2))

    def stand(self, cid, x, y, face=1, k=1, alt=False, pose=None, front=False):
        form = cid if cid != 'glitch' else list(ROSTER)[self.t // 40 % len(ROSTER)]
        front = front and not pose
        p = list(pose or (FRONT[form][0] if front else ROSTER[form].stance))
        s = sin(self.t * .08 + x) * 1.2
        for i in (1, 3, 7, 9):
            p[i] += s
        img, ox, oy, *_ = draw_pose(tuple(p), form, cid, alt, k, clock=self.t, turn=FRONT[form][1] + .12 * sin(self.t * .03) if front else None)
        if face < 0:
            img, ox = pygame.transform.flip(img, True, False), img.get_width() - ox
        self.out.blit(img, (x - ox, y - oy))

    def tear(self, t, wide):
        """The edges of the hole between the worlds: two jagged lines, top to bottom."""
        left, right = [], []
        for n in range(19):
            y = n * 15
            w = 12 + 82 * wide * max(0, sin(min(pi, max(0, (y - 62) / 212 * pi)))) ** .45
            for side, line in ((-1, left), (1, right)):
                jag = ((n * 37 + side * 11) % 17 - 8) * .8 + 2.2 * sin(t * .07 + n * 1.9 + side) + ((n * 13 + t // 5 * 7) % 5 - 2) * .6
                line.append((SW / 2 + side * w + jag - (y - 135) * .06, y))
        return left, right

    def show_title(self):
        """Two worlds side by side, a tear between them, and the menu inside the tear."""
        out, t = self.out, self.t
        pairs = (('kage', 'ren'), ('ace', 'volk'), ('zuri', 'coin'), ('oyuki', 'shogun'), ('tetsu', 'glitch'), ('duke', 'brine'), ('safira', 'corvo'))
        beat, turn = t % 480, t // 480                       # the cast takes turns: a clash, a flash, and two other worlds
        a, b = pairs[turn % len(pairs)]
        clash = beat > 455
        if not hasattr(self, 'half'):
            self.half, self.glow, self.wheel = pygame.Surface((SW, SH)), pygame.Surface((SW, SH)), float(self.cursor)
        left, right = self.tear(t, min(1, max(0, t - 24) / 14))
        self.half.set_clip((0, 0, 270, SH)); out.set_clip((SW - 270, 0, 270, SH))
        stage.get(info(a).stage).empty(self.half, -50 + 18 * sin(t * .006), t)
        stage.get(info(b).stage).empty(out, 50 + 18 * sin(t * .006), t)
        self.half.set_clip(None); out.set_clip(None)
        middle = [((l[0] + r[0]) / 2, l[1]) for l, r in zip(left, right)]
        self.half.set_colorkey('#ff00ff'); pygame.draw.polygon(self.half, '#ff00ff', middle + [(SW, SH), (SW, 0)])
        out.blit(self.half, (0, 0))
        out.fill('#a89cc0', special_flags=pygame.BLEND_RGB_MULT)
        # the hole, and what drifts in it
        hole = left + right[::-1]
        pygame.draw.polygon(out, '#0c0620', hole)
        out.set_clip(pygame.Rect(140, 60, 200, SH - 60))
        for n in range(46):
            k = ((n * .6180 + t * .0035 * (1 + n % 3 * .5)) % 1) ** 2
            ang = n * 2.399 + t * .004
            x, y = SW / 2 + cos(ang) * k * 150, 165 + sin(ang) * k * 130
            m = min(int(y / 15), 17)
            if 0 <= y < SH - 1 and left[m][0] + 5 < x < right[m][0] - 5:
                out.fill(('#5a2c90', '#8c48c0', '#38b0d8', '#e060b0')[n % 4], (int(x), int(y), 1 + (k > .3), 1 + (k > .3)))
        out.set_clip(None)
        hot = 1.6 if clash or 24 <= t < 34 else 1 + .15 * sin(t * .11)
        self.glow.fill('#000000')
        for line, col in ((left, (40, 90, 150)), (right, (150, 60, 50))):
            for w, k in ((15, .3), (9, .55), (5, .9)):
                pygame.draw.lines(self.glow, [min(255, int(c * k * hot)) for c in col], False, line, w)
        out.blit(self.glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        for line, col in ((left, '#c8f4ff'), (right, '#ffe0b0')):
            pygame.draw.lines(out, col, False, line, 2)
        # the two of them
        enter = max(0, 18 - (beat if turn else t)) * 9
        lunge = max(0, beat - 455) * .9
        for c, x, face in ((a, 74 - enter + lunge, 1), (b, SW - 74 + enter - lunge, -1)):
            pygame.draw.ellipse(out, '#140a24', (x - 42, 236, 84, 9))
            self.stand(c, x, 241, face, 1.7, pose=ROSTER[c].moves['5h'].strike if c in ROSTER and (clash or face > 0 and 214 < beat < 240) else None)
        # the name of the game, slammed together
        shade = pygame.Surface((SW, 100), pygame.SRCALPHA) if not hasattr(self, 'shade') else self.shade
        if not hasattr(self, 'shade'):
            for y in range(100):
                shade.fill((10, 4, 26, int(190 * (1 - y / 100) ** .8)), (0, y, SW, 1))
            self.shade = shade
        out.blit(shade, (0, 0))
        slide = max(0, 24 - t) ** 1.4 * 7
        jolt = (3 if t % 4 < 2 else -3) * (36 - t) / 12 if 24 <= t < 36 else 0
        for word, y, dx in (('WORLDS', 6, -slide), ('COLLIDE', 49, slide)):
            img = self.chunky(word) if word == 'WORLDS' else fancy(word, 6, GOLD)      # the older world, in flat colour
            sweep = (t - 60 - (20 if word == 'COLLIDE' else 0)) % 300 * 5
            if t > 60 and sweep < img.get_width() + 40:      # a light runs over the letters
                img = img.copy(); band = pygame.Surface(img.get_size(), pygame.SRCALPHA); h = img.get_height()
                pygame.draw.polygon(band, (112, 112, 112, 0), [(sweep, 0), (sweep + 16, 0), (sweep - 8, h), (sweep - 24, h)])
                img.blit(band, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            out.blit(img, (SW // 2 - img.get_width() // 2 + dx, y + jolt))
        if 24 <= t < 44:                                     # sparks where they met
            for n in range(26):
                ang, d = n * 2.399, (t - 23) * (3 + n % 5)
                x, y = SW / 2 + cos(ang) * d * 1.5, 50 + sin(ang) * d * .7
                out.fill(('#ffffff', '#f8d038', '#58c8f8')[n % 3], (int(x), int(y), 3 - (t > 34), 3 - (t > 34)))
        if t == 24 or t > 480 and beat == 0:
            self.sound.play('heavy', 1 if t == 24 else .35)
        flash = 150 - (t - 24) * 22 if t >= 24 and t < 32 else 150 - beat * 16 if turn and beat < 10 else max(0, beat - 472) * 18
        if flash > 0:
            out.fill([min(255, int(flash))] * 3, special_flags=pygame.BLEND_RGB_ADD)
        if t >= 30:
            self.show_menu()

    def show_menu(self):
        """A wheel: the choice in the middle, its neighbours above and below."""
        out, t, names = self.out, self.t, list(MENU)
        n = len(names)
        d = (self.cursor - self.wheel + n / 2) % n - n / 2
        self.wheel = float(self.cursor) if abs(d) < .02 else (self.wheel + d * .3) % n
        for k in range(-4, 5):
            i = (round(self.wheel) + k) % n
            off = (i - self.wheel + n / 2) % n - n / 2       # how far from the middle, in rows
            if abs(off) > 3.4:
                continue
            m = names[i]
            s = m + (f': {LEVELS[self.save["level"]]}' if m == 'Level' else f': {"off" if self.sound.muted else "on"}' if m == 'Sound' else '')
            y = 167 + off * 15 + (6 if off > .5 else -6 if off < -.5 else off * 12)
            if abs(off) < .5:
                img = fancy(s, 2)
                center(out, img, round(y - 11))
                w = img.get_width() // 2 + 7 + (t // 12 % 2)
                for side in (-1, 1):
                    x = SW // 2 + side * w
                    pygame.draw.polygon(out, '#f8e070', [(x, 163), (x, 171), (x - side * 4, 167)])
            else:
                center(out, text(s, ('#f0e8ff', '#b8a8d8', '#8070a4')[min(2, int(abs(off) - .5))]), round(y - 4))
        m = names[self.cursor]
        best = {'Arcade': lambda b: f'{b["score"]:06} by {info(b["who"]).name}', 'Survival': lambda b: f'{b["n"]} beaten by {info(b["who"]).name}'}
        rec = self.save.get(m.lower())
        note = 'Best: ' + best[m](rec) if m in best and rec else f'Chapter {self.save["story"] + 1} of {len(STORY)}' if m == 'Story' else f'{sum(map(len, self.save["trials"].values()))} of {COUNT} solved' if m == 'Combo trials' else ''
        bar = pygame.Surface((SW, 24), pygame.SRCALPHA); bar.fill((12, 6, 28, 225)); out.blit(bar, (0, 246))
        out.fill('#58c8f8', (0, 246, SW // 2, 1)); out.fill('#f86048', (SW // 2, 246, SW // 2, 1))
        center(out, text(MENU[m] or 'See you in the next world.', '#e8dcf8'), 249 if note else 254)
        if note:
            center(out, text(note, '#f8d038'), 259)

    def chunky(self, word):
        out = pygame.Surface((len(word) * 36 + 6, 48), pygame.SRCALPHA)
        for c, d in (('#000000', 6), ('#0058f8', 3), ('#fcfcfc', 0)):
            out.blit(text(word, c, 6, None), (d, d))
        return out

    def show_select(self):
        out = self.out
        self.backdrop(self.t * .002, 130, (.7, .8, 1.1))
        solo, alone = self.mode != 'Two players', self.mode in ALONE
        title = f'Choose fighter {min(3, len(self.team) + 1)} of 3' if self.mode == 'Team battle' else 'Choose your fighter' if not solo or not self.done[0] or alone else 'Choose the opponent'
        center(out, fancy(title, 2), 6)
        for p in (0, 1):
            if p == 1 and (alone or solo and not self.done[0]):
                continue
            dice = self.pick[p] == len(ORDER)
            c = ORDER[(self.t // 7 + p * 5) % len(ORDER) if dice else self.pick[p]]
            alt = p == 1 and self.pick[0] == self.pick[1]
            pose = ROSTER[c].moves['5h'].strike if self.done[p] and c != 'glitch' and self.t < 24 else None
            self.stand(c, 76 if p == 0 else SW - 76, 200, 1 if p == 0 or not self.done[p] else -1, 1.5, alt, pose, True)
            d = info(c) if not dice else SimpleNamespace(name='Random', archetype='Anybody', points=None, about='Close your eyes and press the button.')
            panel = pygame.Surface((150, 62), pygame.SRCALPHA); panel.fill((12, 6, 28, 200)); panel.fill(SIDE[p], (0, 0, 150, 1))
            out.blit(panel, (4 if p == 0 else SW - 154, 206))
            x0 = 8 if p == 0 else SW - 150
            out.blit(text(f'{d.name} - {d.archetype}', SIDE[p]), (x0, 209))
            for i, q in enumerate(QUALITIES):                # what this fighter is made of
                x, y = x0 + i % 2 * 72, 219 + i // 2 * 9
                out.blit(text(q[:3], '#a898b8'), (x, y))
                for n in range(10):
                    on = d.points and n < d.points[i]
                    out.fill(('#58f8a0', '#f86850', '#58c8f8', '#f8d038')[i] if on else '#382c50', (x + 21 + n * 4, y + 2, 3, 5))
            for i, w in enumerate(wrap(d.about, 24)[:3]):
                out.blit(text(w, '#e0d8e8'), (x0, 238 + i * 10))
        for i, c in enumerate((*ORDER, None)):
            x, y = 147 + i % 5 * 38, 50 + i // 5 * 38
            pygame.draw.rect(out, '#180c28', (x - 2, y - 2, 38, 38)); out.fill(('#385088', '#101010', '#883848', '#386880', '#784028', '#607048', '#48203c', '#2888a0', '#282060', '#a83038', '#485c48', '#a05070', '#206078', '#50186c', '#382860')[i], (x, y, 34, 34))
            if c:
                out.blit(portrait(c, 34, False, True), (x, y))
            else:
                center(out, fancy('?', 3), y + 5, x + 17)
            if c in self.save['cleared']:
                pygame.draw.circle(out, '#f8d038', (x + 30, y + 4), 3)
            for p in (0, 1):
                show = self.pick[p] == i and (p == 0 or not solo or (self.done[0] and not alone))
                if show and (self.done[p] or self.t % 16 < 11):
                    pygame.draw.rect(out, SIDE[p], (x - 2 - p, y - 2 - p, 38 + p * 2, 38 + p * 2), 2)
                    out.blit(text(f'{p + 1}P', SIDE[p]), (x + (0 if p == 0 else 21), y + 25))
        if alone:
            self.show_records(ORDER[self.pick[0]] if self.pick[0] < len(ORDER) else None)
        if self.mode == 'Two players':
            for i, s in enumerate(('1P: WASD, F G H T, R', '2P: arrows, J K L I, U')):
                center(out, text(s, SIDE[i]), 172 + i * 12)

    def show_records(self, c):
        """Beside the grid: what this fighter has done in the chosen mode."""
        out, m, name = self.out, self.mode, info(c).name if c else 'anybody'
        center(out, text(m, '#f8d038'), 172)
        if m == 'Team battle':
            for i, t in enumerate(self.team):
                pygame.draw.rect(out, '#180c28', (354 + i * 40, 90, 36, 36)); out.blit(portrait(t, 36, False, True), (354 + i * 40, 90)); pygame.draw.rect(out, SIDE[0], (354 + i * 40, 90, 36, 36), 1)
            if self.team:
                out.blit(text('Your team', '#ffffff'), (354, 76))
            line = 'The winner of each fight recovers 20%.'
        elif m == 'Time attack':
            t = self.save['times'].get(c)
            line = f'Best with {name}: {clock(t)}' if t else f'No time with {name} yet'
        elif m == 'Survival':
            b = self.save['survival']
            line = f'Best: {b["n"]} beaten, by {info(b["who"]).name}' if b else 'You recover 35% after each win.'
        elif m == 'Arcade':
            b = self.save['arcade']
            line = f'High score: {b["score"]:06}, by {info(b["who"]).name}' if b else f'{name} has an ending of their own.' if c else 'Everybody has an ending of their own.'
        else:
            n = [sum(i // 5 == l for i in self.save['trials'].get(c, [])) for l in range(3)]
            for l, s in enumerate(RANKS):                    # the three levels, side by side
                on = l == self.rank
                center(out, text(f'{s} {n[l]}/5' if c and c != 'glitch' else s, ('#f8d038', '#f8a040', '#f86850')[l] if on else '#786890'), 198, 190 + l * 73)
            line = 'Glitch has no trials.' if c == 'glitch' else 'Tab: change level'
        center(out, text(line, '#e8d8f0'), 186)

    def show_chapters(self):
        out = self.out
        self.backdrop(self.t * .001, 120, (.8, .6, .9))
        shade = pygame.Surface((SW, SH), pygame.SRCALPHA); shade.fill((10, 4, 24, 130)); out.blit(shade, (0, 0))
        center(out, fancy('Story', 3), 6)
        a, b, place, _, rule, *_ = STORY[self.chapter]
        for i, ch in enumerate(STORY):
            open_, on = i <= self.save['story'], i == self.chapter
            if on:
                out.fill('#40186c', (14, 39 + i * 15, 226, 13))
            out.blit(text(f'{i + 1:>2}  ' + (ch[3] if open_ else '- - -'), '#f8e070' if on else '#e8d8f0' if open_ else '#786890'), (20, 42 + i * 15))
        sides = ['ren', 'kage'] if a == 'twin' else [a]
        for i, c in enumerate(sides):
            pygame.draw.rect(out, '#180c28', (262 + i * 44, 50, 80, 80)); out.blit(portrait(c, 80), (262 + i * 44, 50))
        pygame.draw.rect(out, '#180c28', (384, 50, 80, 80)); out.blit(pygame.transform.flip(portrait(b, 80), True, False), (384, 50)); pygame.draw.rect(out, SIDE[1], (383, 49, 82, 82), 1)
        out.blit(text(' + '.join(info(c).name for c in sides), SIDE[0]), (262, 136)); out.blit(text(info(b).name, SIDE[1]), (384, 136))
        out.blit(text(NAMES[place], '#e8d8f0'), (262, 156))
        for i, l in enumerate(wrap(rule[0] if rule else 'Best of three rounds', 34)):
            out.blit(text(l, '#f8d038'), (262, 172 + i * 12))
        center(out, text('Enter: play     Esc: back', '#c8b8d8'), 256)

    def show_scene(self):
        out = self.out
        ch = STORY[self.chapter]
        stage.get(ch[2]).empty(out, 60 * sin(self.chapter + self.line * .4), self.t if self.t < 999 else 0)
        out.fill('#8078a0', special_flags=pygame.BLEND_RGB_MULT)
        lines = ch[5 + self.part]
        who, words = lines[min(self.line, len(lines) - 1)]
        cast = []
        for c, _ in lines:                                   # the first speaker stands on the left
            if c not in cast:
                cast.append(c)
        left = who == 'ren' and ch[0] == 'twin' or cast.index(who) % 2 == 0
        self.stand(who, 100 if left else SW - 100, 226, 1 if left else -1, 1.7)
        others = [c for c in cast if c != who and (cast.index(c) % 2 == 0) != left]
        if others:
            c = next((x for x, _ in reversed(lines[:self.line]) if x in others), others[0])
            self.stand(c, SW - 100 if left else 100, 226, -1 if left else 1, 1.5)
        if self.line == 0 and self.part == 0:
            center(out, fancy(ch[3], 2), 10)
        box = pygame.Surface((SW - 24, 62), pygame.SRCALPHA); box.fill((12, 6, 28, 225)); out.blit(box, (12, 200))
        pygame.draw.rect(out, SIDE[0 if left else 1], (12, 200, SW - 24, 62), 1)
        out.blit(text(info(who).name, SIDE[0 if left else 1]), (20, 205))
        n = self.t
        for i, l in enumerate(wrap(words, 72)):
            out.blit(text(l[:max(0, n)], '#ffffff'), (20, 219 + i * 13)); n -= len(l)
        if n > 0 and self.t % 40 < 28 or self.t >= 999:
            out.blit(text('Enter', '#f8e070'), (SW - 50, 250))

    def show_results(self):
        out, (title, lines) = self.out, self.report
        self.backdrop(self.t * .003, 130)
        center(out, fancy(title, 4 if len(title) < 15 else 3), 30)
        box = pygame.Surface((340, 96), pygame.SRCALPHA); box.fill((12, 6, 28, 210)); out.blit(box, (70, 86))
        for i, l in enumerate(lines):
            center(out, text(l, '#ffffff'), 98 + i * 14)
        if self.record and self.t % 30 < 22:
            center(out, fancy('New record!', 2), 188)
        if self.t > 40:
            center(out, text('Enter: continue', '#f8e070'), 240)

    def count(self):
        """Which fight this is, in words."""
        m = self.mode
        if m == 'Story':
            return f'Chapter {self.chapter + 1} of {len(STORY)}'
        if m == 'Survival':
            return f'Opponent {self.rung + 1}'
        if m == 'Team battle':
            return f'Fight {7 - len(self.mine) - len(self.theirs)}'
        if m == 'Two players':
            return f'Match {sum(self.tally) + 1}'
        return f'Fight {self.rung + 1} of {len(self.route)}'

    def tile_of(self, c, x, y, state, size=34):
        """One opponent on the way: beaten, next, or still to come. x is the middle."""
        out = self.out
        if state == 'next':
            size += 10
        x, y = x - size // 2, y - size // 2
        out.fill('#180c28', (x - 2, y - 2, size + 4, size + 4))
        out.fill({'beaten': '#282040', 'next': '#a03050', 'later': '#302450', 'in': '#385088'}[state], (x, y, size, size))
        if c and state != 'later':
            img = portrait(c, size, False, True)
            if state == 'beaten':
                img = img.copy(); img.fill('#a8a0c0', special_flags=pygame.BLEND_RGBA_MULT)
            out.blit(img, (x, y))
        else:
            center(out, fancy('?', 2), y + size // 2 - 12, x + size // 2)
        if state == 'beaten':
            for a, b in (((x + 5, y + 5), (x + size - 6, y + size - 6)), ((x + size - 6, y + 5), (x + 5, y + size - 6))):
                pygame.draw.line(out, '#180c28', a, b, 6); pygame.draw.line(out, '#f04838', a, b, 3)
        if state == 'next' and self.t % 20 < 14:
            pygame.draw.rect(out, '#f8d038', (x - 3, y - 3, size + 6, size + 6), 2)

    def show_next(self):
        """Between two fights: how far you are, and who is waiting."""
        out, t, m, y = self.out, self.t, self.mode, 78
        story = STORY[self.chapter] if m == 'Story' else None
        a, b = story[:2] if story else self.pair
        place = story[2] if story else self.view.place
        self.backdrop(t * .002, 150, (.55, .5, .8))
        slide = max(0, 12 - t) * 26
        center(out, text(m, '#a8c8f0'), 6)
        center(out, fancy(self.count(), 4), 16, SW // 2 - slide)
        # the way so far
        if m == 'Story':
            pygame.draw.line(out, '#604880', (45, y), (45 + 30 * (len(STORY) - 1), y), 3)
            for i in range(len(STORY)):
                x, here = 45 + 30 * i, i == self.chapter
                pygame.draw.circle(out, '#180c28', (x, y), 11 if here else 8)
                pygame.draw.circle(out, '#f8d038' if here and t % 20 < 14 else '#f04838' if here else '#58c8f8' if i < self.chapter or i < self.save['story'] else '#483868', (x, y), 9 if here else 6)
                center(out, text(str(i + 1), '#ffffff', shadow='#180c28'), y - 4, x + 1)
        elif m == 'Team battle':
            for side, (team, left) in enumerate(((self.team, self.mine), (self.foes, self.theirs))):
                gone = len(team) - len(left)
                for i, c in enumerate(team):
                    x = 200 - i * 48 if side == 0 else 280 + i * 48
                    self.tile_of(c, x, y, 'beaten' if i < gone else 'next' if i == gone else 'in')
            center(out, fancy('VS', 2), y - 11)
        elif m == 'Two players':
            center(out, fancy(f'{self.tally[0]} - {self.tally[1]}', 5), y - 24)
            out.blit(fancy('1P', 3, ICE), (92, y - 16)); out.blit(fancy('2P', 3, BLOOD), (SW - 130, y - 16))
        else:
            endless = m == 'Survival'
            first = max(0, self.rung - 3) if endless else 0
            n = 7 if endless else len(self.route)
            x0 = SW // 2 - (n - 1) * 25
            pygame.draw.line(out, '#604880', (x0, y), (x0 + (n - 1) * 50 + (60 if endless else 0), y), 3)
            pygame.draw.line(out, '#f8d038', (x0, y), (x0 + round((self.rung - first - max(0, 1 - t / 26)) * 50) if self.rung else x0, y), 3)
            for i in range(first, first + n):
                self.tile_of(self.route[i] if i < len(self.route) else None, x0 + (i - first) * 50, y, 'beaten' if i < self.rung else 'next' if i == self.rung else 'later')
        # who is waiting
        panel = pygame.Surface((SW, 106), pygame.SRCALPHA); panel.fill((12, 6, 28, 190)); out.blit(panel, (0, 128))
        out.fill(SIDE[1], (0, 127, SW, 1)); out.fill(SIDE[1], (0, 234, SW, 1))
        out.set_clip((0, 104, SW, 130))
        self.stand('ren' if a == 'twin' else a, 66 - slide, 244, 1, 1.35); self.stand(b, SW - 72 + slide, 244, -1, 1.35, a == b)
        out.set_clip(None)
        d = info(b)
        head = 'Once more' if self.again else 'The last one' if m in ('Arcade', 'Time attack') and self.rung == len(self.route) - 1 else 'Next fight'
        if story:
            rows = [(story[4][0] if story[4] else f'{"Ren and Kage" if a == "twin" else info(a).name} against {d.name}', '#ffffff')]
            title = fancy(story[3], 3 if len(story[3]) < 15 else 2, BLOOD)
        else:
            title = fancy(d.name, 4, BLOOD)
            f, rows = self.g.f[0], [(d.archetype + (f', from {d.world}' if d.world not in ('???', 'Newcomer') else '') if b != 'glitch' else 'Becomes anybody it has seen', '#ffffff')]
            health = f'{round(f.hp / f.maxhp * 100)}% health'
            if m == 'Arcade':
                rows.append((f'Score {self.score:06}', '#f8e8a0'))
            elif m == 'Time attack':
                rows.append((f'Time so far {clock(self.frames)}', '#f8e8a0'))
            elif m == 'Survival':
                best = self.save['survival']
                rows.append((f'You go in with {health}' + (f'. Best: {best["n"]} beaten' if best else ''), '#f8e8a0'))
            elif m == 'Team battle':
                o = self.g.f[1]
                rows.append((f'{info(a).name} {health[:-7]}, {d.name} {round(o.hp / o.maxhp * 100)}%', '#f8e8a0'))
        center(out, text(head, '#f8d038'), 136); center(out, title, 148 if title.get_height() > 35 else 154, SW // 2 + slide)
        for i, (s, col) in enumerate([(NAMES[place], '#a8c8f0')] + rows):
            for j, l in enumerate(wrap(s, 44)):
                center(out, text(l, col), 192 + i * 13 + j * 11)
        center(out, text('Enter: go on     Esc: leave', '#f8e070' if t % 40 < 28 else '#a898b8'), 248)

    def show_versus(self):
        out, t = self.out, self.t
        a, b = self.pair
        if self.twin:
            a = 'ren' if t % 60 < 30 else 'kage'
        if not hasattr(self, 'cards'):
            self.cards = {}
        for i, c in enumerate(self.pair):
            home = info(c).stage
            if home not in self.cards:
                s = pygame.Surface((SW, SH)); stage.get(home).empty(s, 0, 30); s.fill('#8878a8', special_flags=pygame.BLEND_RGB_MULT); self.cards[home] = s
            clip = pygame.Surface((SW, SH), pygame.SRCALPHA)
            clip.blit(self.cards[home], (0, 0))
            pts = [(258, 0), (SW, 0), (SW, SH), (222, SH)] if i == 0 else [(0, 0), (258, 0), (222, SH), (0, SH)]
            pygame.draw.polygon(clip, (0, 0, 0, 0), pts)
            out.blit(clip, ((-1 if i == 0 else 1) * max(0, 14 - t) * 20, 0))
        if t > 14:
            pygame.draw.line(out, '#ffffff', (258, 0), (222, SH), 4)
        off = max(0, 18 - t) * 18
        out.set_clip((0, 0, 250, SH)); self.stand(a, 118 - off, 250, 1, 2.3)
        out.set_clip((230, 0, 250, SH)); self.stand(b, 362 + off, 250, -1, 2.3, a == b)
        out.set_clip(None)
        for i, c in enumerate(self.pair):
            n, w = fancy(info(c).name, 4, ICE if i == 0 else BLOOD), text(info(c).world, '#f8f0e0')
            if self.twin and i == 0:
                n = fancy('Ren + Kage', 3, ICE)
            out.blit(n, (8 if i == 0 else SW - 8 - n.get_width(), 216)); out.blit(w, (12 if i == 0 else SW - 12 - w.get_width(), 256))
        if t > 20:
            center(out, fancy('VS', 7 if t > 26 else 9), 90 if t > 26 else 80)
        center(out, text(NAMES[self.view.place], '#f8e070'), 6)
        if self.mode == 'Story' and STORY[self.chapter][4]:
            for i, l in enumerate(wrap(STORY[self.chapter][4][0], 44)):
                center(out, fancy(l, 1), 18 + i * 13)
        if self.mode == 'Arcade':
            center(out, text(f'Fight {self.rung + 1} of {len(self.route)}', '#ffffff'), 18)

    def show_fight(self):
        self.view.draw(self.out)
        if self.mode == 'Practice' and not self.paused:
            center(self.out, text(f'Opponent {DUMMY[self.dummy]} (Tab)', '#e8e0f0'), 40)
        elif not self.paused:
            self.show_goal()
        if self.paused:
            self.show_pause()

    def show_goal(self):
        """The line under the clock, and whatever else the mode keeps on screen."""
        out, m, g = self.out, self.mode, self.g
        if m == 'Arcade':
            center(out, text(f'{self.count()}   {self.score:06}', '#f8e8a0'), 40)
        elif m == 'Survival':
            center(out, text(self.count(), '#f8e8a0'), 40)
        elif m == 'Time attack':
            center(out, text(f'{self.count()}   {clock(self.frames)}', '#f8e8a0'), 40)
        elif m == 'Story' and self.twin and g.phase == 'fight' and g.pt < 400:
            center(out, text('Down + throw (U): change body', '#f8e8a0'), 40)
        elif m == 'Story' and g.survive:
            center(out, text(f'{self.count()}   Stay alive', '#f8e8a0'), 40)
        elif m == 'Story':
            center(out, text(self.count(), '#f8e8a0'), 40)
        elif m == 'Two players':
            center(out, text(f'{self.count()}   {self.tally[0]} - {self.tally[1]}', '#f8e8a0'), 40)
        elif m == 'Team battle':
            center(out, text(self.count(), '#f8e8a0'), 40)
            for side, team in enumerate((self.mine, self.theirs)):
                for i, c in enumerate(team[1:]):
                    x = 30 + i * 22 if side == 0 else SW - 50 - i * 22
                    out.fill('#282040', (x, 40, 20, 20)); out.blit(portrait(c, 20), (x, 40)); pygame.draw.rect(out, SIDE[side], (x, 40, 20, 20), 1)
        elif m == 'Combo trials':
            name, _, steps = TRIALS[self.me][self.step_i]
            done = len(steps) if self.solved else self.best
            box = pygame.Surface((166, 22 + len(steps) * 21), pygame.SRCALPHA); box.fill((12, 6, 28, 190)); out.blit(box, (6, 44))
            out.blit(text(f'{self.step_i % 5 + 1}. {name}', ('#f8d038', '#f8a040', '#f86850')[self.rank]), (12, 49))
            for i, (k, wait) in enumerate(steps):
                on = i < done
                out.blit(text(g.f[0].d.moves[k].name, '#58f8a0' if on else '#ffffff'), (24, 63 + i * 21)); out.blit(text(('wait, then ' if i and wait >= 16 else '') + (KEYNAMES.get(k) or press_for(self.me, k)), '#38a878' if on else '#a8c8f0'), (24, 72 + i * 21))
                pygame.draw.circle(out, '#58f8a0' if on else '#504868', (15, 70 + i * 21), 3)
            if self.solved:
                center(out, fancy('Solved!', 5), 90, 320)
            elif g.phase == 'fight':
                center(out, text('Demonstration' if self.demo else 'Tab: show me     Esc: other trials', '#f8e070' if self.demo and self.t % 30 < 20 else '#e8e0f0'), 40, 320)

    def show_pause(self):
        out = self.out
        out.fill('#484068', special_flags=pygame.BLEND_RGB_MULT)
        center(out, fancy('Paused', 3), 8)
        me = self.g.f[0]
        for i, s in enumerate(self.options()):
            center(out, text(s, '#f8e070' if i == self.choice else '#c8b8d8'), 202 + i * 11)
        if self.combos:
            self.show_combos(me)
            return
        out.blit(text('Controls' if self.mode != 'Two players' else 'Controls (2P side; 1P uses F G H T R)', '#f8d038'), (16, 46))
        for i, (a, b) in enumerate(KEYS1):
            out.blit(text(a, '#58c8f8'), (16, 60 + i * 12)); out.blit(text(b, '#f0e8f8'), (64, 60 + i * 12))
        out.blit(text(info(me.cid).name + (' as ' + me.d.name if me.cid == 'glitch' else '') + ': specials', '#f8d038'), (290, 46))
        rows = [('L', '5s', 'down, forward + J'), ('forward + L', '6s', 'fwd, down, fwd + J'), ('down + L', '2s', 'down, back + J')] + ([('in the air: L', 'js', '')] if 'js' in me.d.moves else []) + [('I', '5u', 'needs 1 bar')]
        for i, (k, m, alt) in enumerate(rows):
            y = 60 + i * 23
            out.blit(text(me.d.moves[m].name, '#ffffff'), (290, y)); out.blit(text(k, '#58c8f8'), (290, y + 10))
            out.blit(text(alt, '#a898b8'), (366, y + 10))
        center(out, text('Motions in grey also work, and hit 15% harder.', '#a898b8'), 190)

    def show_combos(self, me):
        """The second page of the pause menu: signature strings."""
        out, d = self.out, me.d
        center(out, text(f'{d.name} - {d.archetype}', '#f8d038'), 46); center(out, text(d.tip, '#e8d8f0'), 58)
        for i, (title, keys) in enumerate(MOVELIST[me.form]):
            y = 80 + i * 32
            out.blit(text(title, '#ffffff'), (60, y)); out.blit(text(',  '.join(press_for(me.form, k) for k in keys), '#58c8f8'), (60, y + 12))
        center(out, text('Press the next button as each blow lands. Specials and the super', '#a898b8'), 178)
        center(out, text('can follow any step except a throw or a launcher.', '#a898b8'), 189)

    def show_quote(self):
        out = self.out
        c, l = self.pair[self.won], self.pair[1 - self.won]
        self.backdrop(self.t * .001, 150, (.9, .7, .8))
        alt = self.won == 1 and c == l
        out.blit(portrait(c, 150, alt), (24, 34)); pygame.draw.rect(out, SIDE[self.won], (22, 32, 154, 154), 2)
        s = pygame.transform.flip(portrait(l, 60, self.won == 0 and c == l), True, False).copy()
        s.fill('#8078a0', special_flags=pygame.BLEND_RGBA_MULT); out.blit(s, (396, 34)); pygame.draw.rect(out, '#605878', (394, 32, 64, 64), 1)
        out.blit(fancy(info(c).name + ' wins', 3), (196, 34))
        n = self.t // 2
        for i, line in enumerate(wrap(QUOTES[c], 40)):
            out.blit(text(line[:max(0, n)], '#ffffff'), (196, 112 + i * 13)); n -= len(line)
        if self.t > 40:
            s = {'Arcade': 'Enter: next fight' if self.won == 0 else 'Enter: continue, score back to 0     Esc: give up', 'Story': 'Enter: try again     Esc: chapters'}.get(self.mode, 'Enter: choose again     Esc: title')
            center(out, text(s, '#f8e070'), 236)

    def show_ending(self):
        out, c = self.out, self.pair[0]
        stage.get(info(c).stage if c != 'glitch' else 'lake').empty(out, 40 * sin(self.t * .004), self.t)
        out.fill('#a090b0', special_flags=pygame.BLEND_RGB_MULT)
        self.stand(c, 80, 244, 1, 1.4, pose=WIN.get(c))
        panel = pygame.Surface((300, 110), pygame.SRCALPHA); panel.fill((10, 6, 24, 190)); out.blit(panel, (166, 60))
        center(out, fancy('Champion', 4), 14)
        n = self.t // 2
        for i, line in enumerate(wrap(ENDINGS[c], 46)):
            out.blit(text(line[:max(0, n)], '#f8f0e8'), (176, 70 + i * 14)); n -= len(line)
        if self.t > 200:
            center(out, text(f'Score {self.score:06}' + ('  New record!' if self.record else ''), '#f8d038'), 184, 316)

    # ---- main loop ----
    def present(self):
        w, h = self.win.get_size()
        k = min(w / SW, h / SH)
        k = int(k) if k >= 1 else k
        s = pygame.transform.scale(self.out, (int(SW * k), int(SH * k)))
        self.win.fill('#000000')
        self.win.blit(s, ((w - s.get_width()) // 2, (h - s.get_height()) // 2))
        pygame.display.flip()

    def draw(self):
        getattr(self, 'show_' + self.at)()

    def run(self):
        owed = 0.0
        while self.running:
            owed = min(owed + self.clock.tick(60) * .06, 4)
            if owed < .5:
                continue
            while owed >= .5 and self.running:               # 60 rules steps a second, whatever the screen does
                self.frame()
                owed -= 1
            self.draw()
            self.present()
        pygame.quit()
