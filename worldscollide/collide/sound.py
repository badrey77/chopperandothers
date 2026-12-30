"""Everything you hear, synthesised at start-up. Each stage has its own key, scale and tempo."""
import numpy as np
import pygame

RATE = 22050
SCALES = {  # scale steps, bar roots, square lead (older console) or layered
    'heroic': ([0, 2, 4, 7, 9], [0, 0, 5, 7, 0, 9, 5, 7]), 'insen': ([0, 1, 5, 7, 10], [0, 0, 5, 0, 0, 0, 5, 7]), 'hira': ([0, 2, 3, 7, 8], [0, 0, -4, 0, 3, 3, -4, -5]),
    'aeolian': ([0, 2, 3, 5, 7, 8, 10], [0, -4, 3, -2, 0, -4, 5, 7]), 'phrygian': ([0, 1, 3, 5, 7, 8], [0, 0, 1, 0, 0, 3, 1, 0]), 'chaos': ([0, 1, 4, 6, 7, 10], [0, 6, 1, 7, 0, 6, 4, -1]),
    'march': ([0, 2, 3, 5, 7, 8, 11], [0, 0, 5, 0, -4, 0, 7, 7]), 'court': ([0, 1, 5, 6, 10], [0, 0, 1, 0, 0, -2, 1, 0]), 'samba': ([0, 2, 4, 5, 7, 9, 10], [0, 9, 2, 7, 0, 9, 5, 7]),
    'bit': ([0, 2, 4, 7, 9, 11], [0, 5, 9, 7, 0, 5, 2, 7]),
    'menu': ([0, 3, 5, 7, 10], [0, 0, 3, 5, 0, 0, -2, 5]),
}


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


class Sound:
    def __init__(self):
        self.ok, self.muted, self.songs, self.playing, self.bank = False, False, {}, None, {}
        self.rng = np.random.default_rng(1)
        try:
            pygame.mixer.quit()
            pygame.mixer.init(RATE, -16, 2, 512, allowedchanges=0)
            pygame.mixer.set_num_channels(20)
            pygame.mixer.set_reserved(1)
            self.stereo = pygame.mixer.get_init()[2]
            self.ok = True
            self.bank = self.effects()
        except pygame.error:
            pass                                             # no audio device: play silently

    def tone(self, f0, f1, dur, chip=False, duty=.25):
        ph = np.cumsum(np.geomspace(f0, f1, int(RATE * dur))) / RATE % 1
        return np.where(ph < duty, .5, -.5) if chip else (2 * ph - 1) * .4 + np.sin(ph * 2 * np.pi) * .6

    def noise(self, dur, hold=4, smooth=6):
        n = int(RATE * dur)
        return np.convolve(np.repeat(self.rng.uniform(-1, 1, n // hold + 1), hold)[:n], np.ones(smooth) / smooth, 'same') * 1.7

    @staticmethod
    def fade(x, power=2.0):
        return x * np.linspace(1, 0, len(x)) ** power

    def make(self, x, vol=.5, echo=0):
        if echo:
            d = int(RATE * .12)
            x = np.concatenate([x, np.zeros(d * 3)])
            x[d:] += x[:-d] * echo
        a = (np.tanh(x * vol) * 32000).astype(np.int16)
        return pygame.sndarray.make_sound(np.repeat(a[:, None], self.stereo, 1).copy(order='C') if self.stereo > 1 else a)

    def effects(self):
        T, N, F, M = self.tone, self.noise, self.fade, self.make

        def add(*xs):
            out = np.zeros(max(map(len, xs)))
            for x in xs:
                out[:len(x)] += x
            return out

        def seq(notes, each, chip=False):
            return np.concatenate([F(T(hz(n), hz(n), each, chip), 1) for n in notes])
        ring = lambda f, d: F(T(f, f * .99, d) * .5 + T(f * 2.76, f * 2.7, d) * .3 + N(d, 1, 2) * .25, 3)
        gong = add(F(T(110, 108, 1.6), 1.5), F(T(163, 160, 1.4), 2) * .6, F(T(277, 270, .9), 2) * .4, F(N(.3, 6, 10)) * .8)
        rotor = np.concatenate([F(N(.05, 6, 12), 1) for _ in range(9)])
        return {
            'light': M(add(F(T(240, 70, .1)), F(N(.07, 3, 4))), .6), 'heavy': M(add(F(T(190, 38, .24)), F(N(.16, 6, 8)) * 1.1), .9, .2), 'block': M(add(F(T(420, 240, .07)), F(N(.06, 2, 3)) * .7), .4),
            'whiff': M(F(N(.09, 2, 5), 1), .16), 'swing': M(F(N(.15, 3, 9), 1), .3), 'dash': M(F(N(.22, 3, 10), 1), .35), 'rotor': M(rotor, .5), 'jump': M(F(T(230, 420, .09)), .14), 'land': M(F(N(.07, 10, 14)), .25),
            'fall': M(add(F(T(120, 36, .22)), F(N(.2, 14, 16))), .7), 'step': M(F(N(.08, 5, 9)), .2), 'grab': M(add(F(T(300, 160, .08)), F(N(.05, 3, 3))), .4), 'clang': M(ring(1250, .22), .45), 'parry': M(ring(1900, .6), .6, .35), 'ring': M(ring(2400, .3), .16),
            'boom': M(add(F(T(90, 26, .6)), F(N(.7, 18, 20))), .9, .25), 'burst': M(F(N(.35, 10, 14)), .6), 'flare': M(add(F(N(.3, 3, 8), 1.5), F(T(700, 1500, .16)) * .3), .4), 'hook': M(F(T(500, 1500, .16), 1), .2), 'throw': M(F(T(1500, 700, .08)), .2),
            'moon': M(add(F(T(900, 300, .3)), F(N(.25, 2, 5))), .35, .3), 'smoke': M(F(N(.35, 5, 14), 1), .35), 'nope': M(F(T(130, 110, .1)), .22), 'glitch': M(np.concatenate([F(T(f, f * 1.4, .035, True), .5) for f in (300, 1200, 180, 2400, 90, 700)]), .3),
            'super': M(add(F(T(110, 880, .5), .6) * .6, F(T(1760, 1720, .8), 2) * .4, F(N(.5, 2, 6), 1) * .4), .55, .35), 'round': M(gong, .6), 'fight': M(add(gong[:len(gong) // 2], F(N(.4, 8, 8))), .7), 'ko': M(add(F(T(140, 28, 1.1)), F(N(.9, 16, 18)), gong), .8, .3),
            'swap': M(seq([64, 69, 76, 81], .035), .3, .3), 'step_ok': M(seq([88], .06), .2),
            'move': M(seq([79], .045), .25), 'pick': M(seq([69, 76, 81], .06), .32, .3), 'back': M(seq([69, 62], .05), .25), 'win': M(seq([69, 69, 69, 74, 78, 81, 78, 81, 86], .13), .4, .3), 'lose': M(seq([62, 60, 57, 53, 50], .22), .4, .3),
        }

    def song(self, root, style, beat):
        """Sixteen bars: motif A twice, B, then A again higher. Bass, arpeggio, lead and drums."""
        rng = np.random.default_rng(root * 7 + len(style))
        steps, roots = SCALES[style]
        n, chip = int(RATE * beat), style in ('insen', 'bit')
        out = np.zeros(n * 260)

        def put(x, at, vol):
            x = x[:len(out) - at * n]
            out[at * n:at * n + len(x)] += x * vol

        def motif():
            """Two bars that start on the root and move mostly by step."""
            deg, res = 0, []
            for s in range(32):
                if s % 16 in (0, 3, 6, 10, 12) or (s % 2 == 0 and rng.random() < .28):
                    if s % 16 == 0:
                        deg = int(rng.choice([0, 2, 4]))
                    else:
                        deg = int(np.clip(deg + rng.choice([-2, -1, -1, 1, 1, 2]), -1, 8))
                    res.append((s, 0 if s == 30 else deg))
            return res
        A, B = motif(), motif()
        note = lambda d: root + 24 + steps[d % len(steps)] + 12 * (d // len(steps))
        groove = [1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 1, 0]
        for bar in range(16):
            r, at = roots[bar % 8], bar * 16
            for s in range(16):
                if groove[s] or s % 2 == 0:
                    f = hz(root - (0 if root > 44 else -0) + r + (12 if s in (6, 14) else 0))
                    put(self.fade(self.tone(f, f, beat * 1.5, chip, .5), .9), at + s, .34 if groove[s] else .16)
                if s % 2 == 0 and (bar >= 4 or style == 'chaos'):
                    f = hz(root + 12 + r + (0, 7, 12, 7)[s // 2 % 4])
                    put(self.fade(self.tone(f, f, beat * 1.6, chip, .125), 1.3), at + s, .10)
                if s in (0, 8, 10) and style != 'aeolian' or s in (0, 10):
                    put(self.fade(self.tone(150, 42, .13)), at + s, .62)
                if s in (4, 12):
                    put(self.fade(self.noise(.12, 3)) + self.fade(self.tone(220, 150, .12)) * .3, at + s, .38)
                if s % 2 == 0:
                    put(self.fade(self.noise(.03, 1, 2)), at + s, .1 if s % 4 else .06)
            if bar % 8 == 7:
                for s in (12, 13, 14, 15):
                    put(self.fade(self.tone(260 - s * 10, 90, .1)), at + s, .4)
            if bar % 2 == 0:
                part = B if bar // 2 % 4 == 2 else A
                for i, (s, d) in enumerate(part):
                    end = part[i + 1][0] if i + 1 < len(part) else 32
                    f = hz(note(d) + (0 if bar < 8 else (12 if root < 46 else 0)) + (r if part is B else 0))
                    L = beat * min(5, end - s) * 1.05
                    x = self.fade(self.tone(f, f, L, chip), .7)
                    if not chip:
                        x = x * .6 + self.fade(self.tone(f * 1.006, f * 1.006, L), .7) * .4
                    put(x, at + s, .2)
        loop = out[:n * 256]
        loop[:n * 4] += out[n * 256:]
        return self.make(loop + np.roll(loop, n * 3) * (.2 if not chip else .08), .6)

    def play(self, name, vol=1.0):
        if self.ok and not self.muted:
            ch = pygame.mixer.find_channel()
            if ch:
                ch.set_volume(vol)
                ch.play(self.bank[name])

    def music(self, want):
        """Start (or keep) a loop: (root, style, beat), or None for silence."""
        want = None if self.muted else want
        if not self.ok or want == self.playing:
            return
        self.playing, ch = want, pygame.mixer.Channel(0)
        if want is None:
            ch.stop()
            return
        if want not in self.songs:
            self.songs[want] = self.song(*want)
        ch.set_volume(.5)
        ch.play(self.songs[want], -1)
