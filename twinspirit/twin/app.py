"""Window, input, menus and rendering. TAB changes who you are, and the machine you are on changes with you."""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace as Obj

import pygame

from . import art
from .game import BIG, BOSS, HEALTH, NINJA, SAMURAI, SWAP_CD, Game, blank, clamp
from .icon import icon
from .level import FLOOR, H, LEVELS, T
from .pixel import SCALE, SIZE, Pen, finish, quant, text, wrap
from .sound import Sound

SAVE = (Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent.parent) / 'save.json'
K = pygame
LEFT, RIGHT, UP, DOWN = (K.K_LEFT, K.K_a, K.K_q), (K.K_RIGHT, K.K_d), (K.K_UP, K.K_w, K.K_z), (K.K_DOWN, K.K_s)
KEYS = {'jump': (K.K_SPACE,), 'attack': (K.K_j, K.K_x), 'defend': (K.K_k, K.K_c), 'tech': (K.K_l, K.K_v, K.K_LSHIFT, K.K_RSHIFT), 'swap': (K.K_TAB,)}
PAD = {0: 'jump', 1: 'tech', 2: 'attack', 3: 'swap', 4: 'defend', 5: 'defend'}
YELLOW, WHITE, GREEN, REDC, GREY = '#f8d838', '#f8f8f8', '#58d854', '#f83800', '#bcbcbc'


class App:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.save = dict(best={}, muted=False, level=0)
        try:
            self.save.update(json.loads(SAVE.read_text()))
        except (OSError, ValueError):
            pass
        if not isinstance(self.save['best'], dict):            # saves from when there was one level
            self.save['best'] = {'castle': self.save['best']} if self.save['best'] else {}
        self.names = [f() for f in LEVELS]
        self.level = clamp(int(self.save['level']), 0, len(LEVELS) - 1)
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except (pygame.error, IndexError):
            dw, dh = 1280, 720
        k = max(1, min((dw - 40) // 960, (dh - 90) // 540))
        pygame.display.set_icon(icon(64))
        self.win = pygame.display.set_mode((960 * k, 540 * k), pygame.RESIZABLE)
        pygame.display.set_caption('Twin Spirit')
        self.sound = Sound()
        self.sound.muted = self.save['muted']
        self.sprites, self.shades, self.pads = {}, {}, {}
        self.running, self.screen, self.row, self.t = True, 'title', 0, 0.
        self.pressed, self.axis_held, self.cam, self.new_best = set(), False, 0., False
        self.game = Game(index=self.level)
        self.views = {}
        self.set_mode(SAMURAI)
        if self.sound.ok:
            for m in (SAMURAI, NINJA):
                self.sound.bank[m] = self.sound.effects(m)
        self.prepare()

    def prepare(self):
        """Draw and compose both worlds of the chosen level now, so TAB is instant."""
        L = self.names[self.level]
        for m in (SAMURAI, NINJA):
            if (m, self.level) not in self.views:
                self.views[(m, self.level)] = Obj(sky=art.sky(m, L.theme), layers=art.layers(m, L.theme), ground=art.ground(m, L))
            for tense in (False, True):
                if self.sound.ok and (m, L.root, tense) not in self.sound.songs:
                    self.sound.songs[(m, L.root, tense)] = self.sound.song(m, L.root, tense)

    def choose(self, i):
        self.level = self.save['level'] = i % len(LEVELS)
        self.prepare()

    def set_mode(self, mode):
        self.mode, self.s = mode, SCALE[mode]
        self.W, self.H = SIZE[mode]
        self.surf = pygame.Surface(SIZE[mode]).convert()

    def store(self):
        try:
            SAVE.write_text(json.dumps(self.save, indent=1))
        except OSError:
            pass

    # ---- main loop ---------------------------------------------------------------------------
    def run(self):
        clock, acc = pygame.time.Clock(), 0
        while self.running:
            dt = min(.1, clock.tick(60) / 1000)
            for e in pygame.event.get():
                self.event(e)
            acc += dt
            while acc >= 1 / 120:
                self.step(1 / 60)
                acc -= 1 / 60
            self.draw()
            self.present()
        self.store()
        pygame.quit()

    def present(self):
        ww, wh = self.win.get_size()
        k = min(ww / self.W, wh / self.H)
        if k >= 1 and int(k) > k * .8:
            k = int(k)
        size = (max(1, round(self.W * k)), max(1, round(self.H * k)))
        self.win.fill((0, 0, 0))
        self.win.blit(pygame.transform.scale(self.surf, size), ((ww - size[0]) // 2, (wh - size[1]) // 2))
        pygame.display.flip()

    # ---- input -------------------------------------------------------------------------------
    def event(self, e):
        play = self.screen == 'play'
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.JOYDEVICEADDED:
            j = pygame.joystick.Joystick(e.device_index)
            self.pads[j.get_instance_id()] = j
        elif e.type == pygame.JOYDEVICEREMOVED:
            self.pads.pop(e.instance_id, None)
        elif e.type == pygame.WINDOWFOCUSLOST and play:
            self.screen, self.row = 'pause', 0
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            elif k == pygame.K_m:
                self.sound.muted = self.save['muted'] = not self.sound.muted
            elif k in (pygame.K_ESCAPE, pygame.K_p):
                self.action('back')
            elif play:
                self.pressed |= {n for n, ks in KEYS.items() if k in ks}
            else:
                self.action('left' if k in LEFT else 'right' if k in RIGHT else 'up' if k in UP else 'down' if k in DOWN else 'ok' if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) else 'swap' if k == pygame.K_TAB else None)
        elif e.type == pygame.JOYBUTTONDOWN:
            if e.button == 7:
                self.action('back' if play else 'ok')
            elif play:
                self.pressed |= {PAD[e.button]} if e.button in PAD else set()
            else:
                self.action({0: 'ok', 1: 'back', 3: 'swap'}.get(e.button))
        elif e.type == pygame.JOYHATMOTION and not play:
            self.action({(0, 1): 'up', (0, -1): 'down', (-1, 0): 'left', (1, 0): 'right'}.get(e.value))
        elif e.type == pygame.JOYAXISMOTION and e.axis < 2 and not play:
            if abs(e.value) < .3:
                self.axis_held = False
            elif abs(e.value) > .7 and not self.axis_held:
                self.axis_held = True
                self.action((('left', 'right'), ('up', 'down'))[e.axis][e.value > 0])

    def options(self):
        if self.screen == 'pause':
            return [('Resume', self.resume), ('Last shrine', self.shrine), ('Start again', self.start), ('Quit to title', self.title)]
        more = [('Next level', self.next)] if self.game.index < len(LEVELS) - 1 else []
        return more + [('Play again', self.start), ('Title', self.title)]

    def next(self):
        self.choose(self.game.index + 1)
        self.start()

    def resume(self):
        self.screen = 'play'
        self.pressed.clear()

    def shrine(self):
        self.game.respawn()
        self.resume()

    def title(self):
        self.screen, self.row = 'title', 0

    def start(self):
        self.game = Game(self.mode, index=self.level)
        self.store()
        self.cam = 0.
        self.sound.play('start', self.mode)
        self.resume()

    def action(self, a):
        if not a:
            return
        if self.screen == 'play':
            if a == 'back' and not self.game.over:
                self.screen, self.row = 'pause', 0
            return
        self.sound.play('select', self.mode)
        if a == 'swap':
            if self.screen == 'title':
                self.set_mode(NINJA if self.mode == SAMURAI else SAMURAI)
        elif self.screen == 'title':
            if a == 'ok':
                self.start()
            elif a in ('left', 'right', 'up', 'down'):
                self.choose(self.level + (1 if a in ('right', 'down') else -1))
            elif a == 'back':
                self.running = False
        elif a in ('left', 'right'):
            pass
        elif a in ('up', 'down'):
            self.row = (self.row + (1 if a == 'down' else -1)) % len(self.options())
        elif a == 'ok':
            self.options()[self.row][1]()
        else:
            self.resume() if self.screen == 'pause' else self.title()

    def read_input(self):
        keys = pygame.key.get_pressed()
        on = lambda ks: any(keys[k] for k in ks)
        i = blank()
        i.x, i.y = on(RIGHT) - on(LEFT), on(DOWN) - on(UP)
        i.jump_held, i.defend_held = on(KEYS['jump']), on(KEYS['defend'])
        for j in self.pads.values():
            btn = lambda n: n < j.get_numbuttons() and j.get_button(n)
            ax = [j.get_axis(n) if j.get_numaxes() > n else 0 for n in (0, 1)]
            hat = j.get_hat(0) if j.get_numhats() else (0, 0)
            i.x += (ax[0] if abs(ax[0]) > .3 else 0) + hat[0]
            i.y += (ax[1] if abs(ax[1]) > .3 else 0) - hat[1]
            i.jump_held, i.defend_held = i.jump_held or btn(0), i.defend_held or btn(4) or btn(5)
        i.x, i.y = clamp(i.x, -1, 1), clamp(i.y, -1, 1)
        if self.game.freeze <= 0:              # presses made during hit-stop wait for the next live frame
            for n in self.pressed:
                setattr(i, n, True)
            self.pressed.clear()
        return i

    def step(self, dt):
        self.t += dt
        g = self.game
        if self.screen == 'play':
            g.update(dt, self.read_input())
            if g.p.mode != self.mode:
                self.set_mode(g.p.mode)
            for n in dict.fromkeys(g.sounds):
                self.sound.play(n, self.mode)
            g.sounds.clear()
            if g.over == 'lost' and g.over_t > 1.6:
                g.respawn()
                self.pressed.clear()
                self.cam = self.aim()
            elif g.over == 'won' and g.over_t > 2.6:
                self.new_best = g.t < self.save['best'].get(g.L.id, 1e9)
                if self.new_best:
                    self.save['best'][g.L.id] = round(g.t, 1)
                    self.store()
                self.screen, self.row = 'end', 0
            self.cam += (self.aim() - self.cam) * min(1, 6 * dt)
        tense = self.screen == 'play' and (g.duel or g.fight)
        self.sound.music(self.mode, None if self.screen in ('pause', 'end') or g.over and self.screen == 'play' else self.names[self.level].root, tense)

    def aim(self):
        p = self.game.p
        if self.game.fight:
            return clamp(p.x - 480, (self.game.L.arena.x0 - 1) * T, max((self.game.L.arena.x0 - 1) * T, (self.game.L.arena.x1 + 1) * T - 960))
        return clamp(p.x - 480 + p.face * 90, 0, self.game.w * T - 960)

    # ---- sprites -----------------------------------------------------------------------------
    def sprite(self, key, draw, flip=False, rot=0, zoom=1):
        full = (self.mode, key, flip, rot, zoom)
        got = self.sprites.get(full)
        if got is None:
            s = self.s * zoom
            n = int(200 * s)
            big = pygame.Surface((n, n), pygame.SRCALPHA)
            ox, oy = n // 2, int(n * .65)
            draw(Pen(big, self.mode, ox, oy, s, rot))
            img, box = finish(big, self.mode)
            x, y = box.x - ox, box.y - oy
            if flip:
                img, x = pygame.transform.flip(img, True, False), -(x + box.w)
            got = self.sprites[full] = (img, x, y)
        return got

    def put(self, spr, x, y, tint=None, add=False):
        img, ox, oy = spr
        if tint:
            img = img.copy()
            img.fill(tint, special_flags=pygame.BLEND_RGB_ADD if add else pygame.BLEND_RGB_MULT)
        self.surf.blit(img, (math.floor(x) + ox, math.floor(y) + oy))

    def txt(self, s, x, y, col=WHITE, align=0, size=1):
        img = text(s, quant(col, self.mode), size)
        self.surf.blit(img, (int(x - img.get_width() * align), int(y)))

    def box(self, x, y, w, h, col='#000000', edge=None):
        if edge:
            self.surf.fill(quant(edge, self.mode), (x - 1, y - 1, w + 2, h + 2))
        self.surf.fill(quant(col, self.mode), (x, y, w, h))

    def dim(self):
        self.surf.fill((60, 50, 80), special_flags=pygame.BLEND_RGB_MULT)

    def shade(self, w, h, amount):
        key = (self.mode, w, h, amount)
        if key not in self.shades:
            self.shades[key] = art.shade(w, h, self.mode, amount)
        return self.shades[key]

    # ---- screens -----------------------------------------------------------------------------
    def draw(self):
        if self.screen == 'title':
            self.draw_title()
            return
        self.draw_world()
        if self.screen == 'play':
            self.draw_hud()
        else:
            self.dim()
            self.draw_pause() if self.screen == 'pause' else self.draw_end()

    def backdrop(self, cam):
        v = self.views[(self.mode, self.level)]
        self.surf.blit(v.sky, (0, 0))
        for img, k in v.layers:
            w = img.get_width()
            x = -int(cam * k * self.s) % w - w
            while x < self.W:
                self.surf.blit(img, (x, 0))
                x += w

    def draw_title(self):
        hi, cx = self.mode == SAMURAI, self.W // 2
        self.backdrop(self.t * 60)
        s = self.s
        self.surf.fill(quant('#201020' if hi else '#000000', self.mode), (0, int(440 * s), self.W, self.H))
        self.txt('Twin', cx, 60 * s, YELLOW, .5, 5 if hi else 3)
        self.txt('Spirit', cx, 160 * s, YELLOW, .5, 5 if hi else 3)
        if hi:
            self.put(self.sprite('t', lambda p: art.fighter(p, 'samurai', 'idle'), zoom=2.4), cx, 440 * s)
        else:
            self.put(self.sprite('t', lambda p: art.ninja(p, 'idle'), zoom=2.8), cx, 440 * s)
        if self.t % 1 < .65:
            self.txt('Press Enter', cx, 453 * s, WHITE, .5)
        L = self.names[self.level]
        best = self.save['best'].get(L.id)
        self.txt(f'<  {self.level + 1}. {L.name}  >', cx, 485 * s, YELLOW, .5)
        self.txt(('Best ' + clock(best) + '   ' if best else '') + 'TAB: ' + ('Samurai, 16-bit' if hi else 'Ninja, 8-bit'), cx, 514 * s, GREY, .5)

    def menu(self, y):
        for n, (label, _) in enumerate(self.options()):
            on = n == self.row
            self.txt(('> ' if on else '  ') + label, self.W // 2 - 42, y + n * 12, YELLOW if on else WHITE)

    def draw_pause(self):
        cx = self.W // 2
        self.txt('Paused', cx, 10, YELLOW, .5, 2)
        self.menu(34)
        rows = [('Move, climb', 'Arrows', 'Stick'), ('Jump', 'Space', 'A'), ('Attack', 'J or X', 'X'), ('Defend: smoke / guard', 'K or C', 'RB'), ('Tech: hook / dash', 'L or Shift', 'B'), ('Change spirit', 'Tab', 'Y')]
        x = cx - 140
        for n, (a, b, c) in enumerate(rows):
            y = 92 + n * 11
            self.txt(a, x, y, GREY); self.txt(b, x + 150, y); self.txt(c, x + 240, y)
        self.txt('F11 fullscreen   M sound', cx, self.H - 14, GREY, .5)

    def draw_end(self):
        g, cx = self.game, self.W // 2
        self.txt('Peace, at last' if g.index == len(LEVELS) - 1 else g.L.name, cx, 10, YELLOW, .5, 2)
        x = cx - 120
        for n, (key, name, how) in enumerate(g.L.goals):
            self.txt(name, x, 38 + n * 12, GREY); self.txt(how.get(g.solved.get(key), '-'), x + 88, 38 + n * 12)
        s = g.stats
        self.txt(f'Time {clock(g.t)}' + ('  New best!' if self.new_best else ''), cx, 96, GREEN, .5)
        self.txt(f'Spotted {s.spotted}  Defeated {s.kills}  Deaths {s.deaths}  Changes {s.swaps}', cx, 110, WHITE, .5)
        self.menu(128)

    # ---- the level ---------------------------------------------------------------------------
    def draw_world(self):
        g, s, p, surf = self.game, self.s, self.game.p, self.surf
        cam = math.floor(self.cam * s) / s
        if g.shake:
            cam += math.sin(g.shake * 60) * g.shake * 8
        X, Y = lambda x: (x - cam) * s, lambda y: y * s
        self.backdrop(cam)
        surf.blit(self.views[(self.mode, self.level)].ground, (0, 0), (int(cam * s), 0, self.W, self.H))
        pen = Pen(surf, self.mode, -cam * s, 0)
        near = lambda x, m=80: cam - m < x < cam + 960 + m
        hi = self.mode == SAMURAI
        # darkness
        dim = [(a * T, b * T, c * T, d * T) for a, b, c, d in g.darks]
        for l in g.lamps:
            if not l.lit:
                dim.append((l.x0, l.top, l.x1, FLOOR * T))
        for a, b, c, d in dim:
            if c > cam and a < cam + 960:
                x0, x1, y0, y1 = round(X(a)), round(X(c)), round(Y(b)), round(Y(d))
                surf.blit(self.shade(x1 - x0, y1 - y0, .8 if any(r[0] * T <= a < r[1] * T for r in g.L.rooms) else .7), (x0, y0))
        # doors, bamboo, posts
        for tx in range(max(0, int(cam // T)), min(g.w, int(cam // T) + 34)):
            for ty in range(H):
                c, x, y = g.grid[tx][ty], tx * T, ty * T
                if c == 'B':
                    for k in (2, 12, 21):
                        pen.rect(x + k, y, 7, 30, '#78a848' if hi else '#00a800'); pen.rect(x + k, y, 2, 30, '#c0e080' if hi else '#b8f818'); pen.rect(x + k - 1, y + 24, 9, 2, '#38582c' if hi else '#005800')
                elif c in 'GKX':
                    pen.rect(x, y, 30, 30, '#6c3c28' if hi else '#881400'); pen.rect(x + 14, y, 2, 30, '#38201c' if hi else '#000000'); pen.rect(x, y + 12, 30, 5, '#c89840' if hi else '#f8b800')
                elif c == 'i':
                    pen.rect(x, y, 30, 30, '#90c8e8' if hi else '#3cbcfc'); pen.rect(x, y, 30, 5, '#f8f8f8'); pen.line(x + 6, y + 24, x + 16, y + 10, 2, '#d8f0f8' if hi else '#a4e4fc')
                elif c == 'b' and self.names[self.level].grid[tx][ty] == 'r':
                    art.timber(pen, x, y, hi)
        for a, b in g.L.fires:
            if near(a * T, 200):
                for k in range((b - a) * 3):
                    x, h = a * T + k * 10, 58 + 34 * math.sin(self.t * 9 + k * 2.1) + 8 * math.sin(self.t * 23 + k)
                    for w, m, col in ((9, 1, '#e04018'), (6, .7, '#f89020'), (3, .4, '#f8f080')):
                        pen.poly((x + 5 - w, 420, x + 5 + w, 420, x + 5 + math.sin(self.t * 7 + k) * 4, 420 - h * m), col)
        for q in g.posts:
            if near(q.x, 200):
                self.draw_post(q, pen, hi)
        for x, y in g.rings:
            if near(x):
                pen.line(x, y - 60, x, y - 8, 2, GREY)
                pygame.draw.circle(surf, quant(YELLOW, self.mode), (X(x), Y(y)), 9 * s, max(1, round(3 * s)))
        for l in g.lamps:
            if near(l.x):
                pen.line(l.x, l.top, l.x, l.y - 14, 2, DARKC)
                pen.ell(l.x, l.y, 11, 14, '#f86030' if l.lit else '#383040'); pen.rect(l.x - 7, l.y - 15, 14, 4, DARKC); pen.rect(l.x - 7, l.y + 11, 14, 4, DARKC)
                if l.lit:
                    pen.ell(l.x, l.y, 5, 8, '#f8e8a0')
        for e in g.foes:
            if near(e.x):
                self.draw_foe(e, X, Y, pen)
        self.draw_player(X, Y, pen)
        for sh in g.shots:
            if sh.kind == 'star':
                n = int(g.t * 30) % 3
                self.put(self.sprite(('star', n), lambda q: art.star(q, n)), X(sh.x), Y(sh.y))
            else:
                r = round(math.atan2(sh.vy, sh.vx) * 8) / 8
                self.put(self.sprite('arrow', art.arrow, rot=r), X(sh.x), Y(sh.y))
        for q in g.parts:
            n = max(1, round(q.size * s * (.4 + .6 * q.t / q.life)))
            surf.fill(quant(q.col, self.mode), (int(X(q.x)), int(Y(q.y)), n, n))
        self.weather(cam)
        for m in g.msgs:
            lines = wrap(m.text, 26)
            w = max(map(len, lines)) * 3 + 3
            x, y = clamp(X(m.x), w + 2, self.W - w - 2), max(36, Y(m.y))
            self.box(int(x - w), int(y - 3), 2 * w, 9 * len(lines) + 4)
            for n, line in enumerate(lines):
                self.txt(line, x, y + n * 9, m.col, .5)

    def draw_post(self, q, pen, hi):
        """Things a katana can cut or strike, and what hangs from them."""
        g, wood, rope = self.game, '#b07840' if hi else '#ac7c00', '#e8d0a0' if hi else '#fce0a8'
        k = g.works[q.work]
        if q.kind == 'post':
            if q.hp > 0:
                pen.rect(q.x - 5, 300, 10, 120, wood)
                if q.hp < q.max:
                    pen.poly((q.x - 6, 378, q.x + 6, 370, q.x + 6, 384, q.x - 6, 392), '#000000')
        elif q.kind == 'bell':
            a = math.sin(self.t * 14) * 5 if k.done or q.hp < q.max else 0
            x, y = q.x + a, 300
            pen.line(q.x, 290, x, y, 3, rope)
            pen.poly((x - 14, y, x + 14, y, x + 20, y + 58, x + 25, y + 66, x - 25, y + 66, x - 20, y + 58), '#a88030' if hi else '#ac7c00'); pen.rect(x - 19, y + 44, 38, 4, '#f0d070' if hi else '#f8d878'); pen.rect(x - 10, y + 6, 4, 34, '#f0d070' if hi else '#f8d878')
        else:
            pen.rect(q.x - 5, q.y - 60, 10, 60, wood); pen.rect(q.x - 9, q.y - 40, 18, 6, rope)
            if not k.done and k.lay:                       # the raised span and its rope
                xs = [x for x in range(g.w) if g.grid[x][FLOOR] == 'r']
                x = (xs[-1] + 1) * T
                pen.line(q.x, q.y - 37, x - 8, 60, 2, rope); pen.rect(x - 14, 50, 14, 370, wood); pen.rect(x - 14, 50, 4, 370, '#d09860' if hi else '#fca044')
            if not k.done and k.drop:                      # cargo over the deck
                x = (k.drop[0] + k.drop[1]) / 2 * T
                pen.path((q.x, q.y - 37, q.x, 40, x, 40, x, 110), 2, rope)
                for a in (-150, -50, 50):
                    pen.rect(x + a, 110, 98, 54, wood); pen.rect(x + a, 110, 98, 5, '#d09860' if hi else '#fca044'); pen.line(x + a + 4, 160, x + a + 94, 114, 4, '#5c3424' if hi else '#503000')

    def weather(self, cam):
        """Rain over the harbour, snow on the mountain, embers round the tower. Only out of doors."""
        L, s = self.game.L, self.s
        if L.theme == 'sunset':
            return
        inside = [(int((a * T - cam) * s), int((b * T - cam) * s), top * T * s) for a, b, top in L.rooms]
        windy = [(int((a * T - cam) * s), int((b * T - cam) * s)) for a, b, _ in L.winds]
        for n in range(90):
            r, k, n0 = n * 7919 % 997 / 997, .6 + n % 5 * .15, n * 5501 % 983
            if L.theme == 'harbour':
                x, y, w, h, col = (n0 - cam * k - self.t * 90 * k) % 960, (r * 540 + self.t * 700 * k) % 540, 1, 5, '#b0d0d8' if self.mode == SAMURAI else '#6888fc'
            elif L.theme == 'snow':
                x, y, w, h, col = (n0 - cam * k - self.t * 60 * k + math.sin(self.t + n) * 14) % 960, (r * 540 + self.t * 70 * k) % 540, 1, 1, WHITE
            else:
                x, y, w, h, col = (n0 - cam * k + math.sin(self.t * 2 + n) * 20) % 960, (r * 540 - self.t * 60 * k) % 540, 1, 1, '#f8a030'
            x, y = int(x * s), int(y * s)
            if any(a <= x < b and y > top for a, b, top in inside):
                continue
            if any(a <= x < b and y < 420 * s for a, b in windy):
                x, w, h, col = int((n0 - cam - self.t * 900 * k) % 960 * s), 14, 1, WHITE
                if not any(a <= x < b for a, b in windy):
                    continue
            self.surf.fill(quant(col, self.mode), (x, y, w, h))

    def draw_foe(self, e, X, Y, pen):
        pose, step = 'idle', 0
        if e.asleep:
            pose = 'asleep'
        elif e.state in ('wind', 'stagger'):
            pose = 'raise' if e.move == 'slam' and e.state == 'wind' else e.state
        elif e.state == 'strike' or e.state == 'recover' and e.t > .3:
            pose = 'strike'
        elif int(e.walk * 2) != getattr(e, 'seen_walk', None):
            pose, step = 'run', int(e.walk) % 4
        e.seen_walk = int(e.walk * 2)
        if e.state == 'blink':
            return
        if e.state == 'leap':
            pose = 'jump'
        look = 'shade' if e.form == 'shade' else e.kind
        zoom = 1.3 if e.w > 30 else 1.1 if e.kind == 'captain' else 1
        y = e.y
        if e.kind in BOSS and e.state == 'strike' and e.move == 'slam':
            y -= math.sin(clamp(e.t / .5, 0, 1) * math.pi) * 90
        guarding = e.kind == 'shield' and e.state not in ('wind', 'strike', 'stagger', 'recover')

        def figure(q):
            art.fighter(q, look, pose, step)
            if guarding:
                art.shield(q)
        spr = self.sprite((look, pose, step, guarding), figure, e.face < 0, zoom=zoom)
        blink = e.state == 'wind' and int(e.t * 20) % 2
        warn = (150, 0, 0) if e.move == 'slam' and e.kind in BOSS else (70, 70, 40)
        self.put(spr, X(e.x), Y(y), (200, 200, 200) if e.flash > 0 else warn if blink else None, True)
        top = Y(y - e.h - 22)
        if e.asleep:
            self.txt('z' * (1 + int(self.t * 2) % 3), X(e.x + 10), Y(e.y - 44), GREY)
        elif e.key:
            self.txt('Key', X(e.x), top, YELLOW, .5)
        if e.state == 'stagger':
            self.txt('*', X(e.x) + math.sin(self.t * 9) * 5, top, YELLOW, .5)
        elif e.passive or e.kind in BIG:
            if e.kind in BOSS and self.game.fight and e.lost > .25:
                self.txt('?', X(e.x), top, YELLOW, .5)
        elif e.alert > 0:
            self.txt('!', X(e.x), top, REDC, .5)
        elif e.notice > .05:
            self.txt('?', X(e.x), top, YELLOW, .5)

    def draw_player(self, X, Y, pen):
        g, p = self.game, self.game.p
        if g.over == 'lost' or p.inv > 0 and p.hurt <= 0 and int(p.inv * 16) % 2:
            return
        n = int(p.walk) % 4
        moving = p.ground and abs(p.vx) > 25
        if p.mode == NINJA:
            pose = 'zip' if p.zip else 'hang' if p.hang else 'crouch' if p.crouch else ('stab' if p.stab else 'throw') if p.atk > 0 else 'climb' if p.cling else 'run' if moving else 'jump' if not p.ground else 'idle'
            n = n if pose in ('run', 'climb', 'hang', 'crouch') else int(self.t * 5) % 2
            spr = self.sprite(('ninja', pose, n), lambda q: art.ninja(q, pose, n), p.face < 0)
            if p.zip:
                pen.line(p.x, p.y - 36, *p.zip, 2, GREY)
            self.put(spr, X(p.x), Y(p.y), (90, 90, 130) if p.hidden else None)
            if p.hidden:                       # only the eyes show
                y = p.y - (18 if p.crouch else 33)
                self.surf.fill((248, 248, 248), (int(X(p.x + p.face * 6)), int(Y(y)), 2, 1))
        else:
            pose = 'dash' if p.dash > 0 else ('wind' if p.atk > .15 else 'strike') if p.atk > 0 else 'guard' if p.guard else 'stagger' if p.hurt > 0 else 'run' if moving else 'jump' if not p.ground else 'idle'
            n = n if pose == 'run' else 0
            self.put(self.sprite(('samurai', pose, n), lambda q: art.fighter(q, 'samurai', pose, n), p.face < 0), X(p.x), Y(p.y))
            if 0 < p.atk < .15:                # sword trail
                pts = [(p.x + p.face * (14 + math.cos(a) * 50), p.y - 30 + math.sin(a) * 44) for a in (-1.1, -.7, -.3, .1, .5)]
                inner = [(p.x + p.face * (14 + math.cos(a) * 40), p.y - 30 + math.sin(a) * 32) for a in (.5, .1, -.3, -.7, -1.1)]
                pygame.draw.polygon(self.surf, quant('#f8f8f8', self.mode), [(X(x), Y(y)) for x, y in pts + inner])

    def draw_hud(self):
        g, p = self.game, self.game.p
        ninja = p.mode == NINJA
        for n in range(HEALTH):
            self.box(5 + n * 9, 5, 7, 7, REDC if n < p.hp else '#000000', WHITE)
        self.txt('Ninja' if ninja else 'Samurai', 5, 16, WHITE)
        k = 1 - p.swap / SWAP_CD
        self.box(5, 27, 52, 3, '#000000', GREY)
        self.box(5, 27, int(52 * k), 3, GREEN if k >= 1 else GREY)
        self.txt('Tab', 62, 24, GREEN if k >= 1 else GREY)
        if ninja:
            self.txt(f'Smoke {p.smokes}', self.W - 4, 5, WHITE, 1)
            if p.hidden:
                self.txt('Hidden', self.W - 4, 16, '#6888fc', 1)
        elif g.duel:
            self.txt('Duel', self.W - 4, 5, YELLOW, 1)
        if p.key:
            self.txt('Key', self.W - 4, 27, YELLOW, 1)
        foe = next((e for e in g.foes if e.kind in BOSS and g.fight or e.kind == 'captain' and g.duel), None)
        if foe:
            w = self.W // 3
            x = (self.W - w) // 2
            self.txt(g.L.boss if foe.kind in BOSS else 'Captain of the gate' if g.index == 0 else 'The champion', self.W // 2, 4, WHITE, .5)
            self.box(x, 15, w, 4, '#000000', WHITE); self.box(x, 15, int(w * foe.hp / foe.max), 4, REDC)
        elif not g.over:
            tx = p.x / T
            hint = next((h[2] if ninja else h[3] for h in g.L.hints if h[0] <= tx < h[1] and (h[0] != 153 or p.y < 8 * T)), None)
            if hint:
                lines = wrap(hint, self.W // 6 - 6)
                y = self.H - 6 - 10 * len(lines)
                self.box(0, y - 4, self.W, self.H - y + 4)
                for n, line in enumerate(lines):
                    self.txt(line, self.W // 2, y + n * 10, YELLOW, .5)
        if g.over == 'lost':
            self.txt('Your spirit returns to the shrine', self.W // 2, self.H // 2 - 20, WHITE, .5)


DARKC = art.DARK


def clock(t):
    return f'{int(t // 60)}:{t % 60:04.1f}'
