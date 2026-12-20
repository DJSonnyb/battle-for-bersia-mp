#!/usr/bin/env python3
"""USER 2026-12-16 18:07 (Arein High Knights: "Both as Barracks choices" - an elven greatsword by default, Gerald's sword as an
item): the soldiers' weapon meshes, all seated on Bip01 R Hand of the male elf (highknight_gen.py: K2A slot 0 on bone 18).

Gerald holds his swords on BoxBone20, a bone under his right hand with a fixed offset (C_GERALD.SAF: its tracks only wobble by
a unit or two). The male elf has no such bone, so each sword is moved into the hand's frame by BoxBone20's bind transform
relative to Bip01 R Hand (p_hand = p_box @ L) - drawn on the hand, it sits where Gerald's does.

  E_HK_SW.SMFX       WeaponList 374: the Arein greatsword - built here in Gerald's sword frame (grip at the origin, the blade down
                     -y): a leaf-swelled two-edged blade 106 long with a raised middle ridge, a crescent guard swept towards the
                     blade, a long two-hand grip, a leaf pommel; trail points (booking00 / 01) as Gerald's. Texture E_HK_SW.dds
                     (512): polished steel, a rune line along the ridge, silver guard / pommel with gold inlay, blue leather grip.
  E_HK_GR / _GR2-4   WeaponList 375-378: Gerald's sword and its three Barracks looks (E_HP_GR, E_HP_GR_R02-04 = WeaponList 27, 197,
                     201, 202 - item type 51) moved onto the hand; their own textures (the game's).
  WeaponList.txt     the Dwarves' (installed one: assets/dwarfmauler) + 374-378.
  E_HP_GR20048.dds   Barracks item picture of the Arein greatsword (item type 51 = model E_HP_GR, variant HS_MARK 0x4E50).
  E_HP_GR20049.dds   Gerald's first sword as an item of its own (variant HS_MARK + 1, mesh 375): the game's picture e_hp_gr00
                     (data4.dat), byte for byte - with --data4.

  highknight_sword.py DATA1_DAT OUTDIR WEAPONLIST_IN [--data4 DATA4_DAT] [--preview PNG]
"""
import sys, os, math, argparse, tempfile, subprocess
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf, smfw

HK_SWORD = 374
GR_COPIES = [(27, 'E_HP_GR', 'E_HK_GR', 375), (197, 'E_HP_GR_R02', 'E_HK_GR2', 376), (201, 'E_HP_GR_R03', 'E_HK_GR3', 377), (202, 'E_HP_GR_R04', 'E_HK_GR4', 378)]
HS_MARK = 0x4E50                      # eq.c: the Arein greatsword item on the type-51 page (picture E_HP_GR20048)
TEX = 512

def hand_frame(pk):
    _, G = saf.read_saf(pk.read('C_GERALD.SAF')); W0 = saf.pose(G, None, 0)
    return W0['BoxBone20'] @ np.linalg.inv(W0['Bip01 R Hand'])

def moved(mesh, L, tex_rename=None):
    out = dict(mesh); objs = []
    for o in mesh['objs']:
        o = dict(o); v = o['vb'].copy()
        v[:, 0:3] = (np.c_[v[:, 0:3], np.ones(len(v))] @ L)[:, :3]; v[:, 3:6] = v[:, 3:6] @ L[:3, :3]
        o['vb'] = v.astype(np.float32); objs.append(o)
    out['objs'] = objs
    allp = np.concatenate([o['vb'][:, :3] for o in objs]); out['bbox'] = np.r_[allp.min(0), allp.max(0)].astype(np.float32) if mesh.get('bbox') is not None else None
    return out

# ---------------------------------------------------------------- the Arein greatsword (Gerald's sword frame)
REG = {'blade': (0, 0, 512, 256), 'guard': (0, 256, 256, 384), 'grip': (256, 256, 384, 512), 'pommel': (384, 256, 512, 384), 'dark': (0, 384, 256, 512)}
def uvr(name, u, v):
    x0, y0, x1, y1 = REG[name]; return ((x0 + (x1 - x0) * u) / TEX, (y0 + (y1 - y0) * v) / TEX)
class M:
    def __init__(s): s.P = []; s.N = []; s.UV = []; s.T = []
    def v(s, p, n, uv): s.P.append(np.asarray(p, float)); n = np.asarray(n, float); s.N.append(n / (np.linalg.norm(n) + 1e-12)); s.UV.append(uv); return len(s.P) - 1
    def tri(s, a, b, c, out):
        cr = np.cross(s.P[b] - s.P[a], s.P[c] - s.P[a]); s.T.append((a, b, c) if cr @ out >= 0 else (a, c, b))
    def grid(s, P, N, UV):
        R, C = P.shape[:2]; idx = [[s.v(P[i, j], N[i, j], UV[i][j]) for j in range(C)] for i in range(R)]
        for i in range(R - 1):
            for j in range(C - 1):
                o = N[i, j] + N[i + 1, j + 1]
                s.tri(idx[i][j], idx[i + 1][j], idx[i + 1][j + 1], o); s.tri(idx[i][j], idx[i + 1][j + 1], idx[i][j + 1], o)
Y_GUARD, Y_TIP, Y_GRIP0, Y_POM = -21.0, -127.0, 15.5, 21.5
def blade_w(f):
    """half width at f (0 guard .. 1 tip): ricasso 3.0, a leaf swell to 3.7 at 0.62, then the point"""
    w = 3.0 + 0.7 * math.sin(math.pi * min(f / 0.62, 1.0) * 0.5) ** 2
    if f > 0.62: w = 3.7 * (1 - ((f - 0.62) / 0.38) ** 1.7) ** 0.75
    return max(w, 0.02)
def sword():
    m = M()
    # blade: per face (z+ / z-) and side, two facets with hard edges - the main bevel (ridge -> 0.85 w) and the sharpened edge
    # (0.85 w -> edge): a diamond section (ridge 0.95 thinning to 0.38 at the tip, edge 0.06); normals from the facet slopes
    NR = 34; fs = np.linspace(0, 1, NR)
    def zat(g, t): return 0.06 + (t - 0.06) * (1 - g / 0.85) * 0.75 + 0.0 if g <= 0.85 else 0.06 + (0.25 * (t - 0.06)) * (1 - g) / 0.15
    for sz in (1, -1):
        for sx in (1, -1):
            for g0, g1 in ((0.0, 0.85), (0.85, 1.0)):
                P = np.zeros((NR, 2, 3)); N = np.zeros_like(P); UV = []
                for i, f in enumerate(fs):
                    y = Y_GUARD + (Y_TIP - Y_GUARD) * f; w = blade_w(f); t = 0.95 * (1 - 0.6 * f)
                    za, zb = zat(g0, t) + (0.25 * (t - 0.06) if g0 == 0.0 else 0), zat(g1, t)
                    if g0 == 0.0: za = t
                    slope = (za - zb) / max((g1 - g0) * w, 1e-3)
                    row = []
                    for j, (g, z) in enumerate(((g0, za), (g1, zb))):
                        P[i, j] = (sx * g * w, y, sz * z); N[i, j] = (sx * slope, 0.0, sz * 1.0)
                        row.append(uvr('blade', (sx * g + 1) / 2, f))
                    UV.append(row)
                m.grid(P, N, UV)
    # ecusson: a leaf of silver laid on each face below the guard
    for sz in (1, -1):
        P = np.zeros((5, 3, 3)); N = np.zeros_like(P); UV = []
        for i, f in enumerate(np.linspace(0, 1, 5)):
            y = Y_GUARD + 0.5 - 9.0 * f; hw = 2.6 * math.sin(math.pi * min(f * 1.15, 1.0)) ** 0.8 + 0.05 if f < 1 else 0.02
            row = []
            for j, g in enumerate((-1, 0, 1)):
                P[i, j] = (g * hw, y, sz * (1.02 + 0.25 * (1 - abs(g)))); N[i, j] = (g * 0.3, 0, sz)
                row.append(uvr('guard', 0.45 + 0.1 * (g + 1) / 2, 0.5))
            UV.append(row)
        m.grid(P, N, UV)
    # guard: a crescent across the blade (x), swept down towards the tip at its ends; front / back faces and the top / bottom edges
    NG = 21; xs = np.linspace(-1, 1, NG); span = 15.5
    for sz in (1, -1):
        P = np.zeros((2, NG, 3)); N = np.zeros_like(P); UV = [[], []]
        for j, g in enumerate(xs):
            x = g * span; drop = 7.5 * abs(g) ** 2.2; hw = 2.0 * (1 - 0.65 * abs(g))
            for i, dy in enumerate((hw, -hw)):
                P[i, j] = (x, Y_GUARD + 1.2 - drop + dy, sz * 1.25 * (1 - 0.4 * abs(g))); N[i, j] = (0, 0, sz)
                UV[i].append(uvr('guard', (g + 1) / 2, i))
        m.grid(P, N, UV)
    for i_e, sgn in ((0, 1), (1, -1)):                                       # top / bottom edges of the guard
        P = np.zeros((2, NG, 3)); N = np.zeros_like(P); UV = [[], []]
        for j, g in enumerate(xs):
            x = g * span; drop = 7.5 * abs(g) ** 2.2; hw = 2.0 * (1 - 0.65 * abs(g)); zz = 1.25 * (1 - 0.4 * abs(g))
            for k, sz in enumerate((1, -1)):
                P[k, j] = (x, Y_GUARD + 1.2 - drop + sgn * hw, sz * zz); N[k, j] = (0, sgn, 0)
                UV[k].append(uvr('dark', (g + 1) / 2, 0.2 + 0.6 * k))
        m.grid(P, N, UV)
    # grip (8-sided) with a collar at each end, pommel (a leaf: wider in x than z), a cap
    def ring_rows(spec, reg):
        n = 10; th = np.linspace(0, 2 * math.pi, n + 1)
        P = np.zeros((len(spec), n + 1, 3)); N = np.zeros_like(P); UV = []
        for i, (y, rx, rz) in enumerate(spec):
            row = []
            for j, t in enumerate(th):
                P[i, j] = (rx * math.cos(t), y, rz * math.sin(t)); N[i, j] = (math.cos(t) / max(rx, .01), 0, math.sin(t) / max(rz, .01))
                row.append(uvr(reg, j / n, i / (len(spec) - 1)))
            UV.append(row)
        m.grid(P, N, UV)
    ring_rows([(Y_GUARD + 3.0, 2.2, 2.0), (Y_GUARD + 4.2, 1.7, 1.7), (Y_GUARD + 5.2, 1.6, 1.6)], 'pommel')
    ring_rows([(Y_GUARD + 5.2, 1.6, 1.6), (Y_GRIP0, 1.6, 1.6)], 'grip')
    ring_rows([(Y_GRIP0, 1.6, 1.6), (Y_GRIP0 + 1.2, 2.1, 1.9), (Y_GRIP0 + 2.2, 1.6, 1.4), (Y_GRIP0 + 3.4, 2.7, 1.7), (Y_POM - 0.4, 1.9, 1.2), (Y_POM + 1.2, 0.3, 0.3)], 'pommel')
    P = np.array(m.P, np.float32); Nn = np.array(m.N, np.float32); UV = np.array(m.UV, np.float32)
    return np.c_[P, Nn, UV].astype(np.float32), np.array(m.T, np.uint16).ravel()

def lerp(a, b, t): t = np.clip(np.broadcast_to(np.asarray(t, float), (TEX, TEX)), 0, 1)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t
def paint():
    yy, xx = np.mgrid[0:TEX, 0:TEX] + 0.5
    col = np.zeros((TEX, TEX, 3)); spec = np.zeros((TEX, TEX))
    rng = np.random.RandomState(5); nz = np.asarray(Image.fromarray((rng.rand(TEX // 8, TEX // 8) * 255).astype(np.uint8)).resize((TEX, TEX), Image.BICUBIC)) / 255
    def box(name):
        x0, y0, x1, y1 = REG[name]; mk = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1); return mk, (xx - x0) / (x1 - x0), (yy - y0) / (y1 - y0)
    steel = lambda L: lerp((0.10, 0.11, 0.13), (0.92, 0.95, 1.0), L)
    gold = lambda L: lerp((0.25, 0.15, 0.04), (1.0, 0.88, 0.55), L)
    mk, u, v = box('blade'); g = np.abs(u - 0.5) * 2                     # 0 at the ridge .. 1 at the edges
    L = 0.55 + 0.25 * np.cos(g * math.pi) * 0.5 + 0.25 * (g > 0.86) + 0.05 * (nz - 0.5) - 0.08 * v
    rune = (g < 0.10) & (v > 0.05) & (v < 0.75) & (np.sin(v * 220) > 0.35) & (np.abs(u - 0.5) * 2 > 0.025)
    c = steel(L); c[rune] = lerp((0.20, 0.30, 0.45), (0.45, 0.70, 1.0), 0.6 + 0.4 * np.sin(v * 31))[rune]
    col[mk] = c[mk]; spec[mk] = 0.95; spec[mk & rune] = 0.6
    mk, u, v = box('guard'); L = 0.62 + 0.25 * (1 - np.abs(v - 0.5) * 2) + 0.05 * (nz - 0.5)
    c = steel(L); inl = (np.abs(v - 0.5) < 0.12) | (np.abs(np.sin(u * math.pi * 9)) > 0.97)
    c[inl] = gold(0.75 + 0.2 * nz)[inl]; col[mk] = c[mk]; spec[mk] = 0.9
    mk, u, v = box('pommel'); c = steel(0.65 + 0.2 * np.sin(v * math.pi) + 0.05 * (nz - 0.5)); band = np.abs(np.sin(v * math.pi * 3)) > 0.85
    c[band] = gold(0.85)[band]; col[mk] = c[mk]; spec[mk] = 0.9
    mk, u, v = box('grip'); wrap = 0.5 + 0.5 * np.sin((u * 6 + v * 18) * math.pi)
    c = lerp((0.02, 0.03, 0.08), (0.12, 0.20, 0.42), 0.35 + 0.5 * wrap); col[mk] = c[mk]; spec[mk] = 0.25
    mk, u, v = box('dark'); col[mk] = steel(0.35)[mk]; spec[mk] = 0.7
    img = Image.fromarray((col.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    return np.asarray(img).astype(float) / 255, spec

def save_dds(arr, path):
    a = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t: Image.fromarray(a).save(t.name)
    subprocess.run(['convert', t.name, '-define', 'dds:compression=dxt1', '-define', 'dds:cluster-fit=true', path], check=True, env=dict(os.environ, MAGICK_THREAD_LIMIT='1'))
    os.remove(t.name)

def item_picture(o, col, spec, path):
    """Barracks item picture: the sword on black, 128 x 128 DXT1"""
    import render_s as RS
    from PIL import ImageEnhance
    a = math.radians(-45); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])   # blade to the lower left, as the game's sword pictures
    ob = [dict(verts=o['vb'][:, :3].astype(float) @ R.T, nrm=o['vb'][:, 3:6].astype(float) @ R.T, uvs=o['vb'][:, 6:8], tris=smfw.tris(o),
               tex=np.dstack([col, np.ones(col.shape[:2])]).astype(np.float32), spec=spec.astype(np.float32))]
    v = ob[0]['verts']; c = (v.min(0) + v.max(0)) / 2; r = max(np.ptp(v[:, 0]), np.ptp(v[:, 1])) / 2
    im = RS.render(ob, 512, 512, 0, 0, (c, r * 1.08), bg=(0, 0, 0), ss=2).resize((128, 128), Image.LANCZOS)
    ImageEnhance.Brightness(im).enhance(1.2).save(path, pixel_format='DXT1')

def generate(data1, outdir, wl_in, preview=None, data4=None):
    pk = pack.Pack(data1); os.makedirs(outdir, exist_ok=True)
    L = hand_frame(pk)
    tmpl = smfw.read(pk.read('E_HP_GR.SMFX'))
    vb, idx = sword()
    o0 = dict(tmpl['objs'][0]); o0.update(name='E_HK_SW', prim=0, vb=vb, idx=idx, mat=smfw.mat_set(o0['mat'], name='E_HK_SW', tex={0: 'E_HK_SW.BMP', 1: 'E_HK_SW_SPEC.BMP'}))
    objs = [o0]
    for o, y in zip(tmpl['objs'][1:3], (Y_GUARD - 3.0, Y_TIP + 4.0)):          # trail points: above the guard, near the tip
        o = dict(o); v = o['vb'].copy(); c = v[:, :3].mean(0); v[:, :3] += np.array([c[0], y, c[2]]) - c; o.update(vb=v, parent='E_HK_SW'); objs.append(o)
    sw = moved(dict(head=tmpl['head'], objs=objs, bbox=None), L)
    d = smfw.write(sw); assert smfw.write(smfw.read(d)) == d
    open(os.path.join(outdir, 'E_HK_SW.SMFX'), 'wb').write(d)
    col, spec = paint(); save_dds(col, os.path.join(outdir, 'E_HK_SW.dds')); save_dds(spec, os.path.join(outdir, 'E_HK_SW_SPEC.dds'))
    for wid, src, dst, nid in GR_COPIES:
        m = moved(smfw.read(pk.read(src + '.SMFX')), L)
        open(os.path.join(outdir, dst + '.SMFX'), 'wb').write(smfw.write(m))
    wl = open(wl_in, 'rb').read().decode('latin1').rstrip('\r\n').split('\r\n')
    rows = ['%d\tE_HK_SW.SMF' % HK_SWORD] + ['%d\t%s.SMF' % (nid, dst) for _, _, dst, nid in GR_COPIES]
    wl[0] = str(int(wl[0]) + len(rows)); open(os.path.join(outdir, 'WeaponList.txt'), 'wb').write(('\r\n'.join(wl + rows) + '\r\n').encode('latin1'))
    pic = os.path.join(outdir, '..', '..', 'itemimage', 'E_HP_GR%02d.dds' % HS_MARK)
    os.makedirs(os.path.dirname(pic), exist_ok=True); item_picture(o0, col, spec, pic)
    if data4:
        d = pack.Pack(data4).read('e_hp_gr00.dds', 'data\\interface\\itemimage\\'); assert d and d[:4] == b'DDS '
        open(os.path.join(os.path.dirname(pic), 'E_HP_GR%02d.dds' % (HS_MARK + 1)), 'wb').write(d)
    if preview:
        import render_s as RS
        ob = [dict(verts=o0['vb'][:, :3].astype(float), nrm=o0['vb'][:, 3:6].astype(float), uvs=o0['vb'][:, 6:8], tris=smfw.tris(o0),
                   tex=np.dstack([col, np.ones(col.shape[:2])]).astype(np.float32), spec=spec.astype(np.float32))]
        gm = smfw.read(pk.read('E_HP_GR.SMFX')); go = gm['objs'][0]
        gt = np.asarray(Image.open(os.path.join('/home/claude/work/texpack/KuF_Universal_texture_pack_v0.9/Data/Units', 'C_HP_GR.dds')).convert('RGBA')).astype(np.float32) / 255
        ob2 = [dict(verts=go['vb'][:, :3].astype(float), nrm=go['vb'][:, 3:6].astype(float), uvs=go['vb'][:, 6:8], tris=smfw.tris(go), tex=gt, spec=None)]
        ims = [RS.render(o, 300, 620, y, 5, (np.array([0, -50.0, 1.0]), 80.0), ss=2) for o in (ob, ob2) for y in (0, 70)]
        sh = Image.new('RGB', (1200, 620))
        for i, im in enumerate(ims): sh.paste(im, (i * 300, 0))
        sh.save(preview)
    print('E_HK_SW %d verts %d tris; Gerald copies %s' % (len(vb), len(idx) // 3, [c[2] for c in GR_COPIES]))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('data1'); ap.add_argument('outdir'); ap.add_argument('weaponlist'); ap.add_argument('--preview'); ap.add_argument('--data4')
    a = ap.parse_args(); generate(a.data1, a.outdir, a.weaponlist, a.preview, a.data4)
