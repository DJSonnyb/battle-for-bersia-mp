#!/usr/bin/env python3
"""Dwarven Cannoneers - cannon looks as Barracks items (USER 2026-12-19 14:59: "3 or 4 recoloured ... and then perhaps 1 or 2
different shaped versions"; 15:00: the Dwarven Cannon is already an item (type 45, E_HL_DC, WeaponMeshList -> 174)).

Each look = a hand mesh (Bip01 R Hand frame, as E_HL_D3_R) + its back copy (Bip01 Spine2, cannoneer_gen.back_mesh) + for the
recolours a new texture (the spec map stays E_HL_D3_R_SPEC). net/eq.c offers them to the Cannoneers on the type 45 list
(variants CN_MARK + i, pictures ItemImage E_HL_DC<variant>.dds); net/mauler.c eqr_fix puts the chosen hand mesh into slot 0 and
its back copy into slot 2 (default: 174 / 381).

  cannon_looks.py DATA1 UNITS_OUT ITEMIMAGE_OUT  (run by cannoneer_gen.py BUILD; the C_DWARF.SAF it uses is UNITS_OUT's)"""
import sys, os, io, math, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
from PIL import Image, ImageEnhance

CN_MARK = 0x4E80
HAND0, BACK0 = 382, 388      # WeaponList ids: hands 382-387, backs 388-393 (free: corpse meshes 314-348, props 401-899)
# (texture key or None = the original's, shape, item name) - order = variant CN_MARK + i = mesh HAND0 + i (net/eq.c cn_nm)
LOOKS = [('bronze', None, 'Bronze Dwarven Cannon'),
         ('blackgold', None, 'Black and Gold Dwarven Cannon'),
         ('runed', None, 'Runed Dwarven Cannon'),
         ('verdigris', None, 'Verdigris Dwarven Cannon'),
         (None, 'long', 'Long Dwarven Cannon'),
         (None, 'blunder', 'Dwarven Blunderbuss')]

def recolour(rgba, kind):
    """the officer cannon's texture re-finished; the leather strap (saturated brown) kept"""
    import cv2
    rgb, al = rgba[..., :3], rgba[..., 3:]
    hsv = cv2.cvtColor((rgb * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    sat, hue = hsv[..., 1] / 255, hsv[..., 0] * 2
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    leather = cv2.GaussianBlur(((sat > 0.28) & (hue > 10) & (hue < 45)).astype(np.float32), (5, 5), 0)[..., None]
    relief = cv2.GaussianBlur(lum, (0, 0), 0.9) - cv2.GaussianBlur(lum, (0, 0), 4.0)    # + raised edges / ornament, - grooves
    K = np.ones((2, 2), np.uint8)
    def clean(m): return cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_OPEN, K), (0, 0), 0.6)
    def tint(c, k=1.0, g=1.0): return (np.clip(lum, 0, 1) ** g)[..., None] * np.array(c, np.float32) * k
    if kind == 'bronze':
        new = tint([1.0, 0.72, 0.42], 1.55, 0.95) + np.clip(relief, 0, 1)[..., None] * np.array([0.6, 0.45, 0.2])
    elif kind == 'blackgold':
        gold = clean(np.clip((relief - 0.035) * 8, 0, 1).astype(np.float32))[..., None]
        new = tint([0.66, 0.68, 0.76], 1.0, 1.1) * (1 - gold) + gold * np.clip(tint([1.0, 0.80, 0.35], 2.3, 0.8), 0, 1)
    elif kind == 'runed':
        g0 = clean(np.clip((-relief - 0.04) * 8, 0, 1).astype(np.float32))
        groove = np.clip(1.4 * g0 + 0.9 * cv2.GaussianBlur(g0, (0, 0), 2.0), 0, 1)[..., None]
        new = tint([0.78, 0.84, 0.95], 0.85, 1.1) * (1 - groove) + groove * np.array([0.45, 0.95, 1.0])
    else:   # verdigris
        pat = np.clip((-relief + 0.02) * 8, 0, 1)[..., None] * 0.85 + np.clip((0.35 - lum) * 2.2, 0, 1)[..., None] * 0.35
        p = np.clip(pat * 1.5, 0, 1)
        new = tint([1.0, 0.62, 0.45], 1.45, 0.9) * (1 - p) + p * tint([0.45, 0.95, 0.78], 1.9, 0.8)
    out = np.clip(new * (1 - leather) + rgb * leather, 0, 1)
    return np.dstack([out, al])

def reshape(m, kind, ref):
    """ref = (centre, axis, hand position along the axis, muzzle sign) of the original: the grip / breech stay where they are"""
    cc, u, th, mz, L = ref
    for o in m['objs']:
        vb = o['vb'].copy(); p = vb[:, :3]; n = vb[:, 3:6]
        tt = (p - cc) @ u; radial = (p - cc) - np.outer(tt, u)
        s = (tt - th) * mz                                         # distance from the hand towards the muzzle
        if kind == 'long':                                         # the barrel beyond the grip 38% longer
            snew = np.where(s > 4, 4 + (s - 4) * 1.38, s); rs = np.ones_like(s)
        else:                                                      # blunderbuss: a bell muzzle (to 2.1x), barrel a touch shorter
            f = np.clip((s - 0.45 * L) / (0.55 * L), 0, 1); rs = 1.0 + 1.1 * f ** 1.8
            snew = np.where(s > 0, s * 0.92, s)
            nt = n @ u; nr = n - np.outer(nt, u); n = nr * (1 / rs)[:, None] + np.outer(nt, u) * (1 + 0.6 * f)[:, None]
            n = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9)
        vb[:, :3] = cc + np.outer(th + snew * mz, u) + radial * rs[:, None]; vb[:, 3:6] = n; o['vb'] = vb
    P = np.concatenate([o['vb'][:, :3] for o in m['objs']])
    if m['bbox'] is not None: m['bbox'] = np.r_[P.min(0), P.max(0)].astype(np.float32)
    return m

def save_dds(rgba, path, kind='dxt1', mips=True):
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t: Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8)).save(t.name)
    args = ['convert', t.name, '-define', 'dds:compression=%s' % kind, '-define', 'dds:cluster-fit=true']
    if not mips: args += ['-define', 'dds:mipmaps=0']
    subprocess.run(args + [path], check=True, env=dict(os.environ, MAGICK_THREAD_LIMIT='1')); os.remove(t.name)

def picture(P, smfx, texarr):
    """as the game's E_HL_DC00: the cannon diagonal, muzzle down-left, on black, 128 DXT1 without mip-maps"""
    import render as R; from smf import read_smf
    o = read_smf(smfx); R._tc.clear()
    if texarr is not None: R._tc['e_hl_d3_r'] = texarr
    for x in o:
        if x['tex'] and x['tex'].lower().startswith('e_hl_dc'): x['tex'] = 'E_HL_D3_R.bmp'
    V = np.concatenate([x['verts'] for x in o if not x['marker']]); c = (V.min(0) + V.max(0)) / 2
    im = R.render(P, o, 384, 384, 65, pitch=12, focus=(c, 47.0), bg=(0, 0, 0)).rotate(135, Image.BICUBIC)
    im = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(1.5)).enhance(1.25).resize((128, 128), Image.LANCZOS)
    R._tc.clear()
    return np.dstack([np.asarray(im).astype(np.float32) / 255, np.ones((128, 128), np.float32)])

def build(data1, units_out, item_out):
    import pack, smfw, cannoneer_gen as CG
    P = pack.Pack(data1)
    gun_d = P.read('E_HL_D3_R.SMFX'); saf_d = open(os.path.join(units_out, 'C_DWARF.SAF'), 'rb').read(); body_d = P.read('C_HL_D00.SMFX')
    tex0 = np.asarray(Image.open(io.BytesIO(P.read('E_HL_D3_R.dds'))).convert('RGBA')).astype(np.float32) / 255
    m0 = smfw.read(gun_d); V = np.concatenate([o['vb'][:, :3] for o in m0['objs']]); cc = V.mean(0)
    u = np.linalg.svd(V - cc)[2][0]; t = (V - cc) @ u; th = float((-cc) @ u)
    mz = -1 if abs(t.min() - th) > abs(t.max() - th) else 1; L = (t.max() - th) if mz > 0 else (th - t.min())
    os.makedirs(units_out, exist_ok=True); os.makedirs(item_out, exist_ok=True)
    rows, sheet = [], []
    for i, (tk, shape, name) in enumerate(LOOKS):
        m = smfw.read(gun_d); texarr = None
        if tk:
            tn = 'E_HL_DC%d' % (i + 1); texarr = recolour(tex0, tk)
            save_dds(texarr, os.path.join(units_out, tn + '.dds'))
            for o in m['objs']: o['mat'] = smfw.mat_set(o['mat'], tex={0: tn + '.bmp'})
        if shape: m = reshape(m, shape, (cc, u, th, mz, L))
        hand = smfw.write(m)
        hn, bn = 'E_HL_DC%d_R' % (i + 1), 'E_HL_DC%d_B' % (i + 1)
        open(os.path.join(units_out, hn + '.SMFX'), 'wb').write(hand)
        open(os.path.join(units_out, bn + '.SMFX'), 'wb').write(CG.back_mesh(hand, saf_d, body_d, ref=gun_d))
        rows += ['%d\t%s.SMF' % (HAND0 + i, hn), '%d\t%s.SMF' % (BACK0 + i, bn)]
        pic = picture(P, hand, texarr); sheet.append(pic)
        save_dds(pic, os.path.join(item_out, 'E_HL_DC%d.dds' % (CN_MARK + i)), mips=False)
    Image.fromarray((np.concatenate(sheet, 1)[..., :3] * 255).astype(np.uint8)).save(os.path.join(units_out, '..', 'cannon_pictures_preview.png'))
    return sorted(rows, key=lambda r: int(r.split('\t')[0]))

if __name__ == '__main__':
    print('\n'.join(build(*sys.argv[1:4])))
