"""Test 54 (USER 2026-12-15): Javelineers job icon (42x41, game style: Dwarf.png frame, black interior, white symbol) - a javelin
in flight, point up-right, with three speed lines behind it."""
import os as _os_, sys
ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__)))) + '/'
from PIL import Image, ImageDraw
sys.path.insert(0, ROOT + 'jobs/abil'); import make_maulers as mm
S = ROOT + 'jobs/'; K = mm.K; P = mm.P
def jav(d):
    # the frame's black interior is the diamond |x - 20.5| + |y - 20| < 15.5: a javelin standing upright, point up, with speed
    # lines on its left (it is flying)
    cx = 21.5
    d.rectangle([*P(cx - 1.1, 12), *P(cx + 1.1, 33.5)], fill=255)               # shaft
    d.polygon([P(cx, 4.6), P(cx + 3.4, 10.5), P(cx, 14.5), P(cx - 3.4, 10.5)], fill=255)   # leaf point
    d.rectangle([*P(cx - 2.2, 14.2), *P(cx + 2.2, 15.6)], fill=255)              # socket ring
    for y0, x0, l in ((19, 17.2, 5.0), (24, 17.2, 6.0), (29, 17.6, 4.0)):        # speed lines
        d.rectangle([*P(x0 - l, y0 - 0.7), *P(x0, y0 + 0.7)], fill=255)
def main():
    big = Image.new('L', (42 * K, 41 * K), 0); jav(ImageDraw.Draw(big))
    m = big.resize((42, 41), Image.BOX); im = mm.base(); px = im.load(); mp = m.load()
    for y in range(41):
        for x in range(42):
            if mp[x, y] > 110 and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Javelineer.png'); im.resize((168, 164), Image.NEAREST).save(S + 'build/javelineer_x4.png')
if __name__ == '__main__': main()
