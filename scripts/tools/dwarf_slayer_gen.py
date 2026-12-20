#!/usr/bin/env python3
"""USER 2026-12-16 11:09 ("another look for the dwarf based on the slayer in this image ... The new dwarf look can simply be called
slayer"): Dwarf look 4 = C_HL_DH1 - a bare-chested, tattooed slayer with a tall orange mohawk, a braided orange beard with gold beads,
gold armbands, rune bracers and greaves, a studded belt with a gold face buckle, a loincloth (the team colour) and bare legs / feet.

  C_HL_DH1.SMFX   3 objects on C_DWARF.SAF:
                  0 team   = the loincloth: a front and a back pair of flaps (left / right halves on their thighs, top row on the
                             pelvis, so they part with the legs), material C_HL_D00_TEAM (team colour), UVs from the nearest trouser
                             vertices (the trousers' cloth with its folds), both sides;
                  1 body   = C_HL_D00's body without the hood (head-bone triangles of the hood around the face mask), the vest's studs
                             pressed flat (torso vertices clamped to a smoothed radius), material C_HL_DH1_BODY (C_HL_DH1_BODY / _SPEC
                             1024, recoloured from the texture pack's upscale: skin + tattoos, orange hair, leather belt / lappets);
                  2 armour = new geometry, material C_HL_DH1_ARM (2048): a skull dome behind the face mask (bald scalp, orange stubble
                             along the crest) and the mohawk fin on Bip01 Head; armbands (Bip01 L/R UpperArm), bracers (Forearm),
                             greaves (Calf) fitted round their limbs; and the bare legs = C_HL_D00's trouser object moved here with skin
                             UVs (the team colour moves to the loincloth).
  dwarf_slayer_gen.py DATA1_DAT ASSETS/dwarfharness/units   (+ ASSETS/itemimage/A_HL_DAR19956.dds)
"""
import sys, os, io, math
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack, saf, smfw
import dwarf_harness_gen as G
from dwarf_harness_gen import Mesh, lerp, gold, vnoise, knight_detail, save_dds, raster_labels, HI_SRC

NAME = 'C_HL_DH1'
AW, AW_OUT = 512, 2048
R_SCALP = (0, 0, 192, 192); R_MOH = (200, 0, 328, 192); R_LEG = (336, 0, 512, 256)
R_RING = (0, 200, 192, 248); R_BRACER = (0, 256, 192, 352); R_GREAVE = (200, 200, 328, 456); R_DARK = (336, 264, 400, 328)
def px(x, y): return (x / AW, y / AW)
TORSO = ('Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2')
BEARD_ONLY = ('BoxBone02', 'BoxBone03', 'BoxBone05', 'Bip01 Ponytail1', 'Bip01 Ponytail2', 'Bip01 Ponytail21')

def skin(L):
    """tanned, the tone of the game's own bare skin: the dwarf's face (pack texture, median 0.58 0.38 0.20) and the ogre's
    (0.51 0.33 0.21) - USER 2026-12-16 11:36 pointed at the half-naked orcs / ogres as the reference"""
    L = np.clip(L, 0, 1); a = lerp((0.16, 0.08, 0.035), (0.64, 0.41, 0.24), np.clip(L / 0.7, 0, 1))
    return np.where((L > 0.7)[..., None], lerp((0.64, 0.41, 0.24), (0.92, 0.68, 0.46), (L - 0.7) / 0.3), a)
OG_PATCH = (460, 190, 660, 390)   # clean skin on the pack's ogre texture (assets/src/texpack/C_DL_OG00_BODY.dds)
def ogre_skin(res):
    """(detail, shine) at res x res: the ogre skin patch's high-passed luminance (pores, grain, soft mottling) and its spec map,
    mirror-tiled"""
    from scipy import ndimage
    x0, y0, x1, y1 = OG_PATCH
    b = np.asarray(Image.open(os.path.join(HI_SRC, 'C_DL_OG00_BODY.dds')).convert('RGB').crop(OG_PATCH)).astype(float) / 255
    sp = Image.open(os.path.join(HI_SRC, 'C_DL_OG00_SPEC.dds')).convert('L'); sp = sp.resize((2048, 1024)) if sp.size != (2048, 1024) else sp
    sp = np.asarray(sp.crop(OG_PATCH)).astype(float) / 255
    Lo = b @ np.array([0.30, 0.55, 0.15]); det = Lo - ndimage.gaussian_filter(Lo, 18.0, mode='mirror'); det /= det.std() + 1e-6
    def tile(a):
        t = np.concatenate([a, a[:, ::-1]], 1); t = np.concatenate([t, t[::-1]], 0)
        reps = (res // t.shape[0] + 1, res // t.shape[1] + 1); return np.tile(t, reps)[:res, :res]
    return tile(det), tile(sp)
def vertex_ao(obj, nd=40, reach=14.0):
    """ambient occlusion per vertex (1 open .. 0 closed): rays over the normal's hemisphere against the mesh's own triangles"""
    v = obj['vb'][:, :3].astype(float); n = obj['vb'][:, 3:6].astype(float); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    T = smfw.tris(obj); A = v[T[:, 0]]; E1 = v[T[:, 1]] - A; E2 = v[T[:, 2]] - A
    rng = np.random.default_rng(7); D = rng.normal(size=(nd, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
    ao = np.ones(len(v))
    for i in range(len(v)):
        d = D * np.sign(D @ n[i])[:, None]; d = (d + n[i]) ; d /= np.linalg.norm(d, axis=1, keepdims=True)   # cosine-ish lobe
        o = v[i] + n[i] * 0.05
        P = np.cross(d[:, None, :], E2[None]); det = (E1[None] * P).sum(-1)
        ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        S = o - A; u = (S[None] * P).sum(-1) * inv; Q = np.cross(S, E1); w = (d[:, None, :] * Q[None]).sum(-1) * inv
        t = (E2[None] * Q[None]).sum(-1) * inv
        hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0.02) & (t < reach)
        ao[i] = 1 - hit.any(1).mean()
    return ao
def ginger(L):
    L = np.clip(L, 0, 1); a = lerp((0.22, 0.06, 0.01), (0.93, 0.40, 0.07), np.clip(L / 0.7, 0, 1))
    return np.where((L > 0.7)[..., None], lerp((0.93, 0.40, 0.07), (1.0, 0.78, 0.30), (L - 0.7) / 0.3), a)
def leather(L):
    L = np.clip(L, 0, 1); return lerp((0.05, 0.035, 0.025), (0.42, 0.30, 0.20), L)

# ------------------------------------------------------------------ geometry
def classify_head(body, bn, tex256):
    """hood triangles (to drop): head-bone triangles that are neither the face mask (front, below the brow, inside the cheeks) nor
    skin / hair coloured"""
    import matplotlib.colors as mc
    v = body['vb'][:, :3]; uv = body['vb'][:, 6:8]; T = smfw.tris(body); hsv = mc.rgb_to_hsv(tex256)
    hood = np.zeros(len(T), bool)
    for k, t in enumerate(T):
        if not all(bn[i] == 'Bip01 Head' for i in t): continue
        hs = []
        for w in ((1 / 3, 1 / 3, 1 / 3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)):
            p = w[0] * uv[t[0]] + w[1] * uv[t[1]] + w[2] * uv[t[2]]
            hs.append(hsv[int(np.clip(p[1] * 256, 0, 255)), int(np.clip(p[0] * 256, 0, 255))])
        hs = np.array(hs); h, s_, val = hs[:, 0].mean(), hs[:, 1].mean(), hs[:, 2].mean()
        c = v[t].mean(0)
        face = (s_ < 0.2 and val > 0.45) or (h < 0.09 and s_ > 0.35) or (c[2] > 12 and c[1] < 152 and abs(c[0]) < 8.0)
        if c[1] > 136 and (abs(c[0]) > 9.0 or c[2] < 11.0): face = False   # hood edge bits beside / behind the face mask
        hood[k] = not face
    # hood seams: triangles mixing the head with the collar / sideburn bones beside or behind the face (they were the hood's sides)
    for k, t in enumerate(T):
        bs_ = set(bn[i] for i in t)
        if 'Bip01 Head' in bs_ and bs_ <= {'Bip01 Head', 'Bip01 Spine2', 'Bip01 Neck', 'BoxBone01', 'BoxBone04'} and len(bs_) > 1:
            c = v[t].mean(0)
            if c[1] > 129.0 and (abs(c[0]) > 8.5 or c[2] < 11.0): hood[k] = True
    # face-mask edge triangles that still reach back to where the hood was (a head vertex behind the face plane above the jaw)
    for k, t in enumerate(T):
        if hood[k]: continue
        hv = [i for i in t if bn[i] == 'Bip01 Head']
        if hv and any(v[i][2] < 9.0 and v[i][1] > 131.0 for i in hv) and not any(bn[i] in BEARD_ONLY for i in t): hood[k] = True
    # the tops of the sideburn braids (BoxBone01 / 04 above the cheek) sat inside the hood - flat flaps beside the face now
    for k, t in enumerate(T):
        if all(bn[i] in ('BoxBone01', 'BoxBone04') for i in t) and v[t].mean(0)[1] > 133.5: hood[k] = True
    return T, hood
def flatten_studs(v, bn, studs, cz=5.0):
    """the vest's pyramid studs pressed into the chest: torso vertices above the belt clamped to a smooth surface - per 3-unit
    height band the 25th percentile radius in angle bins, smoothed round the body and between bands, + 0.3"""
    v = v.copy(); sel = np.nonzero(np.isin(bn, TORSO) & (v[:, 1] > 84) & (v[:, 1] < 134))[0]
    p = v[sel]; th = np.arctan2(p[:, 0], p[:, 2] - cz); r = np.hypot(p[:, 0], p[:, 2] - cz); st = studs[sel]
    YB = np.arange(84, 135, 3.0); AB = np.linspace(-math.pi, math.pi, 37)
    F = np.full((len(YB), len(AB) - 1), np.nan)
    for i, y0 in enumerate(YB):
        for j in range(len(AB) - 1):
            k = (p[:, 1] >= y0 - 1.5) & (p[:, 1] < y0 + 4.5) & (th >= AB[j]) & (th < AB[j + 1]) & ~st   # the surface without the studs
            if k.sum() >= 2: F[i, j] = np.percentile(r[k], 50)
    for _ in range(3):   # fill gaps / smooth
        G_ = np.where(np.isfinite(F), F, 0); C = np.isfinite(F).astype(float)
        S_ = G_ + np.roll(G_, 1, 1) + np.roll(G_, -1, 1); Cn = C + np.roll(C, 1, 1) + np.roll(C, -1, 1)
        F = np.where(Cn > 0, S_ / np.maximum(Cn, 1), np.nan)
    Fi = np.where(np.isfinite(F), F, np.nanmax(F))
    iy = np.clip(((p[:, 1] - 84) / 3.0).astype(int), 0, len(YB) - 1); ia = np.clip(((th + math.pi) / (2 * math.pi) * 36).astype(int), 0, 35)
    lim = Fi[iy, ia] + 0.3
    k = np.where(st, np.minimum(r, Fi[iy, ia] + 0.1), np.minimum(r, lim)) / np.maximum(r, 1e-6)
    v[sel, 0] = p[:, 0] * k; v[sel, 2] = cz + (p[:, 2] - cz) * k
    return v
# ---- the head (USER 2026-12-16 11:52: "His face looks stuck on and the head is perfectly round ... gaps between his face and head
# ... look at the orc heads or ogre heads"): a skull whose surface runs through the face mask's open edge (the edge left where the
# hood was) and the neck opening - fitted per direction, so the face sits in it with no gap - and stays behind the face elsewhere.
# Its base shape: a squarish superellipsoid (flatter crown, broad back, narrower temples) like the game's orc / ogre heads.
HC = np.array([0.0, 145.2, 8.2])   # fitted (Nelder-Mead) so the base shape passes within ~1 unit of the face mask's edge
BRAID_FWD = 9.5   # units the back braid's root moves forward onto the skull
NECK_C = (0.0, 4.5); NECK_R = (6.5, 6.0); NECK_Y1 = 118.0   # the neck ellipse (x, z) round the Neck joint (y 132.4, z 6.8), down into the chest
SK = dict(xb=9.43, xf=8.83, yuf=10.51, yub=9.31, zb=10.0, zf=13.41)   # radii: sides back / front, crown front / back, occiput, forehead (fitted, USER 12:14: "bulging in weird places")
def skull_r(d):
    """distance from HC to the skull surface along unit directions d (N, 3)"""
    d = np.atleast_2d(d); x, y, z = np.abs(d[:, 0]), d[:, 1], d[:, 2]
    sm = lambda t: np.clip(0.5 + t / 0.7, 0, 1) ** 2 * (3 - 2 * np.clip(0.5 + t / 0.7, 0, 1))   # smooth step over -0.35..0.35
    ax = SK['xb'] + (SK['xf'] - SK['xb']) * sm(d[:, 2])        # temples narrower than the back of the head (eased, no ridge)
    ayu = SK['yuf'] + (SK['yub'] - SK['yuf']) * sm(-d[:, 2])   # crown: sloping down towards the back (the orcs' / ogres' low skull)
    ay = 15.0 + (ayu - 15.0) * sm(y)                           # .. / down to the neck
    az = SK['zb'] + (SK['zf'] - SK['zb']) * sm(d[:, 2])        # occiput / forehead
    n = SK.get('n', 2.6)                                       # > 2: squarer than an ellipsoid (flat-ish crown and sides)
    k = (x / ax) ** n + (np.abs(y) / ay) ** n + (np.abs(z) / az) ** n
    return k ** (-1.0 / n)
def boundary_loops(v, T, ymin=126.0):
    """open edges of the kept body mesh above ymin, welded by position, as connected vertex sets (index lists)"""
    import collections
    key = np.round(v, 3); _, w = np.unique(key, axis=0, return_inverse=True); w = w.ravel()
    rep = {}
    for i in range(len(v)): rep.setdefault(w[i], i)
    E = collections.Counter()
    for t in T:
        for a_, b_ in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E[tuple(sorted((w[a_], w[b_])))] += 1
    adj = collections.defaultdict(list)
    for (a_, b_), c in E.items():
        if c == 1 and v[rep[a_]][1] > ymin and v[rep[b_]][1] > ymin: adj[a_].append(b_); adj[b_].append(a_)
    seen = set(); out = []
    for s0 in adj:
        if s0 in seen: continue
        st = [s0]; comp = []
        while st:
            x_ = st.pop()
            if x_ in seen: continue
            seen.add(x_); comp.append(rep[x_]); st += adj[x_]
        out.append(comp)
    return out
SKULL_LMAX = 132   # degrees from the top: down into the neck at the back (under the pelt)
def skull_mesh(m, v, T, bn):
    """the skull grid (armour object, scalp skin): base superellipsoid, corrected to pass 0.25 inside the face mask's open edge and
    the neck opening (Gaussian-weighted over the sphere), and kept 0.6 behind the face where it is in front"""
    loops = boundary_loops(v, T)
    Q = []
    for L_ in loops:                                  # the face mask's edge only: its head vertices above the jaw (not the sideburn
        if len(L_) < 30: continue                     # flaps, the chin underside, the neck opening or the braid root - they made it a hood)
        Q += [v[i] for i in L_ if bn[i] == 'Bip01 Head' and v[i][1] > 134.0]
    Q = np.array(Q); dq = Q - HC; rq = np.linalg.norm(dq, axis=1); dq /= rq[:, None]; cq = rq - 0.25 - skull_r(dq)
    face_t = np.array([t for t in T if all(bn[i] in ('Bip01 Head', 'BoxBone01', 'BoxBone04', 'Bip01 Ponytail1') for i in t)
                       and v[t].mean(0)[2] > 6.0])
    NL, NA = 26, 56
    lats = np.radians(np.linspace(0, SKULL_LMAX, NL)); lons = np.linspace(0, 2 * math.pi, NA + 1)
    D = np.stack([np.sin(lats)[:, None] * np.sin(lons)[None], np.cos(lats)[:, None] + 0 * lons[None], np.sin(lats)[:, None] * np.cos(lons)[None]], -1)
    Df = D.reshape(-1, 3); r = skull_r(Df)
    ang = np.arccos(np.clip(Df @ dq.T, -1, 1)); wq = np.exp(-(ang / math.radians(13)) ** 2)
    r = r + (wq @ cq) / (wq.sum(1) + 0.15)
    for k in range(len(Df)):                          # behind the face
        t_ = ray_hit(HC, Df[k], v, face_t)
        if np.isfinite(t_): r[k] = min(r[k], t_ - 0.6)
    P = (HC + Df * r[:, None]).reshape(NL, NA + 1, 3)
    for _ in range(2):                                # smooth the grid a little (the face cap's edge)
        P[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:])
    # the neck (USER 12:14: "under his chin behind his beard there's a gap where it looks detached from his body"): the skull's
    # lower ring carried down into the chest, easing into a neck ellipse round the Neck joint (under the beard / pelt)
    NN = 6; yb = P[-1, :, 1].mean(); ring = P[-1].copy(); rows = [P]
    th = lons[None, :]
    for k_ in range(1, NN + 1):
        t = k_ / NN; e = t * t * (3 - 2 * t); yk = yb - t * (yb - NECK_Y1)
        nx = NECK_C[0] + NECK_R[0] * np.sin(th[0]); nz = NECK_C[1] + NECK_R[1] * np.cos(th[0])
        row = np.stack([ring[:, 0] * (1 - e) + nx * e, np.full(NA + 1, yk), ring[:, 2] * (1 - e) + nz * e], -1)
        rows.append(row[None])
    P = np.concatenate(rows, 0); NT_ = P.shape[0]
    P[:, -1] = P[:, 0]
    dl = np.gradient(P, axis=0); dlo = np.gradient(np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1), axis=1)[:, 1:-1]
    N = np.cross(dlo, dl); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    ctr = np.where((P[..., 1] > yb)[..., None], HC, np.array([0.0, 0.0, NECK_C[1]]) + P * np.array([0, 1, 0]))
    N = np.where(((N * (P - ctr)).sum(-1) < 0)[..., None], -N, N); N[0] = (0, 1, 0)
    x0, y0, x1, y1 = R_SCALP; UV = np.zeros((NT_, NA + 1, 2))
    for i in range(NT_):
        for j in range(NA + 1):
            lm = lons[j] if lons[j] <= math.pi else 2 * math.pi - lons[j]
            UV[i, j] = px(x0 + (x1 - x0) * lm / math.pi, y0 + (y1 - y0) * 0.96 * min(i, NL - 1) / (NL - 1))   # (inside the region's edge)
    bones = [['Bip01 Head' if P[i, 0, 1] > 134.0 else ('Bip01 Neck' if P[i, 0, 1] > 126.0 else 'Bip01 Spine2')] * (NA + 1) for i in range(NT_)]
    m.grid(P, N, UV, bones)
    return P
def ray_hit(o, d, P, T):
    """nearest hit distance of the ray o + t d against triangles T of points P (inf if none)"""
    A = P[T[:, 0]]; E1 = P[T[:, 1]] - A; E2 = P[T[:, 2]] - A
    pv = np.cross(d, E2); det = (E1 * pv).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    S_ = o - A; u = (S_ * pv).sum(1) * inv; q = np.cross(S_, E1); w = (q @ d) * inv; t = (E2 * q).sum(1) * inv
    h = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0)
    return t[h].max() if h.any() else np.inf
# ---- the torso (USER 11:52: "make his torso less round/fat ... more stocky/muscular ... akin to the reference image"): the pot
# belly pulled in, the waist narrowed, the chest a little broader and fuller; the belt / pelvis / legs as they were
TY = [76, 84, 92, 100, 108, 116, 124, 132, 140]
TSX = [1.0, 0.95, 0.87, 0.86, 0.92, 1.03, 1.05, 1.02, 1.0]    # side to side
TSF = [1.0, 0.92, 0.80, 0.78, 0.86, 1.00, 1.04, 1.02, 1.0]    # forwards (the belly / chest)
TSB = [1.0, 0.97, 0.93, 0.93, 0.96, 1.0, 1.0, 1.0, 1.0]       # backwards
def slim_torso(v, bn, cz=4.0):
    v = v.copy(); sel = np.isin(bn, list(TORSO) + ['Bip01 Pelvis'])
    y = v[sel, 1]; sx = np.interp(y, TY, TSX); sf = np.interp(y, TY, TSF); sb = np.interp(y, TY, TSB)
    z = v[sel, 2] - cz
    v[sel, 0] *= sx; v[sel, 2] = cz + z * np.where(z > 0, sf, sb)
    return v
SC = np.array([0.0, 143.0, 3.0]); SR = np.array([9.6, 12.8, 10.8])   # (the first version's skull dome - no longer built)
SLAT = 128   # the dome's lower edge (degrees from the top): down to the neck at the back, no gap above the pelt
def scalp(m):
    NL, NA = 12, 36
    lats = np.linspace(0, math.radians(SLAT), NL); lons = np.linspace(0, 2 * math.pi, NA + 1)
    P = np.zeros((NL, NA + 1, 3)); N = np.zeros_like(P); UV = np.zeros((NL, NA + 1, 2))
    x0, y0, x1, y1 = R_SCALP
    for i, la in enumerate(lats):
        for j, lo in enumerate(lons):
            d = np.array([math.sin(la) * math.sin(lo), math.cos(la), math.sin(la) * math.cos(lo)])
            P[i, j] = SC + d * SR; N[i, j] = d / SR
            lm = lo if lo <= math.pi else 2 * math.pi - lo
            UV[i, j] = px(x0 + (x1 - x0) * lm / math.pi, y0 + (y1 - y0) * la / lats[-1])
    m.grid(P, N, UV, [['Bip01 Head'] * (NA + 1)] * NL)
def mohawk(m, headP=None, headT=None):
    """a tall fin of hair along the crest of the head, its top cut into spikes; two sheets (both sides) slightly apart; the roots on
    the scalp's own surface (ray from the skull centre) when the head mesh is given"""
    NS = 26; x0, y0, x1, y1 = R_MOH
    las = np.linspace(math.radians(-28), math.radians(100), NS)           # from the top of the forehead over to the back
    for side in (-1, 1):
        P = np.zeros((2, NS, 3)); N = np.zeros_like(P); UV = np.zeros((2, NS, 2))
        for j, la in enumerate(las):
            d = np.array([0.0, math.cos(la), math.sin(-la) * -1.0]); d = np.array([0.0, math.cos(la), math.sin(la) * -1.0])
            if headP is None: base = SC + d * SR * 0.97
            else:
                t_ = ray_hit(HC, d, headP, headT); base = HC + d * ((t_ if np.isfinite(t_) else skull_r(d)[0]) - 0.3)
            f = (j / (NS - 1))
            h = (5 + 22 * math.sin(math.pi * min(1.0, 0.15 + f * 0.95)) ** 0.7) * (1.0 if j % 2 == 0 else 0.70)   # spiky top, tallest at the crown
            out = d * np.array([0, 1.0, 1.0]); out = out / np.linalg.norm(out)
            lean = np.array([0, 0.35, -0.85])                                      # swept back
            tip = base + (out + lean) / np.linalg.norm(out + lean) * h
            for i, p in enumerate((base, tip)):
                P[i, j] = p + np.array([0.55 * side, 0, 0]); N[i, j] = (side, 0, 0)
                UV[i, j] = px(x0 + (x1 - x0) * f, y1 - (y1 - y0) * i)
        m.grid(P, N, UV, [['Bip01 Head'] * NS] * 2)
def ring(m, W, v, bn, bone, d0, d1, rect, NA=28, extra=1.0, flare=0.0, nbones=None):
    """a band round a limb: along the bone axis from d0 to d1 (units from the joint), radius = the limb's vertices there + extra"""
    M = W[bone]; J = M[3, :3]; a = M[0, :3] / np.linalg.norm(M[0, :3])
    e1 = np.cross(a, [0, 0, 1.0]); e1 = e1 / np.linalg.norm(e1); e2 = np.cross(a, e1)
    sel = np.isin(bn, nbones or [bone]); p = v[sel] - J; t = p @ a; q = p - np.outer(t, a); rad = np.linalg.norm(q, axis=1)
    ang = np.arctan2(q @ e2, q @ e1)
    rows = np.linspace(d0, d1, 5); P = np.zeros((len(rows), NA + 1, 3)); N = np.zeros_like(P); UV = np.zeros((len(rows), NA + 1, 2))
    x0, y0, x1, y1 = rect
    # radius per angle round the limb (the limbs are not round): the outermost vertices of each sector near this row, smoothed
    R = np.zeros((len(rows), NA))
    for i, d in enumerate(rows):
        k = (t > d - 3.0) & (t < d + 3.0)
        for j in range(NA):
            an = 2 * math.pi * j / NA; dd = np.abs((ang - an + math.pi) % (2 * math.pi) - math.pi)
            kk = k & (dd < 2.5 * math.pi / NA)
            R[i, j] = rad[kk].max() if kk.sum() else np.nan
        fill = np.nanmedian(R[i]) if np.isfinite(R[i]).any() else 6.0
        R[i] = np.where(np.isfinite(R[i]), R[i], fill)
    R = np.maximum(R, np.roll(R, 1, 1)); R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4      # cover, then smooth round
    R = np.maximum.accumulate(R[::-1], 0)[::-1] * 0 + np.max(R, 0, keepdims=True) * 0.35 + R * 0.65   # rows alike (a band, not a sleeve)
    for i, d in enumerate(rows):
        for j in range(NA + 1):
            an = 2 * math.pi * j / NA; dirn = math.cos(an) * e1 + math.sin(an) * e2
            r = R[i, j % NA] + extra + flare * (i / (len(rows) - 1)) ** 2
            P[i, j] = J + a * d + dirn * r; N[i, j] = dirn
            UV[i, j] = px(x0 + (x1 - x0) * j / NA, y0 + (y1 - y0) * i / (len(rows) - 1))
    m.grid(P, N, UV, [[bone] * (NA + 1)] * len(rows), back_uv=R_DARK, back=True)
def smooth_rings(P):
    return P
def legs_to_armour(m, team, W):
    """the trousers become bare legs: their vertices (own bones / normals) with skin UVs - per leg, around the leg (mirrored) x down"""
    v = team['vb'][:, :3]; n = team['vb'][:, 3:6]; vb_ = np.zeros(len(v), int); vb_[team['w']['v']] = team['w']['b']
    x0, y0, x1, y1 = R_LEG; idx = []
    for i in range(len(v)):
        side = 'L' if v[i, 0] < 0 else 'R'; J = W['Bip01 %s Thigh' % side][3, :3]
        an = abs(math.atan2(v[i, 0] - J[0], v[i, 2] - J[2]))
        u = x0 + (x1 - x0) * an / math.pi; vv = y0 + (y1 - y0) * np.clip((86 - v[i, 1]) / 64, 0, 1)
        idx.append(m.v(v[i], n[i], px(u, vv), team['bones'][vb_[i]]))
    for a, b, c in smfw.tris(team):
        m.T.append((idx[a], idx[b], idx[c]))
def loincloth(team, W, body_v):
    """front and back flaps, each split in a left and right half (top row on the pelvis, the rest on that side's thigh); UVs of the
    nearest trouser vertex; both sides"""
    tv = team['vb'][:, :3]; tuv = team['vb'][:, 6:8]
    P = []; N = []; UV = []; B = []; T = []
    rows = [80.5, 72, 62, 52, 43]
    for zs in (1, -1):                                                  # front, back
        for half in (-1, 1):
            xs = np.array([0.4, 4.5, 9.0]) * half
            grid = np.zeros((len(rows), len(xs)), int)
            for i, y in enumerate(rows):
                w = 1.0 - 0.22 * i / (len(rows) - 1)
                for j, x in enumerate(xs * w):
                    near = body_v[(np.abs(body_v[:, 1] - y) < 4) & (np.abs(body_v[:, 0] - x) < 3) & (np.sign(body_v[:, 2] - 4) == zs)]
                    z = (near[:, 2].max() if zs > 0 else near[:, 2].min()) if len(near) else 4 + zs * 16
                    p = np.array([x, y, z + zs * (1.6 + 0.9 * i)])
                    k = int(np.argmin(np.linalg.norm(tv - p, axis=1)))
                    bone = 'Bip01 Pelvis' if i == 0 else 'Bip01 %s Thigh' % ('L' if half < 0 else 'R')
                    P.append(p); N.append((0, 0.15, zs)); UV.append(tuv[k]); B.append(bone); grid[i, j] = len(P) - 1
            for i in range(len(rows) - 1):
                for j in range(len(xs) - 1):
                    q = (grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1])
                    for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                        cr = np.cross(P[b] - P[a], P[c] - P[a])
                        T.append((a, b, c) if cr[2] * zs >= 0 else (a, c, b))
    # back faces
    n0 = len(P)
    for i in range(n0): P.append(P[i] - np.array(N[i]) * 0.12); N.append(tuple(-np.array(N[i]))); UV.append(UV[i]); B.append(B[i])
    T += [(a + n0, c + n0, b + n0) for a, b, c in T]
    N = np.array(N, float); N /= np.linalg.norm(N, axis=1, keepdims=True)
    bones = sorted(set(B)); bi = {b: i for i, b in enumerate(bones)}
    w = np.zeros(len(P), smfw.WD); w['v'] = np.arange(len(P)); w['b'] = [bi[b] for b in B]; w['w'] = 1
    o = dict(team); o['vb'] = np.c_[np.array(P, np.float32), N.astype(np.float32), np.array(UV, np.float32)].astype(np.float32)
    o['idx'] = np.array(T, np.uint16).ravel(); o['prim'] = 0; o['bones'] = bones; o['_bones'] = []; o['w'] = w
    o['name'] = NAME + '_loincloth'; o['_name'] = None
    return o

SKIN_BONES = ('Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 L Clavicle', 'Bip01 R Clavicle', 'Bip01 L UpperArm', 'Bip01 R UpperArm',
              'Bip01 L Forearm', 'Bip01 R Forearm', 'Bip01 L Hand', 'Bip01 R Hand')
def _rast(uvt, res):
    p = uvt * res; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
    X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); (ax, ay), (bx, by), (cx, cy) = p
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-9: return np.zeros((0, 2), int)
    w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
    ys, xs = np.nonzero((w0 >= -0.05) & (w1 >= -0.05) & (1 - w0 - w1 >= -0.05)); q = np.c_[xs + x0, ys + y0]
    return q[(q[:, 0] >= 0) & (q[:, 0] < res) & (q[:, 1] >= 0) & (q[:, 1] < res)]
def own_uvs(vb_, T, vbone, names, res=256):
    """the chest sides (skin) share their picture with the waist lappets / belt (leather): those leather triangles get their own
    vertices with UVs on a small free patch (painted leather), so the shared pixels can be skin"""
    isk = np.array([all(names[vbone[i]] in SKIN_BONES for i in t) for t in T])
    skin_m = np.zeros((res, res), bool); used = np.zeros((res, res), bool)
    for k, t in enumerate(T):
        q = _rast(vb_[t, 6:8], res); used[q[:, 1], q[:, 0]] = True
        if isk[k]: skin_m[q[:, 1], q[:, 0]] = True
    conf = [k for k in np.nonzero(~isk)[0] if (lambda q: len(q) and skin_m[q[:, 1], q[:, 0]].mean() > 0.3)(_rast(vb_[T[k], 6:8], res))]
    if not conf: return vb_, T, vbone.copy()
    from scipy import ndimage
    free = ndimage.binary_erosion(~used, iterations=2)
    P = 10; dest = None
    for yy in range(res - P):
        for xx in range(res - P):
            if free[yy:yy + P, xx:xx + P].all(): dest = (xx, yy); break
        if dest: break
    assert dest, 'no free texture patch'
    cv = np.unique(np.array([T[k] for k in conf]).ravel()); pos = vb_[cv, :3]
    lo, hi = pos[:, [0, 1]].min(0), pos[:, [0, 1]].max(0)
    new = {}; vb2 = [vb_]; vbone2 = [vbone]; n0 = len(vb_)
    for i in cv:
        r = vb_[i].copy(); f = (r[[0, 1]] - lo) / np.maximum(hi - lo, 1e-6)
        r[6] = (dest[0] + 1 + f[0] * (P - 2)) / res; r[7] = (dest[1] + 1 + f[1] * (P - 2)) / res
        new[i] = n0 + len(new); vb2.append(r[None]); vbone2.append(vbone[i:i + 1])
    T = T.copy()
    for k in conf: T[k] = [new[i] for i in T[k]]
    print('own_uvs: %d waist triangles shared the chest\'s skin pixels -> own leather patch at texel %s (of %d)' % (len(conf), dest, res))
    return np.vstack(vb2), T, np.concatenate(vbone2)
def build(data1):
    pk = pack.Pack(data1)
    src = smfw.read(pk.read('C_HL_D00.SMFX')); _, H = saf.read_saf(pk.read('C_DWARF.SAF'))
    W = {b['name']: np.linalg.inv(b['ib']) for b in H}
    team, body = src['objs']
    v = body['vb'][:, :3].astype(float); vb = np.zeros(len(v), int); vb[body['w']['v']] = body['w']['b']; bn = np.array([body['bones'][i] for i in vb])
    tex256 = np.asarray(Image.open(io.BytesIO(pk.read('C_HL_D00_BODY.dds'))).convert('RGB')).astype(float) / 255
    T, hood = classify_head(body, bn, tex256)
    uv0 = body['vb'][:, 6:8]; cu = uv0[T].mean(1)
    stud_t = (cu[:, 0] > 0.78) & (cu[:, 0] < 0.93) & (cu[:, 1] > 0.63) & (cu[:, 1] < 0.76)      # the stud picture every stud shares
    studs = np.zeros(len(v), bool); studs[np.unique(T[stud_t])] = True
    # each stud pyramid (a connected piece of stud triangles) collapsed onto its base: all its vertices to its lowest radius
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ST = T[stud_t]; ed = np.r_[ST[:, [0, 1]], ST[:, [1, 2]], ST[:, [0, 2]]]
    g = coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), shape=(len(v), len(v)))
    nc, lbl = connected_components(g, directed=False)
    vc = v.copy(); cz = 5.0
    for c_ in np.unique(lbl[studs]):
        ids = np.nonzero((lbl == c_) & studs)[0]; r = np.hypot(vc[ids, 0], vc[ids, 2] - cz); rt = r.min()
        vc[ids, 0] *= rt / r; vc[ids, 2] = cz + (vc[ids, 2] - cz) * rt / r
    vf = flatten_studs(vc, bn, studs)
    vf = slim_torso(vf, bn)
    # the back braid hung from the hood's back (z -12 .. -17 at its root); the skull's back is at z ~ -2 (USER 12:20: "the braid now
    # looks detached from the back of the head"): the braid and its root carried forward onto the skull, easing to nothing 10 units down
    br = np.isin(bn, ['Bip01 Ponytail2', 'Bip01 Ponytail21']) | ((bn == 'Bip01 Head') & (vf[:, 2] < -3.0) & (vf[:, 1] < 146.0))
    yy_b = vf[br, 1]; e_ = np.clip((yy_b - 126.0) / 10.0, 0, 1); vf[br, 2] += BRAID_FWD * e_ * e_ * (3 - 2 * e_)
    # .. and laid over the fur collar, not through it (USER 12:32): below the root, each height of the braid pushed back until its
    # front is 1.2 behind the collar's back surface there; the root (above the collar's top) stays on the skull
    col_ = (bn == 'Bip01 Spine2') & (vf[:, 2] < 0) & (np.abs(vf[:, 0]) < 5.0) & ~br
    pt_ = np.isin(bn, ['Bip01 Ponytail2', 'Bip01 Ponytail21'])            # the braid itself (not its root on the skull)
    gy = np.arange(116.0, 142.01, 0.5); sh = np.zeros(len(gy))
    for i_, y_ in enumerate(gy):
        kb = pt_ & (np.abs(vf[:, 1] - y_) < 1.0); kc = col_ & (np.abs(vf[:, 1] - y_) < 1.5)
        if kb.any() and kc.any(): sh[i_] = min(0.0, (vf[kc, 2].min() - 1.6) - vf[kb, 2].max())
    sh = np.array([sh[max(0, i_ - 1):i_ + 2].min() for i_ in range(len(sh))])   # (each height at least its neighbours' push: no kinks)
    sh *= np.clip((139.6 - gy) / 1.0, 0, 1)                                 # the root stays
    vf[br, 2] += np.interp(vf[br, 1], gy, sh)
    T2 = T[~hood]
    vbuf = body['vb'].copy(); vbuf[:, :3] = vf
    # normals of the moved vertices from the flattened surface (area-weighted face normals of the kept triangles)
    moved = np.linalg.norm(vf - v, axis=1) > 0.01
    fn = np.cross(vf[T2[:, 1]] - vf[T2[:, 0]], vf[T2[:, 2]] - vf[T2[:, 0]]); acc = np.zeros_like(vf)
    for c_ in range(3): np.add.at(acc, T2[:, c_], fn)
    # split vertices at UV seams share one normal (no shading seam): sum over coincident positions
    key = np.round(vf, 3); _, inv_ = np.unique(key, axis=0, return_inverse=True); inv_ = inv_.ravel()
    gs = np.zeros((inv_.max() + 1, 3)); np.add.at(gs, inv_, acc); ga = gs[inv_]
    ok_ = np.linalg.norm(ga, axis=1) > 0.3 * np.linalg.norm(acc, axis=1)   # (not where two sides of a thin part meet: their own)
    acc = np.where(ok_[:, None], ga, acc)
    acc = np.where((np.linalg.norm(acc, axis=1) < 1e-9)[:, None], vbuf[:, 3:6], acc)   # (no kept triangle: as it was)
    nn = acc / np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-9)
    vbuf[moved, 3:6] = nn[moved]
    vbuf, T2, bones_v = own_uvs(vbuf, T2, vb, body['bones'])
    used = np.unique(T2); remap = -np.ones(len(vbuf), int); remap[used] = np.arange(len(used))
    nb = dict(body); nb['vb'] = vbuf[used].copy(); nb['idx'] = remap[T2].astype(np.uint16).ravel(); nb['prim'] = 0
    w = np.zeros(len(used), smfw.WD); w['v'] = np.arange(len(used)); w['b'] = bones_v[used]; w['w'] = 1.0; nb['w'] = w
    nb['mat'] = smfw.mat_set(body['mat'], name=NAME + '_BODY', tex={0: NAME + '_BODY.bmp', 1: NAME + '_SPEC.bmp'}); nb['name'] = NAME + '_body'
    # armour
    tv = team['vb'][:, :3].astype(float); tb = np.zeros(len(tv), int); tb[team['w']['v']] = team['w']['b']; tbn = np.array([team['bones'][i] for i in tb])
    allv = np.r_[vf, tv]; allb = np.r_[bn, tbn]
    m = Mesh()
    SP = skull_mesh(m, vf, T[~hood], bn)
    gi = np.arange(SP.shape[0] * SP.shape[1]).reshape(SP.shape[:2]); sq = []
    for i in range(SP.shape[0] - 1):
        for j in range(SP.shape[1] - 1): sq += [(gi[i, j], gi[i + 1, j], gi[i + 1, j + 1]), (gi[i, j], gi[i + 1, j + 1], gi[i, j + 1])]
    mohawk(m, SP.reshape(-1, 3), np.array(sq))
    for s in 'LR':
        L_ua = np.linalg.norm(W['Bip01 %s Forearm' % s][3, :3] - W['Bip01 %s UpperArm' % s][3, :3])
        L_fa = np.linalg.norm(W['Bip01 %s Hand' % s][3, :3] - W['Bip01 %s Forearm' % s][3, :3])
        L_ca = np.linalg.norm(W['Bip01 %s Foot' % s][3, :3] - W['Bip01 %s Calf' % s][3, :3])
        ring(m, W, allv, allb, 'Bip01 %s UpperArm' % s, 0.50 * L_ua, 0.50 * L_ua + 4.0, R_RING, extra=0.4)
        ring(m, W, allv, allb, 'Bip01 %s Forearm' % s, L_fa - 12.5, L_fa - 1.0, R_BRACER, extra=1.0, flare=1.2)
        ring(m, W, allv, allb, 'Bip01 %s Calf' % s, 3.0, L_ca - 8.0, R_GREAVE, extra=1.1, flare=0.6)
    legs_to_armour(m, team, W)
    bones = sorted(set(m.B)); bi = {b: i for i, b in enumerate(bones)}
    P = np.array(m.P, np.float32); Nn = np.array(m.N, np.float32); UVa = np.array(m.UV, np.float32)
    wa = np.zeros(len(P), smfw.WD); wa['v'] = np.arange(len(P)); wa['b'] = [bi[b] for b in m.B]; wa['w'] = 1
    arm = dict(flags=1, nuv=1, prim=0, pad6=b'\0' * 6, parent='Scene Root', name=NAME + '_armour', hm=1,
               mat=smfw.mat_set(body['mat'], name=NAME + '_ARM', tex={0: NAME + '_ARM.bmp', 1: NAME + '_ARMSPEC.bmp'}),
               vb=np.c_[P, Nn, UVa].astype(np.float32), idx=np.array(m.T, np.uint16).ravel(), bones=bones, w=wa)
    cloth = loincloth(team, W, nb["vb"][:, :3].astype(float))
    out = dict(head=src['head'], objs=[cloth, nb, arm], bbox=None)
    allp = np.r_[cloth['vb'][:, :3], nb['vb'][:, :3], P]
    out['bbox'] = np.r_[np.minimum(src['bbox'][:3], allp.min(0)), np.maximum(src['bbox'][3:], allp.max(0))].astype(np.float32)
    return out, dict(pk=pk, W=W, H=H, body_src=body, body_new=nb, hood=int(hood.sum()), arm_v=len(P), bn=bn, vf=vf, studs=int(studs.sum()))


# ================================================================== textures
def tattoo(s_, y, cx, cy, size=7.0):
    """a knot-like spiral (as the slayer's tattoos): s_ / y surface coordinates, centre cx / cy"""
    dx, dy = s_ - cx, y - cy; r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
    sp = np.abs(((r / (size / 3.2) - a / math.pi) % 2.0) - 1.0) < 0.16
    return sp & (r < size) & (r > size * 0.12)
def body_texture(pk, body_src, W, scalp=None):
    from scipy import ndimage
    import matplotlib.colors as mc
    src = open(os.path.join(HI_SRC, 'C_HL_D00_BODY.dds'), 'rb').read()
    org = np.asarray(Image.open(io.BytesIO(src)).convert('RGB')).astype(float) / 255; res = org.shape[0]; k = res // 256
    lab, pos = raster_labels(body_src, res); names = body_src['bones']
    bn = np.array([names[i] for i in lab.ravel()]).reshape(lab.shape)
    hsv = mc.rgb_to_hsv(org); S, Vv = hsv[..., 1], hsv[..., 2]
    L = org @ np.array([0.30, 0.55, 0.15]); Lb = ndimage.gaussian_filter(L, 3.0 * k)
    yy_, xx_ = np.mgrid[0:res, 0:res] / res
    stud_pic = (xx_ > 0.78) & (xx_ < 0.93) & (yy_ > 0.63) & (yy_ < 0.76)            # the studs' shared picture: flat now
    Lb[stud_pic] = np.median(Lb[stud_pic])
    out = org.copy(); spec = np.full(L.shape, 0.12)
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    beard = np.isin(bn, list(G.BEARD)); head = bn == 'Bip01 Head'
    skin_hue = (hsv[..., 0] < 0.09) & (S > 0.30) & (Vv > 0.22)                     # the face's own skin
    hood_hue = (hsv[..., 0] >= 0.11) & (hsv[..., 0] < 0.30) & (S > 0.25)          # olive hood cloth left at the forehead -> skin
    eyeisl = (xx_ * 1024 < 260) & (yy_ * 1024 > 230) & (yy_ * 1024 < 400) & (pos[..., 1] < 146.3)   # the eyes / cheeks picture below the brows
    hair = beard | (head & (S < 0.30) & (Vv > 0.40) & ~eyeisl & (pos[..., 1] < 148.6))   # (above the brows: the old hood's fur trim - skin)   # the face's own (white) hair - brows; its shadows stay skin (USER 12:14 close-ups: blotchy)
    hair |= head & hood_hue & (np.abs(pos[..., 0]) > 7.5) & (pos[..., 1] < 141.0) & (pos[..., 2] > 8.0)   # hood cloth by the jaw: sideburns, not skin
    # sideburn triangles (head + a beard bone, beside the face): their whole picture is hair
    Tb = smfw.tris(body_src); vb_ = np.zeros(len(body_src['vb']), int); vb_[body_src['w']['v']] = body_src['w']['b']
    bnv = np.array([names[i] for i in vb_]); vv = body_src['vb'][:, :3]; uvp = body_src['vb'][:, 6:8] * res
    sb = np.zeros(L.shape, bool)
    for t in Tb:
        c = vv[t].mean(0)
        if not (any(bnv[i] in G.BEARD for i in t) and any(bnv[i] == 'Bip01 Head' for i in t) and abs(c[0]) > 7.0 and c[2] > 8.0): continue
        pp = uvp[t]; x0, y0 = np.floor(pp.min(0)).astype(int); x1, y1 = np.ceil(pp.max(0)).astype(int)
        Y, X = np.mgrid[max(y0, 0):min(y1, res - 1) + 1, max(x0, 0):min(x1, res - 1) + 1] + 0.5
        (ax, ay), (bx, by), (cx, cy) = pp; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        m = (w0 >= -0.05) & (w1 >= -0.05) & (1 - w0 - w1 >= -0.05)
        sb[(Y[m] - 0.5).astype(int), (X[m] - 0.5).astype(int)] = True
    hair |= sb
    face_skin = head & ~hair
    skinm = np.isin(bn, ['Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 L Clavicle', 'Bip01 R Clavicle', 'Bip01 L UpperArm', 'Bip01 R UpperArm',
                         'Bip01 L Forearm', 'Bip01 R Forearm', 'Bip01 L Hand', 'Bip01 R Hand', 'Bip01 L Foot', 'Bip01 R Foot', 'Bip01 L Calf', 'Bip01 R Calf'])
    leathm = (S > 0.45) & (Vv < 0.55)
    back = z < -2
    belt = np.isin(bn, ['Bip01 Spine', 'Bip01 Pelvis']) & (y > 74.5) & (y < 86)
    lapp = (bn == 'Bip01 Pelvis') & (y <= 74.5)
    straps = np.zeros(L.shape, bool)                                              # (bare back: the mail / straps pixels gave speckles)
    sk = skinm & ~belt & ~straps
    # skin: soft shading from the blurred original, a warm variation, a little chest / arm hair
    n1 = vnoise(res, res, 24 * k, 31); n2 = vnoise(res, res, 2 * k, 32)
    tor_ = np.isin(bn, ['Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2'])
    Ls = 0.62 + np.where(tor_, 0.12, 0.75) * (Lb - Lb[sk].mean()) + 0.08 * (n1 - 0.5) + np.where(tor_, 0.10 * np.clip((y - 100) / 25, -1, 1), 0)
    # the game's bare-skin look (the ogres / orcs, USER 11:36): baked occlusion in the creases, the ogre skin's pores and grain,
    # speckled shine instead of a flat one
    from scipy.spatial import cKDTree
    ao_v = vertex_ao(body_src); _, nn = cKDTree(body_src['vb'][:, :3]).query(pos.reshape(-1, 3), k=4)
    ao = ndimage.gaussian_filter(ao_v[nn].mean(1).reshape(L.shape), 1.5 * k)
    det, oshine = ogre_skin(res)
    Ls = Ls - np.where(tor_, 0.28, 0.42) * (1 - ao) ** 1.3 + 0.045 * det
    # muscle (USER 11:52: "more stocky/muscular ... akin to the reference image"): pectorals (a shadow under their lower edge, a
    # sheen above it, the breastbone groove) and the abdominal blocks, painted on the front of the slimmer torso
    g = lambda t, w: np.exp(-(t / w) ** 2)
    fr = tor_ & (z > 6.0)
    ye = 110.5 + 0.018 * x ** 2                                   # pectoral lower edge, rising to the armpits
    pec = fr & (np.abs(x) < 19) & (y > 104) & (y < 128)
    Ls = Ls + np.where(pec, -0.16 * g(y - (ye - 1.0), 1.3) + 0.10 * g(y - (ye + 4.5), 3.0) - 0.06 * g(x, 0.7) * (y > ye), 0)
    ab = fr & (np.abs(x) < 8.5) & (y > 86) & (y < ye)
    blk = (g(y - 96.5, 1.6) + g(y - 102.2, 1.6)) * g(np.abs(x) - 3.6, 1.8)   # the blocks' sheen
    abd = -0.10 * g(x, 0.6) - 0.09 * (g(y - 93.5, 0.6) + g(y - 99.5, 0.6) + g(y - 105.0, 0.6)) * (np.abs(x) < 7.5) - 0.07 * g(np.abs(x) - 7.8, 0.9) + 0.09 * blk
    Ls = Ls + np.where(ab, abd * np.clip((8.5 - np.abs(x)) / 2.0, 0, 1), 0)
    # hands (USER 12:32: "his hands are you able to add any more fidelity so it doesn't look like he has mittens"): the fists were
    # the gloves' mesh - the glove picture's finger panels (pack u 790-845 and 898-935, v 172-245) become fingers: grooves between
    # them, each finger rounded, knuckle bumps with creases at the top, nails at the ends; faint tendons up the back of the hand
    hand = np.isin(bn, ['Bip01 L Hand', 'Bip01 R Hand']); U_ = xx_ * 1024; V_ = yy_ * 1024
    for gx in ((792.5, 816.0, 840.0), (900.0, 916.0, 932.5)):
        w_ = np.diff(gx).mean(); edges = (gx[0] - w_,) + gx + (gx[-1] + w_,)
        fing = hand & (V_ > 168) & (V_ < 247) & (U_ > edges[0]) & (U_ < edges[-1])
        for gu in gx:
            Ls = Ls - np.where(fing, 0.22 * np.exp(-((U_ - gu) / 1.2) ** 2), 0)                   # groove between two fingers
            Ls = Ls - np.where(hand & (V_ > 110) & (V_ <= 168), 0.05 * np.exp(-((U_ - gu) / 2.0) ** 2), 0)   # tendon shadow
        for a0, a1 in zip(edges[:-1], edges[1:]):
            c_ = (a0 + a1) / 2; hw = (a1 - a0) / 2; f_ = fing & (U_ > a0) & (U_ < a1)
            Ls = Ls + np.where(f_, 0.10 * (1 - ((U_ - c_) / hw) ** 2) - 0.04, 0)                    # rounded finger
            Ls = Ls + np.where(f_, 0.10 * np.exp(-(((U_ - c_) / (0.7 * hw)) ** 2 + ((V_ - 176.0) / 4.0) ** 2)), 0)   # knuckle
            Ls = Ls - np.where(f_ & (np.abs(U_ - c_) < 0.6 * hw), 0.07 * (np.exp(-((V_ - 183.0) / 0.8) ** 2) + np.exp(-((V_ - 210.0) / 0.8) ** 2)), 0)   # creases
    out[sk] = skin(Ls[sk]); out[sk] *= (1 - 0.05 * (n2[sk] > 0.8))[:, None]
    for gx in ((792.5, 816.0, 840.0), (900.0, 916.0, 932.5)):
        w_ = np.diff(gx).mean(); edges = (gx[0] - w_,) + gx + (gx[-1] + w_,)
        for a0, a1 in zip(edges[:-1], edges[1:]):
            c_ = (a0 + a1) / 2; hw = (a1 - a0) / 2
            nail = hand & (np.abs(U_ - c_) < 0.45 * hw) & (V_ > 236) & (V_ < 243.5)
            out[nail] = lerp((0.46, 0.33, 0.25), (0.64, 0.50, 0.40), np.clip(1 - np.abs(U_[nail] - c_) / (0.45 * hw), 0, 1)); spec[nail] = 0.3
            nrim = hand & (np.abs(np.abs(U_ - c_) - 0.45 * hw) < 0.6) & (V_ > 236) & (V_ < 243.5); out[nrim] *= 0.7
    # tattoos: torso (arc / height round the body axis) and the upper arms (along / round the arm)
    th = np.arctan2(x, z - 5.0); s_ = th * 20.0
    tt = np.zeros(L.shape, bool)
    torso = np.isin(bn, ['Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 L Clavicle', 'Bip01 R Clavicle'])
    for cx_, cy_, sz in ((-11, 116, 7.5), (11, 116, 7.5), (-26, 112, 6.5), (26, 112, 6.5)):
        tt |= torso & tattoo(s_ * (1 if cx_ >= 0 else -1), y, abs(cx_), cy_, sz) if cx_ != 0 else torso & tattoo(s_, y, cx_, cy_, sz)
    for sd in 'LR':
        ua = bn == 'Bip01 %s UpperArm' % sd
        if ua.any():
            J = W['Bip01 %s UpperArm' % sd][3, :3]; ax = W['Bip01 %s UpperArm' % sd][0, :3]
            d = (pos - J) @ ax; e1 = np.cross(ax, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
            q = pos - J - d[..., None] * ax; an = np.arctan2(q @ e2, q @ e1) * 7.0
            tt |= ua & tattoo(an, d, 0.0, 6.0, 5.5)
    tt &= sk
    out[tt] *= np.array([0.42, 0.48, 0.62])
    # hair: ginger, gold beads on the braids
    out[hair] = ginger(0.18 + 0.95 * L[hair])
    for bnm, rings in (('BoxBone02', (1.5, 4.0, 6.5)), ('BoxBone03', (1.5, 4.0, 6.5)), ('Bip01 Ponytail21', (3.0, 7.0))):
        bb = bn == bnm
        if not bb.any(): continue
        j = W[bnm][3, :3]; ax = W[bnm][0, :3]; d = (pos[bb] - j) @ ax
        for r0 in rings:
            idx = np.argwhere(bb)[(d > r0) & (d < r0 + 1.2)]; out[idx[:, 0], idx[:, 1]] = gold(np.clip(L[idx[:, 0], idx[:, 1]] * 1.2 + 0.3, 0, 1)); spec[idx[:, 0], idx[:, 1]] = 0.95
    # belt: dark leather, round steel studs, a gold face buckle at the front
    out[belt] = leather(0.15 + 0.8 * Lb[belt]); spec[belt] = 0.15
    thb = np.arctan2(x, z - 4.0)
    stud = belt & (np.abs(((thb / (2 * math.pi) * 14) % 1.0) - 0.5) < 0.17) & (np.abs(y - 80.2) < 2.6) & (np.abs(x) > 6)
    out[stud] = G.metal(0.45 + 0.9 * (L[stud] - L[stud].mean() + 0.3)); spec[stud] = 0.85
    buck = np.isin(bn, ['Bip01 Spine', 'Bip01 Pelvis']) & (np.abs(x) < 6.0) & (y > 73) & (y < 88) & (z > 6)
    gb = 0.62 + 0.25 * np.clip((y - 73) / 15, 0, 1) - 0.25 * (np.abs(x) > 5.2)
    eyes = buck & (np.hypot(np.abs(x) - 2.2, (y - 83.5) * 1.3) < 0.9)
    nose = buck & (np.abs(x) < 0.7) & (y > 78.5) & (y < 83.5)
    mouth = buck & (np.abs(x) < 2.6) & (np.abs(y - 77.2) < 0.55)
    out[buck] = gold(gb[buck] + 0.3 * (L[buck] - L[buck].mean())); spec[buck] = 0.95
    out[eyes | mouth] = (0.08, 0.04, 0.02); out[nose] = gold(0.95 + 0 * L[nose])
    # lappets below the belt: dark leather, the studs steel
    out[lapp] = leather(0.12 + 0.9 * L[lapp]); spec[lapp] = 0.15
    ls_ = lapp & (Vv > 0.6) & (S < 0.35); out[ls_] = G.metal(L[ls_]); spec[ls_] = 0.8
    out[straps] = leather(0.10 + 0.9 * L[straps]); spec[straps] = 0.15
    # the hood's drape round the neck / shoulders (bare skin looked like a fleshy cowl): a brown fur pelt
    pelt = (((bn == 'Bip01 Spine2') & (y > 122.5) & (z < 8.5)) | (np.isin(bn, ['Bip01 L Clavicle', 'Bip01 R Clavicle']) & (y > 131) & (z < 1.0))) & ~hair   # + the collar fold on the collarbones
    fur = vnoise(res, res, max(1, k), 51); fur2 = vnoise(res, res, 3 * k, 52)
    out[pelt] = lerp((0.06, 0.035, 0.02), (0.48, 0.32, 0.18), np.clip(0.25 + 0.6 * Lb[pelt] + 0.35 * (fur[pelt] - 0.5) + 0.2 * (fur2[pelt] - 0.5), 0, 1))
    spec[pelt] = 0.06
    fs = face_skin & hood_hue; out[fs] = skin(0.60 + 0.6 * (Lb[fs] - Lb[fs].mean()))
    fk = face_skin & ~hood_hue; Lf = L[fk]
    out[fk] = org[fk] * 0.25 + skin(0.60 + 0.65 * (Lf - np.median(Lf))) * 0.75   # the face recoloured to the body / scalp tone, its shading kept
    # the face mask's top edge (the old hood brim across the forehead - dark specks): forehead skin
    brim = head & (pos[..., 1] > 148.0) & (pos[..., 2] > 11.0) & ~beard & ~(hair & (pos[..., 1] < 149.5))
    wb = np.clip((pos[..., 1] - 148.0) / 2.5, 0, 1)[brim][:, None]                 # eased into the forehead (no step at the skull)
    out[brim] = out[brim] * (1 - wb) + skin(0.60 + 0.05 * (n1[brim] - 0.5) + 0.045 * det[brim]) * wb; hair &= ~(brim & (pos[..., 1] > 149.5))
    # the scalp (the hood's triangles reshaped, USER 11:52): skin as the body, top-lit, a ginger stubble strip under the mohawk
    if scalp is not None:
        scm = np.zeros(L.shape, bool)
        for t in Tb:
            if not scalp[t].all(): continue
            pp = uvp[t]; x0, y0 = np.floor(pp.min(0)).astype(int); x1, y1 = np.ceil(pp.max(0)).astype(int)
            Y, X = np.mgrid[max(y0, 0):min(y1, res - 1) + 1, max(x0, 0):min(x1, res - 1) + 1] + 0.5
            (ax_, ay_), (bx_, by_), (cx_, cy_) = pp; den = (by_ - cy_) * (ax_ - cx_) + (cx_ - bx_) * (ay_ - cy_)
            if abs(den) < 1e-9: continue
            w0 = ((by_ - cy_) * (X - cx_) + (cx_ - bx_) * (Y - cy_)) / den; w1 = ((cy_ - ay_) * (X - cx_) + (ax_ - cx_) * (Y - cy_)) / den
            mm = (w0 >= -0.03) & (w1 >= -0.03) & (1 - w0 - w1 >= -0.03)
            scm[(Y[mm] - 0.5).astype(int), (X[mm] - 0.5).astype(int)] = True
        Lsc = 0.56 + 0.12 * np.clip((y - 141) / 12, -1, 1) + 0.045 * det - 0.30 * (1 - ao) + 0.04 * (n1 - 0.5)
        out[scm] = skin(Lsc[scm])
        stb = scm & (np.abs(x) < 2.6) & (y > 141); sg_ = stb & (n2 > 0.5)
        out[stb] = out[stb] * 0.7 + ginger(0.5 + 0 * L[stb]) * 0.3; out[sg_] = ginger(0.42 + 0.3 * n2[sg_])
        spec[scm] = np.clip(0.05 + 0.5 * oshine[scm], 0, 1)
        sk = sk & ~scm
    spec[hair] = 0.10; spec[sk] = np.clip(0.05 + 0.55 * oshine[sk] * (0.4 + 0.6 * ao[sk]), 0, 1)   # the ogre skin's speckled shine
    # open eyes (USER 12:14: "can you open his eyes at all? They look fused shut"): the painted slit under the brow (pack texture
    # u 46-140, v 302-316 of 1024, both eyes share it) becomes an almond eye - sclera, a steel-blue iris half under the upper lid,
    # pupil, a catch-light, dark lid lines
    q = res / 1024.0; yy_e, xx_e = np.mgrid[0:res, 0:res] / q
    ex, ey, ew = 93.0, 309.0, 46.0
    dx = (xx_e - ex) / ew; top = ey - 8.0 * np.clip(1 - dx ** 2, 0, 1) ** 0.75; bot = ey + 6.0 * np.clip(1 - dx ** 2, 0, 1) ** 0.9
    eye = (np.abs(dx) < 1) & (yy_e > top) & (yy_e < bot)
    scl = lerp((0.50, 0.44, 0.38), (0.86, 0.82, 0.74), np.clip((yy_e - top) / 6.0, 0, 1))       # the upper lid's shadow
    out[eye] = scl[eye]
    ir = np.hypot(xx_e - ex, yy_e - (ey + 0.5)); iris = eye & (ir < 7.5)   # centred: both eyes share this picture (mirrored)
    out[iris] = lerp((0.10, 0.16, 0.22), (0.38, 0.55, 0.66), np.clip(ir[iris] / 7.5, 0, 1) ** 0.6 * (0.7 + 0.3 * np.clip((yy_e[iris] - top[iris]) / 6, 0, 1)))
    out[iris & (ir > 6.6)] = (0.08, 0.10, 0.12); out[eye & (ir < 3.0)] = (0.02, 0.02, 0.03)
    out[eye & (np.hypot(xx_e - (ex - 2.5), yy_e - (ey - 2.0)) < 1.4)] = (0.95, 0.95, 0.92)
    lid = (np.abs(dx) < 1.08) & (np.abs(yy_e - top) < 1.3); out[lid] = out[lid] * 0.25 + np.array([0.10, 0.05, 0.03]) * 0.75
    llid = (np.abs(dx) < 1.0) & (np.abs(yy_e - bot) < 0.9); out[llid] = out[llid] * 0.6 + np.array([0.25, 0.13, 0.08]) * 0.4
    spec[eye] = 0.55
    return out.clip(0, 1), spec.clip(0, 1)
def armour_texture():
    S2 = AW_OUT // AW; N = AW * S2; cs = S2 / 2.0
    col = np.zeros((N, N, 3)); spec = np.zeros((N, N))
    yy, xx = np.mgrid[0:N, 0:N] / S2 + 0.5 / S2
    n1 = vnoise(N, N, int(24 * cs), 41); n2 = vnoise(N, N, max(1, int(1.5 * cs)), 42); n3 = vnoise(N, N, int(6 * cs), 43)
    def rect(r): x0, y0, x1, y1 = r; return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    def uvr(r): x0, y0, x1, y1 = r; return (xx - x0) / (x1 - x0), (yy - y0) / (y1 - y0)
    m = rect(R_DARK); col[m] = leather(0.15 + 0.1 * n1[m]); spec[m] = 0.05
    # scalp: skin, an orange stubble crest; u = longitude 0 front .. 1 back (mirrored), v = 0 top .. 1 lower edge
    m = rect(R_SCALP); u, v = uvr(R_SCALP)
    la = v * math.radians(SKULL_LMAX); lo = u * math.pi
    sx = np.sin(la) * np.sin(lo) * SR[0]; sy = np.cos(la) * SR[1]
    det_, osh_ = ogre_skin(N // 2); det_ = det_.repeat(2, 0).repeat(2, 1); osh_ = osh_.repeat(2, 0).repeat(2, 1)   # the body's skin grain
    L = 0.58 + 0.16 * np.clip(sy / SR[1], -1, 1) + 0.05 * (n1 - 0.5) + 0.045 * det_ - 0.18 * np.clip((v - 0.75) / 0.25, 0, 1)
    c = skin(L); stub = (np.abs(sx) < 2.8) & (v < 0.85); sg = (n2 > 0.55) & stub
    c[stub] = c[stub] * 0.75 + ginger(0.55 + 0 * L[stub]) * 0.25; c[sg] = ginger(0.45 + 0.3 * n2[sg])
    side = (np.abs(sx) > 6.5) & (v > 0.35) & (n2 > 0.7); c[side] = c[side] * 0.85
    col[m] = c[m]; spec[m] = 0.05 + 0.5 * osh_[m]
    # mohawk: strands, dark roots, bright tips; u = along the crest, v = 0 tip .. 1 root
    m = rect(R_MOH); u, v = uvr(R_MOH)
    strand = vnoise(N, N, 1, 44); st = np.asarray(Image.fromarray((strand * 255).astype(np.uint8)).resize((N, N)).filter(ImageFilter.GaussianBlur(0))).astype(float) / 255
    sx_ = (np.sin(u * 900.0 + 3 * n3) * 0.5 + 0.5)
    L = 0.28 + 0.62 * np.clip(1 - v, 0, 1) ** 0.8 + 0.12 * (sx_ - 0.5) + 0.10 * (n2 - 0.5)
    col[m] = ginger(L[m]); spec[m] = 0.15
    # armband: twisted gold rope
    m = rect(R_RING); u, v = uvr(R_RING)
    tw = np.sin(2 * math.pi * (u * 22 + v * 1.6)); L = 0.55 + 0.30 * tw + 0.08 * (n2 - 0.5) - 0.25 * ((v < 0.08) | (v > 0.92))
    col[m] = gold(L[m]); spec[m] = 0.95
    # bracers: rims, an engraved rune band, a green gem
    m = rect(R_BRACER); u, v = uvr(R_BRACER)
    L = 0.60 + 0.12 * np.sin(u * 2 * math.pi) + 0.05 * (n2 - 0.5)
    rim = (v < 0.14) | (v > 0.86); L = np.where(rim, 0.80 - 0.25 * (np.abs(v - 0.5) > 0.47), L)
    cu = (u * 16) % 1.0; band = (v > 0.28) & (v < 0.72)
    runes = band & (((np.abs(cu - 0.5) < 0.06) | (np.abs((cu - 0.5) - (v - 0.5) * 0.9) < 0.05) | ((np.abs(v - 0.40) < 0.03) & (cu > 0.3) & (cu < 0.7))))
    L = np.where(band & ~runes, L - 0.12, L)
    c = gold(L); c[runes] = (0.12, 0.07, 0.02)
    for gu in (0.25, 0.75):
        gm = (np.abs((u - gu) * 4.0) + np.abs(v - 0.5) * 1.6 < 0.22); c[gm] = lerp((0.02, 0.25, 0.08), (0.45, 0.95, 0.55), 1 - (np.abs((u[gm] - gu) * 4.0) + np.abs(v[gm] - 0.5) * 1.6) / 0.22)
    col[m] = c[m]; spec[m] = 0.95
    # greaves: rims and gold filigree swirls on a darker gold
    m = rect(R_GREAVE); u, v = uvr(R_GREAVE)
    gu_ = (u * 6) % 1.0; gv = (v * 4) % 1.0
    fil = tattoo(gu_ * 12, gv * 12, 6, 6, 5.5) | (np.abs(gu_ - 0.5) < 0.02)
    L = 0.48 + 0.08 * np.sin(u * 2 * math.pi) + 0.05 * (n2 - 0.5); L = np.where(fil, 0.85, L)
    rim = (v < 0.06) | (v > 0.94); L = np.where(rim, 0.82, L)
    col[m] = gold(L[m]); spec[m] = 0.95
    # bare legs
    m = rect(R_LEG); u, v = uvr(R_LEG)
    L = 0.62 - 0.18 * u + 0.05 * (n1 - 0.5) - 0.08 * np.clip((v - 0.85) / 0.15, 0, 1) + 0.045 * det_
    c = skin(L); hr = n2 > 0.82; c[hr] *= 0.85
    col[m] = c[m]; spec[m] = 0.05 + 0.5 * osh_[m]
    col, spec = G.fine_detail(col, spec, N, cs)
    img = Image.fromarray((col.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    sp = Image.fromarray((spec.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    return np.asarray(img).astype(float) / 255, np.asarray(sp).astype(float) / 255
ITEM_VARIANT = 0x4C00 + 31 * 16 + 4   # eq.c: LK_MARK + DW_KEY * 16 + look 4 -> ItemImage A_HL_DAR19956.dds
REWORK = os.environ.get('SLAYER_REWORK', '1') != '0'   # Test 60: the reworked Slayer (scripts/tools/slayer2/rework.py); 0 = Test 59's
def generate(data1, outdir):
    mesh, info = build(data1)
    bt, bs = body_texture(info['pk'], info['body_new'], info['W'])
    at, as_ = armour_texture()
    ht = hs = None
    if REWORK:
        sys.path.insert(0, os.path.join(HERE, 'slayer2')); import rework
        mesh, (bt, bs, at, as_, ht, hs), st = rework.rework(mesh, info, bt, bs, at, as_, NAME); info.update(st)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, NAME + '.SMFX'), 'wb').write(smfw.write(mesh))
    save_dds(bt, os.path.join(outdir, NAME + '_BODY.dds')); save_dds(bs, os.path.join(outdir, NAME + '_SPEC.dds'))
    save_dds(at, os.path.join(outdir, NAME + '_ARM.dds')); save_dds(as_, os.path.join(outdir, NAME + '_ARMSPEC.dds'))
    if ht is not None:
        import dxt1a                                  # the hair cards' see-through edges: 1-bit alpha in every mip
        save_dds(ht[..., :3], os.path.join(outdir, NAME + '_HEAD.dds')); dxt1a.patch(os.path.join(outdir, NAME + '_HEAD.dds'), ht)
        save_dds(hs, os.path.join(outdir, NAME + '_HEADSPEC.dds'))
    G.NAME_ = NAME
    item_picture(mesh, bt, bs, at, as_, os.path.join(outdir, '..', '..', 'itemimage', 'A_HL_DAR%02d.dds' % ITEM_VARIANT), ht, hs)
    portrait(mesh, bt, bs, at, as_, os.path.join(outdir, '..', '..', 'portrait', 'UV_HU_HERO_DWARF_4_Prt.dds'), ht=ht, hs=hs)
    return mesh, info
def _objs(mesh, bt, bs, at, as_, ht=None, hs=None):
    tex = {1: (bt, bs), 2: (at, as_)}   # (object 0, the loincloth, is below these pictures)
    if ht is not None: tex[3] = (ht, hs)
    def rgba(t): return (t if t.shape[2] == 4 else np.dstack([t, np.ones(t.shape[:2])])).astype(np.float32)
    return [dict(verts=o['vb'][:, :3].astype(float), nrm=o['vb'][:, 3:6].astype(float), uvs=o['vb'][:, 6:8], tris=smfw.tris(o),
                 tex=rgba(tex[i][0]), spec=tex[i][1].astype(np.float32))
            for i, o in enumerate(mesh['objs']) if i in tex]
def item_picture(mesh, bt, bs, at, as_, path, ht=None, hs=None):
    """Barracks item picture: the look front-on, upper body, on black, 128 x 128 DXT1 (smooth shading, as the previews)"""
    import render_s as RS
    from PIL import ImageEnhance
    fr = (np.array([0.0, 136.0, 6.0]), 46) if ht is not None else (np.array([0.0, 132.0, 6.0]), 40)   # (the rework: the mohawk too)
    im = RS.render(_objs(mesh, bt, bs, at, as_, ht, hs), 512, 512, 172, 5, fr, bg=(0, 0, 0)).resize((128, 128), Image.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(1.3); os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path, pixel_format='DXT1')
def portrait(mesh, bt, bs, at, as_, path, frame=None, ht=None, hs=None):
    """the hero / troop portrait UV_HU_HERO_DWARF_<look>_Prt (the game has UV_HU_HERO_DWARF_0-3_Prt only; a missing file would leave
    the portrait empty). USER 2026-12-16 14:22: the game's portraits are 2D paintings -> a bust lit from the front left, painted
    (tools/looks/paint_prt.py), 100 x 100 at the top left of a 128 x 128 texture = the portrait rectangle of the dwarf's look 3
    (UnitUVInfo row 114: 100 x 100, centre 50,58; eq.c bfb_uv), the outline in alpha (DXT5 - ImageMagick writes no DXT3; the
    game's are DXT3, D3DX loads both)"""
    import render_s as RS, paint_prt
    objs = _objs(mesh, bt, bs, at, as_, ht, hs); f = frame or ((np.array([0.0, 140.0, 8.0]), 30.0) if ht is not None else (np.array([2.0, 136.0, 8.0]), 27.0))
    L0 = RS.L_DIR; RS.L_DIR = np.array([0.2, 0.65, 0.85]) / np.linalg.norm([0.2, 0.65, 0.85])   # key light from the front left
    try: ra = np.asarray(RS.render(objs, 512, 512, 160, 6, f, ss=3, alpha=True, amb=0.55, dif=0.8, spk=0.45))
    finally: RS.L_DIR = L0
    c = np.zeros((128, 128, 4), np.uint8); c[:100, :100] = paint_prt.painted(ra, 100)
    im = Image.fromarray(c, 'RGBA')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import tempfile, subprocess   # no mips, as the game's portraits; ImageMagick's blocks (Pillow's left colour specks at the edges)
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t: im.save(t.name)
    subprocess.run(['convert', t.name, '-define', 'dds:compression=dxt5', '-define', 'dds:cluster-fit=true', '-define', 'dds:mipmaps=0', path],
                   check=True, env=dict(os.environ, MAGICK_THREAD_LIMIT='1'))
    os.remove(t.name)

if __name__ == '__main__':
    mesh, info = generate(sys.argv[1], sys.argv[2])
    print({k: v for k, v in info.items() if k in ('hood', 'arm_v')})
