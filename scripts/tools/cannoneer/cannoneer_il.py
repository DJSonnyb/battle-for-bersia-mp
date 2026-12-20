"""Dwarven Cannoneers (USER 2026-12-19): job description picture IL_job_J_DwarfCannon (Data\\Interface\\job_illust; eq.c names it from
the token) - a Cannoneer in the braced aim (C_DWARF.SAF motion 53) with the hand cannon, front three-quarter, rendered with the
Workbench previewer; the game's layout (job_illust): 128x128 DXT1, picture 80x112 top left in a 1 px gold frame and a 1 px dark
line, the rest transparent.
  cannoneer_il.py DATA1_DAT UNITS_DIR OUT_DDS [PREVIEW_PNG]"""
import sys, os, io, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, os.path.join(TOOLS, 'kendal')); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import kendal_preview as KP, pack
from job_illust import GOLD, DARK
def main(data1, units, out, prev=None):
    P = pack.Pack(data1); saf = open(os.path.join(units, 'C_DWARF.SAF'), 'rb').read()
    sm = P.read('C_HL_D00.SMFX'); gun = P.read('E_HL_D3_R.SMFX')
    tex = lambda n: np.asarray(Image.open(io.BytesIO(P.read(n))).convert('RGBA'))
    texs = {'c_hl_d00_body': tex('C_HL_D00_BODY.dds'), 'c_hs_ir_team': tex('C_HS_ir_team.dds'), 'e_hl_d3_r': tex('E_HL_D3_R.dds')}
    o = KP.posed(sm, saf, 54, 2) + KP.weapon(gun, saf, 54, 2, 'Bip01 R Hand')
    for x in o: x['yaw'] = 35
    tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'il.png')
    KP.render([(o, texs, '')], p, W=460, H=640, labels=False, bg=(0.36, 0.31, 0.25))
    im = Image.open(p).convert('RGB'); a = np.asarray(im).astype(int); bgc = a[2, 2]
    ys, xs = np.where(np.abs(a - bgc).sum(2) > 30); cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
    h = int((ys.max() - ys.min()) * 1.12); w = int(h * 80 / 112)
    im = im.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h)).resize((76, 108), Image.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(1.15); im = ImageEnhance.Contrast(im).enhance(1.08).filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    o = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    fr = Image.new('RGBA', (80, 112), GOLD + (255,)); fr.paste(Image.new('RGBA', (78, 110), DARK + (255,)), (1, 1)); fr.paste(im, (2, 2))
    o.paste(fr, (0, 0)); q = os.path.join(tmp, 'p.png'); o.save(q)
    subprocess.run(['convert', q, '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=0', out], check=True)
    if prev: o.crop((0, 0, 80, 112)).resize((240, 336), Image.NEAREST).save(prev)
if __name__ == '__main__': main(*sys.argv[1:5])
