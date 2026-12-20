"""Dwarven Cannoneers (USER 2026-12-19): job icon.
  jobs/icons/Dwarven_Cannoneers.png  job icon 42x41 in the game style (Dwarf.png frame, black interior, white symbol): the dwarf hand
                                     cannon on the diagonal, muzzle up-right - barrel with two bands, flared muzzle, the grip and the
                                     breech knob, and a puff of the shot at the muzzle.
  make_cannoneer.py"""
import os as _os_, sys, math
sys.path.insert(0, _os_.path.dirname(_os_.path.abspath(__file__)))
from PIL import Image, ImageDraw
from make_spellsword import base, S, K
def job_icon():
    big = Image.new('L', (42 * K, 41 * K), 0); d = ImageDraw.Draw(big)
    a = math.radians(-35); ux, uy = math.cos(a), math.sin(a); vx, vy = -uy, ux
    def q(t0, t1, w0, w1, cx=12.5, cy=26.5):
        return [(( cx + ux * t + vx * w) * K, (cy + uy * t + vy * w) * K) for t, w in ((t0, -w0), (t1, -w1), (t1, w1), (t0, w0))]
    d.polygon(q(0, 15, 2.6, 2.3), fill=255)                      # barrel
    d.polygon(q(14.5, 18.0, 2.4, 3.4), fill=255)                 # flared muzzle
    for t in (4.0, 10.0): d.polygon(q(t, t + 1.4, 3.2, 3.2), fill=255)   # bands
    d.polygon(q(-2.6, 0.2, 1.6, 2.4), fill=255)                  # breech
    cx, cy = 12.5 + ux * 6 + vx * 2.4, 26.5 + uy * 6 + vy * 2.4
    d.polygon([((cx + vx * t + ux * w) * K, (cy + vy * t + uy * w) * K) for t, w in ((0, -0.9), (4.2, -0.9), (4.2, 0.9), (0, 0.9))], fill=255)   # grip
    mx, my = 12.5 + ux * 20.5, 26.5 + uy * 20.5
    for r, ox, oy in ((1.6, 0.0, 0.0), (1.2, 2.2, -1.4), (0.9, 1.0, -3.0)): d.ellipse(((mx + ox - r) * K, (my + oy - r) * K, (mx + ox + r) * K, (my + oy + r) * K), fill=255)   # the shot's puff
    m = big.resize((42, 41), Image.BOX); im = base(); px = im.load(); mp = m.load()
    for y in range(41):
        for x in range(42):
            if mp[x, y] > 100 and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Dwarven_Cannoneers.png')
    return im
if __name__ == '__main__':
    j = job_icon(); sh = Image.new('RGBA', (200, 200), (40, 40, 48, 255)); sh.alpha_composite(j.resize((168, 164), Image.NEAREST), (16, 18))
    sh.save(S + 'build/cannoneer_preview.png')
