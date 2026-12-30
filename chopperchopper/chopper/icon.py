"""App icon, drawn from the Apache sprite. Rebuild icon.ico with:  python -m chopper.icon"""
import io
import struct
from pathlib import Path

import pygame

from . import sprites
from .pixel import Pen, finish, quant

SKY = ['#b83820', '#d05c28', '#e88038', '#f8a848']


def icon(size=256):
    """Sunset tile with the helicopter on it. Drawn at 128 px, then scaled."""
    tile = pygame.Surface((128, 128), pygame.SRCALPHA)
    for i, col in enumerate(SKY):
        tile.fill(quant(col, 16), (0, i * 32, 128, 32))
    pygame.draw.circle(tile, quant('#f8e8a0', 16), (88, 44), 26)
    big = pygame.Surface((400, 300), pygame.SRCALPHA)
    sprites.chopper(Pen(big, 16, 200, 180, .76, .14), 'apache', 0)
    art, _ = finish(big, 16)
    tile.blit(art, art.get_rect(center=(64, 68)))
    mask = pygame.Surface((128, 128), pygame.SRCALPHA)
    pygame.draw.rect(mask, '#ffffff', mask.get_rect(), border_radius=20)
    tile.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    scale = pygame.transform.scale if size >= 128 else pygame.transform.smoothscale
    return scale(tile, (size, size))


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
