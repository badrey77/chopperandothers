"""Pixel toolkit: palettes, dithering, the bitmap font and Pen, which draws unit-space shapes without anti-aliasing.

MODE 16: 480x270, 15-bit colour, dithered gradients, shaded sprites.
MODE  8: 320x180, a fixed 54-colour console palette, flat sprites with black outlines.
"""
import math
from functools import lru_cache

import numpy as np
import pygame

SIZE = {16: (480, 270), 8: (320, 180)}
SCALE = {16: .5, 8: 1 / 3}

NES = [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in (
    '7C7C7C 0000FC 0000BC 4428BC 940084 A80020 A81000 881400 503000 007800 006800 005800 004058 000000 BCBCBC 0078F8 0058F8 6844FC '
    'D800CC E40058 F83800 E45C10 AC7C00 00B800 00A800 00A844 008888 F8F8F8 3CBCFC 6888FC 9878F8 F878F8 F85898 F87858 FCA044 F8B800 '
    'B8F818 58D854 58F898 00E8D8 A4E4FC B8B8F8 D8B8F8 F8B8F8 F8A4C0 F0D0B0 FCE0A8 F8D878 D8F878 B8F8B8 B8F8D8 00FCFC D8D8D8').split()]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) else tuple(c[:3])


@lru_cache(None)
def quant(c, mode):
    """Snap a colour to what the chosen console could show."""
    r, g, b = rgb(c)
    if mode == 16:
        return tuple(v >> 3 << 3 | v >> 5 for v in (r, g, b))
    if (r, g, b) in NES:
        return r, g, b
    grey = r * .3 + g * .59 + b * .11
    if max(r, g, b) - min(r, g, b) > 18:           # push muted colours away from grey so hues survive
        r, g, b = (max(0, min(255, grey + (v - grey) * 1.9)) for v in (r, g, b))
    return min(NES, key=lambda n: 3 * (n[0] - r) ** 2 + 4 * (n[1] - g) ** 2 + 2 * (n[2] - b) ** 2)


def bayer(w, h):
    return np.tile(BAYER, (w // 4 + 1, h // 4 + 1))[:w, :h]


class Pen:
    """Draws in world units onto a surface: origin (ox, oy) in pixels, s pixels per unit, optional rotation and x squash."""

    def __init__(self, surf, mode, ox=0, oy=0, s=None, rot=0, sx=1):
        self.surf, self.mode, self.ox, self.oy = surf, mode, ox, oy
        self.s = s or SCALE[mode]
        self.rot, self.sx, self.c, self.n = rot, sx, math.cos(rot), math.sin(rot)

    def pt(self, x, y):
        return (self.ox + (x * self.c - y * self.n) * self.s * self.sx, self.oy + (x * self.n + y * self.c) * self.s)

    def sub(self, x, y, rot=0):
        ox, oy = self.pt(x, y)
        return Pen(self.surf, self.mode, ox, oy, self.s, self.rot + rot, self.sx)

    def poly(self, pts, col):
        pts = [self.pt(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]
        pygame.draw.polygon(self.surf, quant(col, self.mode), [(round(x), round(y)) for x, y in pts])

    def rect(self, x, y, w, h, col):
        if self.rot or self.sx != 1:
            self.poly((x, y, x + w, y, x + w, y + h, x, y + h), col)
            return
        x0, y0 = self.pt(x, y)
        x1, y1 = self.pt(x + w, y + h)
        self.surf.fill(quant(col, self.mode), (round(x0), round(y0), max(1, round(x1) - round(x0)), max(1, round(y1) - round(y0))))

    def circ(self, x, y, r, col):
        pygame.draw.circle(self.surf, quant(col, self.mode), self.pt(x, y), max(1, r * self.s))

    def ell(self, x, y, rx, ry, col):
        self.poly([v for i in range(24) for v in (x + rx * math.cos(i * math.pi / 12), y + ry * math.sin(i * math.pi / 12))], col)

    def line(self, x0, y0, x1, y1, w, col):
        a, b = self.pt(x0, y0), self.pt(x1, y1)
        pygame.draw.line(self.surf, quant(col, self.mode), a, b, max(1, round(w * self.s)))

    def path(self, pts, w, col):
        for i in range(0, len(pts) - 2, 2):
            self.line(*pts[i:i + 4], w, col)


def finish(surf, mode, outline='#0c0c14'):
    """Crop a drawn sprite, add console-style shading (16-bit) and a one-pixel outline. Returns (surface, crop rect)."""
    box = surf.get_bounding_rect()
    if not box.w:
        return pygame.Surface((1, 1), pygame.SRCALPHA), box
    box.inflate_ip(4, 4)
    out = pygame.Surface(box.size, pygame.SRCALPHA)
    out.blit(surf, (0, 0), box)
    px, al = pygame.surfarray.pixels3d(out), pygame.surfarray.pixels_alpha(out)
    solid = al > 0
    up, down = np.roll(solid, 1, 1), np.roll(solid, -1, 1)
    if mode == 16:
        f = px.astype(np.float32)
        w, h = solid.shape
        low = (np.arange(h)[None, :] / h + (bayer(w, h) - .5) * .5) > .66
        f[solid & low] *= .84
        f[solid & ~down] *= .72
        rim = solid & ~up
        f[rim] = f[rim] * .7 + 255 * .3
        px[:] = np.clip(f, 0, 255).astype(np.uint8) & 0xF8
    edge = ~solid & (up | down | np.roll(solid, 1, 0) | np.roll(solid, -1, 0))
    px[edge] = quant(outline, mode)
    al[edge] = 255
    del px, al
    return out, box


def gradient(w, h, stops, bands, mode):
    """Vertical dithered gradient. stops: [(0..1, colour), ...]"""
    pos, cols = [s[0] for s in stops], np.array([rgb(s[1]) for s in stops], float)
    t = np.linspace(0, 1, h)[None, :] + (bayer(w, h) - .5) / bands
    t = np.clip(np.floor(t * bands) / bands, 0, 1)
    arr = np.stack([np.interp(t, pos, cols[:, i]) for i in range(3)], -1).astype(np.uint8)
    if mode == 8:
        uniq, inv = np.unique(arr.reshape(-1, 3), axis=0, return_inverse=True)
        arr = np.array([quant(tuple(map(int, u)), 8) for u in uniq], np.uint8)[inv.reshape(-1)].reshape(arr.shape)
    return pygame.surfarray.make_surface(arr)


def haze(surf, col, y0, y1, amount):
    """Dithered mist that thickens downwards, only over opaque pixels (alpha is untouched)."""
    px = pygame.surfarray.pixels3d(surf)
    w, h = surf.get_size()
    t = np.clip((np.arange(h) - y0) / max(1, y1 - y0), 0, 1)[None, :] * amount
    t = np.clip(np.floor(t * 10 + bayer(w, h)) / 10, 0, 1)[..., None]
    px[:] = (px * (1 - t) + np.array(rgb(col)) * t).astype(np.uint8) & 0xF8


# ---- 5x7 bitmap font, column bytes, ASCII 32..90 ------------------------------------------------
_FONT = bytes.fromhex(
    '0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649562050 0008070300 001C224100 0041221C00 2A1C7F1C2A 08083E0808 '
    '0080703000 0808080808 0000606000 2010080402 3E5149453E 00427F4000 7249494946 2141494D33 1814127F10 2745454539 3C4A494931 4121110907 '
    '3649494936 464949291E 0000140000 0040340000 0008142241 1414141414 0041221408 0201590906 3E415D594E 7C1211127C 7F49494936 3E41414122 '
    '7F4141413E 7F49494941 7F09090901 3E41415173 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F021C027F 7F0408107F 3E4141413E '
    '7F09090906 3E4151215E 7F09192946 2649494932 03017F0103 3F4040403F 1F2040201F 3F4038403F 6314081463 0304780403 6159494D43'.replace(' ', ''))


@lru_cache(2000)
def text(s, col='#ffffff', size=1, shadow='#000000'):
    s = s.upper()
    out = pygame.Surface(((len(s) * 6) * size + size, 9 * size), pygame.SRCALPHA)
    for c, off in ((shadow, size), (col, 0)):
        if not c:
            continue
        c = rgb(c)
        for i, ch in enumerate(s):
            k = (ord(ch) - 32) * 5
            for x, bits in enumerate(_FONT[k:k + 5] if 0 <= k < len(_FONT) else b''):
                for y in range(8):
                    if bits >> y & 1:
                        out.fill(c, ((i * 6 + x) * size + off, y * size + off, size, size))
    return out


def wrap(s, cols):
    lines = ['']
    for word in s.split():
        if len(lines[-1]) + len(word) + 1 > cols and lines[-1]:
            lines.append('')
        lines[-1] += (' ' if lines[-1] else '') + word
    return lines
