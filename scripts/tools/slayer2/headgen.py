"""Slayer head (bind pose, dwarf model space, +y up, +z front): skull + features as a lat-long grid around C, a nose, eyes, ears,
the neck down into the torso. Every vertex: pos, normal, uv (0..1 in the HEAD atlas), bone weights."""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np, math
C = np.array([0.0, 144.0, 8.0])
A_X, B_UP, B_DN, C_F, C_B = 12.2, 10.6, 14.5, 12.0, 11.4     # half width, up, down (jaw), front, back
NU, NV, V_END = 96, 64, 150.0                                # grid (azimuth, polar from the top), the head's last ring (deg)
# atlas (2048): head skin (0,0)-(1024,1024) by (u, v) of the grid; ears (1792,768)-(2048,1024); eyes (1024,768)-(1280,1024)
def g(x, mu, s): return np.exp(-((x - mu) / s) ** 2)
def base_dir(u, v):
    """unit-ish direction for azimuth u (deg, 0 = front, + = model +x) and polar v (deg from the top)"""
    ur, vr = math.radians(u), math.radians(v)
    return np.array([math.sin(vr) * math.sin(ur), math.cos(vr), math.sin(vr) * math.cos(ur)])
def radius(u, v):
    d = base_dir(u, v)
    by = B_UP if d[1] > 0 else B_DN; cz = C_F if d[2] > 0 else C_B
    r = 1.0 / math.sqrt((d[0] / A_X) ** 2 + (d[1] / by) ** 2 + (d[2] / cz) ** 2)
    au = abs(u)
    r += 1.9 * g(v, 83, 4.5) * g(au, 0, 42)                       # heavy brow ridge
    r += 0.8 * g(v, 80, 6) * g(au, 0, 12)                         # the brow's centre
    r -= 1.9 * g(v, 93, 5.5) * g(au, 23, 9)                       # eye sockets
    r += 1.1 * g(v, 104, 7) * g(au, 38, 10)                       # cheekbones
    r -= 0.7 * g(v, 80, 9) * g(au, 62, 10)                        # temples
    r += 1.3 * g(v, 118, 12) * g(au, 0, 40)                       # muzzle / upper lip mass
    r += 1.6 * g(v, 130, 12) * g(au, 35, 28)                      # broad jaw (under the beard)
    r -= 0.8 * g(v, 140, 12) * g(au, 180, 50)                     # the back of the neck
    # the nose: a bridge down from the brow and a big round tip with nostril wings
    r += 1.6 * g(au, 0, 4.0) * (g(v, 92, 6) + 0.6 * g(v, 98, 5))
    r += 3.2 * g(au, 0, 9.0) * g(v, 105, 8.0) + 2.2 * g(au, 0, 6.0) * g(v, 106, 5.0)   # a round, bulbous tip
    r += 2.0 * g(au, 9.5, 4.0) * g(v, 109, 4.0)                    # nostril wings
    r -= 0.9 * g(au, 0, 3.0) * g(v, 113, 2.0)                      # under the tip (the septum line)
    return r
def surf(u, v): return C + base_dir(u, v) * radius(u, v)
class Mesh:
    def __init__(s): s.P, s.N, s.UV, s.W, s.T = [], [], [], [], []
    def v(s, p, n, uv, w):
        s.P.append(np.asarray(p, float)); n = np.asarray(n, float); s.N.append(n / (np.linalg.norm(n) + 1e-12)); s.UV.append(uv); s.W.append(w)
        return len(s.P) - 1
    def tri(s, a, b, c, out=None):
        P = s.P; cr = np.cross(P[b] - P[a], P[c] - P[a])
        if out is not None and cr @ out < 0: a, c = c, a
        s.T.append((a, b, c))
HEAD = [('Bip01 Head', 1.0)]
def neckw(y):
    a = float(np.clip((y - 128.0) / 6.0, 0, 1)); return [('Bip01 Head', a), ('Bip01 Spine2', 1 - a)] if 0 < a < 1 else ([('Bip01 Head', 1.0)] if a >= 1 else [('Bip01 Spine2', 1.0)])
NECK_RINGS = []     # USER 11:46: no neck tube in a hole - the torso's trapezius climbs to the skull base and ends ON the head's edge
def vend(u):
    """the head grid's last ring (polar deg) at azimuth u: the chin at the front, the skull base at the back"""
    a = float(np.clip((abs(u) - 70) / 80, 0, 1)); a = a * a * (3 - 2 * a); return 150.0 - 34.0 * a
LAST_RING = None
def skull(m, opening=None):
    global LAST_RING
    us = np.linspace(-180, 180, NU + 1)
    G = np.array([[surf(u, vend(u) * i / NV) for u in us] for i in range(NV + 1)])
    LAST_RING = G[-1].copy()
    # neck rings below the head: towards an ellipse (rx 7.6, rz 7.0) round (0, y, 5.5), down into the torso
    neck = []
    def ell(u, y, rx, rzf, rzb):
        ur = math.radians(u); rz = rzf if math.cos(ur) > 0 else rzb
        return np.array([rx * math.sin(ur), y, 5.3 + rz * math.cos(ur)])
    def open_pt(u):
        """the orc body's neck opening at azimuth u (about (0, 5.3)), interpolated round its loop"""
        a = np.degrees(np.arctan2(opening[:, 0], opening[:, 2] - 5.3)); o = np.argsort(a); a = a[o]; P = opening[o]
        a = np.r_[a - 360, a, a + 360]; P = np.r_[P, P, P]
        return np.array([np.interp(u, a, P[:, k]) for k in range(3)])
    for k in range(len(NECK_RINGS) if opening is None else 4):
        ring = []
        for j, u in enumerate(us):
            if opening is None: p = ell(u, *NECK_RINGS[k])
            else:
                e = open_pt(u); h = G[-1][j]
                if k == 0: p = h + (e - h) * np.array([0.35, 0.45, 0.35])       # bulging a little out of the line
                elif k == 1: p = h + (e - h) * np.array([0.75, 0.8, 0.75])
                elif k == 2: p = e                                              # exactly the body's edge: no gap, no shelf
                else: p = e * np.array([0.85, 1, 0.85]) + np.array([0, -6.0, 0.15 * 5.3]) 
            ring.append(p)
        neck.append(ring)
    if neck: G = np.concatenate([G, np.array(neck)], 0)
    R_, C_ = G.shape[:2]; NR = R_ - 1 - NV
    gi = np.gradient(G, axis=0); gj = np.gradient(G, axis=1); N = np.cross(gi, gj)
    N *= np.sign(np.einsum('ijk,ijk->ij', N, G - C))[..., None] + 1e-9
    zero = np.linalg.norm(N, axis=-1) < 1e-9                       # the top row meets at the pole: no surface direction there
    N[zero] = (G - C)[zero]
    idx = np.zeros((R_, C_), int)
    for i in range(R_):
        for j in range(C_):
            uv = (j / (C_ - 1), i / (NV + 3))
            idx[i, j] = m.v(G[i, j], N[i, j], (uv[0] * 0.5, uv[1] * 0.5), neckw(G[i, j][1]) if (i > NV - 2 and NR > 0) else HEAD)
    for i in range(R_ - 1):
        for j in range(C_ - 1):
            a, b, c, d = idx[i, j], idx[i, j + 1], idx[i + 1, j], idx[i + 1, j + 1]
            out = G[i, j] - C; m.tri(a, c, b, out); m.tri(b, c, d, out)
    return G
def head_uv(p):
    """the skin atlas uv of a point near the head (by its direction from C): for the nose / ears to share the face's paint"""
    d = p - C; u = math.degrees(math.atan2(d[0], d[2])); v = math.degrees(math.acos(np.clip(d[1] / np.linalg.norm(d), -1, 1)))
    return ((u + 180) / 360 * 0.5, min(v, vend(u)) / vend(u) * (NV / (NV + 3)) * 0.5)
def nose(m):
    """bulbous dwarf nose: bridge from between the brows to a round tip, nostril wings"""
    top = surf(0, 86) - np.array([0, 0, 0.6]); tip = surf(0, 108) + np.array([0, -0.8, 5.6])
    prof = [];  K = 12
    for k in range(K + 1):
        t = k / K
        p = top * (1 - t) + tip * t + np.array([0, 0, 1.2 * math.sin(math.pi * t) * 0.6])
        w = 1.4 + 1.6 * t ** 2.2; h = 1.0 + 1.4 * t ** 2                 # half width / half depth of the section
        prof.append((p, w, h))
    NA = 14; rings = []
    for p, w, h in prof:
        rings.append([p + np.array([w * math.cos(a), h * 0.35 * math.sin(a), h * math.sin(a)]) for a in np.linspace(-math.pi * 0.05, math.pi * 1.05, NA)])
    # the bulb: a ball at the tip
    bc = tip + np.array([0, 0.2, -0.6]); br = (3.0, 2.6, 2.4)
    idx = []
    for ring in rings:
        idx.append([m.v(q, q - (prof[0][0] * 0 + q * 0 + np.array([0, q[1] - q[1], -1]) * -1), head_uv(q), HEAD) for q in ring])
    for i in range(len(rings) - 1):
        for j in range(NA - 1):
            a, b, c, d = idx[i][j], idx[i][j + 1], idx[i + 1][j], idx[i + 1][j + 1]
            m.tri(a, c, b, np.array([0, 0, 1.0])); m.tri(b, c, d, np.array([0, 0, 1.0]))
    ellipsoid(m, bc, br, 12, 10, lambda q: head_uv(q), HEAD)
    for sx in (-1, 1): ellipsoid(m, tip + np.array([sx * 2.6, -1.4, -2.0]), (1.5, 1.1, 1.6), 8, 6, lambda q: head_uv(q), HEAD)
    return tip
def ellipsoid(m, c, r, nu, nv, uvf, w, rot=None):
    idx = []
    for i in range(nv + 1):
        th = math.pi * i / nv; row = []
        for j in range(nu + 1):
            ph = 2 * math.pi * j / nu; d = np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)])
            q = d * np.array(r); nn = d / np.array(r)
            if rot is not None: q = q @ rot.T; nn = nn @ rot.T
            row.append(m.v(c + q, nn, uvf(c + q) if callable(uvf) else uvf(i / nv, j / nu), w))
        idx.append(row)
    for i in range(nv):
        for j in range(nu):
            a, b, cc, d = idx[i][j], idx[i][j + 1], idx[i + 1][j], idx[i + 1][j + 1]
            out = m.P[a] - c; m.tri(a, cc, b, out); m.tri(b, cc, d, out)
    return idx
EYE = (1024, 768, 1280, 1024); EAR = (1792, 768, 2048, 1024)
def eyes(m):
    out = []
    for sx in (-1, 1):
        s = surf(sx * 23, 93); n = (s - C) / np.linalg.norm(s - C)
        c = s - n * 0.6 + np.array([0, 0, -0.3])
        # eyeball uv: front pole = the iris centre (atlas EYE region, polar projection)
        def uvf(q, c=c):
            d = (q - c) / 1.7; x0, y0, x1, y1 = EYE
            return ((x0 + (x1 - x0) * (0.5 + 0.45 * d[0])) / 2048, (y0 + (y1 - y0) * (0.5 - 0.45 * d[1])) / 2048)
        ellipsoid(m, c, (1.7, 1.7, 1.7), 12, 10, uvf, HEAD); out.append(c)
    return out
def ears(m, piercings=None):
    for sx in (-1, 1):
        base = surf(sx * 90, 98); n = np.array([sx * 1.0, 0, -0.35]); n /= np.linalg.norm(n)
        # ear frame: up tilted back, out = n
        up = np.array([0, 0.94, -0.34]); fwd = np.cross(n, up) * sx
        R = np.stack([fwd, up, n], 1)                # local (x fwd, y up, z out) -> model
        c = base + n * 0.4 + up * 0.6
        def uvf(q, c=c, R=R):
            l = (q - c) @ R; x0, y0, x1, y1 = EAR
            return ((x0 + (x1 - x0) * np.clip(0.5 + l[0] / 7.6, 0, 1)) / 2048, (y0 + (y1 - y0) * np.clip(0.5 - l[1] / 9.0, 0, 1)) / 2048)
        idx = ellipsoid(m, c, (2.9, 4.1, 1.1), 14, 12, uvf, HEAD, rot=R)
        # cup: push the outer face's centre in
        for row in idx:
            for k in row:
                l = (m.P[k] - c) @ R
                if l[2] > 0: dep = 0.9 * math.exp(-(l[0] ** 2 / 4.0 + l[1] ** 2 / 7.0)); m.P[k] = m.P[k] - n * dep
        if piercings is not None: piercings.append((c, R))
def build(opening=None, ears_on=True):
    m = Mesh(); G = skull(m, opening); tip = surf(0, 106); ey = eyes(m)
    ellipsoid(m, tip + np.array([0, -0.5, -2.0]), (2.5, 2.2, 2.1), 14, 10, lambda q: head_uv(q), HEAD)   # the round tip
    pier = []
    if ears_on: ears(m, pier)
    return m, dict(tip=tip, eyes=ey, piercings=pier)
