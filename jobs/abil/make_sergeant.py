"""Test 55 (USER 2026-12-15 14:47): Sergeant Spearmen job icon 42x41 in the game style (Dwarf.png frame, black interior, white
symbol): a kite shield with a short spear behind it, point up.
  make_sergeant.py"""
import os as _os_
ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__)))) + '/'
from PIL import Image, ImageDraw
S = ROOT + 'jobs/'
K = 8
def base():
    im = Image.open(S + 'icons/Dwarf.png').convert('RGBA'); px = im.load()
    for y in range(41):
        for x in range(42):
            if px[x, y][3] and abs(x - 20.5) + abs(y - 20) < 16.5: px[x, y] = (0, 0, 0, 255)
    return im
def P(x, y): return (x * K, y * K)
def draw(d):
    # spear upright to the right of the shield, leaf head at the top (inside the frame's diamond |x-20.5|+|y-20| < 15.5)
    sx = 24.2
    d.line([P(sx, 31.0), P(sx, 14.0)], fill=255, width=int(1.4 * K))
    d.polygon([P(sx, 8.6), P(sx + 1.9, 12.2), P(sx, 14.6), P(sx - 1.9, 12.2)], fill=255)
    # kite shield: round top, point at the bottom, a dark cross
    cx = 15.8
    d.polygon([P(cx - 6.0, 15.0), P(cx - 5.0, 13.0), P(cx, 12.2), P(cx + 5.0, 13.0), P(cx + 6.0, 15.0), P(cx + 5.2, 21.8), P(cx, 29.5), P(cx - 5.2, 21.8)], fill=255)
    d.line([P(cx, 14.2), P(cx, 26.5)], fill=0, width=int(0.9 * K))
    d.line([P(cx - 4.2, 16.8), P(cx + 4.2, 16.8)], fill=0, width=int(0.9 * K))
def job_icon():
    big = Image.new('L', (42 * K, 41 * K), 0); draw(ImageDraw.Draw(big))
    m = big.resize((42, 41), Image.BOX); im = base(); px = im.load(); mp = m.load()
    for y in range(41):
        for x in range(42):
            if mp[x, y] > 110 and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Sergeant_Spearman.png')
    return im
if __name__ == '__main__':
    j = job_icon(); sh = Image.new('RGBA', (200, 200), (40, 40, 48, 255)); sh.alpha_composite(j.resize((168, 164), Image.NEAREST), (16, 18))
    sh.save(S + 'build/sergeant_preview.png')
