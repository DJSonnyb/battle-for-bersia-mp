"""Test 60, the Slayer rework (USER 2026-12-18 08:13 - 13:00, reviewed on Blender renders step by step):
  08:13  "The slayer look itself i think it needs reworking ... its skin and proportions look odd and very clay like"
  10:47  "redo the slayers head ... features, dimensions and hair" (the reference: the 2026-12-16 "Dwarf Slayer" picture)
  10:5x  skin "Pale like the reference"; details: ear piercings, gold beads on the beard braids, head / chest tattoos (no nose chain)
  11:00  the orc infantry body graft "looks weird" -> the dwarf body;  11:1x "New bare torso";  11:2x skin "a bit too pale" -> tanned,
         "more detailing ... muscle lines"; the back profile, the neck "swallowed by a circular hole" (11:46: as the orc infantry, the
         neck goes into the shoulders), the shoulders' tops, "a sharp point" / "still jutting out" at the back of the shoulder;
  12:20  "Pretty much perfect" - the loincloth's back flaps over the skirt; 12:22 the hands "more detail ... fingers"; 12:40 keep the
         quality ("dont lower the quality of the slayer if you don't have too"); 13:00 "go for it".

rework(mesh, info, bt, bs, at, as_) takes dwarf_slayer_gen.build()'s mesh (loincloth, body, armour) and its textures and returns the
new mesh (loincloth, body, armour, HEAD) and textures (+ the HEAD atlas, 2048, 1-bit alpha for the hair):
  body     the old head (face, beard, hood: head / neck / beard bones) and the vest's torso triangles off; the skirt's centre-back
           tab off (under the back flap); the upper arms' shoulder ends reshaped onto a rounded deltoid round the arm bone and
           subdivided once; the fists subdivided twice with finger grooves, knuckles and joints in the shape (dwarf_hands' island
           layout); skin repainted (dskin: shading from the form, pores, freckles, forearm hair, tattoos; handskin)
  armour   the old scalp dome and mohawk fin (Bip01 Head) off; the legs' skin repainted (dskin)
  loincloth the back flaps hung over the skirt (back_flaps_over_skirt3) and overlapping at the centre (back_flaps_overlap)
  HEAD     NEW object, material <NAME>_HEAD: the head (headgen: skull, brow, nose, eyes, pierced ears - its lower edge tilted from
           the chin to the skull base), the bare torso (torsogen: the vest's outline smoothed + sculpted muscles; its top climbs to
           the head's edge - one surface), the hair (hairgen: mohawk, brows, moustache, beard locks, braids with gold beads, back
           braid, ear rings); atlas: headtex (skin, ears, eyes) + hairgen (strands, braid, gold, silver) + torsotex (torso skin)
"""
import sys, os, math
_H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np
from collections import Counter
import smfw
import headgen, hairgen, headtex, torsogen, torsotex, dskin, handskin
from s2common import dom, GROUPS
import dwarf_hands as DHN
import dwarf_worn_gen as WG

OLD_HEAD = ['Bip01 Head', 'Bip01 Neck', 'BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04', 'BoxBone05', 'Bip01 Ponytail1',
            'Bip01 Ponytail2', 'Bip01 Ponytail21']
TORSOB = ['Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Neck', 'Bip01 L Clavicle', 'Bip01 R Clavicle']
ARMSB = ['Bip01 L UpperArm', 'Bip01 R UpperArm', 'Bip01 L Forearm', 'Bip01 R Forearm', 'Bip01 L Hand', 'Bip01 R Hand']
MAXW = 3                                    # bone influences per vertex at most (the game's: 1 mostly, C_EU_FW 2, C_ENCA_BIG 3 - none 4)

def with_tris(o, keep):
    T = smfw.tris(o); return dict(o, idx=T[keep].astype(np.uint16).ravel(), prim=0)
def flatten_hood(o, y0=126.0, k=0.45):
    """the vest's hood at the back of the neck pressed into the upper back (only shapes the outline the new torso is measured on)"""
    o = dict(o); vb = o['vb'].copy(); v = vb[:, :3].astype(float)
    w = np.clip((16 - np.abs(v[:, 0])) / 6, 0, 1) * np.clip((-1.0 - v[:, 2]) / 5, 0, 1) * (v[:, 1] > y0)
    v[:, 1] -= w * (1 - k) * (v[:, 1] - y0); vb[:, :3] = v; o['vb'] = vb; return o

# ------------------------------------------------------------------ the loincloth's back flaps (USER 12:20 / 12:27 / 12:42)
def back_flaps_over_skirt(team, body, gap=2.2):
    """every back-flap vertex gap outside the back of the skirt straight in front of it (a ray along z, the widest of x +- 2.5); a
    column never goes back in further down (cloth falls over the bulge); below the hem it hangs straight down; between each pair of
    rows the skirt is checked at 14 heights and the rows pushed out just enough"""
    v = body['vb'][:, :3].astype(float); T = smfw.tris(body)
    TRI = v[T].copy(); TRI = TRI[(TRI[:, :, 1].mean(1) < 88.5) & (TRI[:, :, 2].mean(1) < 0)]; TRI[..., 2] *= -1
    def zback(x, y):
        zs = [-WG.front_z(TRI, np.array([x + dx]), np.array([y]))[0] for dx in (-2.5, -1.25, 0.0, 1.25, 2.5)]
        zs = [z for z in zs if not np.isnan(z)]
        return min(zs) if zs else None
    o = dict(team); vb = o['vb'].copy(); tv = vb[:, :3].astype(float)
    back = np.where(tv[:, 2] < -3)[0]
    rows = sorted({round(float(tv[i, 1]), 1) for i in back}, reverse=True)
    colx = {}
    for r in rows:                              # columns by their order across each row (the flap narrows downwards)
        xs = sorted({round(float(tv[i, 0]), 1) for i in back if round(float(tv[i, 1]), 1) == r})
        for j, x in enumerate(xs): colx[(r, x)] = j
    ncol = max(colx.values()) + 1
    key = lambda i: (colx[(round(float(tv[i, 1]), 1), round(float(tv[i, 0]), 1))], round(float(tv[i, 1]), 1))
    X = {key(i): float(tv[i, 0]) for i in back}; Z = {}
    for c in range(ncol):
        last = None
        for r in rows:
            if (c, r) not in X: continue
            zb = zback(X[(c, r)], r); cur = min(tv[i, 2] for i in back if key(i) == (c, r))
            z = min(zb - gap, cur) if zb is not None else (last - 0.2 if last is not None else cur)
            if last is not None: z = min(z, last)
            Z[(c, r)] = z; last = z
    for c in range(ncol):
        rr = [r for r in rows if (c, r) in Z]
        for r0, r1 in zip(rr[:-1], rr[1:]):
            push = 0.0
            for t in np.linspace(0.05, 0.95, 14):
                y = r0 + (r1 - r0) * t; x = X[(c, r0)] + (X[(c, r1)] - X[(c, r0)]) * t; zb = zback(x, y)
                if zb is None: continue
                push = max(push, Z[(c, r0)] + (Z[(c, r1)] - Z[(c, r0)]) * t - (zb - gap))
            if push > 0: Z[(c, r0)] -= push; Z[(c, r1)] -= push
        last = None
        for r in rr:
            if last is not None: Z[(c, r)] = min(Z[(c, r)], last)
            last = Z[(c, r)]
    grp = {}
    for i in back: grp.setdefault(key(i), []).append(i)
    for k, ids in grp.items():
        top = min(tv[i, 2] for i in ids)                     # the outward face; the inner (back-face) copy keeps its offset
        for i in ids: tv[i, 2] = Z[k] + (tv[i, 2] - top)
    vb[:, :3] = tv; o['vb'] = vb.astype(np.float32); return o
def back_flaps_overlap(team, cross=1.8, dz=0.35):
    """the halves ride different thighs and part at the centre when the legs move: the inner columns cross over the middle; the right
    half dz further out (no flicker)"""
    o = dict(team); vb = o['vb'].copy(); tv = vb[:, :3].astype(float); back = tv[:, 2] < -3
    inner = back & (np.abs(tv[:, 0]) < 1.0); right = back & (vb[:, 0] > 0)
    tv[inner, 0] = -np.sign(tv[inner, 0]) * cross; tv[right, 2] -= dz
    vb[:, :3] = tv; o['vb'] = vb.astype(np.float32); return o

# ------------------------------------------------------------------ meshes
def _mesh_obj(m, like, name, mat):
    """a headgen.Mesh -> an SMFX object (as dwarf_slayer_gen's armour object), weights <= MAXW per vertex"""
    names = sorted({b for w in m.W for b, _ in w}); bi = {b: i for i, b in enumerate(names)}; recs = []
    for k, w in enumerate(m.W):
        w = sorted(w, key=lambda x: -x[1])[:MAXW]; s = sum(x for _, x in w)
        for b, x in w: recs.append((k, bi[b], x / s))
    P = np.array(m.P, np.float32); N = np.array(m.N, np.float32); UV = np.array(m.UV, np.float32)
    assert len(P) < 65536, len(P)
    return dict(flags=like['flags'], nuv=1, prim=0, pad6=b'\0' * 6, parent='Scene Root', name=name, hm=1, mat=mat,
                vb=np.c_[P, N, UV].astype(np.float32), idx=np.array(m.T, np.uint16).ravel(), bones=names, w=np.array(recs, smfw.WD))
def append(m, m2):
    n0 = len(m.P); m.P += m2.P; m.N += m2.N; m.UV += m2.UV; m.W += m2.W; m.T += [(a + n0, b + n0, c + n0) for a, b, c in m2.T]
def torso_mesh(G, W):
    m = headgen.Mesh(); R_, C_ = G.shape[:2]
    gi = np.gradient(G, axis=0); gj = np.gradient(G, axis=1); N = np.cross(gj, gi)
    cax = np.stack([np.zeros(R_ * C_), G[..., 1].ravel(), np.full(R_ * C_, torsogen.CZ)], 1).reshape(G.shape)
    N *= np.sign(np.einsum('ijk,ijk->ij', N, G - cax))[..., None] + 1e-9
    idx = np.zeros((R_, C_), int); x0, y0, x1, y1 = torsogen.R_TORSO
    for i in range(R_):
        for j in range(C_):
            w = torsogen.weights_top(G[i, j], W, 1 - i / torsogen.N_UP) if i < torsogen.N_UP else torsogen.weights(G[i, j], W)
            idx[i, j] = m.v(G[i, j], N[i, j], ((x0 + (x1 - x0) * j / (C_ - 1)) / 2048, (y0 + (y1 - y0) * i / (R_ - 1)) / 2048), w)
    for i in range(R_ - 1):
        for j in range(C_ - 1):
            a, b, c, d = idx[i, j], idx[i, j + 1], idx[i + 1, j], idx[i + 1, j + 1]; out = G[i, j] - cax[i, j]
            m.tri(a, c, b, out); m.tri(b, c, d, out)
    return m
def shoulder_caps(body, W, bn):
    """the vest's shoulder flaps on the upper-arm mesh: the arm's shoulder end reshaped onto a rounded deltoid round the arm bone,
    tucked under the torso's dome (up / back) - USER 12:01 'the top of the shoulders are borked'"""
    vb = body['vb'].copy(); vv = vb[:, :3].astype(float)
    for sd in 'LR':
        A_ = W['Bip01 %s UpperArm' % sd][3, :3]; B_ = W['Bip01 %s Forearm' % sd][3, :3]; ab = B_ - A_; Lb = np.linalg.norm(ab); ax = ab / Lb
        for i in np.where(bn == 'Bip01 %s UpperArm' % sd)[0]:
            p_ = vv[i]; s_ = (p_ - A_) @ ax / Lb; c_ = A_ + ax * Lb * np.clip(s_, -0.3, 1); d_ = p_ - c_; r_ = np.linalg.norm(d_)
            if r_ < 1e-6: continue
            w_ = float(np.clip((0.55 - s_) / 0.25, 0, 1))
            rt = 8.8 - 2.6 * np.clip(s_, 0, 1) + 1.0 * max(0.0, (d_ / r_) @ np.array([0, 0, 1.0])) * np.exp(-((s_ - 0.45) / 0.2) ** 2)
            if s_ < 0: rt = rt * np.sqrt(max(0.0, 1 - (s_ / 0.3) ** 2))
            dn = d_ / r_; rt *= 1 - 0.55 * max(0.0, dn[1]) * (1 - np.clip(s_, 0, 1)) - 0.35 * max(0.0, -dn[2]) * (1 - np.clip(s_ / 0.5, 0, 1))
            vv[i] = p_ * (1 - w_) + (c_ + d_ / r_ * rt) * w_
    vb[:, :3] = vv; return dict(body, vb=vb)
def finger_detail(body):
    """finger grooves, knuckles and joints in the shape (the painted lines' places on the hand island); every copy of a position
    (texture seams) moves the same - no cracks"""
    vb = body['vb'].copy(); bnh = dom(body); uvh = vb[:, 6:8]
    cxh = uvh[:, 0] * 1024 - DHN.OX; cyh = uvh[:, 1] * 1024 - DHN.OY
    dz = np.zeros(len(vb))
    for gx in (117, 142, 165): dz -= 0.55 * np.exp(-((cxh - gx) / 2.6) ** 2) * ((cyh > 113) & (cyh < 186))
    for kx in (101, 129.5, 153.5, 185): dz += 0.45 * np.exp(-(((cxh - kx) / 7.0) ** 2 + ((cyh - 107) / 5.0) ** 2))
    for yc in (136, 158): dz -= 0.18 * np.exp(-((cyh - yc) / 1.6) ** 2) * ((cxh > 85) & (cxh < 205))
    dz *= np.array([b.endswith('Hand') for b in bnh])
    key = {}; pid = np.array([key.setdefault(tuple(q), len(key)) for q in np.round(vb[:, :3], 3)])
    dz = (np.bincount(pid, weights=dz) / np.bincount(pid))[pid]
    nrm = vb[:, 3:6] / (np.linalg.norm(vb[:, 3:6], axis=1, keepdims=True) + 1e-9)
    vb[:, :3] += nrm * dz[:, None]
    # the hands' texture seams (a crease line on the back of the left hand): every copy of a position gets the copies' mean normal
    hv_ = np.array([b.endswith('Hand') for b in bnh])
    acc = np.zeros((len(key), 3)); np.add.at(acc, pid[hv_], nrm[hv_])
    nm = acc[pid] / (np.linalg.norm(acc[pid], axis=1, keepdims=True) + 1e-9)
    vb[hv_, 3:6] = nm[hv_]
    return dict(body, vb=vb)

def rework(mesh, info, bt, bs, at, as_, name):
    W = info['W']
    team, body, arm = mesh['objs']
    # the old head off the body, the old scalp / mohawk off the armour
    body = flatten_hood(with_tris(body, ~np.isin(dom(body), OLD_HEAD)[smfw.tris(body)].any(1)))
    arm = with_tris(arm, ~np.isin(dom(arm), ['Bip01 Head', 'Bip01 Neck'])[smfw.tris(arm)].any(1))
    team = back_flaps_overlap(back_flaps_over_skirt(team, body))
    # the vest's torso off (its outline kept for the new torso), the skirt's centre-back tab off
    bn = dom(body); T = smfw.tris(body); v = body['vb'][:, :3].astype(float); cen = v[T].mean(1)
    drop = np.isin(bn[T], TORSOB).any(1) & ~np.isin(bn[T], ARMSB).all(1)
    drop |= (bn[T[:, 0]] == 'Bip01 Pelvis') & (cen[:, 1] > 88.5)
    drop |= (np.abs(cen[:, 0]) < 7) & (cen[:, 1] < 80) & (cen[:, 1] > 64) & (cen[:, 2] < -15) & (bn[T[:, 0]] == 'Bip01 Pelvis')
    A = v[T[drop]]; rng = np.random.default_rng(0); k = 40
    r1 = rng.random((len(A), k)); r2 = rng.random((len(A), k)); s = np.sqrt(r1)
    Pold = ((1 - s)[..., None] * A[:, None, 0] + (s * (1 - r2))[..., None] * A[:, None, 1] + (s * r2)[..., None] * A[:, None, 2]).reshape(-1, 3)
    body = with_tris(body, ~drop)
    body = shoulder_caps(body, W, bn)
    body = DHN.subdivide_hands(body, smfw, 1, pred=lambda b: b.endswith('UpperArm'))
    body = finger_detail(DHN.subdivide_hands(body, smfw, 2))
    # head, torso (its top on the head's edge), hair
    hm, hinfo = headgen.build(None)
    ys, ts, G = torsogen.build(Pold, headgen.LAST_RING)
    tm = torso_mesh(G, W)
    TRI = np.concatenate([np.array(tm.P)[np.array(tm.T)], team['vb'][:, :3].astype(float)[smfw.tris(team)]]); Zs = WG.surface(TRI)
    hairgen.build(hm, hinfo['piercings'], lambda x, y: WG.zat(Zs, x, y))
    append(hm, tm)
    head = _mesh_obj(hm, arm, name + '_head', smfw.mat_set(body['mat'], name=name + '_HEAD', tex={0: name + '_HEAD.bmp', 1: name + '_HEADSPEC.bmp'}))
    # textures: the arms / hands' and legs' skin, the HEAD atlas
    bt2, _ = dskin.paint(body, bt.copy(), set(ARMSB))
    bt2 = handskin.paint(bt2, DHN.uv_mask([(body, smfw)], bt2.shape[0]))
    bs2 = bs.copy(); ch = np.abs(bt2 - bt).sum(-1) > 1e-6; bs2[ch] = 0.12
    legb = {b for g in ('Lth', 'Rth', 'Lc', 'Rc', 'Lf', 'Rf') for b in GROUPS[g]} | {'Bip01 Pelvis'}
    res = at.shape[0]; kk = res / 2048
    at2, _ = dskin.paint(arm, at.copy(), legb, region_px=tuple(int(x * kk) for x in (1344, 0, 2048, 1024)))
    as2 = as_.copy(); ch = np.abs(at2 - at).sum(-1) > 1e-6; as2[ch] = 0.12
    HA = hairgen.paint(headtex.atlas()); TA = torsotex.paint(np.zeros((2048, 2048, 4)), G); HA[1024:] = TA[1024:]
    hs = np.full(HA.shape[:2], 0.12)
    for R, sv in ((hairgen.R_MOH, 0.18), (hairgen.R_BRD, 0.18), (hairgen.R_BRAID, 0.2), (hairgen.R_GOLD, 0.75), (hairgen.R_SILV, 0.8), (headgen.EYE, 0.6)):
        x0, y0, x1, y1 = R; hs[y0:y1, x0:x1] = sv
    out = dict(mesh, objs=[team, body, arm, head])
    allp = np.concatenate([o['vb'][:, :3] for o in out['objs']])
    out['bbox'] = np.r_[np.minimum(mesh['bbox'][:3], allp.min(0)), np.maximum(mesh['bbox'][3:], allp.max(0))].astype(np.float32)
    stats = dict(head_v=len(head['vb']), head_t=len(head['idx']) // 3, body_v=len(body['vb']), arm_v=len(arm['vb']))
    return out, (bt2, bs2, at2, as2, HA, hs), stats
