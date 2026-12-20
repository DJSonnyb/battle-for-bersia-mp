#!/usr/bin/env python3
"""KUF2 Kendal's weapons for Heroes Kendal (USER 2026-12-19 09:1x: "Yes, as weapon items"):
  kendal_weapons.py SRC_DIR DATA1_DAT OUTDIR WEAPONLIST_IN
  E_HP_KDX_R.SMFX  WeaponList 379: the KUF2 mace (e_esh_kd000), right hand (item type 60, Dummy08_Rhand)
  E_HP_KDX_L.SMFX  WeaponList 380: the KUF2 spiked warhammer (e_esh_kd010), left hand (item type 61, Dummy07_Lhand)
  + their textures (512, the normal map folded into the colour), WeaponList.txt (the High Knights' + 379 / 380).
Frame: each weapon keeps the way the KUF2 hand holds it - its KUF2 placement carried through the body conversion (axes, scale S,
the hand's re-pose map) into the Heroes hand dummy's frame; then snapped: the handle exactly on the dummy's y axis, the grip at its
origin (where kendal_conv put the fist). The mace's head points +y as Heroes Kendal's mace, the warhammer's -y as his polearm's.
Objects as the game's weapon of that hand: the mesh, booking00 (grip) and booking01 (tip, moved to the new tip)."""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools', 'looks'))
import kendal_conv as kc, pack, smfw
from PIL import Image
from dwarf_harness_gen import save_dds
WEAP = [('e_esh_kd000', 'R', 'Dummy08_Rhand', 'E_HP_KD1_R.SMFX', 'E_HP_KDX_R', 379, 'kendal_mace'),
        ('e_esh_kd010', 'L', 'Dummy07_Lhand', 'E_HP_KD2_L.SMFX', 'E_HP_KDX_L', 380, 'kendal_warhammer')]
C = np.array([[-1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # kc.conv as a matrix
def texture(texdir, base):
    b = np.asarray(Image.open(os.path.join(texdir, base + '_base_color.png')).convert('RGB')).astype(np.float32) / 255
    n = np.asarray(Image.open(os.path.join(texdir, base + '_normal_gl.png')).convert('RGB')).astype(np.float32) / 255 * 2 - 1
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    L = np.array([-0.35, 0.55, 0.76]); L /= np.linalg.norm(L)
    shade = np.clip(0.62 + 0.38 * (n @ L) / L[2], 0.55, 1.22)
    return np.clip(b * (0.45 * shade + 0.55)[..., None] * kc.BRIGHT, 0, 1)
def build(src, data1, outdir, wl_in):
    out, D, Jh, Jk, M = kc.convert(os.path.join(src, 'kuf2.npz'), data1)
    Jw = kc.heroes_joints(data1, True); S = out[0]['S']
    W = np.load(os.path.join(src, 'kuf2_weapons.npz')); pk = pack.Pack(data1)
    os.makedirs(outdir, exist_ok=True); info = {}
    for key, s, dm, tpl_name, name, wid, texbase in WEAP:
        Mw = W[key + '/M']; R, jk, jh = M['Bip01 %s Hand' % s]
        G = R @ C @ Mw[:3, :3]                                   # weapon axes (columns) in Heroes world
        Dr = Jw[dm][:3, :3].T                                    # dummy axes (columns)
        Lw = Dr.T @ G                                            # weapon axes in dummy-local coordinates
        y = np.array([0, 1.0, 0]) * np.sign(Lw[1, 2])            # snap: the handle (weapon z) exactly on +-y
        x = Lw[:, 0] - (Lw[:, 0] @ y) * y; x /= np.linalg.norm(x)
        Ls = np.c_[x, np.cross(y, x) * np.sign(np.linalg.det(Lw)) * -1, y]   # keep the handedness (the mirror: det -1)
        if np.sign(np.linalg.det(Ls)) != np.sign(np.linalg.det(Lw)): Ls[:, 1] *= -1
        P = W[key + '/P'] * S; lv = W[key + '/lv']; luv = W[key + '/luv']; lnr = W[key + '/lnr']
        V = []; key_ = {}; T = []
        for li in range(len(lv)):
            v = lv[li]; uv = (round(float(luv[li, 0]), 5), round(float(1 - luv[li, 1]), 5))
            nn = Ls @ lnr[li]; nl = np.linalg.norm(nn); nn = nn / nl if nl > 1e-6 else np.array([0, 1.0, 0])
            k = (v, uv, tuple(np.round(nn, 2)))
            if k not in key_: key_[k] = len(V); V.append(np.r_[Ls @ P[v], nn, uv])
            T.append(key_[k])
        T = np.array(T).reshape(-1, 3)
        if np.linalg.det(Ls) < 0: T = T[:, [0, 2, 1]]
        VB = np.array(V, np.float32)
        tpl = smfw.read(pk.read(tpl_name)); objs = []
        mesh_o = [o for o in tpl['objs'] if not o['name'].startswith('booking')][0]
        tipy = VB[:, 1].max() if Ls[1, 2] > 0 else VB[:, 1].min()
        for o in tpl['objs']:
            if o['name'].startswith('booking'):
                o = dict(o, vb=o['vb'].copy())
                if o['name'] == 'booking01':                      # the tip: same offset from the new tip as from the old one
                    old_tip = mesh_o['vb'][:, 1].max() if Ls[1, 2] > 0 else mesh_o['vb'][:, 1].min()
                    o['vb'][:, 1] += tipy - old_tip
                objs.append(o)
            else:
                objs.append(dict(o, name=name, _name=None, prim=0, vb=VB, idx=T.astype(np.uint16).ravel(),
                                 mat=smfw.mat_set(o['mat'], name, {0: name + '.BMP'})))
        Pm = VB[:, :3]
        m = dict(head=tpl['head'], objs=objs, bbox=np.r_[Pm.min(0), Pm.max(0)].astype(np.float32) if tpl['bbox'] is not None else None)
        open(os.path.join(outdir, name + '.SMFX'), 'wb').write(smfw.write(m))
        save_dds(texture(os.path.join(src, 'tex'), texbase), os.path.join(outdir, name + '.dds'))
        info[name] = dict(id=wid, tris=len(T), verts=len(VB), y=(float(Pm[:, 1].min()), float(Pm[:, 1].max())), axis_err=float(np.degrees(np.arccos(abs(Lw[1, 2])))))
    wl = open(wl_in, 'rb').read().decode('latin1').replace('\r\n', '\n').strip('\n').split('\n')
    rows = ['%d\t%s.SMF' % (w[5], w[4]) for w in WEAP]
    assert not any(r.split('\t')[0] == l.split('\t')[0] for r in rows for l in wl[1:])
    wl[0] = str(int(wl[0]) + len(rows))
    open(os.path.join(outdir, 'WeaponList.txt'), 'wb').write(('\r\n'.join(wl + rows) + '\r\n').encode('latin1'))
    return info
if __name__ == '__main__':
    for k, v in build(*sys.argv[1:5]).items(): print(k, v)
