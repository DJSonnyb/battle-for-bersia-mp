"""Arein High Knights (USER 2026-12-16): job icon.
  jobs/icons/Arein_High_Knight.png  job icon 42x41 in the game style (Dwarf.png frame, black interior, white symbol): the Arein
                                    greatsword point up - a long leaf blade, the crescent guard swept towards it, a long grip with
                                    two leaves hanging from it and a round pommel.
  make_highknight.py"""
import os as _os_, sys, math
sys.path.insert(0, _os_.path.dirname(_os_.path.abspath(__file__)))
from PIL import Image, ImageDraw
from make_spellsword import base, S, K
def leaf(d, cx, cy, ang, L, w, k):
    a = math.radians(ang); ux, uy = math.sin(a), -math.cos(a); px_, py_ = -uy, ux; pts_l, pts_r = [], []
    for i in range(11):
        t = i / 10; ww = w * math.sin(math.pi * t) ** 0.8
        x, y = cx + ux * L * t, cy + uy * L * t
        pts_l.append(((x + px_ * ww) * k, (y + py_ * ww) * k)); pts_r.append(((x - px_ * ww) * k, (y - py_ * ww) * k))
    d.polygon(pts_l + pts_r[::-1], fill=255)
def job_icon():
    big = Image.new('L', (42 * K, 41 * K), 0); d = ImageDraw.Draw(big)
    cx = 20.5
    # blade: from the guard (y 26) to the point (y 6), swelling a little (leaf blade)
    pts_l, pts_r = [], []
    for i in range(13):
        t = i / 12; y = 26 - 20 * t
        w = (1.5 + 0.5 * math.sin(math.pi * min(t / 0.62, 1) * 0.5) ** 2) if t < 0.62 else 2.0 * (1 - ((t - 0.62) / 0.38) ** 1.6)
        pts_l.append(((cx - max(w, 0.05)) * K, y * K)); pts_r.append(((cx + max(w, 0.05)) * K, y * K))
    d.polygon(pts_l + pts_r[::-1], fill=255)
    # crescent guard swept up towards the blade
    g = []
    for i in range(21):
        s = -1 + i / 10; g.append(((cx + 7.5 * s) * K, (26.6 - 3.2 * abs(s) ** 2) * K))
    for i in range(20, -1, -1):
        s = -1 + i / 10; g.append(((cx + 7.5 * s) * K, (28.2 - 3.6 * abs(s) ** 2 - 0.9 * abs(s)) * K))
    d.polygon(g, fill=255)
    d.rectangle([(cx - 0.9) * K, 28 * K, (cx + 0.9) * K, 33.2 * K], fill=255)                     # grip
    d.ellipse([(cx - 1.7) * K, 32.6 * K, (cx + 1.7) * K, 35.8 * K], fill=255)                      # pommel
    leaf(d, cx - 2.2, 31.0, -128, 6.5, 1.5, K); leaf(d, cx + 2.2, 31.0, 128, 6.5, 1.5, K)            # two leaves hanging from the grip
    m = big.resize((42, 41), Image.BOX); im = base(); px = im.load(); mp = m.load()
    for y in range(41):
        for x in range(42):
            if mp[x, y] > 100 and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Arein_High_Knight.png')
    return im
if __name__ == '__main__':
    j = job_icon(); sh = Image.new('RGBA', (200, 200), (40, 40, 48, 255)); sh.alpha_composite(j.resize((168, 164), Image.NEAREST), (16, 18))
    sh.save(S + 'build/highknight_preview.png')
