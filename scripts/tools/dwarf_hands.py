#!/usr/bin/env python3
"""Test 60 (USER 2026-12-18 ~10:10: "are you able to tidy up the hands now? So they aren't so blocky/clay looking?"; on the before /
after: "Worn + Battle Harness"): the dwarf's gauntleted fists for the Battle Harness (C_HL_DH0, look 3) and the Worn Battle Harness
(C_HL_DH3, look 6) only - the Thane, the Slayer and the game's own dwarves keep theirs.

  subdivide_hands(body, smfw)   one Loop subdivision of the hand triangles (dominant bone Bip01 L / R Hand, ~70 vertices a fist):
                                rounder fists, smooth normals; the wrist edge is held and the arm triangles along it are split at the
                                same points (no cracks, no T-junctions); UVs per corner, weights averaged. The fist holes get
                                ~0.5 more room around the weapon hafts (Loop pulls the ring's inside outward), so no new clipping.
  paint(col, spec, mask)        the hands' shared UV island repainted as jointed steel: three lames over the back of the hand, a
                                knuckle ridge with the 4 old studs as rivets, four fingers (the old finger gaps) of two lames + tip,
                                the thumb's lames, brushed grain; plate edges shadowed / highlighted; the palm keeps the look's own
                                dark glove; the steel tint is the look's own (median of the island). Only texels under hand triangles
                                (uv_mask) change.
"""
import numpy as np, math
def dom_bones(o):
    n = len(o['vb']); d = np.zeros(n, int); wm = np.zeros(n)
    for a, b, w in o['w']:
        if w > wm[a]: wm[a] = w; d[a] = b
    return np.array(o['bones'])[d]
def subdivide_hands(o, smfw, it=1, pred=None):
    """pred(bone name) -> True for the triangles to subdivide (default: the hands)"""
    for _ in range(it): o = _once(o, smfw, pred)
    return o
def _once(o, smfw, pred=None):
    vb = o['vb'].astype(np.float64).copy(); T = smfw.tris(o); bn = dom_bones(o)
    hand = np.array([(pred(b) if pred else b.endswith('Hand')) for b in bn]); HT = hand[T].all(1)
    P = vb[:, :3]
    # weld by position
    key = {}; pid = np.zeros(len(vb), int)
    for i, p in enumerate(np.round(P, 4)):
        pid[i] = key.setdefault(tuple(p), len(key))
    NP = len(key); PP = np.zeros((NP, 3))
    for i in range(len(vb)): PP[pid[i]] = P[i]
    # weights per vertex
    W = {}
    for a, b, w in o['w']: W.setdefault(int(a), {})[int(b)] = W.get(int(a), {}).get(int(b), 0) + float(w)
    # edges of hand triangles (position topology)
    from collections import defaultdict
    E = defaultdict(list)                                   # (pa, pb) -> [(tri index, opposite position)]
    for ti in np.where(HT)[0]:
        t = T[ti]; q = pid[t]
        for k in range(3):
            a, b, c = q[k], q[(k + 1) % 3], q[(k + 2) % 3]; E[(min(a, b), max(a, b))].append((ti, c))
    bnd = {e for e, l in E.items() if len(l) == 1}
    bverts = {p for e in bnd for p in e}
    # verts of hand tris touching non-hand tris are also held (the wrist)
    nh = set(pid[T[~HT]].ravel()); hold = bverts | (set(pid[T[HT]].ravel()) & nh)
    # new edge points
    EP = {}
    for e, l in E.items():
        a, b = e
        if e in bnd or (a in hold and b in hold and len(l) == 1): EP[e] = (PP[a] + PP[b]) / 2
        elif len(l) == 2: EP[e] = 3 / 8 * (PP[a] + PP[b]) + 1 / 8 * (PP[l[0][1]] + PP[l[1][1]])
        else: EP[e] = (PP[a] + PP[b]) / 2
    # new even points
    nb = defaultdict(set)
    for (a, b) in E: nb[a].add(b); nb[b].add(a)
    NPP = PP.copy()
    for p, ns in nb.items():
        if p in hold: continue
        n = len(ns); beta = (5 / 8 - (3 / 8 + 1 / 4 * math.cos(2 * math.pi / n)) ** 2) / n
        NPP[p] = (1 - n * beta) * PP[p] + beta * sum(PP[q] for q in ns)
    # build
    out_vb = [v.copy() for v in vb]; out_w = dict(W)
    for i in range(len(vb)): out_vb[i][:3] = NPP[pid[i]]
    mid_cache = {}
    def mid(i, j):
        k = (min(i, j), max(i, j))
        if k in mid_cache: return mid_cache[k]
        e = (min(pid[i], pid[j]), max(pid[i], pid[j]))
        v = (vb[i] + vb[j]) / 2; v[:3] = EP[e] if e in EP else (P[i] + P[j]) / 2
        n = v[3:6]; v[3:6] = n / (np.linalg.norm(n) + 1e-12)
        w = {}
        for s in (i, j):
            for b, x in W.get(s, {}).items(): w[b] = w.get(b, 0) + x / 2
        out_vb.append(v); out_w[len(out_vb) - 1] = w; mid_cache[k] = len(out_vb) - 1; return mid_cache[k]
    NT = []
    bnd_pairs = {}
    for ti, t in enumerate(T):
        a, b, c = [int(x) for x in t]
        if HT[ti]:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            NT += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    # non-hand triangles sharing a hand boundary edge: split at that edge's point (no T-junction)
    for ti, t in enumerate(T):
        if HT[ti]: continue
        t = [int(x) for x in t]; done = False
        for k in range(3):
            i, j, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            e = (min(pid[i], pid[j]), max(pid[i], pid[j]))
            if e in bnd and not done:
                m_ = mid(i, j); NT += [(i, m_, c), (m_, j, c)]; done = True
        if not done: NT.append(tuple(t))
    vbn = np.array(out_vb, np.float32)
    # smooth normals over the hand (position-welded, angle weighted), held verts keep theirs
    Tn = np.array(NT); Pn = vbn[:, :3].astype(float)
    key2 = {}; pid2 = np.array([key2.setdefault(tuple(p), len(key2)) for p in np.round(Pn, 4)])
    acc = np.zeros((len(key2), 3))
    isH = np.zeros(len(vbn), bool); isH[:len(vb)] = hand
    for v_ in range(len(vb), len(vbn)): isH[v_] = True
    for t in Tn:
        if not isH[t].all(): continue
        p0, p1, p2 = Pn[t]; fn = np.cross(p1 - p0, p2 - p0)
        for k in range(3):
            u = Pn[t[(k + 1) % 3]] - Pn[t[k]]; w_ = Pn[t[(k + 2) % 3]] - Pn[t[k]]
            ang = math.acos(np.clip(u @ w_ / (np.linalg.norm(u) * np.linalg.norm(w_) + 1e-12), -1, 1))
            acc[pid2[t[k]]] += fn / (np.linalg.norm(fn) + 1e-12) * ang
    heldv = np.array([pid[i] in hold for i in range(len(vb))] + [False] * (len(vbn) - len(vb)))
    for v_ in range(len(vbn)):
        if isH[v_] and not heldv[v_]:
            n = acc[pid2[v_]]; vbn[v_, 3:6] = n / (np.linalg.norm(n) + 1e-12)
    recs = []
    for v_ in range(len(vbn)):
        w = out_w.get(v_, {}); s = sum(w.values()) or 1
        for b, x in sorted(w.items()): recs.append((v_, b, x / s))
    o = dict(o, vb=vbn, idx=np.array(NT, np.uint16).ravel(), w=np.array(recs, smfw.WD), prim=0)
    return o

from scipy import ndimage
OX, OY = 675, 61                        # the hand island crop origin (px)
def P(x, y): return OX + x, OY + y      # crop units (1/3 of the uvmap figure)
def paint(col, spec, mask=None, seed=3, res=1024, tone_mean=None):
    """mask: (H, W) bool of the hand islands (uv_mask) - only those texels change"""
    k = col.shape[0] / res; S = 4                               # supersample
    x0, y0, x1, y1 = OX + 40, OY + 35, OX + 330, OY + 192
    X0, Y0, X1, Y1 = [int(round(v * k)) for v in (x0, y0, x1, y1)]
    h, w = (Y1 - Y0) * S, (X1 - X0) * S
    yy, xx = np.mgrid[0:h, 0:w].astype(float); X = x0 + xx / (S * k); Y = y0 + yy / (S * k)   # texture px (1024 layout)
    cx, cy = X - OX, Y - OY                                      # crop units
    src = col[Y0:Y1, X0:X1].copy()
    # the look's own steel: median of the back-of-hand texels (under hand triangles); tone_mean None = its own brightness
    yy_, xx_ = np.mgrid[0:col.shape[0], 0:col.shape[1]] / k
    back = ((xx_ > OX + 85) & (xx_ < OX + 205) & (yy_ > OY + 40) & (yy_ < OY + 183)) & (mask if mask is not None else True)
    steel = np.median(col[back], 0)
    if tone_mean is not None: steel = steel / (steel.mean() + 1e-6) * tone_mean
    rng = np.random.default_rng(seed)
    sh = np.full((h, w), 0.80)                                   # shading multiplier
    seam = np.zeros((h, w))                                      # dark seam lines
    hi = np.zeros((h, w))                                        # bevel highlights
    def hline(yc, xa, xb, curve=0.0):
        """a lame edge at y = yc (crop units): plate below it overlaps the one above (shadow line, highlight just below)"""
        y_ = yc + curve * ((cx - (xa + xb) / 2) / ((xb - xa) / 2 + 1e-6)) ** 2
        inx = (cx >= xa) & (cx <= xb); d = cy - y_
        seam[inx] = np.maximum(seam[inx], np.exp(-(d[inx] / 0.55) ** 2))
        hi[inx] += np.where((d[inx] > 0.6) & (d[inx] < 2.6), np.exp(-((d[inx] - 1.2) / 0.7) ** 2), 0)
        sh[inx & (d > -3.0) & (d < 0)] -= 0.10 * (1 + d[inx & (d > -3.0) & (d < 0)] / 3.0)   # shade under the overlap
    def vline(xc, ya, yb):
        iny = (cy >= ya) & (cy <= yb); d = cx - xc
        seam[iny] = np.maximum(seam[iny], np.exp(-(d[iny] / 0.7) ** 2))
    def rivet(x, y, r=2.0):
        d = np.hypot(cx - x, cy - y)
        sh[d < r] = 0.95; hi[:] += np.exp(-((cx - x + 0.6) ** 2 + (cy - y + 0.6) ** 2) / 0.5) * 1.2
        seam[:] = np.maximum(seam, np.exp(-((d - r) / 0.45) ** 2) * 0.8)
    # back of the hand: three overlapping lames (top -> knuckles), domed across
    for yc in (62, 84): hline(yc, 85, 205, curve=-2.0)
    dome = np.clip(1 - ((cx - 145) / 62) ** 2, 0, 1)
    m = (cx > 85) & (cx < 205) & (cy > 40) & (cy < 104); sh[m] += 0.14 * dome[m]
    # knuckle ridge: a raised band with the 4 rivets (the old studs)
    hline(101, 85, 205); hline(113, 85, 205)
    m = (cy > 101) & (cy < 113) & (cx > 85) & (cx < 205); sh[m] += 0.12 * np.sin(np.pi * (cy[m] - 101) / 12)
    for x in (107, 130, 155, 178): rivet(x, 107, 2.2)
    # fingers: four, each two lames + the tip, rounded across
    gaps = (85, 117, 142, 165, 205)
    for g in gaps[1:-1]: vline(g, 113, 184)
    for a, b in zip(gaps[:-1], gaps[1:]):
        m = (cx > a) & (cx < b) & (cy > 113) & (cy < 184)
        u = (cx[m] - a) / (b - a); sh[m] += 0.16 * (np.sin(np.pi * u) - 0.5)
        for yc in (137, 160): hline(yc + rng.normal(0, 0.6), a + 0.8, b - 0.8, curve=1.2)
    # thumb pieces: lames across
    for yc in (98, 118, 136): hline(yc, 44, 84, curve=1.0)
    for yc in (98, 116, 132): hline(yc, 292, 325, curve=1.0)
    # palm (x 207..292): the look's own dark glove leather, a little grain, a stitched seam
    palm = (cx > 206) & (cx < 292)
    # brushed / worn metal: fine streaks + low-frequency tone
    streak = ndimage.gaussian_filter(rng.random((h, w)), (0.6 * S, 6 * S)) ; streak = (streak - streak.mean()) / (streak.std() + 1e-9)
    tone = ndimage.gaussian_filter(rng.random((h, w)), 10 * S); tone = (tone - tone.mean()) / (tone.std() + 1e-9)
    sh = sh + 0.025 * streak + 0.04 * tone
    out = steel[None, None] * sh[..., None]
    out = out * (1 - 0.7 * seam[..., None]) + np.array([0.86, 0.87, 0.9]) * np.clip(hi, 0, 1)[..., None] * 0.28 * steel.mean() / 0.30
    # palm keeps the original (downsampled later), darkened a little + grain
    srcu = np.kron(src, np.ones((S, S, 1)))[:h, :w]
    out[palm] = srcu[palm] * 0.9
    sp = np.clip(0.45 + 0.5 * np.clip(hi, 0, 1) - 0.4 * seam + 0.05 * streak, 0, 1); sp[palm] = 0.12
    # downsample, blend into the island only (the whole block is hand island or unused)
    o = out.reshape(h // S, S, w // S, S, 3).mean((1, 3)); s = sp.reshape(h // S, S, w // S, S).mean((1, 3))
    mk = np.ones(o.shape[:2], bool) if mask is None else mask[Y0:Y1, X0:X1]
    blk = col[Y0:Y1, X0:X1]; blk[mk] = np.clip(o, 0, 1)[mk]
    sb = spec[Y0:Y1, X0:X1]
    if spec.ndim == 2: sb[mk] = s[mk]
    else: sb[mk] = s[mk][..., None]

    return col, spec

def uv_mask(objs, res, dilate=3):
    """texels covered by hand triangles (dominant bone *Hand) of the given objects' UVs, dilated"""
    from PIL import Image, ImageDraw
    im = Image.new('L', (res, res), 0); d = ImageDraw.Draw(im)
    for o, smfw in objs:
        bn = dom_bones(o); T = smfw.tris(o); uv = o['vb'][:, 6:8]
        for t in T:
            if all(b.endswith('Hand') for b in bn[t]): d.polygon([(uv[i, 0] * res, uv[i, 1] * res) for i in t], fill=255)
    m = np.asarray(im) > 0
    return ndimage.binary_dilation(m, iterations=dilate)
