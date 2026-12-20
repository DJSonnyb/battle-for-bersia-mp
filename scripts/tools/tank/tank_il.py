"""Dwarf Battle Tank (USER 2026-12-18): job description picture IL_job_J_DwarfTank (Data\\Interface\\job_illust; eq.c names it from the
token) - the finished tank (assets/tank/units) rendered in Blender from the front three-quarter, barrels towards the viewer, on a
dusty battlefield ground; the game's layout (job_illust.picture): 128x128 DXT1, picture 80x112 top left in a 1 px gold frame and a
1 px dark line, the rest transparent.
  tank_il.py UNITS_DIR OUT_DDS [PREVIEW_PNG]"""
import sys, os, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import numpy as np, bpy
from PIL import Image, ImageEnhance, ImageFilter
import tank_pose as TPO, tank_model as TM
from job_illust import GOLD, DARK
def main(units, out, prev=None):
    tmp = tempfile.mkdtemp()
    os.environ['YAW'] = '-38'; os.environ['DIST'] = '2500'
    orig_res = (bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y)
    TPO_main = TPO.main
    # render one frame (stand) at portrait size
    import saf, smfw
    TM.reset(); TM._M.clear()
    TPO.main(units, os.path.join(tmp, 'il.png'), "[(10, 0, '')]")
    im = Image.open(os.path.join(tmp, 'il_10_0.png')).convert('RGB')     # 640 x 460
    w, h = im.size; cw = int(h * 80 / 112); x0 = (w - cw) // 2 - 48
    im = im.crop((x0, 0, x0 + cw, h)).resize((76, 108), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(0.85); im = ImageEnhance.Contrast(im).enhance(1.08).filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    o = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    fr = Image.new('RGBA', (80, 112), GOLD + (255,)); fr.paste(Image.new('RGBA', (78, 110), DARK + (255,)), (1, 1)); fr.paste(im, (2, 2))
    o.paste(fr, (0, 0)); p = os.path.join(tmp, 'p.png'); o.save(p)
    subprocess.run(['convert', p, '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=0', out], check=True)
    if prev: o.crop((0, 0, 80, 112)).resize((240, 336), Image.NEAREST).save(prev)
if __name__ == '__main__': main(*sys.argv[1:4])
