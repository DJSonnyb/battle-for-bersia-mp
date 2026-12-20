"""Test 53 (USER 2026-12-15): Heavy Maulers icons.
  jobs/icons/Heavy_Mauler.png  job icon 42x41 in the game style (Dwarf.png frame, black interior, white symbol): "just a Hammer in
                               a vertical position (large head like ruperts design)" - long haft with a pommel spike, a big
                               block head with flanged faces and a spike on top.
  jobs/icons/WarCry.png        War Cry ability icon 36x36: "a version of the orcs enrage ability ... the same icon coloured Blue" -
                               the game's Enrage icon (Font2.dds rect 254,37-290,73 = _UVID_ABILITY_ENRAGE_HEAL) with its hue moved
                               from red to blue (brightness and alpha kept; alpha made binary like the packed icons).
  make_maulers.py FONT2_DDS   (Steam's Font2.dds)"""
import os as _os_, sys, colorsys
ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__)))) + '/'
from PIL import Image, ImageDraw
sys.path.insert(0, ROOT + 'jobs/enca')
S = ROOT + 'jobs/'
K = 8
def base():
    im = Image.open(S + 'icons/Dwarf.png').convert('RGBA'); px = im.load()
    for y in range(41):
        for x in range(42):
            if px[x, y][3] and abs(x - 20.5) + abs(y - 20) < 16.5: px[x, y] = (0, 0, 0, 255)
    return im
def P(x, y): return (x * K, y * K)
def hammer(d):
    # the frame's black interior is the diamond |x - 20.5| + |y - 20| < 15.5, so the head sits at the middle where it is widest
    cx = 20.5
    d.rectangle([*P(cx - 1.3, 19), *P(cx + 1.3, 31.5)], fill=255)               # haft
    d.polygon([P(cx - 1.7, 31.5), P(cx + 1.7, 31.5), P(cx, 34.6)], fill=255)    # pommel spike
    d.rectangle([*P(cx - 2.3, 27.2), *P(cx + 2.3, 28.6)], fill=255)              # grip ring
    d.rectangle([*P(cx - 6.6, 11.8), *P(cx + 6.6, 19.6)], fill=255)             # big block head
    d.rectangle([*P(cx - 4.6, 15.1), *P(cx + 4.6, 16.3)], fill=0)                # band around the head
    d.polygon([P(cx - 2.4, 12), P(cx + 2.4, 12), P(cx, 6.3)], fill=255)         # top spike
def job_icon():
    big = Image.new('L', (42 * K, 41 * K), 0); hammer(ImageDraw.Draw(big))
    m = big.resize((42, 41), Image.BOX); im = base(); px = im.load(); mp = m.load()
    for y in range(41):
        for x in range(42):
            if mp[x, y] > 110 and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Heavy_Mauler.png')
    return im
def war_cry(font2):
    e = Image.open(font2).convert('RGBA').crop((254, 37, 290, 73)); px = e.load()
    for y in range(36):
        for x in range(36):
            r, g, b, a = px[x, y]
            if a < 40: px[x, y] = (0, 0, 0, 0); continue
            r, g, b = r * a // 255, g * a // 255, b * a // 255   # binary alpha: the dim sphere stays, as over black
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            h = (h + 0.60) % 1.0 if s > 0.15 else h                          # red (0) -> blue (0.60)
            r, g, b = colorsys.hsv_to_rgb(h, s, v)
            px[x, y] = (int(r * 255 + .5), int(g * 255 + .5), int(b * 255 + .5), 255)
    e.save(S + 'icons/WarCry.png')
    return e
if __name__ == '__main__':
    j = job_icon(); w = war_cry(sys.argv[1])
    sh = Image.new('RGBA', (400, 200), (40, 40, 48, 255))
    sh.alpha_composite(j.resize((168, 164), Image.NEAREST), (10, 10)); sh.alpha_composite(w.resize((144, 144), Image.NEAREST), (220, 20))
    sh.save(S + 'build/maulers_preview.png')
