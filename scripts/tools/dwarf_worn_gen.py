#!/usr/bin/env python3
"""Test 60 (USER 2026-12-18 08:13: "perhaps a pallete swap [of the Battle Harness] with more worn metals, muted color perhaps,
potentially extend the beard darken the colour akin to the reference image ... So the beard covers the chest piece or becomes like
the chest piece"; Iddy: the Battle Harness is too "clean"; 09:01 on the mock-up: "the worn look is heading the right way carry on").

A second Battle Harness, NOT a change to it: Dwarf look 6 = C_HL_DH3, item "Worn Battle Harness" (USER 09:2x) - the Battle Harness,
C_HL_DH0, stays as it is. Also writes the item picture A_HL_DAR19958 and the portrait UV_HU_HERO_DWARF_6_Prt.

  geometry   dwarf_harness_gen.build() (helm, pauldrons, lamellar skirt, the dwarf body) without the two side braids (USER 10:04:
             they poked through the helm) + a long beard on the armour object: 35 hair-lock cards in 3 layers, rooted inside the
             helm's lower opening, falling over the chest plate to the belt, following the chest's smoothed front surface; their
             top quarter rides the beard bone BoxBone05 (moves with the head) blending into Bip01 Spine2 (the chest) below.
  textures   the same painters with worn colours: steel dulled and darkened (WORN_LO / WORN_HI), gold -> tarnished brass, leather
             near black, hair charcoal; then grime (low-frequency dirt, darker in the plates' lower parts) and fine scratches over
             the metal, lower shine. The hair-lock picture (with 1-bit alpha) in the free bottom strip of the armour atlas (R_BEARD).

  dwarf_worn_gen.py DATA1_DAT ASSETS/dwarfharness/units      -> C_HL_DH3.SMFX + _BODY / _SPEC (1024) + _ARM / _ARMSPEC (2048)
"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack, saf, smfw
import dwarf_harness_gen as G

NAME = 'C_HL_DH3'
LOOK = 6                              # eq.c: lk_items { DW_KEY, 6, "Worn Battle Harness" } (USER 09:2x: the name), mesh slot 1099
ITEM_VARIANT = 0x4C00 + 31 * 16 + LOOK  # LK_MARK + DW_KEY * 16 + look -> ItemImage A_HL_DAR19958.dds (Dwarf armour type 50)
R_BEARD = (0, 400, 288, 512)          # armour atlas (512 layout): the hair-lock picture (x along a lock, y: 4 variants across)
HAIR_SHADE = 0.72                     # the hair-lock picture's brightness (the approved v6 preview, lit as in the game file)
SIDE_BRAIDS = ('BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04')   # USER 10:04: left off (through the helm)
WORN_LO, WORN_HI = (0.035, 0.036, 0.04), (0.66, 0.67, 0.66)   # dulled, nearly neutral steel (the Battle Harness: violet 0.86-0.99)

# ------------------------------------------------------------------ worn painters (G's painters call these module names)
def worn_gold(L):
    """tarnished brass: brown-olive shadows, muted mids, no pale highlight"""
    L = np.clip(L, 0, 1); return G.lerp((0.07, 0.05, 0.02), (0.56, 0.44, 0.22), L ** 1.1)
def worn_leather(L):
    L = np.clip(L, 0, 1); return G.lerp((0.04, 0.03, 0.02), (0.34, 0.24, 0.16), L ** 0.95)
def charcoal(L):
    L = np.clip(L, 0, 1); return G.lerp((0.025, 0.022, 0.02), (0.30, 0.28, 0.26), L ** 1.1)
def _swap():
    old = (G.METAL_LO, G.METAL_HI, G.gold, G.leather, G.hair, G.NAME)
    G.METAL_LO, G.METAL_HI, G.gold, G.leather, G.hair, G.NAME = WORN_LO, WORN_HI, worn_gold, worn_leather, charcoal, NAME
    return old
def _restore(old): G.METAL_LO, G.METAL_HI, G.gold, G.leather, G.hair, G.NAME = old

def noise(h, w, cell, seed):
    from scipy import ndimage
    g = np.random.default_rng(seed).random((h // cell + 3, w // cell + 3))
    return ndimage.zoom(g, cell, order=3)[:h, :w]
def grime(h, w, seed):
    n = 0.5 * noise(h, w, max(4, w // 32), seed) + 0.3 * noise(h, w, max(2, w // 128), seed + 1) + 0.2 * noise(h, w, 2, seed + 2)
    return (n - n.min()) / (np.ptp(n) + 1e-9)
def scratches(h, w, seed, n=None):
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im); rng = np.random.default_rng(seed)
    for _ in range(n or (w * h) // 4000):
        x, y = rng.random() * w, rng.random() * h; a = rng.random() * np.pi; L = (0.004 + rng.random() * 0.016) * w
        d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=int(110 + rng.random() * 145), width=1)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(0.5))).astype(float) / 255
def weather(col, spec, metal_mask, seed, dirt=0.38, scr=0.20):
    """grime over everything (stronger on metal), scratches on the metal only, shine lowered"""
    h, w = col.shape[:2]; gm = grime(h, w, seed); sc = scratches(h, w, seed + 7)
    k = np.where(metal_mask, 1 - dirt * (1 - gm), 1 - 0.5 * dirt * (1 - gm))
    out = col * k[..., None] + (sc * scr * metal_mask)[..., None] * np.array([0.9, 0.9, 0.88])
    sp = spec * np.where(metal_mask, 0.55 + 0.25 * gm, 0.8) + sc * 0.35 * metal_mask
    return out.clip(0, 1), sp.clip(0, 1)

# ------------------------------------------------------------------ the long beard
def front_z(TRI, X, Y):
    """front surface (largest z) of the triangles TRI (n, 3, 3) under each point (X, Y) - a ray from the front; nan = no hit"""
    A = TRI[:, 0]; E1 = TRI[:, 1] - A; E2 = TRI[:, 2] - A
    out = np.full(len(X), np.nan)
    for k, (x, y) in enumerate(zip(X, Y)):
        # 2D barycentric test in x / y, then z on the plane
        d = (E1[:, 0] * E2[:, 1] - E1[:, 1] * E2[:, 0]); ok = np.abs(d) > 1e-9
        px, py = x - A[:, 0], y - A[:, 1]
        u = np.where(ok, (px * E2[:, 1] - py * E2[:, 0]) / np.where(ok, d, 1), -1)
        v = np.where(ok, (E1[:, 0] * py - E1[:, 1] * px) / np.where(ok, d, 1), -1)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1)
        if hit.any(): out[k] = (A[hit, 2] + u[hit] * E1[hit, 2] + v[hit] * E2[hit, 2]).max()
    return out
# USER 09:34 - 09:45: the beard as one sheet looked bent, detached, then "phasing through the helmet"; 09:45 ("are there any tools that
# would help you") -> Blender previews and hair cards. USER 10:04 on the hair-lock version: "it looks amazing overall but the side braids
# are poking through the helmet" -> the Battle Harness' two side braids (BoxBone01-04) are left off this look, and every lock's root
# sits inside the helm's lower opening (ROOT_HALF), under the rim, behind the helm's front.
#   35 locks in 3 layers: each a card (3 vertices across, the centre raised) along a curve from under the helm rim down over the chest
#   to the belt, following the chest's smoothed front surface (surface()), widening and waving; the picture (lock_atlas, in R_BEARD)
#   has see-through edges and parted tips (DXT1 1-bit alpha, dxt1a.patch, as the game's own hair); both faces drawn.
GX = np.arange(-28, 29, 1.0); GY = np.arange(72, 134, 1.0)
K = 10                                  # segments along a lock
ROOT_HALF = 9.0                         # every root (card edges included) within |x| < ROOT_HALF: inside the helm's lower opening
def surface(TRI):
    from scipy import ndimage
    X, Y = np.meshgrid(GX, GY); Z = front_z(TRI, X.ravel(), Y.ravel()).reshape(X.shape)
    Z = np.where(np.isnan(Z), np.nanmin(Z), Z)
    Zm = ndimage.maximum_filter(Z, size=5, mode='nearest'); return np.maximum(ndimage.gaussian_filter(Zm, 1.5, mode='nearest'), Z)
def zat(Zs, x, y):
    from scipy import ndimage
    return ndimage.map_coordinates(Zs, [[(y - GY[0])], [(x - GX[0])]], order=1, mode='nearest')[0]
def locks(seed=5):
    rng = np.random.default_rng(seed); L = []
    for layer, n, xr, wdt, off, spread in ((0, 15, 12.0, 10.0, 0.8, 0.50), (1, 12, 9.5, 8.5, 1.8, 0.38), (2, 8, 6.0, 7.0, 2.8, 0.28)):
        for k in range(n):
            x0 = (k / (n - 1) - 0.5) * 2 * xr + rng.normal(0, 0.6); r = abs(x0) / 12.0
            yend = 80.0 + 12.0 * r ** 1.4 + layer * 3.0 + rng.normal(0, 1.2)
            amp = 0.5 + 0.7 * rng.random(); ph = rng.random() * 6.28; fq = 0.7 + 0.6 * rng.random()
            L.append(dict(layer=layer, x0=x0, yend=yend, w=wdt * (0.85 + 0.3 * rng.random()) * (1 - 0.25 * r), off=off,
                          spread=spread, amp=amp, ph=ph, fq=fq, var=3 if layer == 0 else int(rng.integers(0, 3))))
    return L
def lock_curve(Zs, l, helm):
    ha, hb, hcz = helm
    def rim_y(x): return G.helm_bottom(math.asin(max(-1.0, min(1.0, x / ha))))
    def helm_front(x): return hcz + hb * math.sqrt(max(0.0, 1 - min(abs(x) / ha, 1) ** 2))
    half_root = 0.25 * l['w']                             # card(): half width 0.5 * w * 0.5 at the root
    xr = max(-(ROOT_HALF - half_root), min(ROOT_HALF - half_root, l['x0'] * 0.75)); y0 = rim_y(abs(xr) + half_root) - 0.8
    P = []
    for i in range(K + 1):
        t = i / K; y = y0 + (l['yend'] - y0) * t
        xp = l['x0'] * (1 + l['spread'] * t) + l['amp'] * math.sin(6.283 * l['fq'] * t + l['ph']) * t
        ex = min(t / 0.35, 1); ex = ex * ex * (3 - 2 * ex); x = (1 - ex) * xr + ex * xp
        zs = zat(Zs, x, y) + l['off'] + 0.6 * math.sin(math.pi * min(t * 1.2, 1))
        z_root = min(zat(Zs, x, y) - 2.0, helm_front(abs(x) + half_root) - 1.5)      # the root hidden inside the helm
        e = min(t / 0.16, 1); e = e * e * (3 - 2 * e)
        P.append((x, y, (1 - e) * z_root + e * zs))
    return np.array(P)
def card(P, w, row, nrows=4):
    """3-across ribbon (left, raised centre, right) along P; (t along 0..1, v across within the variant row 0..1), weights blend"""
    V = []; UV = []; T = []
    for i in range(len(P)):
        tg = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        side = np.cross(tg, [0, 0, 1.0]); side /= np.linalg.norm(side) + 1e-9
        nrm = np.cross(side, tg); nrm *= np.sign(nrm[2] + 1e-9)
        t = i / (len(P) - 1); ww = w * (1.0 - 0.55 * t ** 1.8) * (0.5 + 0.5 * math.sin(0.5 * math.pi * min(t * 3.0, 1)))
        for s_, f_ in ((-0.5, 0.0), (0.0, 0.22), (0.5, 0.0)):
            V.append((P[i] + side * s_ * ww + nrm * f_ * ww, nrm)); UV.append((t, (row + 0.5 + s_) / nrows))
    for i in range(len(P) - 1):
        for a in range(2):
            p0 = i * 3 + a; T += [(p0, p0 + 3, p0 + 1), (p0 + 1, p0 + 3, p0 + 4)]
    return V, UV, T
def beard(TRI, helm):
    """the hair-card beard on a G.Mesh: front faces + back faces (own vertices, flipped normals), weights per vertex (WT)"""
    Zs = surface(TRI); x0, y0, x1, y1 = R_BEARD
    m = G.Mesh(); WT = []
    for l in sorted(locks(), key=lambda l: l['layer']):
        V, UV, T = card(lock_curve(Zs, l, helm), l['w'], l['var'])
        for side in (1.0, -1.0):
            base = []
            for k, ((p, n), (t, v)) in enumerate(zip(V, UV)):
                base.append(m.v(p, n * side, G.px2uv(x0 + (x1 - x0) * t, y0 + (y1 - y0) * v), 'Bip01 Spine2'))
                a = float(np.clip(1 - (k // 3) / K / 0.25, 0, 1))
                WT.append([('BoxBone05', a), ('Bip01 Spine2', 1 - a)] if 0 < a < 1 else ([('BoxBone05', 1.0)] if a >= 1 else [('Bip01 Spine2', 1.0)]))
            for tri in T:
                m.tri(base[tri[0]], base[tri[1]], base[tri[2]], side * sum(V[i][1] for i in tri))
    return m, WT

def lock_atlas(W_, H_, nrows=4, seed=9):
    """W_ (along) x H_ (across, nrows variants) RGBA: charcoal hair locks, tapered ragged tips, splits; variant 0 / 1 with two
    tarnished gold rings"""
    rng = np.random.default_rng(seed); out = np.zeros((H_, W_, 4)); h = H_ // nrows
    u = np.linspace(0, 1, W_)[None, :]
    for r in range(nrows):
        v = np.linspace(0, 1, h)[:, None]
        st = np.zeros((h, W_)); gs = np.zeros((h, W_))
        for k in range(320):
            v0 = 0.04 + 0.92 * rng.random(); wav = 0.015 * rng.random() * np.sin(u * (3 + 6 * rng.random()) + rng.random() * 6)
            vc = 0.5 + (v0 - 0.5) * (1 - 0.55 * u ** 1.6) + wav
            g = np.exp(-((v - vc) / (0.004 + 0.008 * rng.random())) ** 2) * (0.3 + 0.7 * rng.random())
            st += g
            if rng.random() < 0.06: gs += g                                   # a few iron-grey hairs
        st /= np.percentile(st, 99) + 1e-9; gs = np.clip(gs / (np.percentile(st, 99) + 1e-9), 0, 1)
        stc = np.clip(st, 0, 1)
        hw = 0.49 * (1 - 0.70 * u ** 2.6)                                    # half width, tapering to the tip
        edge = 0.03 * (noise(h, W_, 8, seed + r) - 0.5)
        if r == nrows - 1: hw = 0.5 * (1 - 0.55 * u ** 3.0); edge = 0 * edge   # the base layer: solid, a soft point
        d = np.abs(v - 0.5)
        a = ((d < (hw + edge) * 0.55) | ((d < hw + edge) & (stc > 0.30))).astype(float)   # ragged, strand-cut sides
        if r != nrows - 1:
            split = (u > 0.78) & (stc < 0.12 + 1.4 * (u - 0.78))   # the tip parts into strands
            a[split] = 0
        a[:, -int(W_ * 0.01):] = 0
        L = 0.04 + 0.21 * stc ** 1.3 + 0.05 * (1 - d * 2) - 0.03 * (u < 0.1)
        L = L * HAIR_SHADE                                                   # USER-approved preview's darkness with real normals
        col = np.stack([L * 1.06, L * 0.99, L * 0.93], -1)
        grey = (0.30 + 0.25 * gs)[..., None] * np.array([1.0, 0.98, 0.95])
        col = col * (1 - 0.6 * gs[..., None]) + grey * 0.6 * gs[..., None]
        if r < 2:
            for b in (0.48, 0.62):
                m = (np.abs(u - b) < 0.012).astype(float) * np.ones_like(v) * (d < hw)
                col = col * (1 - m[..., None]) + worn_gold(0.45 + 0.4 * np.cos((v - 0.5) * 3)) * m[..., None]
                a = np.maximum(a, m)
        out[r * h:(r + 1) * h, :, :3] = col; out[r * h:(r + 1) * h, :, 3] = a
    return out
# ------------------------------------------------------------------ build
def build(data1):
    old = _swap()
    try:
        mesh, info = G.build(data1)
    finally:
        _restore(old)
    team, body, arm = mesh['objs']
    # USER 10:04 ("the side braids are poking through the helmet"): the Battle Harness' two side braids (BoxBone01 / 02 and
    # BoxBone04 / 03) are left off this look - the long beard takes their place; the vertices stay (team / body vertex data unchanged)
    vbn = np.zeros(len(body['vb']), int); wmax = np.zeros(len(body['vb']))
    for v_, b_, w_ in body['w']:
        if w_ > wmax[v_]: wmax[v_] = w_; vbn[v_] = b_
    dom = np.array([body['bones'][i] for i in vbn]); T = smfw.tris(body)
    braid = np.isin(dom, SIDE_BRAIDS)[T].any(1)
    body = dict(body, idx=T[~braid].astype(np.uint16).ravel(), prim=0); info['braid_t'] = int(braid.sum())
    # USER ~10:10 ("tidy up the hands ... blocky/clay looking"; "Worn + Battle Harness"): rounder fists (dwarf_hands, as C_HL_DH0)
    import dwarf_hands as DHN
    body = DHN.subdivide_hands(body, smfw)
    # the surface the beard lies on: body + team + the armour without the helm
    av = np.zeros(len(arm['vb']), int); av[arm['w']['v']] = arm['w']['b']; ahead = np.array(arm['bones'])[av] == 'Bip01 Head'
    AT = smfw.tris(arm); AT = AT[~ahead[AT].any(1)]
    TRI = np.concatenate([o['vb'][:, :3].astype(float)[smfw.tris(o)] for o in (team, body)] + [arm['vb'][:, :3].astype(float)[AT]])
    bm, WT = beard(TRI, info['helm'])
    nA = len(arm['vb'])
    P = np.array(bm.P, np.float32); Nn = np.array(bm.N, np.float32); UV = np.array(bm.UV, np.float32)
    vb = np.r_[arm['vb'], np.c_[P, Nn, UV].astype(np.float32)]
    bones = list(arm['bones'])
    for wl in WT:
        for b, _ in wl:
            if b not in bones: bones.append(b)
    recs = [tuple(r) for r in arm['w']]
    old_names = arm['bones']; recs = [(v, bones.index(old_names[b]), w) for v, b, w in recs]
    for k, wl in enumerate(WT):
        for b, w in wl: recs.append((nA + k, bones.index(b), w))
    wa = np.array(recs, smfw.WD)
    idx = np.r_[arm['idx'], (np.array(bm.T, np.int64) + nA).ravel()]
    assert len(vb) < 65536
    arm = dict(arm, vb=vb, idx=idx.astype(np.uint16), bones=bones, w=wa)
    mesh = dict(mesh, objs=[team, body, arm])
    mesh['bbox'] = np.r_[np.minimum(mesh['bbox'][:3], P.min(0)), np.maximum(mesh['bbox'][3:], P.max(0))].astype(np.float32)
    info['beard_v'] = len(P); info['beard_t'] = len(bm.T)
    return mesh, info

def textures(info, data1):
    pk = info['pk']; src = smfw.read(pk.read('C_HL_D00.SMFX'))
    old = _swap()
    try:
        bt, bs = G.body_texture(pk, src['objs'][1], info['W'])
        at, as_ = G.armour_texture(*info['helm'])
    finally:
        _restore(old)
    # metal = low saturation (steel and mail); hair / skin / leather keep their colour under the dirt
    import dwarf_hands as DHN                          # steel lames on the gauntlets (before the dirt, so they wear too)
    bt, bs = DHN.paint(bt, bs, DHN.uv_mask([(src['objs'][1], smfw)], bt.shape[0]), tone_mean=0.30)
    def metal_mask(c):
        mx, mn = c.max(-1), c.min(-1); return ((mx - mn) < 0.07) & (mx > 0.12)
    bt, bs = weather(bt, bs, metal_mask(bt), 31)
    at, as_ = weather(at, as_, metal_mask(at), 37)
    # the hair-lock picture into R_BEARD (lock_atlas: 4 lock variants, RGBA - its alpha goes into the DXT1 file, see generate)
    res = at.shape[0]; k = res / G.AW; x0, y0, x1, y1 = [int(round(v * k)) for v in R_BEARD]
    la = lock_atlas(x1 - x0, y1 - y0)
    alpha = np.ones(at.shape[:2]); at[y0:y1, x0:x1] = la[..., :3]; alpha[y0:y1, x0:x1] = la[..., 3]
    as_[y0:y1, x0:x1] = 0.08 + 0.5 * la[..., :3].max(-1)
    info['arm_alpha'] = alpha
    return bt, bs, at, as_

def generate(data1, outdir, pictures=True):
    mesh, info = build(data1)
    bt, bs, at, as_ = textures(info, data1)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, NAME + '.SMFX'), 'wb').write(smfw.write(mesh))
    G.save_dds(bt, os.path.join(outdir, NAME + '_BODY.dds')); G.save_dds(bs, os.path.join(outdir, NAME + '_SPEC.dds'))
    G.save_dds(at, os.path.join(outdir, NAME + '_ARM.dds')); G.save_dds(as_, os.path.join(outdir, NAME + '_ARMSPEC.dds'))
    import dxt1a                                      # the locks' see-through edges: 1-bit alpha in the armour picture, every mip
    dxt1a.patch(os.path.join(outdir, NAME + '_ARM.dds'), np.dstack([at, info['arm_alpha']]))
    if pictures:
        # the Barracks item picture (armour page) and the portrait of the dwarf's look 6, as the Battle Harness' own
        n0 = G.NAME; G.NAME = NAME                     # item_picture keys the textures by G.NAME
        try: G.item_picture(mesh, bt, at, info['pk'], os.path.join(outdir, '..', '..', 'itemimage', 'A_HL_DAR%02d.dds' % ITEM_VARIANT))
        finally: G.NAME = n0
        import dwarf_slayer_gen as S
        S.portrait(mesh, bt, bs, at, as_, os.path.join(outdir, '..', '..', 'portrait', 'UV_HU_HERO_DWARF_%d_Prt.dds' % LOOK), frame=G.PRT_FRAME)
    return mesh, info, (bt, bs, at, as_)

if __name__ == '__main__':
    m, info, _ = generate(sys.argv[1], sys.argv[2])
    print(NAME, 'armour + beard verts', len(m['objs'][2]['vb']), 'beard', info['beard_v'], info['beard_t'])
