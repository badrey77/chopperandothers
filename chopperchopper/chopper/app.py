"""Window, input, menus and rendering. TAB swaps between the 8-bit and 16-bit machine at any time."""
import json
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace as Obj

import pygame

from . import scenery, sprites
from .data import CHOPPERS, DIFFS, FOES, LEVELS, WATER
from .game import SKID, Game
from .icon import icon
from .pixel import SCALE, SIZE, Pen, finish, quant, text, wrap
from .sound import Sound
from .world import World, clamp

# A packaged exe unpacks to a temp folder, so its save goes beside the exe instead.
SAVE = (Path(sys.executable).parent if getattr(sys, 'frozen', False)
        else Path(__file__).resolve().parent.parent) / 'save.json'
K = pygame
LEFT, RIGHT = (K.K_LEFT, K.K_a, K.K_q), (K.K_RIGHT, K.K_d)
UP, DOWN = (K.K_UP, K.K_w, K.K_z), (K.K_DOWN, K.K_s)          # Q and Z cover AZERTY keyboards
FIRE, MISSILE, BOMB = (K.K_SPACE, K.K_j), (K.K_x, K.K_k), (K.K_c, K.K_l)
YELLOW, WHITE, GREEN, REDC, GREY = '#f8d838', '#f8f8f8', '#58d854', '#f83800', '#bcbcbc'
SKINS = ['#f0c8a0', '#c68e62', '#8d5a3a']
SMOKE = {'dark': '#383440', 'light': '#d8d4cc', 'dust': '#c8b890', 'blood': '#a01828'}


class App:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.save = dict(mode=16, chopper=0, diff=1, open=1, best={}, muted=False)
        try:
            self.save.update(json.loads(SAVE.read_text()))
        except (OSError, ValueError):
            pass
        self.mode = self.save['mode'] if self.save['mode'] in (8, 16) else 16
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except (pygame.error, IndexError):
            dw, dh = 1280, 720
        k = max(1, min((dw - 40) // 960, (dh - 90) // 540))
        pygame.display.set_icon(icon(64))
        self.win = pygame.display.set_mode((960 * k, 540 * k), pygame.RESIZABLE)
        pygame.display.set_caption('Chopper Rescue')
        self.sound = Sound()
        self.sound.muted = self.save['muted']
        self.sprites, self.scenes, self.worlds = {}, {}, {}
        self.screen, self.t, self.row = 'title', 0, 0
        self.level = min(self.save['open'], len(LEVELS)) - 1
        self.game, self.result, self.running, self.wx = None, None, True, 0
        self.pads, self.axis_held = {}, False
        R = random.Random(2)
        self.specks = [(R.random(), R.random(), R.uniform(.4, 1), R.uniform(0, 6)) for _ in range(110)]
        self.set_mode(self.mode)

    def set_mode(self, mode):
        self.mode, self.s = mode, SCALE[mode]
        self.W, self.Hp = SIZE[mode]
        self.surf = pygame.Surface(SIZE[mode]).convert()
        self.save['mode'] = mode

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
            while acc >= 1 / 120:              # at most one step late, never a spiral
                self.step(1 / 60)
                acc -= 1 / 60
            self.draw()
            self.present()
        self.store()
        pygame.quit()

    def present(self):
        ww, wh = self.win.get_size()
        k = min(ww / self.W, wh / self.Hp)
        if k >= 1 and int(k) > k * .8:
            k = int(k)
        size = (max(1, round(self.W * k)), max(1, round(self.Hp * k)))
        self.win.fill((0, 0, 0))
        self.win.blit(pygame.transform.scale(self.surf, size), ((ww - size[0]) // 2, (wh - size[1]) // 2))
        pygame.display.flip()

    # ---- input -------------------------------------------------------------------------------
    def event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.JOYDEVICEADDED:
            j = pygame.joystick.Joystick(e.device_index)
            self.pads[j.get_instance_id()] = j
        elif e.type == pygame.JOYDEVICEREMOVED:
            self.pads.pop(e.instance_id, None)
        elif e.type == pygame.WINDOWFOCUSLOST and self.screen == 'play':
            self.screen = 'pause'
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_TAB:
                self.set_mode(8 if self.mode == 16 else 16)
                self.sound.play('select', self.mode)
            elif k == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            elif k == pygame.K_m:
                self.sound.muted = self.save['muted'] = not self.sound.muted
            else:
                act = 'left' if k in LEFT else 'right' if k in RIGHT else 'up' if k in UP else 'down' if k in DOWN else \
                    'ok' if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) else 'back' if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE) else 'pause' if k == pygame.K_p else None
                self.action(act)
        elif e.type == pygame.JOYBUTTONDOWN:
            if self.screen == 'play':
                self.action('pause' if e.button == 7 else None)
            elif e.button == 6:
                self.set_mode(8 if self.mode == 16 else 16)
            else:
                self.action({0: 'ok', 1: 'back', 7: 'ok'}.get(e.button))
        elif e.type == pygame.JOYHATMOTION and self.screen != 'play':
            self.action({(-1, 0): 'left', (1, 0): 'right', (0, 1): 'up', (0, -1): 'down'}.get(e.value))
        elif e.type == pygame.JOYAXISMOTION and e.axis < 2 and self.screen != 'play':
            if abs(e.value) < .3:
                self.axis_held = False
            elif abs(e.value) > .7 and not self.axis_held:
                self.axis_held = True
                self.action((('left', 'right'), ('up', 'down'))[e.axis][e.value > 0])

    def action(self, a):
        if not a:
            return
        s, S = self.screen, self.save
        d = {'left': -1, 'right': 1, 'up': -1, 'down': 1}.get(a, 0)
        if s == 'play':
            if a in ('pause', 'back'):
                self.screen, self.row = 'pause', 0
            return
        self.sound.play('select', self.mode)
        if s == 'title':
            if a == 'ok':
                self.screen = 'hangar'
            elif a == 'back':
                self.running = False
            elif d:
                self.set_mode(8 if self.mode == 16 else 16)
        elif s == 'hangar':
            if d:
                S['chopper'] = (S['chopper'] + d) % len(CHOPPERS)
            elif a == 'ok':
                self.screen = 'missions'
            elif a == 'back':
                self.screen = 'title'
        elif s == 'missions':
            if a in ('left', 'right'):
                self.level = (self.level + d) % len(LEVELS)
            elif d:
                S['diff'] = clamp(S['diff'] - d, 0, len(DIFFS) - 1)
            elif a == 'ok' and self.level < S['open']:
                self.start(self.level)
            elif a == 'back':
                self.screen = 'hangar'
        elif s in ('pause', 'debrief'):
            opts = self.options()
            if d:
                self.row = (self.row + d) % len(opts)
            elif a == 'ok':
                opts[self.row][1]()
            elif s == 'pause':
                self.screen = 'play'
            else:
                self.to_missions()

    def options(self):
        if self.screen == 'pause':
            return [('Resume', lambda: setattr(self, 'screen', 'play')), ('Restart', lambda: self.start(self.game.index)), ('Quit mission', self.to_missions)]
        won, last = self.game.over.won, self.game.index == len(LEVELS) - 1
        opts = [('Next mission', lambda: self.start(self.game.index + 1))] if won and not last else []
        return opts + [('Fly again', lambda: self.start(self.game.index)), ('Change chopper', self.to_hangar), ('Mission select', self.to_missions)]

    def to_missions(self):
        self.screen, self.game = 'missions', None

    def to_hangar(self):
        self.screen, self.game = 'hangar', None

    def start(self, i):
        self.level = i
        self.game = Game(i, self.save['diff'], self.save['chopper'])
        self.screen = 'play'
        self.sound.play('start', self.mode)
        self.store()

    def read_input(self):
        keys = pygame.key.get_pressed()
        on = lambda ks: any(keys[k] for k in ks)
        i = Obj(x=on(RIGHT) - on(LEFT), y=on(DOWN) - on(UP), fire=on(FIRE), missile=on(MISSILE), bomb=on(BOMB))
        for j in self.pads.values():
            btn = lambda n: n < j.get_numbuttons() and j.get_button(n)
            ax = [j.get_axis(n) if j.get_numaxes() > n else 0 for n in (0, 1)]
            hat = j.get_hat(0) if j.get_numhats() else (0, 0)
            i.x += (ax[0] if abs(ax[0]) > .2 else 0) + hat[0]
            i.y += (ax[1] if abs(ax[1]) > .2 else 0) - hat[1]
            i.fire, i.missile, i.bomb = i.fire or btn(0), i.missile or btn(2) or btn(5), i.bomb or btn(1) or btn(4)
        i.x, i.y = clamp(i.x, -1, 1), clamp(i.y, -1, 1)
        return i

    def step(self, dt):
        self.t += dt
        g, snd = self.game, self.sound
        if self.screen == 'play':
            g.update(dt, self.read_input())
            self.wx += g.wind * dt
            for n in dict.fromkeys(g.sounds):
                snd.play(n, self.mode)
            g.sounds.clear()
            if g.over and g.over_t > (3.2 if g.over.won else 2):
                self.debrief()
        in_play = self.screen == 'play'
        snd.rotor(self.mode, .2 + min(1, math.hypot(g.p.vx, g.p.vy) / 300) if in_play and g.p.dead <= 0 else 0)
        if in_play:
            snd.music(self.mode, None if g.over else g.L['root'], bool(g.boss))
        else:
            snd.music(self.mode, 43 if self.screen in ('title', 'hangar', 'missions') else None)

    def debrief(self):
        g, S = self.game, self.save
        self.result = False
        if g.over.won:
            S['open'] = max(S['open'], min(len(LEVELS), g.index + 2))
            self.result = g.score > S['best'].get(g.L['id'], 0)
            if self.result:
                S['best'][g.L['id']] = g.score
            self.store()
        self.screen, self.row = 'debrief', 0

    # ---- sprite and scene caches -------------------------------------------------------------
    def sprite(self, key, draw, flip=False, rot=0, sx=1, zoom=1):
        full = (self.mode, key, flip, rot, sx, zoom)
        got = self.sprites.get(full)
        if got is None:
            s = self.s * zoom
            w, h = int(440 * s), int(330 * s)
            big = pygame.Surface((w, h), pygame.SRCALPHA)
            ox, oy = w // 2, int(h * .62)
            draw(Pen(big, self.mode, ox, oy, s, rot, sx))
            img, box = finish(big, self.mode)
            x, y = box.x - ox, box.y - oy
            if flip:
                img, x = pygame.transform.flip(img, True, False), -(x + box.w)
            got = self.sprites[full] = (img, x, y)
        return got

    def put(self, spr, x, y, lit=False):
        img, ox, oy = spr
        if lit:
            img = img.copy()
            img.fill((70, 70, 70), special_flags=pygame.BLEND_RGB_ADD)
        self.surf.blit(img, (math.floor(x) + ox, math.floor(y) + oy))

    def scene(self, i):
        key = (i, self.mode)
        if key not in self.scenes:
            L = LEVELS[i]
            if i not in self.worlds:
                self.worlds[i] = World(L)
            if len(self.scenes) > 6:
                self.scenes.pop(next(iter(self.scenes)))
            self.scenes[key] = Obj(sky=scenery.build_sky(L, self.mode), layers=scenery.build_layers(L, self.mode), ground=scenery.build_ground(self.worlds[i], self.mode))
        return self.scenes[key]

    def chopper(self, idx, x, y, tilt=0, spin=0, face=1, sx=1, zoom=1):
        kind = CHOPPERS[idx]['id']
        steps = 12 if self.mode == 16 else 6                       # fewer rotation frames on the older machine
        rot = round(tilt * face * steps) / steps
        if CHOPPERS[idx].get('size'):
            zoom *= .88
        self.put(self.sprite(('ch', kind, spin), lambda p: sprites.chopper(p, kind, spin), face < 0, rot, sx, zoom), x, y)

    # ---- drawing helpers ---------------------------------------------------------------------
    def txt(self, s, x, y, col=WHITE, align=0, size=1):
        """align: 0 left, .5 centre, 1 right."""
        img = text(s, quant(col, self.mode), size)
        self.surf.blit(img, (int(x - img.get_width() * align), int(y)))

    def box(self, x, y, w, h, col='#000000', edge=None):
        r = pygame.Rect(int(x), int(y), int(w), int(h))
        self.surf.fill(quant(col, self.mode), r)
        if edge:
            pygame.draw.rect(self.surf, quant(edge, self.mode), r, 1)

    def panel(self, x, y, w, h):
        self.box(x, y, w, h, '#101830' if self.mode == 16 else '#000000', '#f8f8f8')
        if self.mode == 16:
            self.box(x + 2, y + 2, w - 4, 1, '#5870a8')
            pygame.draw.rect(self.surf, quant('#5870a8', 16), (int(x) + 1, int(y) + 1, int(w) - 2, int(h) - 2), 1)

    def flag(self, nation, x, y):
        b = lambda *a: self.box(x + a[0], y + a[1], a[2], a[3], a[4])
        b(-1, -1, 17, 12, '#000000')
        if nation == 'USA':
            for i in range(5):
                b(0, i * 2, 15, 2, '#d82838' if i % 2 == 0 else '#f8f8f8')
            b(0, 0, 7, 5, '#2038a0')
        elif nation == 'EUROPE':
            b(0, 0, 15, 10, '#2038a0')
            for i in range(8):
                b(7 + round(3.4 * math.cos(i * math.pi / 4)), 4 + round(3.4 * math.sin(i * math.pi / 4)), 1, 1, '#f8d838')
        elif nation == 'USSR':
            b(0, 0, 15, 10, '#d82020'); b(2, 2, 3, 1, '#f8d838'); b(3, 1, 1, 4, '#f8d838')
        elif nation == 'UK':
            b(0, 0, 15, 10, '#2038a0'); b(0, 3, 15, 4, '#f8f8f8'); b(5, 0, 5, 10, '#f8f8f8'); b(0, 4, 15, 2, '#d82838'); b(6, 0, 3, 10, '#d82838')
        else:
            b(0, 0, 15, 10, '#f8f8f8')
            pygame.draw.circle(self.surf, quant('#d82838', self.mode), (int(x) + 7, int(y) + 5), 3)

    def backdrop(self, i, cam):
        sc = self.scene(i)
        self.surf.blit(sc.sky, (0, 0))
        for par, img in sc.layers:
            w = img.get_width()
            x = -int(cam * self.s * par) % w - w
            while x < self.W:
                self.surf.blit(img, (x, 0))
                x += w
        return sc

    def sea(self, cam):
        s, pts = self.s, []
        for px in range(0, self.W + 4, 4):
            x = px / s + cam
            pts.append((px, int((WATER + 2 + math.sin(x * .021 + self.t * 1.6) * 4 + math.sin(x * .047 - self.t * 1.1) * 3) * s)))
        pygame.draw.polygon(self.surf, quant('#1c4c5c' if self.mode == 16 else '#004058', self.mode), pts + [(self.W + 4, self.Hp), (0, self.Hp)])
        for k, c in enumerate(('#e0f8f0', '#5c98a0', '#306070')):
            pygame.draw.lines(self.surf, quant(c, self.mode), False, [(x, y + k * (6 if self.mode == 16 else 5)) for x, y in pts], 1)

    def weather(self, level, cam):
        kind, t, W, H = level['weather'], self.t, self.W, self.Hp
        S, n = self.surf, 110 if self.mode == 16 else 45
        for fx, fy, z, ph in self.specks[:n]:
            if kind == 'rain':
                x, y = fx * W + (-60 * t - cam * self.s + self.wx * .5) * z, fy * H + 460 * z * t
                a = (x % W, y % H)
                pygame.draw.line(S, quant('#b0d0d0', self.mode), a, (a[0] - 2, a[1] + 7 * z))
            elif kind == 'dust':
                x, y = fx * W + (-150 * t - cam * self.s + self.wx * 1.4) * z, fy * H + math.sin(t * 2 + ph) * 4
                S.fill(quant('#ffe8b0', self.mode), (x % W, y % H, 3 + int(6 * z), 1))
            elif kind == 'snow':
                x, y = fx * W + (-22 * t - cam * self.s + self.wx * .5) * z + math.sin(t * 2 + ph) * 5, fy * H + 44 * z * t
                S.fill((255, 255, 255), (x % W, y % H, 1 + (z > .7), 1 + (z > .7)))
            else:
                x, y = fx * W - cam * self.s * z + math.sin(t * 3 + ph) * 5, fy * H - 28 * z * t
                S.fill(quant('#f8a850' if z > .7 else '#e45c10', self.mode), (x % W, y % H, 1, 1))

    # ---- screens -----------------------------------------------------------------------------
    def draw(self):
        getattr(self, 'draw_' + ('world_and_menu' if self.screen in ('play', 'pause', 'debrief') else self.screen))()

    def scenic(self, i, chopper_x=.72, chopper_y=.42):
        """Menu background: the level scrolls by under the chosen chopper."""
        cam = 700 + self.t * 60 % (LEVELS[i]['width'] - 1700)
        sc = self.backdrop(i, cam)
        self.surf.blit(sc.ground, (-int(cam * self.s), 0))
        if LEVELS[i]['id'] == 'sea':
            self.sea(cam)
        if chopper_x:
            self.chopper(self.save['chopper'], self.W * chopper_x, self.Hp * chopper_y + math.sin(self.t * 2) * 4, .13, int(self.t * 20) % 4, zoom=2)
        self.weather(LEVELS[i], cam)

    def draw_title(self):
        W, H, big = self.W, self.Hp, self.mode == 16
        self.scenic(int(self.t / 9) % len(LEVELS), .5, .62)
        size = 6 if big else 4
        for i, word in enumerate(('CHOPPER', 'RESCUE')):
            y = H * .08 + i * size * 9
            if big:
                for off, col in ((3, '#601020'), (0, '#f8d838')):
                    img = text(word, col, size, '#000000')
                    self.surf.blit(img, (W // 2 - img.get_width() // 2, y + off))
                hi = text(word, '#fff8c8', size, None)              # bright upper half, like a chrome logo
                self.surf.blit(hi, (W // 2 - hi.get_width() // 2, y), (0, 0, hi.get_width(), size * 3))
            else:
                self.txt(word, W / 2, y, '#f83800' if i else WHITE, .5, size)
        self.box(0, H - 36, W, 36)
        if self.t % 1 < .65:
            self.txt('Press Enter', W / 2, H - 31, YELLOW, .5)
        for i, m in enumerate((8, 16)):
            x = W / 2 + (-58 if i == 0 else 4)
            on = m == self.mode
            self.box(x, H - 18, 54, 13, '#f8d838' if on else '#000000', '#f8f8f8')
            img = text(f'{m}-bit', '#000000' if on else '#bcbcbc', 1, None)
            self.surf.blit(img, (x + 27 - img.get_width() // 2, H - 15))
        self.txt('Tab', W / 2 + 64, H - 15, GREY)

    def draw_hangar(self):
        W, H, S = self.W, self.Hp, self.save
        self.scenic(self.level, 0)
        self.box(0, 0, W, 16)
        self.txt('Choose your chopper', W / 2, 4, YELLOW, .5)
        big = self.mode == 16
        lw, top, row = int(W * .42), 22, 21 if big else 14
        self.panel(4, top, lw, row * 8 + 8)
        for i, c in enumerate(CHOPPERS):
            y = top + 5 + i * row
            if i == S['chopper']:
                self.box(6, y - 1, lw - 4, row, '#a81000')
            self.flag(c['nation'], 10, y + (row - 12) // 2)
            self.txt(c['name'], 31, y + (row - 9) // 2, WHITE if i == S['chopper'] else GREY)
        c = CHOPPERS[S['chopper']]
        x, w = lw + 9, W - lw - 13
        self.panel(x, top, w, row * 8 + 8)
        ph = 66 if big else 44
        self.box(x + 4, top + 4, w - 8, ph, '#406890' if big else '#0058f8')
        self.box(x + 4, top + ph - 6, w - 8, 10, '#707888' if big else '#7c7c7c')
        self.chopper(S['chopper'], x + w * .56, top + ph * .6 + math.sin(self.t * 2) * 1.5, 0, int(self.t * 20) % 4, zoom=1.7 if big else 1.4)
        y = top + ph + 9
        self.txt(f"{c['nation']}  {c['role']}" if big else c['role'], x + 6, y, YELLOW)
        stats = [('Speed', c['speed'], .7, 1.3), ('Armor', c['armor'], .6, 1.5), ('Gun', c['gun'], .6, 1.6), ('Seats', c['seats'], 0, 16)]
        gap = 13 if big else 10
        for i, (n, v, lo, hi) in enumerate(stats):
            yy = y + gap + 1 + i * gap
            self.txt(n, x + 6, yy)
            bw = w - 66
            self.box(x + 42, yy, bw, 7, '#303850' if big else '#7c7c7c')
            self.box(x + 42, yy, bw * clamp((v - lo) / (hi - lo), .06, 1), 7, '#58d854')
            if n == 'Seats':
                self.txt(str(v), x + w - 5, yy, WHITE, 1)
        load = f"{c['missiles']} {'homing missiles' if c['weapon'] == 'guided' else 'rocket salvos'}, {c['bombs']} bombs"
        for i, line in enumerate(wrap(load, (w - 10) // 6)):
            self.txt(line, x + 6, y + gap * 5 + 1 + i * 9, GREY)
        self.box(0, H - 15, W, 15)
        self.txt('Arrows choose   Enter confirm   Esc back', W / 2, H - 11, WHITE, .5)

    def draw_missions(self):
        W, H, S, L = self.W, self.Hp, self.save, LEVELS[self.level]
        locked = self.level >= S['open']
        self.scenic(self.level, .73, .34)
        w = int(W * .5)
        big = self.mode == 16
        lines = wrap(L['brief'], (w - 16) // 6)
        goal = wrap(f"Finish {LEVELS[self.level - 1]['name']} first." if locked else f"Rescue {L['quota']}, then beat the {L['boss']['name']}.", (w - 16) // 6)
        best = S['best'].get(L['id'])
        self.panel(5, 5, w, 32 + 9 * (len(lines) + len(goal)) + (12 if best else 0) + (18 if big else 10))
        self.txt(L['place'], 13, 12, GREY)
        self.txt(L['name'], 13, 22, YELLOW, 0, 2 if big else 1)
        y = 42 if big else 34
        for s in lines:
            self.txt(s, 13, y); y += 9
        y += 4
        for s in goal:
            self.txt(s, 13, y, REDC if locked else GREEN); y += 9
        if best:
            self.txt(f'Best {best:,}', 13, y + 2, YELLOW)
        cw, y = (W - 10) / 5, H - 52
        self.box(0, y - 4, W, 56)
        for i, l in enumerate(LEVELS):
            on, x = i == self.level, 5 + i * cw
            self.box(x, y, cw - 4, 20, '#a81000' if on else '#303850' if big else '#000000', WHITE if on else '#7c7c7c')
            self.txt(l['name'] if big else l['id'], x + cw / 2 - 2, y + 2 + (0 if i >= S['open'] else 4), WHITE if i < S['open'] else GREY, .5)
            if i >= S['open']:
                self.txt('Locked', x + cw / 2 - 2, y + 11, GREY, .5)
        self.txt('Difficulty', 6, H - 27, GREY)
        for i, d in enumerate(DIFFS):
            self.txt(d['name'], 76 + i * 46, H - 27, YELLOW if i == S['diff'] else '#7c7c7c')
        self.txt('Left/right mission  Up/down difficulty  Enter fly' if big else 'Arrows choose  Enter fly  Esc back', W / 2, H - 12, WHITE, .5)

    def draw_world_and_menu(self):
        g = self.game
        self.draw_world(g)
        if self.screen == 'play':
            self.draw_hud(g)
            return
        W, H = self.W, self.Hp
        for y in range(0, H, 2):                                   # old-school interlaced dimming
            self.surf.fill((0, 0, 0), (0, y, W, 1))
        opts = self.options()
        w = 236 if self.mode == 16 else 224
        if self.screen == 'pause':
            info = [('Fly', 'Arrows / WASD'), ('Gun', 'Space / J'), ('Missile', 'X / K'), ('Bomb', 'C / L'), ('8/16-bit', 'Tab'), ('Sound', 'M'), ('Fullscreen', 'F11')]
            title, why = 'Paused', []
        else:
            o = g.over
            title = ('Campaign won' if g.index == len(LEVELS) - 1 else 'Mission complete') if o.won else 'Mission failed'
            why = wrap(o.why + (' Everyone came home.' if o.won and g.saved == g.total else ''), (w - 20) // 6)
            info = [('Rescued', f'{g.saved} of {g.total}'), ('Lost', g.lost), ('Enemies', g.kills), ('Time', f'{int(g.t // 60)}:{int(g.t % 60):02}'), ('New best' if self.result else 'Score', f'{g.score:,}')]
        h = 30 + len(why) * 10 + len(info) * 11 + 6 + len(opts) * 12 + 4
        x, y = (W - w) // 2, max(2, (H - h) // 2)
        self.panel(x, y, w, h)
        self.txt(title, W / 2, y + 8, YELLOW, .5, 2)
        y += 28
        for s in why:
            self.txt(s, W / 2, y, WHITE, .5); y += 10
        for a, b in info:
            self.txt(a, x + 12, y, GREY); self.txt(str(b), x + w - 10, y, WHITE, 1); y += 11
        y += 6
        for i, (name, _) in enumerate(opts):
            if i == self.row:
                self.box(x + 8, y - 2, w - 16, 12, '#a81000')
            self.txt(name, W / 2, y, WHITE if i == self.row else GREY, .5); y += 12

    # ---- the battlefield ---------------------------------------------------------------------
    def draw_world(self, g):
        S, s, mode, t, p = self.surf, self.s, self.mode, g.t, g.p
        shake = g.shake * s
        cam = g.cam + (random.uniform(-1, 1) * shake if self.screen == 'play' else 0)
        dy = round(random.uniform(-1, 1) * shake) if self.screen == 'play' else 0
        lid = g.L['id']
        sc = self.backdrop(g.index, cam)
        ox = int(cam * s)
        S.blit(sc.ground, (-ox, dy))
        X, Y = lambda x: x * s - ox, lambda y: y * s + dy
        seen = lambda x, m=120: cam - m < x < cam + 960 + m
        if g.flash > .6:
            S.fill((70, 80, 90), special_flags=pygame.BLEND_RGB_ADD)
        for k in g.pads:
            if seen(k.x, 200):
                self.put(self.sprite(('pad', k.home), lambda q: sprites.pad(q, k.home)), X(k.x), Y(k.y))
        for k in g.camps:
            if seen(k.x):
                self.put(self.sprite(('camp', lid, k.open), lambda q: sprites.camp(q, lid, k.open, k.n)), X(k.x), Y(k.y))
        for k in g.crates:
            if k.t > 4 or int(t * 10) % 2:
                self.put(self.sprite(('crate', k.kind), lambda q: sprites.crate(q, k.kind)), X(k.x), Y(k.y))
        for e in g.foes:
            if seen(e.x, 230):
                self.draw_foe(g, e, X, Y)
        for c in g.civs:
            if seen(c.x):
                pose, fr = ('walk', int(c.t * 9) % 4) if c.moving else (f'wave{int(c.t * 5) % 2}', 0)
                skin = SKINS[int(c.to) % 3]
                self.put(self.sprite(('civ', pose, fr, skin), lambda q: sprites.person(q, fr, pose, '#f8c830', skin)), X(c.x), Y(c.y))
        if not p.crashed and not (0 < p.safe < 90 and int(t * 14) % 2):
            tilt = clamp(p.tilt * p.face, -.5, .5) if p.dead <= 0 else p.tilt * p.face % 6.28
            self.chopper(self.save['chopper'], X(p.x), Y(p.y + (0 if p.landed else math.sin(t * 3) * 1.6)), tilt * p.face, int(t * 24) % 4, p.face, .55 if abs(p.turn) < .5 else 1)
            a, gx, gy = p.gun, p.x + 24 * p.face, p.y + 13
            pygame.draw.line(S, quant('#101018', mode), (X(gx), Y(gy)), (X(gx + math.cos(a) * 17 * p.face), Y(gy + math.sin(a) * 17)), 2 if mode == 16 else 1)
        self.draw_shots(g, X, Y)
        if lid == 'sea':
            self.sea(cam)
        self.draw_parts(g, X, Y)
        if g.target and p.dead <= 0:
            tx, ty, r = X(g.target.x), Y(g.target.y), (8 if mode == 16 else 6) + int(t * 6) % 2
            for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                pygame.draw.lines(S, (255, 255, 255), False, [(tx + a * (r - 3), ty + b * r), (tx + a * r, ty + b * r), (tx + a * r, ty + b * (r - 3))])
        self.weather(g.L, cam)

    def draw_foe(self, g, e, X, Y):
        k, flip = e.kind, e.face < 0
        aim = math.pi - e.aim if flip else e.aim
        aim = round(((aim + math.pi) % (2 * math.pi) - math.pi) * 4) / 4
        if k == 'boss':
            f = int(e.t * 12 if e.art in ('kestrel', 'behemoth') else e.x / 12 if e.art != 'leviathan' else e.t * 4) % 4
            spr = self.sprite(('boss', e.art, aim, f), lambda q: sprites.boss(q, e.art, aim, f), flip)
        else:
            f, rot = 0, 0
            if k in ('soldier', 'rpg'):
                f = int(e.t * 8) % 4 if e.moving else 0
            elif k in ('heli', 'drone'):
                f, rot = int(e.t * 20) % 4, round(clamp(e.vx * e.face / 900, -.25, .25) * 8) / 8
            elif k in ('tank', 'technical'):
                f = int(abs(e.x) / 6) % 4
            elif k == 'sam':
                f = int(e.cool < 1.8)
            elif k in ('radar', 'jet'):
                f = int(e.t * (5 if k == 'radar' else 20)) % 4
            elif k == 'mine':
                f = int(e.t * 3) % 2
            if k in ('tank', 'technical', 'sam', 'grad'):
                rot = round(math.atan2(g.w.at(e.x + 20) - g.w.at(e.x - 20), 40) * e.face * 6) / 6
            if k not in ('tank', 'technical', 'aa', 'bunker', 'tower', 'boat'):
                aim = 0
            spr = self.sprite((k, aim, f), lambda q: sprites.foe(q, k, aim, f, 0), flip, rot)
        self.put(spr, X(e.x), Y(e.y), e.flash > 0 and int(g.t * 30) % 2 == 0)
        if e.laser > 0:
            x, y = e.x, e.y + FOES['tower']['cy']
            col = '#f8f8f8' if e.laser < .35 else '#f83030'
            if e.laser < .35 or int(g.t * 20) % 3:
                pygame.draw.line(self.surf, quant(col, self.mode), (X(x), Y(y)), (X(x + math.cos(e.lock) * 900), Y(y + math.sin(e.lock) * 900)))

    def draw_shots(self, g, X, Y):
        S, m, big = self.surf, self.mode, self.mode == 16
        for s in g.shots:
            if s.kind == 'gun':
                pygame.draw.line(S, quant('#fff0a0', m), (X(s.x), Y(s.y)), (X(s.x - s.vx * .02), Y(s.y - s.vy * .02)), 2 if big else 1)
            else:
                self.rocket(s, X, Y, s.kind == 'bomb', '#e04020')
        for s in g.eshots:
            if s.kind in ('missile', 'rpg', 'rocket', 'bomb'):
                self.rocket(s, X, Y, s.kind == 'bomb', '#e01840')
            else:
                r = 3 if s.kind == 'shell' else 2
                pygame.draw.circle(S, quant('#f82050' if s.kind != 'flak' else '#101010', m), (X(s.x), Y(s.y)), r + big)
                pygame.draw.circle(S, quant('#fff0e0' if s.kind != 'flak' else '#f8a040', m), (X(s.x), Y(s.y)), r - 1)

    def rocket(self, s, X, Y, is_bomb, col):
        rot = round(math.atan2(s.vy, s.vx) * 2.546) / 2.546        # 16 headings
        self.put(self.sprite(('bomb',) if is_bomb else ('msl', col), sprites.bomb if is_bomb else lambda q: sprites.missile(q, col), False, rot), X(s.x), Y(s.y))

    def draw_parts(self, g, X, Y):
        S, m, s = self.surf, self.mode, self.s
        for q in g.parts:
            x, y, k = X(q.x), Y(q.y), q.t / q.T
            if not -40 < x < self.W + 40:
                continue
            if q.k == 'smoke':
                if m == 8 and int(q.t * 30) % 2:                   # sprite flicker stands in for transparency
                    continue
                pygame.draw.circle(S, quant(SMOKE[q.col], m), (x, y), max(1, q.r * s * (.35 + k * .75)))
            elif q.k == 'fire':
                pygame.draw.circle(S, quant('#fff8c8' if k > .66 else '#f8b030' if k > .33 else '#e04818', m), (x, y), max(1, q.r * s * (.4 + k * .7)))
            elif q.k == 'flash':
                pygame.draw.circle(S, quant('#fff0a0', m), (x, y), 4 if m == 16 else 3)
            elif q.k == 'text':
                self.txt(q.col, x, y, WHITE, .5)
            else:
                S.fill(quant({'spark': '#f8d850', 'drop': '#d8f0f0', 'chunk': '#201c28'}[q.k], m), (x, y, 2 if q.k == 'chunk' else 1, 2 if q.k == 'chunk' else 1))

    def draw_hud(self, g):
        p, L, W, H, c, big = g.p, g.L, self.W, self.Hp, g.ch, self.mode == 16
        bw = 80 if big else 56
        self.box(5, 5, bw + 2, 9, '#000000', '#f8f8f8')
        self.box(6, 6, bw * p.hull / 100, 7, '#58d854' if p.hull > 55 else '#f8b800' if p.hull > 28 else '#f83800')
        self.txt(f'x{g.lives}', bw + 11, 6)
        self.put(self.sprite(('icon-m',), lambda q: sprites.missile(q, '#e04020')), 13, 22)
        self.txt(str(p.missiles), 24, 19, WHITE if p.missiles else REDC)
        self.put(self.sprite(('icon-b',), sprites.bomb), 51, 22)
        self.txt(str(p.bombs), 60, 19, WHITE if p.bombs else REDC)
        self.txt(f"Rescued {g.saved}/{L['quota']}", W - 5, 5, GREEN if g.saved >= L['quota'] else YELLOW, 1)
        self.txt(f'Aboard {p.load}/{c["seats"]}', W - 5, 15, WHITE if p.load else GREY, 1)
        self.txt(f'{g.score:06}', W - 5, 25, WHITE, 1)
        mw = 150 if big else 92
        mx, m = (W - mw) / 2, lambda x: (W - mw) / 2 + x / L['width'] * mw
        self.box(mx - 3, 4, mw + 6, 13, '#000000', '#7c7c7c')
        self.box(m(g.cam), 5, 960 / L['width'] * mw, 11, '#385070' if big else '#4428bc')
        for e in g.foes:
            if e.kind == 'radar':
                self.box(m(e.x), 7, 2, 3, '#f83800')
        for k in g.pads:
            self.box(m(k.x) - 2, 13, 5, 2, WHITE)
        for k in g.camps:
            if not k.open or any(o.st != 'home' and abs(o.x - k.x) < 400 for o in g.civs):
                self.box(m(k.x) - 1, 10 if k.open else 8, 3, 5 if k.open else 7, '#f8b800')
        x = m(p.x)
        pygame.draw.polygon(self.surf, (255, 255, 255), [(x - 3 * p.face, 6), (x + 3 * p.face, 9), (x - 3 * p.face, 12)])
        b = g.boss
        if b and b.hp > 0:
            w = W * .44
            self.box((W - w) / 2, 21, w, 6, '#000000', '#f8f8f8')
            self.box((W - w) / 2 + 1, 22, (w - 2) * b.hp / L['boss']['hp'], 4, '#f83800')
            self.txt(L['boss']['name'], W / 2, 29, WHITE, .5)
            self.box(m(b.x) - 2, 7, 4, 4, '#f83800')
            if not g.cam < b.x < g.cam + 960 and int(g.t * 4) % 2:
                self.arrow(1 if b.x > g.cam else -1, H * .5, '#f83800')
        if g.jet_warn and int(g.t * 10) % 2:
            side = g.jet_warn[1]
            self.arrow(side, H * .34, '#f8b800')
            self.txt('Jet', W - 20 if side > 0 else 20, H * .34 - 3, YELLOW, 1 if side > 0 else 0)
        if g.msg_t > 0:
            for i, line in enumerate(wrap(g.msg, (W - 40) // 6)):
                self.txt(line, W / 2, (43 if big else 40) + i * 10, WHITE, .5)
        if g.on_pad and (p.load or p.hull < 100 or p.missiles < c['missiles'] or p.bombs < c['bombs']):
            self.txt('Unloading' if p.load else 'Repair + rearm', p.x * self.s - int(g.cam * self.s), (p.y - 66) * self.s, GREEN, .5)

    def arrow(self, side, y, col):
        x = self.W - 5 if side > 0 else 5
        pygame.draw.polygon(self.surf, quant(col, self.mode), [(x, y), (x - side * 10, y - 6), (x - side * 10, y + 6)])
