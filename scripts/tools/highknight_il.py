#!/usr/bin/env python3
"""Arein High Knights (USER 2026-12-16): stand-in job description picture IL_job_J_AreinHK (Data\\Interface\\job_illust, the name eq.c
gives job 71 from its token) until the USER has an in-game shot of them (job_illust.py then replaces it): the knight in the Captain
look (C_HL_AK1) with the Arein greatsword in Gerald's stand (male motion 26 = his 0, frame 0; the attack frames read poorly at 76 x 108), on a misty forest-green ground; the game's layout - 128x128 DXT1, picture 80x112 top left in a 1 px gold frame and
a 1 px dark line, the rest transparent (job_illust.picture).

  highknight_il.py UNITS_DIR OUT_DDS [--preview PNG] [--motion M] [--frame F] [--yaw Y]"""
import argparse, os, sys, subprocess, tempfile
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'looks'))
import saf, smfw, render_s as RS
from job_illust import GOLD, DARK

def posed(o, Hn, W):
    v = np.c_[o['vb'][:, :3].astype(float), np.ones(len(o['vb']))]; n = o['vb'][:, 3:6].astype(float)
    out = np.zeros((len(v), 3)); on = np.zeros((len(v), 3))
    for r in o['w']:
        M = Hn[o['bones'][r['b']]]['ib'] @ W[o['bones'][r['b']]]; out[r['v']] += r['w'] * (v[r['v']] @ M)[:3]; on[r['v']] += r['w'] * (n[r['v']] @ M[:3, :3])
    return out, on

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('units'); ap.add_argument('out'); ap.add_argument('--preview')
    ap.add_argument('--motion', type=int, default=26); ap.add_argument('--frame', type=int, default=0); ap.add_argument('--yaw', type=float, default=210)
    a = ap.parse_args(); U = a.units
    _, H = saf.read_saf(open(os.path.join(U, 'C_DARK_ELF_MALE.SAF'), 'rb').read()); Hn = {b['name']: b for b in H}
    W = saf.pose(H, a.motion, a.frame)
    look = smfw.read(open(os.path.join(U, 'C_HL_AK1.SMFX'), 'rb').read()); ob = []
    for o in look['objs']:
        t = smfw.mat_tex(o['mat'], 0).rsplit('.', 1)[0]
        p, n = posed(o, Hn, W); ob.append(dict(verts=p, nrm=n, uvs=o['vb'][:, 6:8], tris=smfw.tris(o), tex=RS.load(os.path.join(U, t + '.dds')), spec=None))
    sw = smfw.read(open(os.path.join(U, 'E_HK_SW.SMFX'), 'rb').read())['objs'][0]; M = W['Bip01 R Hand']
    v = np.c_[sw['vb'][:, :3], np.ones(len(sw['vb']))] @ M
    ob.append(dict(verts=v[:, :3], nrm=sw['vb'][:, 3:6] @ M[:3, :3], uvs=sw['vb'][:, 6:8], tris=smfw.tris(sw), tex=RS.load(os.path.join(U, 'E_HK_SW.dds')), spec=None))
    allp = np.concatenate([x['verts'] for x in ob]); body = np.concatenate([x['verts'] for x in ob[:4]])
    c = np.array([(body[:, 0].min() + body[:, 0].max()) / 2, (allp[:, 1].min() + allp[:, 1].max()) / 2, (body[:, 2].min() + body[:, 2].max()) / 2])
    r = (allp[:, 1].max() - allp[:, 1].min()) / 2 * 1.04
    fig = RS.render(ob, 304, 432, a.yaw, 6, (c, r), ss=2, alpha=True)
    # ground: misty forest green-gold, lighter at the horizon
    yy = np.linspace(0, 1, 432)[:, None, None]; xx = np.linspace(0, 1, 304)[None, :, None]
    top, mid, low = np.array([0.20, 0.27, 0.22]), np.array([0.58, 0.60, 0.45]), np.array([0.22, 0.24, 0.16])
    g = np.where(yy < 0.62, top + (mid - top) * np.clip(yy / 0.62, 0, 1) ** 1.4, mid + (low - mid) * np.clip((yy - 0.62) / 0.38, 0, 1) ** 0.8) + 0 * xx
    rng = np.random.RandomState(3); mist = np.asarray(Image.fromarray((rng.rand(27, 19) * 255).astype(np.uint8)).resize((304, 432), Image.BICUBIC)).astype(float)[..., None] / 255
    g = np.clip(g * (0.9 + 0.2 * mist), 0, 1)
    bg = Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)).convert('RGBA')
    bg.alpha_composite(fig)
    im = bg.convert('RGB').resize((76, 108), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.08).filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    out = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    frame = Image.new('RGBA', (80, 112), GOLD + (255,)); frame.paste(Image.new('RGBA', (78, 110), DARK + (255,)), (1, 1)); frame.paste(im, (2, 2))
    out.paste(frame, (0, 0))
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, 'p.png'); out.save(p)
        subprocess.run(['convert', p, '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=0', a.out], check=True)
    if a.preview: out.crop((0, 0, 80, 112)).resize((240, 336), Image.NEAREST).save(a.preview)

if __name__ == '__main__':
    main()
