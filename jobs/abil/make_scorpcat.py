"""Scorpion Catapult (USER 2026-12-20): job icon.
  jobs/icons/Scorpion_Catapult.png  job icon 42x41 in the custom-job style (Dwarf.png frame, black interior, white symbol): the game's
                                    own Scorpion glyph (Font2 J_DScorpion, its white pixels) with a catapult arm rising from its
                                    back inside the curl of the tail, a boulder in its cup.
  make_scorpcat.py"""
import os as _os_, sys, math, re
sys.path.insert(0, _os_.path.dirname(_os_.path.abspath(__file__)))
from PIL import Image, ImageDraw
from make_spellsword import base, S, K
R = S[:-5]
def glyph():
    uv = {}
    for l in open(R + 'assets/keaton/interface/K2UVSpecialFontTable.txt', encoding='latin1'):
        m = re.match(r'\s*"\((J_\w+)\)"\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)', l)
        if m: uv[m.group(1).lower()] = tuple(int(x) for x in m.groups()[1:])
    c = Image.open(R + 'assets/keaton/interface/Font2.dds').convert('RGBA').crop(uv['j_dscorpion']).load()
    return {(x, y) for y in range(42) for x in range(42) if c[x, y][3] > 128 and min(c[x, y][:3]) > 200 and abs(x - 20.5) + abs(y - 20.5) < 15}
def job_icon():
    big = Image.new('L', (42 * K, 41 * K), 0); d = ImageDraw.Draw(big)
    def bar(x0, y0, x1, y1, w):
        dx, dy = x1 - x0, y1 - y0; l = math.hypot(dx, dy); nx, ny = -dy / l * w, dx / l * w
        d.polygon([((x0 + nx) * K, (y0 + ny) * K), ((x1 + nx) * K, (y1 + ny) * K), ((x1 - nx) * K, (y1 - ny) * K), ((x0 - nx) * K, (y0 - ny) * K)], fill=255)
    bar(21.0, 18.5, 22.4, 13.8, 0.6)                           # the arm, up from the scorpion's back (inside the tail's curl)
    bar(20.6, 13.6, 24.0, 13.0, 0.6)                           # the cup
    r = 1.5; d.ellipse(((22.3 - r) * K, (11.4 - r) * K, (22.3 + r) * K, (11.4 + r) * K), fill=255)   # the boulder
    m = big.resize((42, 41), Image.BOX).load(); g = glyph(); im = base(); px = im.load()
    for y in range(41):
        for x in range(42):
            if (m[x, y] > 100 or (x, y) in g) and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Scorpion_Catapult.png')
    return im
if __name__ == '__main__':
    j = job_icon(); sh = Image.new('RGBA', (200, 200), (40, 40, 48, 255)); sh.alpha_composite(j.resize((168, 164), Image.NEAREST), (16, 18))
    sh.save(S + 'build/scorpcat_preview.png')
