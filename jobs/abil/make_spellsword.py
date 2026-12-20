"""Test 55 (USER 2026-12-15): Spellswords icons.
  jobs/icons/Spellsword.png        job icon 42x41 in the game style (Dwarf.png frame, black interior, white symbol): two crossed
                                   curved blades (Lucretia's scimitars), points up.
  jobs/icons/ElementalAssault.png  Elemental Assault ability icon 36x36: "an enhanced version" of Elemental Boost - the game's
                                   Elemental Boost icon (Font2.dds rect 254,74-290,110 = _UVID_ABILITY_ELEMENTAL_BOOST) with its
                                   yellow / red glow turned violet-blue (brightness kept; alpha made binary like the packed icons)
                                   and two thin crossed blades over the head.
  make_spellsword.py FONT2_DDS   (Steam's Font2.dds)"""
import os as _os_, sys, colorsys, math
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
def blade(d, cx, cy, ang, L, w, k=1.0, fill=255):
    """a curved scimitar from the grip (cx, cy) along angle ang (deg, 0 = up), length L, curving to the right"""
    a = math.radians(ang); ux, uy = math.sin(a), -math.cos(a); px_, py_ = -uy, ux
    edge, back = [], []
    for i in range(13):
        t = i / 12; bend = 4.0 * t * t; wid = w * (1 - 0.8 * t)
        x = cx + ux * L * t + px_ * bend; y = cy + uy * L * t + py_ * bend
        edge.append(((x + px_ * wid) * k, (y + py_ * wid) * k)); back.append(((x - px_ * wid * 0.4) * k, (y - py_ * wid * 0.4) * k))
    d.polygon(edge + back[::-1], fill=fill)
    # cross guard and grip
    gx, gy = cx * k, cy * k
    d.line([(gx - px_ * 2.6 * k, gy - py_ * 2.6 * k), (gx + px_ * 2.6 * k, gy + py_ * 2.6 * k)], fill=fill, width=int(1.3 * k))
    d.line([(gx, gy), (gx - ux * 4.0 * k, gy - uy * 4.0 * k)], fill=fill, width=int(1.4 * k))
def job_icon():
    big = Image.new('L', (42 * K, 41 * K), 0); d = ImageDraw.Draw(big)
    blade(d, 14.5, 29.0, 30, 19.5, 2.7, K)
    blade(d, 26.5, 29.0, -36, 19.5, 2.7, K)
    m = big.resize((42, 41), Image.BOX); im = base(); px = im.load(); mp = m.load()
    for y in range(41):
        for x in range(42):
            if mp[x, y] > 100 and abs(x - 20.5) + abs(y - 20) < 15.5: px[x, y] = (255, 251, 255, 255)
    im.save(S + 'icons/Spellsword.png')
    return im
def assault(font2):
    e = Image.open(font2).convert('RGBA').crop((254, 74, 290, 110)); px = e.load()
    for y in range(36):
        for x in range(36):
            r, g, b, a = px[x, y]
            if a < 40: px[x, y] = (0, 0, 0, 0); continue
            r, g, b = r * a // 255, g * a // 255, b * a // 255
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s > 0.15: h = (h + 0.68) % 1.0                    # yellow / red -> violet-blue
            r, g, b = colorsys.hsv_to_rgb(h, s, v)
            px[x, y] = (int(r * 255 + .5), int(g * 255 + .5), int(b * 255 + .5), 255)
    big = Image.new('L', (36 * K, 36 * K), 0); d = ImageDraw.Draw(big)
    blade(d, 9.5, 31.0, 38, 24.0, 1.1, K); blade(d, 26.5, 31.0, -38, 24.0, 1.1, K)
    m = big.resize((36, 36), Image.BOX); mp = m.load()
    for y in range(36):
        for x in range(36):
            if mp[x, y] > 110: px[x, y] = (225, 240, 255, 255)
    e.save(S + 'icons/ElementalAssault.png')
    return e
if __name__ == '__main__':
    j = job_icon(); w = assault(sys.argv[1])
    eb = Image.open(sys.argv[1]).convert('RGBA').crop((254, 74, 290, 110))
    sh = Image.new('RGBA', (560, 200), (40, 40, 48, 255))
    sh.alpha_composite(j.resize((168, 164), Image.NEAREST), (10, 10)); sh.alpha_composite(eb.resize((144, 144), Image.NEAREST), (220, 20))
    sh.alpha_composite(w.resize((144, 144), Image.NEAREST), (390, 20))
    sh.save(S + 'build/spellsword_preview.png')
