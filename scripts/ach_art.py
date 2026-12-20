#!/usr/bin/env python3
"""Achievement art (v1.5.1 test 14): one 512x512 texture, Data\\Interface\\BFB_Achievements.dds.
  (0,0)-(511,111)   the popup panel
  64x64 cells from y = 128, 8 per row: badge i = achievement i of scripts/achievements.py
Badges: a shield in the tier's metal (bronze / silver / gold) with a symbol for the kind of achievement. Drawn at 4x and scaled
down. Writes assets/ach/BFB_Achievements.dds (A8R8G8B8, no mip-maps) and assets/ach/preview.png.
"""
import math, os, struct, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from achievements import ACH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'ach')
SS = 4
METAL = [((92, 52, 26), (232, 160, 98), (255, 214, 168)),     # bronze: dark, mid, highlight
         ((96, 104, 116), (206, 213, 222), (250, 252, 255)),   # silver
         ((120, 86, 14), (238, 192, 74), (255, 240, 170))]     # gold
INK = (36, 30, 26)


def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def shield_poly(cx, top, w, h):
    """flat top with rounded corners, straight sides to 40 %, then curving to the point"""
    half, r = w / 2, 5 * SS
    pts = [(cx - half + r, top), (cx + half - r, top)]
    for k in range(1, 6):
        a = math.pi / 2 * k / 5
        pts.append((cx + half - r + r * math.sin(a), top + r - r * math.cos(a)))
    pts.append((cx + half, top + h * 0.40))
    for k in range(1, 31):
        t = k / 30
        pts.append((cx + half * math.cos(t * math.pi / 2) ** 1.3, top + h * 0.40 + h * 0.60 * t))
    for k in range(29, -1, -1):
        t = k / 30
        pts.append((cx - half * math.cos(t * math.pi / 2) ** 1.3, top + h * 0.40 + h * 0.60 * t))
    for k in range(5, 0, -1):
        a = math.pi / 2 * k / 5
        pts.append((cx - half + r - r * math.sin(a), top + r - r * math.cos(a)))
    return pts


def metal_fill(size, tier, mask):
    """vertical metal gradient with a soft diagonal sheen, cut to mask"""
    w, h = size
    dark, mid, hi = METAL[tier]
    img = Image.new('RGBA', size)
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        base = lerp(hi, mid, min(1, t * 1.6)) if t < 0.62 else lerp(mid, dark, (t - 0.62) / 0.38)
        for x in range(w):
            s = 0.18 * math.exp(-((x - y * 0.55 - w * 0.25) / (w * 0.12)) ** 2)
            c = lerp(base, (255, 255, 255), s)
            px[x, y] = c + (255,)
    img.putalpha(mask)
    return img


# ---------------------------------------------------------------- symbols, drawn on a 256x256 field centred at (128,128)
def g_banner(d, c):
    d.rectangle((70, 40, 82, 220), fill=c)
    d.polygon([(82, 46), (196, 46), (172, 88), (196, 130), (82, 130)], fill=c)
    d.ellipse((64, 28, 88, 52), fill=c)

def g_castle(d, c):
    d.rectangle((52, 110, 204, 214), fill=c)
    for x in (52, 84, 116, 148, 180):
        d.rectangle((x, 88, x + 24, 112), fill=c)
    d.rectangle((96, 60, 160, 112), fill=c)
    for x in (96, 120, 144):
        d.rectangle((x, 42, x + 16, 62), fill=c)
    d.pieslice((106, 150, 150, 194), 180, 360, fill=INK)
    d.rectangle((106, 172, 150, 214), fill=INK)

def _sword(d, c, ang):
    L = 150
    cx, cy = 128, 128
    ca, sa = math.cos(ang), math.sin(ang)
    def P(u, v): return (cx + u * ca - v * sa, cy + u * sa + v * ca)
    d.polygon([P(-L / 2 + 20, -9), P(L / 2 - 6, -9), P(L / 2 + 16, 0), P(L / 2 - 6, 9), P(-L / 2 + 20, 9)], fill=c)
    d.polygon([P(-L / 2 + 16, -30), P(-L / 2 + 28, -30), P(-L / 2 + 28, 30), P(-L / 2 + 16, 30)], fill=c)
    d.polygon([P(-L / 2 - 14, -7), P(-L / 2 + 16, -7), P(-L / 2 + 16, 7), P(-L / 2 - 14, 7)], fill=c)
    x, y = P(-L / 2 - 20, 0); d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=c)

def g_swords(d, c):
    _sword(d, c, math.radians(-135)); _sword(d, c, math.radians(-45))

def _small_shield(d, c, x0, y0, s, front):
    pts = [(x0, y0), (x0 + s, y0), (x0 + s, y0 + s * 0.5), (x0 + s / 2, y0 + s * 1.2), (x0, y0 + s * 0.5)]
    if front: d.polygon([(x - 0, y) for x, y in pts], fill=INK, outline=INK, width=14)
    d.polygon(pts, fill=c)
    if front:
        d.line([(x0 + s / 2, y0 + 14), (x0 + s / 2, y0 + s * 1.0)], fill=INK, width=10)
        d.line([(x0 + 16, y0 + s * 0.36), (x0 + s - 16, y0 + s * 0.36)], fill=INK, width=10)

def g_shields(d, c):
    _small_shield(d, c, 30, 34, 120, False); _small_shield(d, c, 106, 66, 120, True)


def g_helmet(d, c):
    d.chord((54, 40, 202, 200), 180, 360, fill=c)
    d.rectangle((54, 118, 202, 206), fill=c)
    d.rectangle((70, 112, 186, 128), fill=INK)
    d.rectangle((120, 112, 136, 196), fill=INK)
    d.polygon([(118, 40), (138, 40), (150, 14), (106, 14)], fill=c)

def g_scroll(d, c):
    d.rectangle((60, 66, 196, 194), fill=c)
    d.ellipse((44, 52, 76, 84), fill=c); d.ellipse((180, 176, 212, 208), fill=c)
    d.ellipse((50, 58, 70, 78), fill=INK)
    pts = [(84, 170), (110, 120), (132, 148), (156, 96), (176, 132)]
    d.line(pts, fill=INK, width=7)
    for x, y in ((84, 170), (176, 132)): d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=INK)
    d.line([(150, 82), (170, 102)], fill=INK, width=7); d.line([(170, 82), (150, 102)], fill=INK, width=7)

def g_skull(d, c):
    d.ellipse((60, 36, 196, 162), fill=c)
    d.rounded_rectangle((86, 140, 170, 206), 14, fill=c)
    d.ellipse((84, 92, 120, 128), fill=INK); d.ellipse((136, 92, 172, 128), fill=INK)
    d.polygon([(128, 134), (118, 156), (138, 156)], fill=INK)
    for x in (100, 120, 140): d.rectangle((x, 176, x + 10, 206), fill=INK)

def g_hammer(d, c):
    d.polygon([(118, 92), (138, 92), (146, 222), (110, 222)], fill=c)
    d.rounded_rectangle((52, 40, 204, 96), 10, fill=c)
    d.rectangle((64, 54, 192, 62), fill=INK)

def g_claw(d, c):
    for i, (x, rot) in enumerate(((70, -0.35), (118, -0.1), (166, 0.18))):
        pts = []
        for k in range(0, 21):
            t = k / 20
            ang = rot + t * 1.2
            pts.append((x + 34 * math.sin(ang) * t + 6, 30 + 170 * t - 20 * t * t))
        for k in range(20, -1, -1):
            t = k / 20
            pts.append((x + 34 * math.sin(rot + t * 1.2) * t - 18 * (1 - t) - 2, 30 + 170 * t - 20 * t * t))
        d.polygon(pts, fill=c)

def g_tower(d, c):
    d.polygon([(84, 214), (96, 86), (160, 86), (172, 214)], fill=c)
    for x in (80, 112, 144):
        d.rectangle((x, 58, x + 32, 90), fill=c)
    d.rectangle((76, 84, 180, 98), fill=c)
    d.pieslice((112, 120, 144, 152), 180, 360, fill=INK); d.rectangle((112, 136, 144, 166), fill=INK)
    d.pieslice((110, 176, 146, 212), 180, 360, fill=INK); d.rectangle((110, 194, 146, 214), fill=INK)

def g_crown(d, c):
    d.polygon([(46, 196), (46, 84), (88, 136), (128, 60), (168, 136), (210, 84), (210, 196)], fill=c)
    for x, y in ((46, 76), (128, 50), (210, 76)): d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=c)
    d.rectangle((46, 166, 210, 180), fill=INK)

def g_flame(d, c):
    def drop(cx, cy, r, tip, fill):
        pts = []
        for k in range(0, 61):
            t = k / 60 * 2 * math.pi
            if math.cos(t) >= 0: pts.append((cx + r * math.sin(t), cy + r * math.cos(t)))
            else:
                u = -math.cos(t)
                pts.append((cx + r * math.sin(t) * (1 - u) ** 0.7 + 10 * u * u * math.sin(2 * t), cy - tip * u ** 1.2))
        d.polygon(pts, fill=fill)
    drop(128, 150, 64, 150, c)
    drop(128, 172, 34, 70, INK)


def g_spiral(d, c):
    pts = []
    for k in range(0, 300):
        t = k / 300 * 5.2 * math.pi
        r = 6 + t * 5.2
        pts.append((128 + r * math.cos(t), 128 + r * math.sin(t)))
    d.line(pts, fill=c, width=16, joint='curve')

def g_dice(d, c):
    d.rounded_rectangle((48, 48, 208, 208), 26, fill=c)
    for x, y in ((88, 88), (168, 88), (128, 128), (88, 168), (168, 168)): d.ellipse((x - 15, y - 15, x + 15, y + 15), fill=INK)

def g_book(d, c):
    d.polygon([(128, 70), (40, 52), (40, 196), (128, 214)], fill=c)
    d.polygon([(128, 70), (216, 52), (216, 196), (128, 214)], fill=c)
    d.line([(128, 70), (128, 214)], fill=INK, width=8)
    for y in (90, 116, 142, 168):
        d.line([(58, y), (112, y + 10)], fill=INK, width=5); d.line([(144, y + 10), (198, y)], fill=INK, width=5)

GLYPH = dict(banner=g_banner, castle=g_castle, swords=g_swords, shields=g_shields, helmet=g_helmet, scroll=g_scroll, skull=g_skull,
             hammer=g_hammer, claw=g_claw, tower=g_tower, crown=g_crown, flame=g_flame, spiral=g_spiral, dice=g_dice, book=g_book)


def badge(tier, icon):
    N = 64 * SS
    img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    # drop shadow
    sh = Image.new('L', (N, N), 0); ImageDraw.Draw(sh).polygon(shield_poly(N / 2, 5 * SS, 54 * SS, 58 * SS), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(2.5 * SS))
    img.paste((0, 0, 0, 255), (0, int(1.5 * SS)), sh)
    outer = Image.new('L', (N, N), 0); ImageDraw.Draw(outer).polygon(shield_poly(N / 2, 3 * SS, 54 * SS, 58 * SS), fill=255)
    img.alpha_composite(metal_fill((N, N), tier, outer))
    # inner field
    inner = Image.new('L', (N, N), 0); ImageDraw.Draw(inner).polygon(shield_poly(N / 2, 8 * SS, 44 * SS, 48 * SS), fill=255)
    field = Image.new('RGBA', (N, N))
    fp = field.load()
    for y in range(N):
        c = lerp((52, 48, 56), (22, 20, 26), y / N)
        for x in range(N): fp[x, y] = c + (255,)
    field.putalpha(inner)
    img.alpha_composite(field)
    # symbol in the tier's light metal, on a 256 field scaled into the inner shield
    sym = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    GLYPH[icon](ImageDraw.Draw(sym), METAL[tier][2] + (255,))
    k = int(37 * SS)
    sym = sym.resize((k, k), Image.LANCZOS)
    img.alpha_composite(sym, (int(N / 2 - k / 2), int(7 * SS + (44 * SS - k) / 2)))
    # rim highlight
    ImageDraw.Draw(img).line(shield_poly(N / 2, 3 * SS, 54 * SS, 58 * SS)[:7], fill=METAL[tier][2] + (200,), width=SS)
    return img.resize((64, 64), Image.LANCZOS)


def panel():
    W, H = 512 * SS, 112 * SS
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((2 * SS, 2 * SS, W - 2 * SS, H - 2 * SS), 18 * SS, fill=255)
    bg = Image.new('RGBA', (W, H)); bp = bg.load()
    for y in range(H):
        for x in range(0, W):
            t = y / H
            c = lerp((34, 32, 40), (14, 13, 18), t)
            v = 0.06 * math.exp(-((x / W - 0.18) / 0.22) ** 2)
            bp[x, y] = lerp(c, (120, 96, 50), v) + (238,)
    bg.putalpha(m.point(lambda a: a * 238 // 255))
    img.alpha_composite(bg)
    d = ImageDraw.Draw(img)
    gold, goldd = (226, 184, 92, 255), (120, 88, 34, 255)
    d.rounded_rectangle((2 * SS, 2 * SS, W - 2 * SS, H - 2 * SS), 18 * SS, outline=goldd, width=3 * SS)
    d.rounded_rectangle((6 * SS, 6 * SS, W - 6 * SS, H - 6 * SS), 14 * SS, outline=gold, width=SS)
    # icon socket on the left
    cx, cy, r = 58 * SS, 56 * SS, 42 * SS
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(10, 9, 12, 255), outline=gold, width=2 * SS)
    d.ellipse((cx - r + 5 * SS, cy - r + 5 * SS, cx + r - 5 * SS, cy + r - 5 * SS), outline=goldd, width=SS)
    # divider line under the heading
    d.line((112 * SS, 34 * SS, 488 * SS, 34 * SS), fill=goldd, width=SS)
    for x in (112, 488): d.polygon([(x * SS, 30 * SS), ((x + 4) * SS, 34 * SS), (x * SS, 38 * SS), ((x - 4) * SS, 34 * SS)], fill=gold)
    # v1.5.1 test 35: the heading is part of the art (the game's text drawing showed nothing on this layer - USER screenshot)
    f = lora(FONT_B, 15 * SS)
    x = 122 * SS
    for ch in 'ACHIEVEMENT UNLOCKED':
        d.text((x, 11 * SS), ch, font=f, fill=gold)
        x += d.textlength(ch, font=f) + 2.2 * SS
    return img.resize((512, 112), Image.LANCZOS)


FONT_V = '/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf'   # Lora (SIL Open Font License)
FONT_B, FONT_R = 'Bold', 'Regular'


def lora(style, size):
    f = ImageFont.truetype(FONT_V, size)
    f.set_variation_by_name(style)
    return f
TW, TH = 512, 80          # one achievement's name + description, white / light grey, drawn under the panel's divider


def text_strip(name, desc):
    W, H = TW * SS, TH * SS
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for size in range(34, 18, -1):
        fb = lora(FONT_B, size * SS)
        if d.textlength(name, font=fb) <= W - 8 * SS: break
    for size in range(24, 12, -1):
        fr = lora(FONT_R, size * SS)
        if d.textlength(desc, font=fr) <= W - 8 * SS: break
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)      # soft dark shadow so it reads on any panel
    ds.text((4 * SS + 2 * SS, 2 * SS + 2 * SS), name, font=fb, fill=(0, 0, 0, 200))
    ds.text((4 * SS + 2 * SS, 46 * SS + 2 * SS), desc, font=fr, fill=(0, 0, 0, 200))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2 * SS)))
    d.text((4 * SS, 2 * SS), name, font=fb, fill=(255, 255, 255, 255))
    d.text((4 * SS, 46 * SS), desc, font=fr, fill=(196, 191, 180, 255))
    return img.resize((TW, TH), Image.LANCZOS)


def write_dds(img, path):
    w, h = img.size
    hdr = struct.pack('<4sIIIIIII', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x8, h, w, w * 4, 0, 1)
    hdr += b'\0' * 44
    hdr += struct.pack('<IIIIIIII', 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    hdr += struct.pack('<IIIII', 0x1000, 0, 0, 0, 0)
    r, g, b, a = img.split()
    data = Image.merge('RGBA', (b, g, r, a)).tobytes()           # BGRA in memory = A8R8G8B8
    open(path, 'wb').write(hdr + data)


def main():
    os.makedirs(OUT, exist_ok=True)
    atlas = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    atlas.alpha_composite(panel(), (0, 0))
    for i, a in enumerate(ACH):
        atlas.alpha_composite(badge(a[1], a[6]), ((i % 8) * 64, 128 + (i // 8) * 64))
    write_dds(atlas, os.path.join(OUT, 'BFB_Achievements.dds'))
    prev = Image.new('RGBA', atlas.size, (60, 70, 60, 255)); prev.alpha_composite(atlas)
    prev.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'preview.png'))
    print('wrote', os.path.join(OUT, 'BFB_Achievements.dds'), len(ACH), 'badges')
    # v1.5.1 test 35: Data\\Interface\\BFB_Achievements_Text.dds, 1024x2048 DXT5: strip i at ((i % 2) * 512, (i // 2) * 80)
    tx = Image.new('RGBA', (1024, 2048), (0, 0, 0, 0))
    for i, a in enumerate(ACH): tx.alpha_composite(text_strip(a[4], a[5]), ((i % 2) * TW, (i // 2) * TH))
    tx.save(os.path.join(OUT, 'BFB_Achievements_Text.dds'), pixel_format='DXT5')
    prev = Image.new('RGBA', (1024, 640), (30, 28, 34, 255)); prev.alpha_composite(tx.crop((0, 0, 1024, 640)))
    prev.save(os.path.join(OUT, 'preview_text.png'))
    print('wrote', os.path.join(OUT, 'BFB_Achievements_Text.dds'), len(ACH), 'text strips')


if __name__ == '__main__':
    main()
