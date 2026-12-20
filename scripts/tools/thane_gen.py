"""Thane - a new hero look (USER 2026-12-16 12:55: "a brand new hero ... on the human side except painting the armor gold reducing
the torso slightly like you did for the slayer but changing the helmet design to a less closed design to resemble a dwarf of
importance" + three pictures of an open-faced dwarf lord's helm with a tall crest of plumes; "For fabric reference some orc helmets
have it (or their hair which is usually colored with the team colors texture) or the d.elf helmets which have plumage textures").

Built from the Battle Harness (dwarf_harness_gen.py) and the Slayer (dwarf_slayer_gen.py) on the dwarf body (C_HL_D00, C_DWARF.SAF):
  - body: the hood dropped, the face kept (the Slayer's face: open eyes, skin tone, beard - here auburn), the back braid dropped
    (under the neck guard), the torso slimmed a little (60 % of the Slayer's change);
  - armour object: an OPEN helm - a shell over the Slayer's fitted skull with the face left open (cheek guards down the sides of the
    face), a dark lining, a silver rim round the opening and the lower edge, a nasal bar, a crest along the top; the skull + neck
    under it (skin); the Battle Harness pauldrons and lamellar skirt;
  - team object: C_HL_D00's team-coloured trousers + a fan of plume blades from the crest, in the team cloth (C_HS_ir_team) so
    the plume takes each army's colour;
  - textures: the Battle Harness paint with the plate in GOLD and its gold trims turned silver (the reverse of the reference: gold
    armour, silver edges); the mail stays dark steel; the face / beard from the Slayer's painter.

  thane_gen.py DATA1_DAT OUTDIR   -> OUTDIR/C_HL_DH2.SMFX + _BODY / _SPEC (1024) + _ARM / _ARMSPEC (2048)
"""
import sys, os, io, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack, saf, smfw
import dwarf_harness_gen as G
import dwarf_slayer_gen as S

NAME = 'C_HL_DH2'
R_SKIN = (0, 400, 96, 496)        # skull / neck under the helm
R_TRIM = (104, 400, 296, 424)     # silver rim band round the face opening and the lower edge
R_NASAL = (304, 400, 336, 496)
R_CREST = (344, 400, 424, 496)
R_PILLAR = (432, 400, 480, 496)
S.R_SCALP = R_SKIN                # S.skull_mesh's chart
SKIRT_SX, SKIRT_SF = 0.90, 0.84   # the skirt's fit: waist side-to-side / forwards
FACE = os.environ.get('THANE_FACE', '1') != '0'   # Test 60: the new face (slayer2/thane.py); 0 = Test 59's
SLIM = 0.6                        # USER: "reducing the torso slightly" - 60 % of the Slayer's slimming

# gold armour, silver trims (G's painters call metal() for the plate and gold() for the trims)
GOLD_LO, GOLD_HI = (0.11, 0.065, 0.015), (1.0, 0.86, 0.50)
_gold0 = G.gold
def plate_gold(L):
    L = np.clip(L, 0, 1); a = G.lerp(GOLD_LO, (0.80, 0.58, 0.20), np.clip(L / 0.62, 0, 1))
    return np.where((L > 0.62)[..., None], G.lerp((0.80, 0.58, 0.20), GOLD_HI, (L - 0.62) / 0.38), a)
def trim_silver(L):
    L = np.clip(L, 0, 1); return G.lerp((0.07, 0.075, 0.08), (0.93, 0.95, 0.97), L)
def auburn(L):
    """the beard: auburn with lighter strands (the reference lord's)"""
    L = np.clip(L, 0, 1); a = G.lerp((0.10, 0.04, 0.02), (0.52, 0.24, 0.10), np.clip(L / 0.7, 0, 1))
    return np.where((L > 0.7)[..., None], G.lerp((0.52, 0.24, 0.10), (0.85, 0.62, 0.42), (L - 0.7) / 0.3), a)

# ------------------------------------------------------------------ geometry
HELM_OUT, HELM_IN = 1.7, 0.8      # shell radii over the skull
LMAX_H = 118                      # degrees from the top the helm reaches (at the back: the neck guard)
def face_open(p):
    """inside the face opening (no shell): in front, below the brow, inside the cheek guards"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    xo = np.where(y > 141.0, 8.3, 8.3 - (141.0 - y) * 0.16)
    return (z > S.HC[2] + 2.0) & (y < 150.8) & (np.abs(x) < xo)
def helm_low(p):
    """below the helm's lower edge: the neck guard at the back reaches lowest"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    th = np.arctan2(x, z - S.HC[2]); c = np.cos(th)
    return y < 131.0 - 3.5 * np.clip(c, 0, 1)                            # the cheek guards reach the jaw (y 127.5), the neck guard y 131
def skull_r_fit(D, v, T, bn):
    """S.skull_mesh's radius (base + the face-edge correction), without the cap behind the face"""
    loops = S.boundary_loops(v, T); Q = []
    for L_ in loops:
        if len(L_) < 30: continue
        Q += [v[i] for i in L_ if bn[i] == 'Bip01 Head' and v[i][1] > 134.0]
    Q = np.array(Q); dq = Q - S.HC; rq = np.linalg.norm(dq, axis=1); dq /= rq[:, None]; cq = rq - 0.25 - S.skull_r(dq)
    r = S.skull_r(D); ang = np.arccos(np.clip(D @ dq.T, -1, 1)); wq = np.exp(-(ang / math.radians(13)) ** 2)
    return r + (wq @ cq) / (wq.sum(1) + 0.15)
def helm_shell(m, v, T, bn):
    NL, NA = 44, 112
    lats = np.radians(np.linspace(0, LMAX_H, NL)); lons = np.linspace(0, 2 * math.pi, NA + 1)
    D = np.stack([np.sin(lats)[:, None] * np.sin(lons)[None], np.cos(lats)[:, None] + 0 * lons[None], np.sin(lats)[:, None] * np.cos(lons)[None]], -1)
    r = skull_r_fit(D.reshape(-1, 3), v, T, bn).reshape(NL, NA + 1)
    ly = np.cos(lats)[:, None]                                             # 1 top .. <0 low
    crown = 3.2 * np.clip(ly, 0, 1) ** 2                                     # a taller, more pointed crown (the reference's)
    flare = 1.2 * np.clip((np.degrees(lats)[:, None] - 70) / 48, 0, 1) ** 2  # the cheek guards / neck guard flare out a little
    Po = S.HC + D * (r + HELM_OUT + crown + flare)[..., None]; Pi = S.HC + D * (r + HELM_IN + crown + flare)[..., None]
    for P_ in (Po, Pi):
        for _ in range(2): P_[1:-1] = 0.5 * P_[1:-1] + 0.25 * (P_[:-2] + P_[2:])
        P_[:, -1] = P_[:, 0]
    keep_v = ~face_open(Po) & ~helm_low(Po)
    keep_c = keep_v[:-1, :-1] & keep_v[1:, :-1] & keep_v[:-1, 1:] & keep_v[1:, 1:]
    dl = np.gradient(Po, axis=0); dlo = np.gradient(np.concatenate([Po[:, -2:-1], Po, Po[:, 1:2]], 1), axis=1)[:, 1:-1]
    N = np.cross(dlo, dl); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    N = np.where(((N * (Po - S.HC)).sum(-1) < 0)[..., None], -N, N); N[0] = (0, 1, 0)
    x0, y0, x1, y1 = G.R_HELM; dx0, dy0, dx1, dy1 = G.R_DARK
    io_ = {}; ii_ = {}
    def vo(i, j):
        if (i, j) not in io_:
            lm = lons[j] if lons[j] <= math.pi else 2 * math.pi - lons[j]
            io_[(i, j)] = m.v(Po[i, j], N[i, j], S.px(x0 + (x1 - x0) * lm / math.pi, y0 + (y1 - y0) * i / (NL - 1)), 'Bip01 Head')
        return io_[(i, j)]
    def vi(i, j):
        if (i, j) not in ii_:
            ii_[(i, j)] = m.v(Pi[i, j], -N[i, j], S.px(dx0 + 4 + 56 * (j % NA) / NA, dy0 + 4 + 56 * i / (NL - 1)), 'Bip01 Head')
        return ii_[(i, j)]
    for i in range(NL - 1):
        for j in range(NA):
            if not keep_c[i, j]: continue
            o = N[i, j] + N[i + 1, j + 1]
            m.tri(vo(i, j), vo(i + 1, j), vo(i + 1, j + 1), o); m.tri(vo(i, j), vo(i + 1, j + 1), vo(i, j + 1), o)
            m.tri(vi(i, j), vi(i + 1, j + 1), vi(i + 1, j), -o); m.tri(vi(i, j), vi(i, j + 1), vi(i + 1, j + 1), -o)
    # rim: every edge between a kept cell and a dropped one (or the last row) gets a band from the outer to the inner shell
    tx0, ty0, tx1, ty1 = R_TRIM; k_ = 0
    def kc(i, j): return 0 <= i < NL - 1 and keep_c[i, j % NA]
    edges = []
    for i in range(NL - 1):
        for j in range(NA):
            if not keep_c[i, j]: continue
            if not kc(i + 1, j): edges.append(((i + 1, j), (i + 1, j + 1)))
            if not kc(i - 1, j) and i > 0: edges.append(((i, j + 1), (i, j)))
            if not kc(i, j - 1): edges.append(((i + 1, j), (i, j)))
            if not kc(i, j + 1): edges.append(((i, j + 1), (i + 1, j + 1)))
    for (a, b) in edges:
        (ia, ja), (ib, jb) = a, b; ja %= NA + 1; jb %= NA + 1
        u0 = tx0 + (k_ % 24) * (tx1 - tx0) / 24.0; u1 = u0 + (tx1 - tx0) / 24.0; k_ += 1
        pa, pb, qa, qb = Po[ia, ja], Po[ib, jb], Pi[ia, ja], Pi[ib, jb]
        out = np.cross(pb - pa, qa - pa); mid = (pa + pb) / 2
        if out @ (mid - S.HC) < 0 and False: out = -out
        nn = (pa + pb - qa - qb); nn = np.cross(pb - pa, nn); nn /= np.linalg.norm(nn) + 1e-9
        A = m.v(pa, nn, S.px(u0, ty0), 'Bip01 Head'); B = m.v(pb, nn, S.px(u1, ty0), 'Bip01 Head')
        C = m.v(qa, nn, S.px(u0, ty1), 'Bip01 Head'); D_ = m.v(qb, nn, S.px(u1, ty1), 'Bip01 Head')
        m.tri(A, B, D_, nn); m.tri(A, D_, C, nn)
    return Po, keep_c, lons, lats
def box_strip(m, pts, half_w, half_t, rect, bone='Bip01 Head'):
    """a bar along pts (K, 3) with width 2*half_w (x) and thickness 2*half_t (normal to the bar in the yz plane): 4 faces"""
    x0, y0, x1, y1 = rect; K = len(pts)
    t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    nz = np.cross(t, [1.0, 0, 0]); nz /= np.linalg.norm(nz, axis=1, keepdims=True)   # in the yz plane, perpendicular to the bar
    nz = np.where((nz[:, 2:3] < 0), -nz, nz)                                            # facing forwards / outwards
    hw = np.broadcast_to(np.asarray(half_w, float), (K,)); ht = np.broadcast_to(np.asarray(half_t, float), (K,))
    ex = np.array([1.0, 0, 0])
    faces = [(nz, ex), (-nz, -ex), (ex, -nz), (-ex, nz)]   # (normal, across)
    for fi, (fn, ac) in enumerate(faces):
        P = np.zeros((2, K, 3)); Nn = np.zeros_like(P); UV = np.zeros((2, K, 2))
        for k in range(K):
            c = pts[k] + (fn[k] if fn.ndim == 2 else fn) * (ht[k] if fi < 2 else hw[k])
            a = (ac[k] if np.ndim(ac) == 2 else ac) * (hw[k] if fi < 2 else ht[k])
            P[0, k] = c - a; P[1, k] = c + a; Nn[:, k] = fn[k] if fn.ndim == 2 else fn
            for s_ in (0, 1): UV[s_, k] = S.px(x0 + (x1 - x0) * (0.2 + 0.6 * s_), y0 + (y1 - y0) * k / (K - 1))
        m.grid(P, Nn, UV, [[bone] * K] * 2)
def nasal(m, Po, lons, lats):
    top = Po[np.argmin(np.abs(np.degrees(lats) - 0)), 0]
    # brow point on the front midline where the opening starts
    j0 = 0; col = Po[:, j0]; ib = [i for i in range(len(col)) if col[i][1] >= 150.8][-1]
    a = col[ib] + np.array([0, 0.6, 0.4]); b = np.array([0.0, 141.8, 25.6])
    pts = np.array([a + (b - a) * t + np.array([0, 0, 0.9 * math.sin(math.pi * t)]) for t in np.linspace(0, 1, 8)])
    box_strip(m, pts, np.linspace(1.35, 0.9, 8), 0.45, R_NASAL)
def crest(m, Po, lons, lats):
    """a raised ridge along the top midline, front to back; returns its top points (for the plume roots)"""
    j0 = 0; jb = len(lons) // 2
    lat_d = np.degrees(lats)
    front = [Po[i, j0] for i in range(len(lats)) if 12 <= lat_d[i] <= 62]
    back = [Po[i, jb] for i in range(len(lats)) if 0 < lat_d[i] <= 92]
    path = np.array(front[::-1] + [Po[0, 0]] + back)
    path = path[np.argsort(-path[:, 2])]                        # front to back
    dirs = (path - S.HC) / np.linalg.norm(path - S.HC, axis=1, keepdims=True)
    ridge = path + dirs * 1.3
    box_strip(m, ridge + dirs * 0.8, 1.0, 2.1, R_CREST)
    return ridge + dirs * 2.6
def pillar(m, Po, lats):
    """the tall plate standing up at the front of the helm (the reference's): it rides the front midline of the shell from above
    the brow up over the forehead, standing further out as it rises, then carries on straight up past the crown"""
    col = Po[:, 0]; lat_d = np.degrees(lats)
    seq = [col[np.argmin(np.abs(lat_d - a_))] for a_ in (50, 42, 34, 26)]
    pts = []
    for k, p_ in enumerate(seq):
        dirn = (p_ - S.HC) / np.linalg.norm(p_ - S.HC); pts.append(p_ + dirn * (0.6 + 0.9 * k))
    top = pts[-1] + np.array([0, 1.0, 0.12]) * 9.0
    pts = np.array(pts + [pts[-1] + (top - pts[-1]) * 0.5, top])
    box_strip(m, pts, np.linspace(1.8, 2.8, len(pts)), np.linspace(0.7, 1.0, len(pts)), R_PILLAR)
def plumes(tops, n=17):
    """team-coloured blades: each a curved strip in the yz plane rising back from the crest (two sided)"""
    P = []; N = []; UV = []; T = []
    sel = np.linspace(0, len(tops) - 1, n + 2)[1:-1]
    for bi, s in enumerate(sel):
        i0 = int(s); f = s - i0; root = tops[i0] * (1 - f) + tops[min(i0 + 1, len(tops) - 1)] * f
        u = bi / (n - 1)                                       # 0 front .. 1 back
        L = 15.0 + 12.0 * math.sin(math.pi * min(1.0, 0.2 + 0.85 * u))
        ang0 = math.radians(88 - 62 * u)                       # rising, the back ones lower
        xo = (0.25 + 0.45 * (bi % 3)) * (1 if bi % 2 else -1)
        seg = 7; pts = []
        for k in range(seg + 1):
            t = k / seg; a = ang0 - math.radians(48) * t ** 1.5   # curling over backwards / down
            if k == 0: p = root.copy()
            else: p = pts[-1] + (L / seg) * np.array([0, math.sin(a), -math.cos(a)])
            pts.append(p)
        pts = np.array(pts) + np.array([xo, 0, 0])
        tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        wv = np.cross(tg, [1.0, 0, 0]); wv /= np.linalg.norm(wv, axis=1, keepdims=True)
        wid = np.linspace(2.3, 0.3, seg + 1) ** 0.9 * (1 + 0.2 * (bi % 3 == 0))
        u0 = 0.04 + 0.34 * (bi / n); u1 = u0 + 0.30 / n
        for side in (1, -1):
            base = len(P)
            for k in range(seg + 1):
                for e in (-1, 1):
                    P.append(pts[k] + wv[k] * wid[k] * e); N.append([side * 1.0, 0, 0])
                    UV.append((u0 if e < 0 else u1, 0.44 + 0.42 * k / seg))
            for k in range(seg):
                a, b, c, d = base + 2 * k, base + 2 * k + 1, base + 2 * k + 2, base + 2 * k + 3
                T += [(a, c, d), (a, d, b)] if side > 0 else [(a, d, c), (a, b, d)]
    P = np.array(P); N = np.array(N); UV = np.array(UV)
    # wind each triangle along its normal
    T2 = []
    for (a, b, c) in T:
        cr = np.cross(P[b] - P[a], P[c] - P[a])
        T2.append((a, b, c) if cr @ N[a] >= 0 else (a, c, b))
    return P, N, UV, np.array(T2)
def build(data1):
    pk = pack.Pack(data1)
    src = smfw.read(pk.read('C_HL_D00.SMFX')); _, H = saf.read_saf(pk.read('C_DWARF.SAF'))
    W = {b['name']: np.linalg.inv(b['ib']) for b in H}
    team, body = src['objs']
    v = body['vb'][:, :3].astype(float); vb = np.zeros(len(v), int); vb[body['w']['v']] = body['w']['b']; bn = np.array([body['bones'][i] for i in vb])
    tex256 = np.asarray(Image.open(io.BytesIO(pk.read('C_HL_D00_BODY.dds'))).convert('RGB')).astype(float) / 255
    T, hood = S.classify_head(body, bn, tex256)
    braid = np.array([any(bn[i] in ('Bip01 Ponytail2', 'Bip01 Ponytail21') for i in t) for t in T])
    drop = hood | braid | G.rear_lappets(v, list(bn), T)   # (USER 13:34: the skirt's back tapered in - the rear lappets under it go)
    # slimmer torso: 60 % of the Slayer's change
    tsx, tsf, tsb = S.TSX, S.TSF, S.TSB
    S.TSX = list(1 + SLIM * (np.array(tsx) - 1)); S.TSF = list(1 + SLIM * (np.array(tsf) - 1)); S.TSB = list(1 + SLIM * (np.array(tsb) - 1))
    vf = S.slim_torso(v, bn); S.TSX, S.TSF, S.TSB = tsx, tsf, tsb
    T2 = T[~drop]
    vbuf = body['vb'].copy(); vbuf[:, :3] = vf
    moved = np.linalg.norm(vf - v, axis=1) > 0.01
    fn = np.cross(vf[T2[:, 1]] - vf[T2[:, 0]], vf[T2[:, 2]] - vf[T2[:, 0]]); acc = np.zeros_like(vf)
    for c_ in range(3): np.add.at(acc, T2[:, c_], fn)
    key = np.round(vf, 3); _, inv_ = np.unique(key, axis=0, return_inverse=True); inv_ = inv_.ravel()
    gs = np.zeros((inv_.max() + 1, 3)); np.add.at(gs, inv_, acc); ga = gs[inv_]
    ok_ = np.linalg.norm(ga, axis=1) > 0.3 * np.linalg.norm(acc, axis=1); acc = np.where(ok_[:, None], ga, acc)
    acc = np.where((np.linalg.norm(acc, axis=1) < 1e-9)[:, None], vbuf[:, 3:6], acc)
    vbuf[moved, 3:6] = (acc / np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-9))[moved]
    used = np.unique(T2); remap = -np.ones(len(vbuf), int); remap[used] = np.arange(len(used))
    nb = dict(body); nb['vb'] = vbuf[used].copy(); nb['idx'] = remap[T2].astype(np.uint16).ravel(); nb['prim'] = 0
    w = np.zeros(len(used), smfw.WD); w['v'] = np.arange(len(used)); w['b'] = vb[used]; w['w'] = 1.0; nb['w'] = w
    nb['mat'] = smfw.mat_set(body['mat'], name=NAME + '_BODY', tex={0: NAME + '_BODY.bmp', 1: NAME + '_SPEC.bmp'}); nb['name'] = NAME + '_body'
    # armour
    tv = team['vb'][:, :3].astype(float); tb = np.zeros(len(tv), int); tb[team['w']['v']] = team['w']['b']; tbn = np.array([team['bones'][i] for i in tb])
    allv = np.r_[vf, tv]; allb = list(bn) + list(tbn)
    m = G.Mesh()
    S.skull_mesh(m, vf, T[~hood], bn)                       # the head under the helm + the neck
    Po, keep_c, lons, lats = helm_shell(m, vf, T[~hood], bn)
    nasal(m, Po, lons, lats)
    tops = crest(m, Po, lons, lats); pillar(m, Po, lats)
    for side in ('L', 'R'): G.pauldron(m, W, G.fit_pauldron(allv, allb, W, side), side)
    # the skirt fitted to his slimmer waist (USER 13:15: "since we reduced his torso the skirt now looks too big"): for the fit only, the
    # body's waist / hips (pelvis, spine below the chest) pulled in as his belly was; the legs (trousers) as they are, so they stay inside
    fv = allv.copy(); nbv = len(vf); hip = np.isin(np.array(allb[:nbv]), ['Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1'])
    cz = 3.8; z_ = fv[:nbv, 2] - cz
    fv[:nbv, 0] = np.where(hip, fv[:nbv, 0] * SKIRT_SX, fv[:nbv, 0])
    fv[:nbv, 2] = np.where(hip, cz + z_ * np.where(z_ > 0, SKIRT_SF, 0.97), fv[:nbv, 2])
    G.SKIRT_FIT = (fv, allb); G.skirt(m, allv, allb); G.SKIRT_FIT = None
    bones = sorted(set(m.B)); bi = {b: i for i, b in enumerate(bones)}
    P = np.array(m.P, np.float32); Nn = np.array(m.N, np.float32); UVa = np.array(m.UV, np.float32)
    wa = np.zeros(len(P), smfw.WD); wa['v'] = np.arange(len(P)); wa['b'] = [bi[b] for b in m.B]; wa['w'] = 1
    arm = dict(flags=1, nuv=1, prim=0, pad6=b'\0' * 6, parent='Scene Root', name=NAME + '_armour', hm=1,
               mat=smfw.mat_set(body['mat'], name=NAME + '_ARM', tex={0: NAME + '_ARM.bmp', 1: NAME + '_ARMSPEC.bmp'}),
               vb=np.c_[P, Nn, UVa].astype(np.float32), idx=np.array(m.T, np.uint16).ravel(), bones=bones, w=wa)
    # team object: the trousers + the plume (team cloth)
    pP, pN, pUV, pT = plumes(tops)
    tT = smfw.tris(team); nt0 = len(team['vb'])
    tm = dict(team); tm['vb'] = np.r_[team['vb'], np.c_[pP, pN, pUV]].astype(np.float32)
    tm['idx'] = np.r_[tT.ravel(), (pT + nt0).ravel()].astype(np.uint16); tm['prim'] = 0
    hb_ = list(team['bones']) + (['Bip01 Head'] if 'Bip01 Head' not in team['bones'] else [])
    tw = np.zeros(len(tm['vb']), smfw.WD); tw['v'] = np.arange(len(tm['vb'])); tw['b'][:nt0] = tb; tw['b'][nt0:] = hb_.index('Bip01 Head'); tw['w'] = 1.0
    tm['w'] = tw; tm['bones'] = hb_
    out = dict(head=src['head'], objs=[tm, nb, arm], bbox=None)
    allp = np.r_[tm['vb'][:, :3], nb['vb'][:, :3], P]
    out['bbox'] = np.r_[np.minimum(src['bbox'][:3], allp.min(0)), np.maximum(src['bbox'][3:], allp.max(0))].astype(np.float32)
    ha, hb, _ = G.fit_helm(v, list(bn), float(W['Bip01 Head'][3, 2]))
    return out, dict(pk=pk, W=W, H=H, body_new=nb, helm=(ha, hb, float(W['Bip01 Head'][3, 2])), arm_v=len(P), plume_t=len(pT), dropped=int(drop.sum()))

# ------------------------------------------------------------------ textures
def body_texture(pk, nb, W):
    """the Battle Harness paint (plate gold, trims silver; the arm mail dark steel) + the Slayer's face / beard (auburn)"""
    from dwarf_harness_gen import raster_labels
    lo, hi, g0 = G.METAL_LO, G.METAL_HI, G.gold
    G.METAL_LO, G.METAL_HI = G.METAL_TINTS['knight']; steel_t, steel_s = G.body_texture(pk, nb, W)
    G.METAL_LO, G.METAL_HI, G.gold = GOLD_LO, GOLD_HI, trim_silver
    G.metal = plate_gold_metal
    gold_t, gold_s = G.body_texture(pk, nb, W)
    G.metal = _metal0; G.METAL_LO, G.METAL_HI, G.gold = lo, hi, g0
    gi0 = S.ginger; S.ginger = auburn
    face_t, face_s = S.body_texture(pk, nb, W)
    S.ginger = gi0
    res = gold_t.shape[0]; lab, pos = raster_labels(nb, res); names = nb['bones']
    bn = np.array([names[i] for i in lab.ravel()]).reshape(lab.shape)
    out = gold_t.copy(); spec = gold_s.copy()
    mail = np.isin(bn, ['Bip01 L UpperArm', 'Bip01 R UpperArm', 'Bip01 L Forearm', 'Bip01 R Forearm', 'Bip01 L Clavicle', 'Bip01 R Clavicle'])
    out[mail] = steel_t[mail] * 0.8; spec[mail] = steel_s[mail]          # (a little darker: the gold reads against it)
    head = np.isin(bn, ['Bip01 Head', 'Bip01 Neck', 'Bip01 Ponytail1'] + [b for b in G.BEARD if b.startswith('BoxBone')])
    out[head] = face_t[head]; spec[head] = face_s[head]
    return out, spec
_metal0 = G.metal
def plate_gold_metal(L): return plate_gold(L)
def armour_texture(ha, hb, hcz):
    """the Battle Harness atlas painted gold (pauldrons, skirt plates) + this helm's own charts"""
    g0, m0 = G.gold, G.metal
    G.gold, G.metal = trim_silver, plate_gold_metal
    col, spec = G.armour_texture(ha, hb, hcz)
    G.gold, G.metal = g0, m0
    N = col.shape[0]; S2 = N // G.AW
    yy, xx = np.mgrid[0:N, 0:N] / S2 + 0.5 / S2
    def rect(r): x0, y0, x1, y1 = r; return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    n1 = G.vnoise(N, N, 24 * S2 // 2, 61); n2 = G.vnoise(N, N, 3 * S2, 62)
    # helm shell: gold, polished; u = longitude 0 front .. pi back, v = latitude 0 top .. LMAX_H
    x0, y0, x1, y1 = G.R_HELM; m = rect(G.R_HELM)
    lon = (xx - x0) / (x1 - x0) * math.pi; lat = (yy - y0) / (y1 - y0) * LMAX_H
    ch = G.chrome(lon * 10, 6.0, 2.2, 13.0, 3.5, 0.30, 0.22) + G.chrome(lat, 40.0, 9.0, 85.0, 12.0, 0.12, 0.12)
    L = 0.50 + 0.18 * np.cos(np.radians(lat)) + 0.05 * (n1 - 0.5) + ch
    hc = plate_gold(L); hs = np.full(L.shape, 0.85)
    # silver ribs (front / sides / back), a silver brow band with diamond studs, engraved diamond panels between the ribs
    ribs = np.zeros(L.shape, bool)
    for lc in (0.0, math.pi):
        ribs |= np.abs(lon - lc) * np.sin(np.radians(np.clip(lat, 8, 90))) * 11 < 1.1
    band = (lat > 96) & (lat < 104)                                  # a silver border round the lower part
    for lc in (0.62, 1.25, 1.9, 2.5):                                # engraved panel seams
        gr = np.abs(lon - lc) * np.sin(np.radians(np.clip(lat, 8, 90))) * 11 < 0.35
        hc[gr & (lat > 14) & (lat < 95)] *= 0.45
    sil = (ribs | band) & (lat > 6)
    hc[sil] = trim_silver(0.62 + 0.25 * np.cos(np.radians(lat[sil])) + 0.8 * ch[sil]); hs[sil] = 0.9
    for lc in (0.31, 0.94, 1.57, 2.5):                              # diamonds on the band
        d = np.abs((lon - lc) * 11) + np.abs(lat - 100) * 0.7; dm = d < 1.6
        hc[dm] = trim_silver(0.9 - 0.3 * d[dm] / 1.6); hs[dm] = 1.0
    for lc in (0.31, 0.94, 1.57, 2.5):                              # engraved diamond lozenges on the gold between ribs
        for lat0 in (35.0, 72.0):
            d = np.abs((lon - lc) * 11) + np.abs(lat - lat0) * 0.55
            ln = np.abs(d - 3.0) < 0.35; hc[ln] = hc[ln] * 0.55
    col[m] = hc[m]; spec[m] = hs[m]
    # rim band (silver, bevelled), nasal (silver), crest (gold with a silver edge)
    for r_, kind in ((R_TRIM, 'rim'), (R_NASAL, 'nasal'), (R_CREST, 'crest'), (R_PILLAR, 'pillar')):
        x0, y0, x1, y1 = r_; m = rect(r_); u = (xx - x0) / (x1 - x0); v = (yy - y0) / (y1 - y0)
        if kind == 'rim':
            c = trim_silver(0.55 + 0.35 * np.sin(math.pi * v) + 0.05 * (n2 - 0.5)); s = np.full(u.shape, 0.9)
        elif kind == 'nasal':
            c = trim_silver(0.50 + 0.35 * np.sin(math.pi * u) + 0.1 * (1 - v) + 0.04 * (n2 - 0.5)); s = np.full(u.shape, 0.95)
            gem = np.hypot((u - 0.5) * 3, (v - 0.15) * 10) < 1.0; c[gem] = plate_gold(0.85 + 0 * u[gem])
        else:
            c = plate_gold(0.55 + 0.3 * np.sin(math.pi * u) + 0.05 * (n2 - 0.5)); s = np.full(u.shape, 0.9)
            e = (u < 0.18) | (u > 0.82); c[e] = trim_silver(0.75 + 0 * u[e])
            if kind == 'pillar':                                        # diamond studs up the plate
                for vc in (0.2, 0.45, 0.7):
                    d = np.abs(u - 0.5) * 4 + np.abs(v - vc) * 9; dm = d < 1.0; c[dm] = trim_silver(0.95 - 0.4 * d[dm])
        col[m] = c[m]; spec[m] = s[m]
    # skull / neck skin under the helm (only its edges show)
    m = rect(R_SKIN); col[m] = S.skin(0.45 + 0.05 * n1[m]); spec[m] = 0.1
    return col.clip(0, 1), spec.clip(0, 1)
PRT_TEAM = 'C_HS_ir_team_4.dds'   # the plume in the green team cloth, as the look previews
PRT_FRAME = (np.array([2.0, 146.0, 8.0]), 31.0)   # portrait focus / half size (the Slayer's: y 136, 27) - the crest and plume
# Test 60 (USER 2026-12-18 09:03: "add some texturing/detailing to thanes armor so it also isn't as clean and sparkly like a grain? (Not a
# whole new look just slight alteration to it)"; 09:2x on the before / after: "Looks right, apply it"): the gold plate and silver trims
# get a fine grain, light grime, small scratches and a little less shine (dwarf_worn_gen.weather, lighter); face, beard, mail and
# leather keep their colour. GRAIN = 0 gives the old textures byte for byte.
GRAIN = os.environ.get('THANE_GRAIN', '1') != '0'
def grain(col, spec, seed, amt, dirt, scr):
    import dwarf_worn_gen as WG, matplotlib.colors as mc
    h, w = col.shape[:2]
    fine = WG.noise(h, w, 2, seed) - 0.5; mid = WG.noise(h, w, max(2, w // 256), seed + 1) - 0.5
    g = 1 + amt * (0.7 * fine + 0.6 * mid) * 2
    hsv = mc.rgb_to_hsv(np.clip(col, 0, 1)); hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    metal = ((hh > 0.09) & (hh < 0.19) & (ss > 0.3) & (vv > 0.2)) | ((ss < 0.18) & (vv > 0.25))   # gold plate / silver trims
    gm = np.where(metal, g, 1.0)
    c, sp = WG.weather(col * gm[..., None], spec if spec.ndim == 2 else spec[..., 0], metal, seed + 2, dirt=dirt, scr=scr)
    return c, np.clip(sp * (1 + 0.5 * fine * metal), 0, 1)
def generate(data1, outdir, portrait_path=None):
    mesh, info = build(data1)
    bt, bs = body_texture(info['pk'], info['body_new'], info['W'])
    at, as_ = armour_texture(*info['helm'])
    if GRAIN:
        at, as_ = grain(at, as_, 51, 0.16, 0.22, 0.14); bt, bs = grain(bt, bs, 53, 0.12, 0.18, 0.10)
    ht = hs = None
    if FACE:                                          # Test 60 (USER 2026-12-18): the Slayer's new face + short facial hair in his helm
        sys.path.insert(0, os.path.join(HERE, 'slayer2')); import thane as TF
        mesh, ht, hs, st = TF.thane_face(mesh, info, NAME); info.update(st)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, NAME + '.SMFX'), 'wb').write(smfw.write(mesh))
    G.save_dds(bt, os.path.join(outdir, NAME + '_BODY.dds')); G.save_dds(bs, os.path.join(outdir, NAME + '_SPEC.dds'))
    G.save_dds(at, os.path.join(outdir, NAME + '_ARM.dds')); G.save_dds(as_, os.path.join(outdir, NAME + '_ARMSPEC.dds'))
    if ht is not None:
        import dxt1a
        G.save_dds(ht[..., :3], os.path.join(outdir, NAME + '_HEAD.dds')); dxt1a.patch(os.path.join(outdir, NAME + '_HEAD.dds'), ht)
        G.save_dds(hs, os.path.join(outdir, NAME + '_HEADSPEC.dds'))
    if portrait_path: portrait(info['pk'], mesh, bt, bs, at, as_, portrait_path, ht, hs)
    return mesh, info
def portrait(pk, mesh, bt, bs, at, as_, path, ht=None, hs=None):
    """Thane's portrait UV_HU_HERO_DWARF_5_Prt (eq.c nch_src: the hero 74 takes the dwarf's picture names; UnitUVID[74][5] ->
    bfb_t row): as the Slayer's (dwarf_slayer_gen.portrait - head and shoulders, 128 x 128, DXT5 with the outline in alpha) plus
    the team object (the plume) in the game's green team cloth (PRT_TEAM), and framed a little higher and wider for the crest"""
    from PIL import Image as I
    tt = np.asarray(I.open(io.BytesIO(pk.read(PRT_TEAM))).convert('RGB')).astype(np.float32) / 255
    old = S._objs
    def objs(mesh, bt, bs, at, as_, ht=None, hs=None):
        o = old(mesh, bt, bs, at, as_, ht, hs); t = mesh['objs'][0]
        o.append(dict(verts=t['vb'][:, :3].astype(float), nrm=t['vb'][:, 3:6].astype(float), uvs=t['vb'][:, 6:8], tris=smfw.tris(t),
                      tex=np.dstack([tt, np.ones(tt.shape[:2])]).astype(np.float32), spec=np.zeros(tt.shape[:2], np.float32)))
        return o
    S._objs = objs
    try: S.portrait(mesh, bt, bs, at, as_, path, frame=PRT_FRAME, ht=ht, hs=hs)
    finally: S._objs = old

if __name__ == '__main__':
    mesh, info = generate(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    print({k: v for k, v in info.items() if k in ('arm_v', 'plume_t', 'dropped')})
