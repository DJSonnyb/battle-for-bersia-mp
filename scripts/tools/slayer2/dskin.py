"""the Slayer's dwarf body as bare skin: torso smoothed (the vest's pockets / straps / hood folds), skin painted from its own form
(cavity: hollows darker, rounded forms lighter), ogre grain, mottling, tattoos"""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np
from s2common import dom, GROUPS, G_OF
import skintex, smfw
from scipy import ndimage
TORSO = ['Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Neck', 'Bip01 L Clavicle', 'Bip01 R Clavicle']
def weld(v):
    P = np.round(v, 3); key = {}; pid = np.array([key.setdefault(tuple(p), len(key)) for p in P]); return pid, len(key)
def smooth_torso(o, it=8, lam=0.5, ymin=88.0):
    o = dict(o); vb = o['vb'].copy(); v = vb[:, :3].astype(float); T = smfw.tris(o); bn = dom(o)
    pid, n = weld(v); PP = np.zeros((n, 3))
    for i in range(len(v)): PP[pid[i]] = v[i]
    nb = [set() for _ in range(n)]
    for t in T:
        a, b, c = pid[t]; nb[a] |= {b, c}; nb[b] |= {a, c}; nb[c] |= {a, b}
    mov = np.zeros(n, bool)
    for i in range(len(v)):
        if bn[i] in TORSO and v[i, 1] > ymin: mov[pid[i]] = True
    # verts on an open edge stay (the neck / arm holes)
    from collections import Counter
    E = Counter(tuple(sorted((pid[t[a]], pid[t[b]]))) for t in T for a, b in ((0, 1), (1, 2), (2, 0)))
    for e, c in E.items():
        if c == 1: mov[e[0]] = mov[e[1]] = False
    for _ in range(it):
        Q = PP.copy()
        for p in np.where(mov)[0]:
            if nb[p]: Q[p] = PP[p] + lam * (np.mean([PP[q] for q in nb[p]], 0) - PP[p])
        PP = Q
    for i in range(len(v)): v[i] = PP[pid[i]]
    vb[:, :3] = v; o['vb'] = vb
    return o
def vertex_cavity(o):
    v = o['vb'][:, :3].astype(float); T = smfw.tris(o); pid, n = weld(v); PP = np.zeros((n, 3)); NN = np.zeros((n, 3))
    for i in range(len(v)): PP[pid[i]] = v[i]
    for t in T:
        p = PP[pid[t]]; fn = np.cross(p[1] - p[0], p[2] - p[0])
        for k in pid[t]: NN[k] += fn
    vn = o['vb'][:, 3:6].astype(float); 
    nb = [set() for _ in range(n)]
    for t in T:
        a, b, c = pid[t]; nb[a] |= {b, c}; nb[b] |= {a, c}; nb[c] |= {a, b}
    cav = np.zeros(n)
    for p in range(n):
        if not nb[p]: continue
        nr = NN[p] / (np.linalg.norm(NN[p]) + 1e-9)
        ref = np.mean([PP[q] for q in nb[p]], 0); cav[p] = (PP[p] - ref) @ nr          # > 0 convex, < 0 hollow
    # smooth a little over the surface
    for _ in range(2): cav = np.array([0.5 * cav[p] + 0.5 * np.mean([cav[q] for q in nb[p]]) if nb[p] else cav[p] for p in range(n)])
    # orient by the outward vertex normals
    return cav[pid] * np.sign(np.einsum('ij,ij->i', NN[pid], vn) + 1e-9)
def paint(o, tex, replace_bones, region_px=None, pelvis_above=None, seed=6, gain=2.2):
    H_, W_ = tex.shape[:2]; v = o['vb'][:, :3].astype(float); uv = o['vb'][:, 6:8].astype(float); T = smfw.tris(o); bn = dom(o)
    cav = vertex_cavity(o); cav = np.clip(cav / (np.percentile(np.abs(cav), 95) + 1e-9), -1, 1)
    out = tex.copy(); rng = np.random.default_rng(seed)
    import dwarf_slayer_gen as S
    det, _ = S.ogre_skin(max(H_, W_)); det = ndimage.gaussian_filter(det, 1.0)[:H_, :W_]
    mot = ndimage.gaussian_filter(rng.random((H_, W_)), 14); mot = (mot - mot.mean()) / (mot.std() + 1e-9)
    TX, LL, PP, BB = [], [], [], []
    for t in T:
        b0 = bn[t[0]]
        if b0 not in replace_bones and not (pelvis_above is not None and b0 == 'Bip01 Pelvis' and v[t][:, 1].min() > pelvis_above): continue
        q = uv[t] * np.array([W_, H_]); x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
        x0, y0 = max(x0 - 1, 0), max(y0 - 1, 0); x1, y1 = min(x1 + 1, W_ - 1), min(y1 + 1, H_ - 1)
        if region_px is not None:
            rx0, ry0, rx1, ry1 = region_px; x0, y0, x1, y1 = max(x0, rx0), max(y0, ry0), min(x1, rx1 - 1), min(y1, ry1 - 1)
        if x1 < x0 or y1 < y0: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; pts = np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]
        a, b_, c = q; M = np.array([b_ - a, c - a]).T
        if abs(np.linalg.det(M)) < 1e-9: continue
        l = np.linalg.solve(M, (pts - a).T).T; w1, w2 = l[:, 0], l[:, 1]; w0 = 1 - w1 - w2
        ins = (w0 > -0.03) & (w1 > -0.03) & (w2 > -0.03)
        if not ins.any(): continue
        P = w0[ins, None] * v[t[0]] + w1[ins, None] * v[t[1]] + w2[ins, None] * v[t[2]]
        cv = w0[ins] * cav[t[0]] + w1[ins] * cav[t[1]] + w2[ins] * cav[t[2]]
        TX.append(pts[ins].astype(int)); LL.append(cv); PP.append(P); BB.append(np.full(int(ins.sum()), b0, dtype=object))
    if not TX: return out, 0
    TX = np.concatenate(TX); cv = np.concatenate(LL); PP = np.concatenate(PP)
    x, y = TX[:, 0], TX[:, 1]
    L = 0.58 + 0.18 * np.tanh(gain * cv) + 0.035 * mot[y, x]
    col = skintex.pale(np.clip(L, 0, 1))
    import skindetail as SD
    pores = ndimage.gaussian_filter(rng.random((H_, W_)), 0.7); pores = (pores - pores.mean()) / (pores.std() + 1e-9)
    grain = 0.6 * det[y, x] + 0.5 * pores[y, x]
    bnt = np.concatenate(BB)
    hz = np.isin(bnt, ['Bip01 L Forearm', 'Bip01 R Forearm']) * 0.8 + np.isin(bnt, ['Bip01 L UpperArm', 'Bip01 R UpperArm', 'Bip01 L Calf', 'Bip01 R Calf', 'Bip01 L Thigh', 'Bip01 R Thigh']) * 0.35
    col = SD.finish(col, PP, None, grain, hair_zone=hz)
    out[y, x] = col
    return out, len(TX)
