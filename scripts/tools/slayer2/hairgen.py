"""the Slayer's hair on the head object: mohawk, eyebrows, moustache, beard locks, braids with gold beads, back braid, ear rings.
Hair cards use the HEAD atlas' strand rows (1-bit alpha); braids / beads / rings are solid geometry."""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np, math
import headgen as H
from scipy import ndimage
# atlas regions (2048 px)
R_MOH = (1024, 0, 2048, 384)        # 2 mohawk lock variants (x along, y across)
R_BRD = (1024, 384, 2048, 768)      # 2 beard / brow lock variants
R_BRAID = (1280, 768, 1792, 896)    # braid pattern (x along, y around)
R_GOLD = (1280, 896, 1536, 1024); R_SILV = (1536, 896, 1792, 1024)
def px(x, y): return (x / 2048, y / 2048)
def region_uv(R, s, t):
    x0, y0, x1, y1 = R; return px(x0 + (x1 - x0) * np.clip(s, 0, 1), y0 + (y1 - y0) * np.clip(t, 0, 1))
HEADW = [('Bip01 Head', 1.0)]
def fallw(y, top=128.0, bot=116.0):
    a = float(np.clip((y - bot) / (top - bot), 0, 1))
    return [('Bip01 Head', a), ('Bip01 Spine2', 1 - a)] if 0 < a < 1 else ([('Bip01 Head', 1.0)] if a >= 1 else [('Bip01 Spine2', 1.0)])
def ribbon(m, P, side, width, R, row, nrows, wts, both=True, raise_c=0.18):
    """a 3-across hair card along P (n, 3), side vectors (n, 3), widths (n,); uv: x = along, y = row within R"""
    n = len(P); idx = []
    for i in range(n):
        tg = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; tg /= np.linalg.norm(tg) + 1e-9
        sd = side[i] - tg * (side[i] @ tg); sd /= np.linalg.norm(sd) + 1e-9; nr = np.cross(sd, tg)
        t = i / (n - 1); row_ = []
        for s_, f_ in ((-0.5, 0.0), (0.0, raise_c), (0.5, 0.0)):
            q = P[i] + sd * s_ * width[i] + nr * f_ * width[i]
            row_.append((q, nr, region_uv(R, t, (row + 0.5 + s_) / nrows), wts(P[i])))
        idx.append(row_)
    for face in ((1.0,) if not both else (1.0, -1.0)):
        k = [[m.v(q, nr * face, uv, w) for q, nr, uv, w in r] for r in idx]
        for i in range(n - 1):
            for a in range(2):
                tri1 = (k[i][a], k[i + 1][a], k[i][a + 1]); tri2 = (k[i][a + 1], k[i + 1][a], k[i + 1][a + 1])
                nrm = idx[i][1][1] * face
                m.tri(*tri1, out=nrm); m.tri(*tri2, out=nrm)
def tube(m, P, rad, R, wts, NA=10, twist=0.0, uv_len=1.0):
    """a round braid tube along P with radii rad; uv around = y, along = x (R)"""
    n = len(P); idx = []
    up = np.array([0, 0, 1.0])
    for i in range(n):
        tg = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; tg /= np.linalg.norm(tg) + 1e-9
        a = np.cross(tg, up); a = a / (np.linalg.norm(a) + 1e-9) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0]); b = np.cross(tg, a)
        row = []
        for j in range(NA + 1):
            th = 2 * math.pi * j / NA; d = a * math.cos(th) + b * math.sin(th)
            row.append(m.v(P[i] + d * rad[i], d, region_uv(R, (i / (n - 1)) * uv_len, j / NA), wts(P[i])))
        idx.append(row)
    for i in range(n - 1):
        for j in range(NA):
            a, b, c, d = idx[i][j], idx[i][j + 1], idx[i + 1][j], idx[i + 1][j + 1]; out = m.P[a] - P[i]
            m.tri(a, c, b, out); m.tri(b, c, d, out)
    # cap the end
    return idx
def bead(m, c, axis, r=1.75, h=1.6, wts=None):
    axis = axis / np.linalg.norm(axis); P = np.array([c - axis * h / 2, c - axis * h / 4, c + axis * h / 4, c + axis * h / 2])
    tube(m, P, [r * 0.9, r, r, r * 0.9], R_GOLD, wts, NA=12)
    for e, s in ((P[0], -1), (P[-1], 1)):          # flat ends
        ring = [m.v(e, axis * s, region_uv(R_GOLD, 0.5, 0.5), wts(e))]
        a = np.cross(axis, [0, 0, 1.0]); a /= np.linalg.norm(a) + 1e-9; b = np.cross(axis, a)
        for j in range(13):
            th = 2 * math.pi * j / 12; ring.append(m.v(e + (a * math.cos(th) + b * math.sin(th)) * r * 0.9, axis * s, region_uv(R_GOLD, 0.5 + 0.4 * math.cos(th), 0.5 + 0.4 * math.sin(th)), wts(e)))
        for j in range(12): m.tri(ring[0], ring[j + 1], ring[j + 2], out=axis * s)
def torus(m, c, axis, R_, r_, wts, Rg=R_GOLD, nu=14, nv=6):
    axis = axis / np.linalg.norm(axis); a = np.cross(axis, [0, 1.0, 0]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0]); b = np.cross(axis, a)
    idx = []
    for i in range(nu + 1):
        th = 2 * math.pi * i / nu; d = a * math.cos(th) + b * math.sin(th); row = []
        for j in range(nv + 1):
            ph = 2 * math.pi * j / nv; n = d * math.cos(ph) + axis * math.sin(ph)
            row.append(m.v(c + d * R_ + n * r_, n, region_uv(Rg, i / nu, j / nv), wts))
        idx.append(row)
    for i in range(nu):
        for j in range(nv):
            p, q, s, t = idx[i][j], idx[i][j + 1], idx[i + 1][j], idx[i + 1][j + 1]; out = m.N[p]
            m.tri(p, s, q, out); m.tri(q, s, t, out)
# ------------------------------------------------------------------ the pieces
def crest_point(a):
    """the midline at angle a (deg): < 0 the front (polar -a at u 0), >= 0 the back (polar a at u 180)"""
    return H.surf(0, -a) if a < 0 else H.surf(180, a)
def mohawk(m, seed=3):
    rng = np.random.default_rng(seed)
    for k, a in enumerate(np.linspace(-38, 122, 64)):
        root = crest_point(a); out = (root - H.C) / np.linalg.norm(root - H.C)
        back = np.array([0, 0, -1.0]); back -= out * (back @ out); back /= np.linalg.norm(back) + 1e-9
        hgt = 11 + 24 * math.exp(-((a - 18) / 48) ** 2) - 5 * max(0, (a - 80) / 42)            # tallest just behind the crown
        lean = 0.15 + 0.35 * np.clip((a + 38) / 160, 0, 1)                                     # sweeping back towards the nape
        d = out * (1 - lean) + back * lean; d /= np.linalg.norm(d)
        for cross in (-1, 0, 1):
            sx = rng.normal(0, 0.5); tip_x = cross * rng.uniform(0.5, 2.4)
            P = []; n = 9
            for i in range(n):
                t = i / (n - 1); q = root + d * hgt * t + np.array([sx + tip_x * t ** 1.5, 0, 0]) + back * 2.5 * t ** 2 - out * 0.5 * (1 - t) ** 4
                P.append(q)
            P = np.array(P); wdt = np.array([6.2 * (1 - 0.40 * (i / (n - 1)) ** 1.5) for i in range(n)])
            side = np.array([np.array([math.sin(math.radians(28 * cross)), 0, 0]) + back * math.cos(math.radians(28 * cross)) for _ in range(n)])
            ribbon(m, P, side, wdt, R_MOH, k % 2, 2, lambda p: HEADW)
def brows(m, seed=21):
    """bushy, uneven brows: two layers of varied locks along the brow ridge, sweeping up and out, curling at the ends"""
    rng = np.random.default_rng(seed)
    for sx in (-1, 1):
        for layer in (0, 1):
            for k in range(12):
                u = sx * (4 + 3.2 * k + rng.normal(0, 0.8)); root = H.surf(u, 82.5 + rng.normal(0, 0.8) + layer * 0.8)
                out = (root - H.C) / np.linalg.norm(root - H.C)
                up = 0.45 + 0.06 * k + rng.normal(0, 0.12); d = out * (0.5 - 0.15 * layer) + np.array([sx * (0.45 + 0.03 * k), up, 0.1]); d /= np.linalg.norm(d)
                L = (2.6 + 0.30 * k) * rng.uniform(0.8, 1.25); curl = rng.uniform(0.4, 1.2)
                P = np.array([root - out * 0.3 + d * L * t + out * (0.7 + 0.3 * layer) * math.sin(math.pi * t) + np.array([sx * curl * t ** 2, -0.4 * curl * t ** 2, 0]) for t in np.linspace(0, 1, 6)])
                side = np.tile(np.array([0, 0.3, 1.0]), (6, 1)); wdt = np.linspace(2.8, 1.2, 6) * rng.uniform(0.85, 1.15)
                ribbon(m, P, side, wdt, R_BRD, int(rng.integers(0, 2)), 2, lambda p: HEADW)
def moustache(m, seed=22):
    """a full moustache: three layers of varied locks from under the nose, sweeping out and down into the beard"""
    rng = np.random.default_rng(seed)
    for sx in (-1, 1):
        for layer in (0, 1, 2):
            for k in range(8):
                u = sx * (1.5 + 2.0 * k + rng.normal(0, 0.5)); root = H.surf(u, 114.5 + layer * 1.3 + rng.normal(0, 0.4))
                out = (root - H.C) / np.linalg.norm(root - H.C)
                L = (6.5 + 1.0 * k - layer * 0.8) * rng.uniform(0.8, 1.2); droop = rng.uniform(0.45, 0.75)
                P = []
                for t in np.linspace(0, 1, 8):
                    q = root - out * 0.4 + np.array([sx * L * t * (0.95 - droop * 0.4), -L * t * droop - 2.2 * t ** 2, 0]) + out * ((1.2 + 0.4 * layer) * math.sin(math.pi * t * 0.7))
                    P.append(q)
                P = np.array(P); side = np.tile(np.array([0, 0.25 + rng.normal(0, 0.1), 1.0]), (8, 1)); wdt = np.linspace(3.6, 1.6, 8) * rng.uniform(0.85, 1.2)
                ribbon(m, P, side, wdt, R_BRD, int(rng.integers(0, 2)), 2, lambda p: HEADW)
def beard(m, zat, seed=5):
    """locks from the cheeks, jaw and chin down onto the chest; zat(x, y) = the chest's front z"""
    rng = np.random.default_rng(seed)
    for layer, (vs, us, Ls, off) in enumerate((((118, 128, 138), np.linspace(-80, 80, 15), 20.0, 0.6), ((122, 132, 140), np.linspace(-60, 60, 11), 24.0, 1.6))):
        for v in vs:
            for u in us + rng.normal(0, 2.0, len(us)):
                root = H.surf(u, v); out = (root - H.C) / np.linalg.norm(root - H.C)
                L = Ls * (1 - 0.45 * (abs(u) / 80) ** 1.5) * (0.85 + 0.3 * rng.random()) + (v - 118) * 0.2
                P = []; n = 9
                for i in range(n):
                    t = i / (n - 1); x = root[0] * (1 - 0.15 * t) + rng.normal(0, 0.15); y = root[1] - L * t
                    z0 = root[2] - out[2] * 0.5; zc = max(zat(x, y) + 1.2 + off, z0 + (out[2] * 2.5) * t) if y < 132 else z0 + out[2] * 2.0 * math.sin(math.pi * min(t * 2, 1) / 2)
                    z = z0 * (1 - min(t * 3, 1)) + zc * min(t * 3, 1)
                    P.append((x, y, z))
                P = np.array(P); side = np.tile(np.array([1.0, 0, 0]), (n, 1)); wdt = np.linspace(6.4, 3.0, n)
                ribbon(m, P, side, wdt, R_BRD, rng.integers(0, 2), 2, lambda p: fallw(p[1]))
def braids(m, zat):
    beads = []
    for k, u in enumerate((-34, -17, 0, 17, 34)):
        v = 133 if u else 138; root = H.surf(u, v); n = 18; L = 44 - abs(u) * 0.22
        P = []
        for i in range(n):
            t = i / (n - 1); x = root[0] * (1 + 0.15 * t); y = root[1] - L * t
            z = max(zat(x, y) + 3.6 + 0.6 * (u == 0), root[2] + 1.5 * t) if y < 132 else root[2] + 1.5 * t
            P.append((x, y, z))
        P = np.array(P); rad = [1.25 * (1 - 0.35 * (i / (n - 1)) ** 2) for i in range(n)]
        tube(m, P, rad, R_BRAID, lambda p: fallw(p[1]), NA=10, uv_len=1.0)
        # tassel: a short hair card out of the end, and two gold beads along the braid
        tg = P[-1] - P[-2]; tg /= np.linalg.norm(tg)
        T = np.array([P[-1] + tg * 4.5 * s for s in np.linspace(0, 1, 5)])
        ribbon(m, T, np.tile(np.array([1.0, 0, 0]), (5, 1)), np.linspace(2.8, 1.4, 5), R_BRD, 0, 2, lambda p: fallw(p[1]))
        for s in (0.45, 0.8):
            i = int(s * (n - 1)); ax = P[min(i + 1, n - 1)] - P[i - 1]
            bead(m, P[i], ax, wts=lambda p: fallw(p[1])); beads.append(P[i])
    return beads
def back_braid(m):
    root = crest_point(118); n = 14; P = []
    for i in range(n):
        t = i / (n - 1); P.append(root + np.array([0, -20 * t, -3.5 * t - 1.0 * math.sin(math.pi * t)]))
    P = np.array(P); tube(m, P, [1.5 * (1 - 0.3 * (i / (n - 1)) ** 2) for i in range(n)], R_BRAID, lambda p: fallw(p[1], 134, 120))
    bead(m, P[n // 2], P[n // 2 + 1] - P[n // 2 - 1], wts=lambda p: fallw(p[1], 134, 120))
def ear_rings(m, pier):
    for c, R in pier:
        for k, (lx, ly) in enumerate(((-1.6, 3.2), (-2.6, 1.8), (-2.9, 0.2))):
            p = c + R @ np.array([lx, ly, 0.0]); axis = R @ np.array([0, 0, 1.0])
            torus(m, p, R @ np.array([0.3, 1.0, 0.0]) * 0 + R @ np.array([1.0, 0.0, 0.0]), 0.75, 0.18, HEADW)
def build(m, pier, zat):
    mohawk(m); brows(m); moustache(m); beard(m, zat); b = braids(m, zat); back_braid(m); ear_rings(m, pier)
    return b
# ------------------------------------------------------------------ atlas pieces
ROOT_ROUND = 0.0     # > 0: the lock's root end rounded too (the Thane's short beard: no hard row edges)
def strands(W, Hh, nrows, root_c, tip_c, seed, n=260, split=0.78, taper=0.68, grey=None, core=0.55):
    rng = np.random.default_rng(seed); out = np.zeros((Hh, W, 4)); h = Hh // nrows
    u = np.linspace(0, 1, W)[None, :]
    for r in range(nrows):
        v = np.linspace(0, 1, h)[:, None]; st = np.zeros((h, W))
        for _ in range(n):
            v0 = 0.04 + 0.92 * rng.random(); wav = 0.012 * rng.random() * np.sin(u * (3 + 6 * rng.random()) + rng.random() * 6)
            vc = 0.5 + (v0 - 0.5) * (1 - 0.5 * u ** 1.5) + wav
            st += np.exp(-((v - vc) / (0.004 + 0.008 * rng.random())) ** 2) * (0.3 + 0.7 * rng.random())
        st /= np.percentile(st, 99) + 1e-9; stc = np.clip(st, 0, 1)
        hw = 0.49 * (1 - taper * u ** 2.4); d = np.abs(v - 0.5)
        if ROOT_ROUND > 0: hw = hw * np.sqrt(np.clip(u / ROOT_ROUND, 0, 1)) * (0.85 + 0.15 * np.clip(st, 0, 1))
        a = ((d < hw * core) | ((d < hw) & (stc > 0.28))).astype(float)
        cut = (u > split) & (stc < 0.12 + 1.5 * (u - split)); a[cut] = 0; a[:, -int(W * 0.01):] = 0
        base = np.array(root_c) * (1 - u[..., None] ** 0.8) + np.array(tip_c) * (u[..., None] ** 0.8)
        L = 0.55 + 0.6 * stc ** 1.2 + 0.1 * (1 - d * 2)
        col = base * L[..., None]
        out[r * h:(r + 1) * h, :, :3] = np.clip(col, 0, 1); out[r * h:(r + 1) * h, :, 3] = a
    return out
def braid_tex(W, Hh, N=22):
    """a three-strand braid seen from any side: four columns of lobes round the tube (t = around), alternating half a lobe along
    the braid (s) and leaning left / right, so each pair reads as the braid's V; darker crossing gaps"""
    yy, xx = np.mgrid[0:Hh, 0:W]; s = (xx + 0.5) / W; t = (yy + 0.5) / Hh
    L = np.zeros((Hh, W))
    for k in range(5):
        tc = 0.125 + 0.25 * (k % 4) + (1.0 if k == 4 else 0.0) - (0 if k < 4 else 1.0) * 0
        tc = (0.125 + 0.25 * k) % 1.0 if k < 4 else -0.125
        ph0 = 0.5 * (k % 2); lean = 1.0 if k % 2 == 0 else -1.0
        ph = (s * N + ph0) % 1.0 - 0.5; dt = (t - tc) * 4.0                  # dt: -0.5 .. 0.5 across the column
        a = ph - lean * dt * 0.55; r2 = (a / 0.58) ** 2 + (dt / 0.62) ** 2
        L = np.maximum(L, np.clip(1 - r2, 0, 1) ** 0.55)
    strand = 0.10 * np.sin((s * N * 7 + t * 40) * np.pi)
    col = np.array(BRAID_COL) * np.clip(0.28 + 0.80 * L + strand * L, 0.10, 1.2)[..., None]
    return np.clip(col, 0, 1)
def gold_tex(W, Hh, silver=False):
    yy, xx = np.mgrid[0:Hh, 0:W]; t = yy / Hh; s = xx / W
    L = 0.55 + 0.4 * np.cos((t - 0.35) * 5.0) + 0.06 * np.sin(s * 60)
    c = np.array([0.80, 0.80, 0.82]) if silver else np.array([0.95, 0.70, 0.22])
    # engraved bands
    L *= 1 - 0.35 * (np.abs(np.sin(s * np.pi * 6)) < 0.08)
    return np.clip(c * L[..., None], 0, 1)
MOH_COLS = ((0.75, 0.20, 0.04), (1.0, 0.80, 0.22))     # roots, tips (the Slayer's flame)
BRD_COLS = ((0.80, 0.30, 0.07), (1.0, 0.62, 0.22))
BRAID_COL = (0.90, 0.40, 0.11)
def paint(A):
    x0, y0, x1, y1 = R_MOH; A[y0:y1, x0:x1] = strands(x1 - x0, y1 - y0, 2, MOH_COLS[0], MOH_COLS[1], 11, n=320)
    x0, y0, x1, y1 = R_BRD; A[y0:y1, x0:x1] = strands(x1 - x0, y1 - y0, 2, BRD_COLS[0], BRD_COLS[1], 12, n=300, split=0.88, taper=0.45, core=0.78)
    x0, y0, x1, y1 = R_BRAID; A[y0:y1, x0:x1, :3] = braid_tex(x1 - x0, y1 - y0); A[y0:y1, x0:x1, 3] = 1
    x0, y0, x1, y1 = R_GOLD; A[y0:y1, x0:x1, :3] = gold_tex(x1 - x0, y1 - y0); A[y0:y1, x0:x1, 3] = 1
    x0, y0, x1, y1 = R_SILV; A[y0:y1, x0:x1, :3] = gold_tex(x1 - x0, y1 - y0, True); A[y0:y1, x0:x1, 3] = 1
    return A
