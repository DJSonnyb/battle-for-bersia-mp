"""Dwarf Battle Tank (USER 2026-12-18): job icon.
  jobs/icons/Dwarf_Battle_Tank.png  job icon 42x41 in the game style (Dwarf.png frame, black interior, white symbol): the tank side
                                    on - hull on two wheels, the upper tier with a smokestack, the cannon pointing right.
  make_tank.py"""
import os as _os_, sys, math
sys.path.insert(0, _os_.path.dirname(_os_.path.abspath(__file__)))
from PIL import Image, ImageDraw
from make_spellsword import base, S, K
def job_icon():
    big = Image.new('L', (42 * K, 41 * K), 0); d = ImageDraw.Draw(big)
    P = lambda pts: [(x * K, y * K) for x, y in pts]
    d.polygon(P([(11.0, 22.6), (29.5, 22.6), (28.0, 17.6), (13.0, 17.6)]), fill=255)                               # hull
    d.rectangle(P([(15.0, 13.0), (24.6, 16.6)]), fill=255)                                                           # upper tier
    d.rectangle(P([(16.4, 9.4), (18.6, 12.4)]), fill=255)                                                            # stack
    d.rectangle(P([(27.0, 18.4), (33.2, 20.6)]), fill=255)                                                           # cannon
    for x in (14.8, 25.6): d.ellipse(P([(x - 2.3, 23.4), (x + 2.3, 28.0)]), fill=255)                               # wheels
    m = big.resize((42, 41), Image.BOX); im = base(); px = im.load(); mp = m.load()
    for y in range(41):
        for x in range(42):
            if mp[x, y] > 100 and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Dwarf_Battle_Tank.png')
    return im
if __name__ == '__main__':
    j = job_icon(); sh = Image.new('RGBA', (200, 200), (40, 40, 48, 255)); sh.alpha_composite(j.resize((168, 164), Image.NEAREST), (16, 18))
    sh.save(S + 'build/tank_preview.png')
