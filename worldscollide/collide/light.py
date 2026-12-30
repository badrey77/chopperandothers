"""Light: additive glows, rim light on fighters, cast shadows, water and heat. All of it in the console's stepped, dithered manner."""
from functools import lru_cache
from math import sin

import numpy as np
import pygame

from .pixel import bayer, rgb

# rim colour on the left, rim colour on the right, tint of the whole figure, colour bounced up from the floor
MOOD = {
    'deck': (None, '#ffb868', (1.0, .93, .95), '#5a4a58'), 'bamboo': (None, '#a8d0ff', (.86, .92, 1.06), '#584010'), 'castle': ('#ffd890', None, (1.03, .93, .90), '#404a78'),
    'lake': ('#78f0d0', '#a8c8ff', (.90, .98, 1.08), '#6898b8'), 'forge': ('#ff8838', '#ff8838', (1.0, .88, .82), '#883818'), 'void': ('#f048d0', '#40e0f0', (.92, .86, 1.05), '#602880'),
    'base': ('#fff8e0', None, (1.05, 1.02, .95), '#a88850'), 'keep': ('#ffb050', '#ffb050', (.98, .88, .88), '#701c20'), 'beach': (None, '#fffbe0', (1.06, 1.03, .98), '#b89860'), 'gym': ('#fff0c0', '#fff0c0', (.98, .95, .98), '#8898b8'),
    'town': (None, '#b8e8a0', (.88, .95, .92), '#404c40'), 'dunes': ('#ffb878', '#a090ff', (.98, .90, 1.0), '#a06050'), 'reef': ('#80f0ff', '#80f0ff', (.80, .98, 1.08), '#408898'),
    'hall': ('#ff58b0', '#40d8f8', (.92, .86, 1.04), '#582080'),
}


@lru_cache(300)
def glow(r, col, squash=1.0):
    """A soft disc in seven dithered steps, to be added to the picture."""
    w, h = r * 2, max(2, int(r * 2 * squash))
    x, y = np.meshgrid((np.arange(w) - r + .5) / r, (np.arange(h) - h / 2 + .5) / (h / 2), indexing='ij')
    t = np.clip(1 - np.sqrt(x * x + y * y), 0, 1) ** 1.6
    t = np.clip(np.floor(t * 7 + bayer(w, h)) / 7, 0, 1)
    return pygame.surfarray.make_surface((t[..., None] * np.array(rgb(col))).astype(np.uint8) & 0xF8)


def shine(out, x, y, r, col, squash=1.0):
    if -r < x < out.get_width() + r:
        s = glow(int(r) // 3 * 3 + 3, col, squash)
        out.blit(s, (x - s.get_width() / 2, y - s.get_height() / 2), special_flags=pygame.BLEND_RGB_ADD)


def relight(s, mood):
    """Tint a (cropped) sprite to its surroundings, catch the light on its edges and bounce floor colour onto the legs."""
    left, right, tint, bounce = MOOD[mood]
    px, al = pygame.surfarray.pixels3d(s), pygame.surfarray.pixels_alpha(s)
    solid = al > 0
    f = px * np.array(tint, np.float32)
    h = solid.shape[1]
    low = np.clip((np.arange(h) / h - .62) / .38, 0, 1)[None, :, None] * .30
    f = f * (1 - low * .55) + np.array(rgb(bounce), np.float32) * low
    pad = np.pad(solid, 3)
    shift = lambda dx, dy: pad[3 + dx:pad.shape[0] - 3 + dx, 3 + dy:pad.shape[1] - 3 + dy]
    inside = solid & shift(-1, 0) & shift(1, 0) & shift(0, -1) & shift(0, 1)               # keep the outline dark
    for col, d in ((left, -1), (right, 1)):
        if col:
            edge = inside & ~(shift(2 * d, 0) & shift(2 * d, -1))
            f[edge] = f[edge] * .38 + np.array(rgb(col), np.float32) * .62
            near = inside & ~edge & ~shift(3 * d, -1)
            f[near] = f[near] * .78 + np.array(rgb(col), np.float32) * .22
    px[:] = np.clip(f, 0, 255).astype(np.uint8) & 0xF8


def shadow(out, s, x, y, oy, lift, floor, lean):
    """The figure's own outline, laid down on the floor towards the viewer."""
    w, height = s.get_size()
    m = pygame.mask.from_surface(s, 40).to_surface(setcolor=(8, 4, 20, max(30, 125 - int(lift * .7))), unsetcolor=(0, 0, 0, 0))
    k = .19
    h = max(3, int(height * k))
    m = pygame.transform.flip(pygame.transform.scale(m, (w, h)), False, True)
    top = floor + (oy - height + lift) * k                                               # higher things fall further away
    for j in range(h):
        yy = int(top + j)
        if floor - 3 <= yy < 270:
            out.blit(m, (x + lean * (yy - floor), yy), (0, j, w, 1))


def ripple(out, y0, y1, amp, clock, speed=.09, wave=.55):
    """Shift rows sideways: water, or hot air."""
    w = out.get_width()
    src = out.subsurface((0, y0, w, y1 - y0)).copy()
    for j in range(y1 - y0):
        d = round(amp * sin(clock * speed + j * wave) * (.4 + .6 * j / (y1 - y0)))
        if d:
            out.blit(src, (d, y0 + j), (0, j, w, 1))


def wet(out, horizon, strength, clock, depth=70):
    """The scenery standing on its head in a polished floor."""
    w = out.get_width()
    src = pygame.transform.flip(out.subsurface((0, horizon - depth * 2, w, depth * 2)), False, True)
    src = pygame.transform.scale(src, (w, depth))
    for j in range(depth):
        a = int(strength * (1 - j / depth) ** 1.2)
        if a > 3:
            src.set_alpha(a)
            out.blit(src, (round(sin(j * .5 + clock * .05) * j * .03), horizon + j), (0, j, w, 1))


def enrich(s, seed, sky=None, mist=0.0, base=200):
    """Give flat painted shapes bevelled edges, grain and, far away, mist."""
    px, al = pygame.surfarray.pixels3d(s), pygame.surfarray.pixels_alpha(s)
    solid = al > 0
    f = px.astype(np.float32)
    v = f.sum(2)
    up, down = np.abs(v - np.roll(v, 1, 1)) > 40, np.abs(v - np.roll(v, -1, 1)) > 40
    f[up & solid] = f[up & solid] * .82 + 255 * .18
    f[down & solid & ~up] *= .80
    w, h = solid.shape
    r = np.random.default_rng(seed)
    coarse = r.uniform(-1, 1, (w // 6 + 2, h // 5 + 2)).repeat(6, 0).repeat(5, 1)[:w, :h]
    f *= (1 + .045 * coarse + .05 * (bayer(w, h) - .5))[..., None]
    f *= (1.05 - .16 * np.clip((np.arange(h) - 60) / 140, 0, 1))[None, :, None]              # darker towards the ground
    if sky is not None:
        t = np.clip((np.arange(h) - base * .45) / (base * .55), 0, 1)[None, :] * mist
        t = np.clip(np.floor(t * 12 + bayer(w, h)) / 12, 0, 1)[..., None]
        f = f * (1 - t) + np.array(rgb(sky), np.float32) * t
    px[:] = np.where(solid[..., None], np.clip(f, 0, 255), px).astype(np.uint8) & 0xF8


@lru_cache(1)
def vignette():
    x, y = np.meshgrid(np.linspace(-1, 1, 480), np.linspace(-1, 1, 270), indexing='ij')
    t = 255 - np.clip((x * x * .75 + y * y * .7 - .62) * 105, 0, 92)
    t = np.clip(t + (bayer(480, 270) - .5) * 10, 0, 255)
    return pygame.surfarray.make_surface(np.repeat(t[..., None], 3, 2).astype(np.uint8))


@lru_cache(20)
def rays(col, step):
    """Speed lines from the middle of the screen, for super moves."""
    s = pygame.Surface((480, 270))
    r = np.random.default_rng(step)
    for a in np.sort(r.uniform(0, 6.283, 46)):
        w, n = r.uniform(.006, .03), r.uniform(90, 170)
        c = np.array(rgb(col)) * r.uniform(.12, .42)
        pygame.draw.polygon(s, c.astype(int).tolist(), [(240 + n * np.cos(a), 150 + n * .8 * np.sin(a)), (240 + 520 * np.cos(a - w), 150 + 520 * np.sin(a - w)), (240 + 520 * np.cos(a + w), 150 + 520 * np.sin(a + w))])
    return s
