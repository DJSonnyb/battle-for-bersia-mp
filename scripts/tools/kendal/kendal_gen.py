#!/usr/bin/env python3
"""Kendal's KUF2 look: kendal_gen.py KUF2_NPZ TEXDIR DATA1_DAT OUTDIR [ASSETS]
  -> OUTDIR/C_HP_KDX0.SMFX + _Body / _Spec.dds + _TEAM(_1.._6).dds; with ASSETS also the teamInfo group C_HP_KDX0_TEAM
  (ASSETS/elf/units/teamInfo.txt) and the pictures (kendal_pics.py). Inputs: assets/src/kendal (kendal_extract.py from Kendal.blend)."""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools', 'looks'))
import kendal_conv as kc, pack, smfw
from dwarf_harness_gen import save_dds
CLOTH = os.environ.get('KENDAL_CLOTH', '1') != '0'   # 0 = Test 62-64c (banners / streamers rigid, no C_KENDAL.SAF)
def generate(npz, texdir, data1, outdir):
    out, D, Jh, Jk, M = kc.convert(npz, data1, curl=float(os.environ.get('KENDAL_CURL', kc.CURL)))
    _, par = kc.heroes_joints(data1)
    if CLOTH:   # USER 2026-12-19 16:08 / 18:03: the side banners and helmet streamers swing on their own bones (kendal_cloth.py)
        import kendal_cloth as KC, saf
        Pk = pack.Pack(data1); fr, H = saf.read_saf(Pk.read('C_KENDAL.SAF'))
        Dz = np.load(npz); lab = {}
        for part in ('tail',):   # each vertex's KUF2 chain (its heaviest B_D0x bone; the crest knot: none -> the nearest chain)
            k = 'c_esh_kd000_' + part; g = Dz[k + '/groups']; best = {}
            for v, b_, w_ in zip(Dz[k + '/wv'], Dz[k + '/wb'], Dz[k + '/ww']):
                if w_ > best.get(v, ('', 0))[1]: best[v] = (str(g[b_]), w_)
            lab[part] = [best.get(v, ('', 0))[0][2:5] if best.get(v, ('', 0))[0].startswith('B_D') else '' for v in range(len(Dz[k + '/P']))]
        cs = KC.chains({o['name']: o['X'] for o in out}, H, lab)
        for o in out:
            if o['name'] in ('l_mantle', 'r_mantle', 'tail'):
                old = o['w']; par = [c for c in cs if c['part'] == o['name']][0]['parent']
                # the top edge rides the chain's own parent (the forearm for a banner; the head for the streamers, as before)
                pw = (lambda i, old=old: old[i]) if o['name'] == 'tail' else (lambda i, par=par: [(par, 1.0)])
                o['w'] = KC.weights(o['name'], o['X'], cs, parent_w=pw)
        os.makedirs(outdir, exist_ok=True)
        sd, _ = KC.build_saf(Pk.read('C_KENDAL.SAF'), cs, log=bool(os.environ.get('KENDAL_LOG')))
        open(os.path.join(outdir, 'C_KENDAL.SAF'), 'wb').write(sd)
    tpl = smfw.read(pack.Pack(data1).read('C_HP_KD.SMFX'))
    mesh, rect = kc.build_mesh(out, D, Jh, M, par, tpl)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, kc.NAME + '.SMFX'), 'wb').write(smfw.write(mesh))
    col, sp, al, raw = kc.textures(D, texdir)
    save_dds(col, os.path.join(outdir, kc.NAME + '_Body.dds'))
    import dxt1a                                  # the beard / brow hair cards (face, under the helmet): 1-bit alpha in every mip
    dxt1a.patch(os.path.join(outdir, kc.NAME + '_Body.dds'), np.dstack([col, al.astype(np.float32)]))
    save_dds(sp, os.path.join(outdir, kc.NAME + '_Spec.dds'))
    for k, t in enumerate(kc.team_textures(raw, rect)):   # C_HP_KDX0_TEAM (KUF2 colours) + _1.._6 (teamInfo group C_HP_KDX0_TEAM)
        save_dds(t, os.path.join(outdir, kc.NAME + '_TEAM%s.dds' % ('' if k == 0 else '_%d' % k)))
    return mesh, col, sp, al
def team_group(path):
    t = open(path, 'rb').read().decode('latin1')
    if 'C_HP_KDX0_TEAM' in t.upper(): return False
    lines = t.replace('\r\n', '\n').split('\n'); first = next(i for i, l in enumerate(lines) if l.strip())
    lines[first] = str(int(lines[first]) + 1)
    while lines and not lines[-1].strip(): lines.pop()
    lines += ['', 'C_HP_KDX0_TEAM', '1', 'C_HP_KDX0']
    open(path, 'wb').write(('\r\n'.join(lines) + '\r\n').encode('latin1')); return True
if __name__ == '__main__':
    m, *_ = generate(*sys.argv[1:5])
    if len(sys.argv) > 5:
        import kendal_pics
        print('teamInfo group added' if team_group(os.path.join(sys.argv[5], 'elf', 'units', 'teamInfo.txt')) else 'teamInfo group already there')
        kendal_pics.main(sys.argv[4], sys.argv[3], sys.argv[5])
    for o in m['objs']: print(o['name'], 'verts', len(o['vb']), 'tris', len(o['idx']) // 3, 'bones', len(o['bones']))
