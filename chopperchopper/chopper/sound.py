"""Synthesised effects and music in two flavours: raw square/noise chip sound (8) and softer, layered, echoing samples (16)."""
import numpy as np
import pygame

RATE = 22050


class Sound:
    def __init__(self):
        self.ok, self.muted, self.bank, self.songs, self.playing = False, False, {}, {}, None
        try:
            pygame.mixer.init(RATE, -16, 1, 512)
            pygame.mixer.set_num_channels(20)
            pygame.mixer.set_reserved(2)       # 0 music, 1 rotor
            self.ok = True
        except pygame.error:
            return                             # no audio device: play silently
        self.rate = pygame.mixer.get_init()[0]
        self.stereo = pygame.mixer.get_init()[2]
        self.rng = np.random.default_rng(1)

    # ---- synthesis ----
    def tone(self, mode, f0, f1, dur, duty=.5):
        n = int(RATE * dur)
        ph = np.cumsum(np.geomspace(f0, f1, n)) / RATE % 1
        if mode == 8:
            return np.where(ph < duty, 1.0, -1.0) * .5
        return (2 * ph - 1) * .45 + np.sin(ph * 2 * np.pi) * .55

    def noise(self, mode, dur, hold=4, smooth=6):
        n = int(RATE * dur)
        x = np.repeat(self.rng.uniform(-1, 1, n // hold + 1), hold)[:n]
        if mode == 8:
            return np.sign(x) * .6
        return np.convolve(x, np.ones(smooth) / smooth, 'same') * 1.7

    @staticmethod
    def fade(x, power=2.0):
        return x * np.linspace(1, 0, len(x)) ** power

    def make(self, x, vol=.5, echo=0):
        if echo:
            d = int(RATE * .13)
            x = np.concatenate([x, np.zeros(d * 2)])
            x[d:] += x[:-d] * echo
        a = (np.clip(x * vol, -1, 1) * 32000).astype(np.int16)
        return pygame.sndarray.make_sound(np.repeat(a[:, None], self.stereo, 1).copy(order='C') if self.stereo > 1 else a)

    def effects(self, mode):
        T, N, F = self.tone, self.noise, self.fade

        def seq(notes, each):
            return np.concatenate([F(T(mode, 440 * 2 ** ((n - 69) / 12), 440 * 2 ** ((n - 69) / 12), each, .25), 1) for n in notes])
        e = .35 if mode == 16 else 0
        t = np.arange(RATE // 2) / RATE
        blade = np.abs(np.sin(np.pi * 12 * t)) ** 3
        return {
            'gun': self.make(F(N(mode, .06, 2, 3)), .22), 'shot': self.make(F(N(mode, .08, 5)), .16), 'thump': self.make(F(T(mode, 160, 50, .16)), .4), 'rocket': self.make(F(N(mode, .45, 3, 9), 1), .25),
            'boom': self.make(F(N(mode, .45, 14, 16)), .6, e), 'bigboom': self.make(F(N(mode, .9, 24, 24)), .8, e), 'flak': self.make(F(N(mode, .2, 9)), .3), 'thunder': self.make(F(N(mode, 1.3, 40, 40), 1.4), .4, e),
            'hit': self.make(F(T(mode, 220, 60, .13)), .45), 'snipe': self.make(F(T(mode, 1800, 200, .2, .25)), .3), 'drop': self.make(F(T(mode, 900, 300, .3, .25), 1), .12), 'board': self.make(F(T(mode, 520, 900, .1, .25)), .3), 'saved': self.make(seq([76, 83], .08), .32, e),
            'pickup': self.make(seq([72, 76, 79, 84], .05), .3, e), 'alarm': self.make(np.concatenate([T(mode, 880, 860, .12), T(mode, 620, 610, .12)] * 2), .2), 'select': self.make(seq([79], .05), .25), 'start': self.make(seq([67, 72, 76, 79, 84], .06), .3, e),
            'win': self.make(seq([67, 67, 67, 72, 76, 79, 76, 79, 84], .13), .35, e), 'lose': self.make(seq([64, 62, 60, 55, 52], .2), .35, e),
            'rotor': self.make(np.convolve(N(mode, .5, 6 if mode == 8 else 3, 12), [1], 'same') * blade, .3 if mode == 8 else .5),
        }

    def song(self, mode, root, tense):
        """Eight bars: driving bass, a lead line and drums."""
        beat = .118 if tense else .14
        n = int(RATE * beat)
        out = np.zeros(n * 128 + n * 4)
        lead = [12, 0, 15, 0, 14, 12, 0, 10, 7, 0, 10, 0, 12, 0, 0, 0, 15, 0, 17, 0, 19, 17, 0, 15, 14, 0, 10, 0, 7, 0, 0, 0]
        bass = [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1]
        for i in range(128):
            bar, s, at = i // 16, i % 16, i * n
            shift = [0, 0, -4, -2, 0, 3, -4, -2][bar]

            def put(x, vol, at=at):
                out[at:at + len(x)] += x[:len(out) - at] * vol
            hz = lambda m: 440 * 2 ** ((m - 69) / 12)
            if bass[s]:
                f = hz(root + shift + (12 if s == 14 else 0)); put(self.fade(self.tone(mode, f, f, beat * 1.2), .8), .32)
            m = lead[i % 32]
            if m and (bar >= 2 or tense):
                f = hz(root + 24 + m + (shift if bar % 4 > 1 else 0)); x = self.fade(self.tone(mode, f, f, beat * 2.6, .25), .9)
                if mode == 16:
                    x = x * .6 + self.fade(self.tone(16, f * 1.006, f * 1.006, beat * 2.6), .9) * .4
                put(x, .2)
            if s % 8 == 0:
                put(self.fade(self.tone(mode, 140, 40, .12)), .55)
            if s % 8 == 4:
                put(self.fade(self.noise(mode, .11, 3)), .34)
            if s % 2 == 0 or tense:
                put(self.fade(self.noise(mode, .03, 1, 2)), .1)
        loop = out[:n * 128]
        loop[:n * 4] += out[n * 128:]
        if mode == 16:
            loop = loop + np.roll(loop, n * 3) * .22
        return self.make(loop, .55)

    # ---- playback ----
    def play(self, name, mode, vol=1):
        if not self.ok or self.muted:
            return
        if mode not in self.bank:
            self.bank[mode] = self.effects(mode)
        ch = pygame.mixer.find_channel()
        if ch:
            ch.set_volume(vol)
            ch.play(self.bank[mode][name])

    def music(self, mode, root=None, tense=False):
        """Start (or keep) the right loop; root None stops the music."""
        if not self.ok:
            return
        want = None if root is None or self.muted else (mode, root, tense)
        if want == self.playing:
            return
        self.playing = want
        ch = pygame.mixer.Channel(0)
        if want is None:
            ch.stop()
            return
        if want not in self.songs:
            self.songs[want] = self.song(*want)
        ch.set_volume(.55)
        ch.play(self.songs[want], -1)

    def rotor(self, mode, level):
        if not self.ok:
            return
        ch = pygame.mixer.Channel(1)
        if self.muted or level <= 0:
            ch.stop()
            return
        if mode not in self.bank:
            self.bank[mode] = self.effects(mode)
        if ch.get_sound() is not self.bank[mode]['rotor']:
            ch.play(self.bank[mode]['rotor'], -1)
        ch.set_volume(.3 + level * .25)
