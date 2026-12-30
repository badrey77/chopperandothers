"""Terrain: a height sample every STEP units, plus buildings/rigs ("blocks") and scenery props."""
import math
import random

from .data import H, STEP, WATER


def clamp(v, a, b):
    return a if v < a else b if v > b else v


class World:
    def __init__(self, level):
        self.level, self.id, self.width = level, level['id'], level['width']
        R = random.Random(level['seed'] * 977)
        n = self.width // STEP + 2
        lid = self.id
        pad_y = {'sea': 410, 'mountain': 440}.get(lid)
        self.sites = [(x, 190, pad_y) for x in level['pads']] + [(x, 190, y) for x, _, y in level['camps']]
        self.blocks = []        # (x0, x1, top, seed)
        if lid in ('sea', 'city'):
            h = [WATER if lid == 'sea' else 478.0] * n
            self.blocks = [(x - r, x + r, y, R.randrange(10**6)) for x, r, y in self.sites if y]
            x = 640
            while lid == 'city' and x < self.width - 200:
                w = R.uniform(110, 210)
                if all(x + w < sx - r - 70 or x > sx + r + 70 for sx, r, _ in self.sites):
                    self.blocks.append((x, x + w, R.uniform(300, 440), R.randrange(10**6)))
                x += w + R.uniform(130, 270)
            for x0, x1, y, _ in self.blocks:
                for i in range(math.ceil(x0 / STEP), int(x1 / STEP) + 1):
                    h[i] = y
        else:
            a, b, d = (R.uniform(0, 9) for _ in range(3))
            sin, h = math.sin, []
            for i in range(n):
                x = i * STEP
                if lid == 'mountain':
                    y = 385 + 70 * sin(x * .0058 + a) + 42 * sin(x * .0131 + b) + 9 * sin(x * .05 + d) + 5 * sin(x * .11)
                elif lid == 'desert':
                    y = 452 + 24 * sin(x * .0062 + a) + 12 * sin(x * .0143 + b)
                else:
                    y = 458 + 13 * sin(x * .008 + a) + 8 * sin(x * .021 + b) + 3 * sin(x * .06 + d)
                h.append(clamp(y, 225, 484))
            ramp = 150 if lid == 'mountain' else 90
            for sx, r, y in self.sites:
                y = y or h[round(sx / STEP)]
                for i in range(n):
                    off = abs(i * STEP - sx) - r
                    if off < 0:
                        h[i] = y
                    elif off < ramp:
                        t = off / ramp
                        h[i] = y + (h[i] - y) * t * t * (3 - 2 * t)
        self.h, self.n = h, n
        self.props = []
        kinds = {'jungle': ['palm', 'palm', 'fern', 'fern', 'fern'], 'desert': ['cactus', 'rock', 'bones', 'rock'],
                 'mountain': ['pine', 'pine', 'pine', 'rock'], 'city': ['lamp', 'car', 'rubble']}.get(lid)
        x = 40
        while kinds and x < self.width:
            hi, lo = self.span(x, 16)
            if lo - hi < 26 and all(abs(sx - x) >= r + 12 for sx, r, _ in self.sites):
                self.props.append((x, self.at(x), R.choice(kinds), R.choice([.8, 1, 1.2]), R.choice([-1, 1])))
            x += R.uniform(30, 75 if lid == 'jungle' else 130)

    def at(self, x):
        p = clamp(x / STEP, 0, self.n - 1.001)
        i = int(p)
        return self.h[i] + (self.h[i + 1] - self.h[i]) * (p - i)

    def span(self, x, r):
        """(highest point, lowest point) of the ground around x. Highest means smallest y."""
        ys = [self.at(x + k) for k in range(-r, r + 1, STEP)]
        return min(ys), max(ys)

    def wet(self, x):
        return self.id == 'sea' and self.at(x) >= WATER - 1
