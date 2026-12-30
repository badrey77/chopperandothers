"""Contact sheets for looking at the art:  python shots.py out.png"""
import os, sys
os.environ['SDL_VIDEODRIVER'] = 'dummy'
import pygame
from collide import rig
from collide.roster import ROSTER
pygame.init(); pygame.display.set_mode((10, 10))
rows = []
for c in ROSTER:
    m = ROSTER[c].moves
    ps = [ROSTER[c].stance, rig.crouched(c), rig.AIRTUCK, m['5l'].strike, m['5h'].wind, m['5h'].strike, m['2h'].strike, m['jh'].strike, m['5s'].strike, m['6s'].strike, rig.HURTHI, rig.LIE, rig.WIN[c]]
    rows.append(ps)
out = pygame.Surface((13 * 120, len(rows) * 125)); out.fill('#7088a0')
for y, (c, ps) in enumerate(zip(ROSTER, rows)):
    for x, p in enumerate(ps):
        s, ox, oy, *_ = rig.draw_pose(p, c)
        out.blit(s, (x * 120 + 50 - ox, y * 125 + 116 - oy))
pygame.image.save(out, sys.argv[1])
