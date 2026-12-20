"""Scorpion Catapult (USER 2026-12-20): job description picture IL_job_J_ScorpCat (Data\\Interface\\job_illust; eq.c names it from
the token) - the finished Scorpion Catapult (assets/scorpcat/units) posed in its throw (clip 10), rendered at a front three-quarter
on the game's layout (job_illust.picture): 128x128 DXT1, picture 80x112 top left in a 1 px gold frame and a 1 px dark line.
  scorpcat_il.py UNITS_DIR DATA1 OUT_DDS [PREVIEW_PNG] [CLIP FRAME YAW ZX ZY ZW]"""
import sys, os, io, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..', '..')
for p in ('tools/looks', 'scripts/tools', 'scripts/tools/kendal'): sys.path.insert(0, os.path.join(R, p))
import numpy as np, pack, smfw, kendal_preview as KP
from PIL import Image, ImageEnhance, ImageFilter
from job_illust import GOLD, DARK
def main(units, data1, out, prev=None, clip='10', frame='12', yaw='25', zx='0', zy='3.3', zw='8'):
    pk = pack.Pack(data1)
    mesh = open(os.path.join(units, 'C_DU_SC0.SMFX'), 'rb').read(); sd = open(os.path.join(units, 'C_SCORPION.SAF'), 'rb').read()
    m = smfw.read(mesh); tx = {}
    for o in m['objs']:
        t = smfw.mat_tex(o['mat'], 0); n = t.rsplit('.', 1)[0]; p = os.path.join(units, n + '.dds')
        d = open(p, 'rb').read() if os.path.exists(p) else (pk.read(n + '.dds') or pk.read(n + '.tga'))
        tx[n.lower()] = np.array(Image.open(io.BytesIO(d)).convert('RGBA'))
    objs = KP.posed(mesh, sd, int(clip), float(frame))
    for o in objs: o['yaw'] = float(yaw)
    tmp = tempfile.mkdtemp(); png = os.path.join(tmp, 'il.png')
    KP.render([(objs, tx, '')], png, W=400, H=560, labels=False, zoom=(float(zx), float(zy), float(zw)), bg=(0.42, 0.36, 0.28))
    im = Image.open(png).convert('RGB').resize((76, 108), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.08).filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    o = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    fr = Image.new('RGBA', (80, 112), GOLD + (255,)); fr.paste(Image.new('RGBA', (78, 110), DARK + (255,)), (1, 1)); fr.paste(im, (2, 2))
    o.paste(fr, (0, 0)); p = os.path.join(tmp, 'p.png'); o.save(p)
    subprocess.run(['convert', p, '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=0', out], check=True)
    if prev: Image.open(png).save(prev)
if __name__ == '__main__': main(*sys.argv[1:])
