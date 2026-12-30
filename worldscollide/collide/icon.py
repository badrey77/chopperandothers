"""App icon: two worlds, one crack. Rebuild icon.ico with:  python -m collide.icon"""
import io
import struct
from pathlib import Path

import pygame

from .pixel import quant
from .rig import portrait


def icon(size=256):
    t = pygame.Surface((128, 128), pygame.SRCALPHA)
    t.fill('#0000bc')
    right = pygame.Surface((128, 128), pygame.SRCALPHA)
    for i, c in enumerate(('#80284c', '#c84850', '#f08048', '#f8c060')):
        right.fill(quant(c, 16), (0, i * 32, 128, 32))
    t.blit(portrait('kage', 116), (-26, 6))
    right.blit(pygame.transform.flip(portrait('ren', 116), True, False), (40, 6))
    crack = [(74, 0), (56, 34), (74, 58), (52, 90), (62, 128)]
    pygame.draw.polygon(right, (0, 0, 0, 0), [(0, 0), *crack, (0, 128)])
    t.blit(right, (0, 0))
    pygame.draw.lines(t, '#ffffff', False, crack, 5)
    mask = pygame.Surface((128, 128), pygame.SRCALPHA)
    pygame.draw.rect(mask, '#ffffff', mask.get_rect(), border_radius=20)
    t.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return (pygame.transform.scale if size >= 128 else pygame.transform.smoothscale)(t, (size, size))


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
