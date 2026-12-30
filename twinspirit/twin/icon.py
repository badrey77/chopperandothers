"""App icon: ninja by night, samurai at sunset. Rebuild icon.ico with:  python -m twin.icon"""
import io
import struct
from pathlib import Path

import pygame

from . import art
from .pixel import Pen, finish, quant


def icon(size=256):
    tile = pygame.Surface((128, 128), pygame.SRCALPHA)
    for i, col in enumerate(('#000000', '#0000bc', '#4428bc', '#6844fc')):
        tile.fill(quant(col, 8), (0, i * 32, 64, 32))
    for i, col in enumerate(('#a84058', '#e07040', '#f8a850', '#f8d890')):
        tile.fill(quant(col, 16), (64, i * 32, 64, 32))
    pygame.draw.circle(tile, quant('#f8f0c8', 16), (64, 40), 26, draw_top_right=True, draw_bottom_right=True)
    pygame.draw.circle(tile, quant('#fce0a8', 8), (64, 40), 26, draw_top_left=True, draw_bottom_left=True)
    for mode, draw, x, k, flip in ((8, lambda p: art.ninja(p, 'idle'), 32, 2.1, True), (16, lambda p: art.fighter(p, 'samurai', 'guard'), 92, 1.75, False)):
        big = pygame.Surface((300, 300), pygame.SRCALPHA)
        draw(Pen(big, mode, 150, 200, k))
        img, box = finish(big, mode)
        dx = box.x - 150
        if flip:
            img, dx = pygame.transform.flip(img, True, False), -(dx + box.w)
        tile.blit(img, (x + dx, 118 + box.y - 200))
    mask = pygame.Surface((128, 128), pygame.SRCALPHA)
    pygame.draw.rect(mask, '#ffffff', mask.get_rect(), border_radius=20)
    tile.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return (pygame.transform.scale if size >= 128 else pygame.transform.smoothscale)(tile, (size, size))


def write_ico(path, sizes=(16, 24, 32, 48, 64, 128, 256)):
    pngs = []
    for n in sizes:
        buf = io.BytesIO()
        pygame.image.save(icon(n), buf, 'icon.png')
        pngs.append(buf.getvalue())
    out, at = struct.pack('<3H', 0, 1, len(sizes)), 6 + 16 * len(sizes)
    for n, png in zip(sizes, pngs):
        out += struct.pack('<4B2H2I', n % 256, n % 256, 0, 0, 1, 32, len(png), at)
        at += len(png)
    Path(path).write_bytes(out + b''.join(pngs))


if __name__ == '__main__':
    write_ico(Path(__file__).resolve().parent.parent / 'icon.ico')
