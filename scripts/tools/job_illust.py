#!/usr/bin/env python3
"""Job description pictures (Data\\Interface\\job_illust\\IL_job_<job token>.dds, the name eq.c sox_fopen gives the job) for the custom jobs and the Encablossa, cut from the
USER's in-game screenshots (2026-11-21 / 11-23). Same layout as the game's own: 128x128 DXT1, picture 80x112 at the top left
(1 px gold frame, 1 px dark line), the rest transparent.

  job_illust.py SCREENSHOT_DIR OUTDIR [--preview PNG]
"""
import argparse, glob, os, subprocess, tempfile
from PIL import Image, ImageEnhance, ImageFilter, ImageStat

# out name, screenshot id (file name prefix), crop box (x0, y0, x1, y1) in the screenshot - about 5:7, the picture's shape
JOBS = [
    ('IL_job_J_Dwarf',        'c7555e3f', (740, 60, 1069, 523)),
    ('IL_job_J_FElf',   '8f7b475e', (480, 180, 800, 630)),
    ('IL_job_J_DElfM', '0880ef54', (150, 30, 450, 452)),
    ('IL_job_J_Lich',         'e606e744', (0, 250, 310, 686)),
    ('IL_job_J_Ogre',         '586c2a8f', (0, 40, 420, 630)),
    ('IL_job_J_EncaBrood',   '4f9c4ecd', (420, 200, 690, 580)),
    ('IL_job_J_EncaSpit',  'cd8fa330', (650, 200, 990, 677)),
    ('IL_job_J_EncaInf', 'c2e8c76e', (200, 520, 630, 1124)),
    ('IL_job_J_EncaFly',    'fc10dcc4', (70, 0, 235, 233)),
]
# Test 55g (USER 2026-12-16: "I also have some screenshots to use for you to replace some of the rendered images you did for their
# description images"): the USER's in-game shots of the new troops replace the rendered stand-ins (mauler_il / sergeant_il /
# spellsword_il / javelin_il / the Elf Ranger's render)
JOBS += [
    ('IL_job_J_HMauler',    'c952eff8', (150, 240, 520, 758)),
    ('IL_job_J_Sergeant',   '8099148e', (420, 400, 760, 876)),
    ('IL_job_J_Spellsword', 'ed7c3ef0', (0, 70, 300, 490)),
    ('IL_job_J_Javelin',    '89341885', (20, 110, 280, 474)),
    ('IL_job_J_ElfRanger',  '19d2cf70', (70, 400, 360, 806)),
]
GOLD, DARK = (136, 110, 42), (6, 4, 6)


def picture(src, box):
    im = Image.open(src).convert('RGB').crop(box).resize((76, 108), Image.LANCZOS)
    # even exposure: the game's pictures sit around this brightness (the dwarf shot is much darker than the snow one)
    lum = ImageStat.Stat(im.convert('L')).mean[0]
    if lum < 80: im = ImageEnhance.Brightness(im).enhance(min(1.5, 80 / max(lum, 1)))
    # the game's pictures are painted, muted and warm: a little less colour, a touch of contrast, warm shadows
    im = ImageEnhance.Color(im).enhance(0.78)
    im = ImageEnhance.Contrast(im).enhance(1.08)
    r, g, b = im.split()
    im = Image.merge('RGB', (r.point(lambda v: min(255, int(v * 1.06 + 4))), g, b.point(lambda v: int(v * 0.88))))
    im = im.filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    out = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    frame = Image.new('RGBA', (80, 112), GOLD + (255,))
    frame.paste(Image.new('RGBA', (78, 110), DARK + (255,)), (1, 1))
    frame.paste(im, (2, 2))
    out.paste(frame, (0, 0))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('shots'); ap.add_argument('out'); ap.add_argument('--preview'); ap.add_argument('--only', nargs='*')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); prev = []
    for name, sid, box in JOBS:
        if a.only and name not in a.only: continue
        src = glob.glob(os.path.join(a.shots, sid + '*'))[0]
        pic = picture(src, box); prev.append(pic)
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'p.png'); pic.save(p)
            subprocess.run(['convert', p, '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=0', os.path.join(a.out, name + '.dds')], check=True)
    if a.preview:
        sh = Image.new('RGB', (len(prev) * 90, 122), (0, 0, 0))
        for i, p in enumerate(prev): sh.paste(p.crop((0, 0, 80, 112)), (i * 90 + 5, 5))
        sh.resize((sh.width * 2, sh.height * 2), Image.NEAREST).save(a.preview)


if __name__ == '__main__':
    main()
