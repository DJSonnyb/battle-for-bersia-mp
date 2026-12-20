"""a new bare torso for the Slayer on the dwarf skeleton: the old vest's outline (radial profile per height, smoothed, a little
inside) + sculpted muscles; UVs (theta, height) in the HEAD atlas' lower half; weights by distance to the spine / clavicle bones"""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np, math
from scipy import ndimage
CZ = 4.0                                    # the axis the profile is measured round: (0, y, CZ)
Y0, Y1 = 82.0, 132.5
NY, NT = 40, 72
R_TORSO = (0, 1024, 2048, 2048)             # atlas px: x = theta (-180..180), y = height (Y1 at the top .. Y0)
def g(x, mu, s): return np.exp(-((x - mu) / s) ** 2)
def vest_profile(P):
    """P: points sampled on the old torso -> R[iy, it] radial extent on the grid, smoothed"""
    ys = np.linspace(Y0, Y1, NY + 1); ts = np.linspace(-180, 180, NT + 1)
    th = np.degrees(np.arctan2(P[:, 0], P[:, 2] - CZ)); rr = np.hypot(P[:, 0], P[:, 2] - CZ)
    R = np.full((NY + 1, NT + 1), np.nan)
    for i, y in enumerate(ys):
        my = np.abs(P[:, 1] - y) < 2.5
        for j, t in enumerate(ts):
            dt = (th[my] - t + 180) % 360 - 180; m = np.abs(dt) < 9
            if m.sum() >= 3: R[i, j] = np.percentile(rr[my][m], 90)
    # fill holes, smooth (wrap in theta)
    for _ in range(40):
        nanm = np.isnan(R)
        if not nanm.any(): break
        Rp = np.where(nanm, 0, R); W = (~nanm).astype(float)
        num = ndimage.uniform_filter(Rp, 3, mode='wrap'); den = ndimage.uniform_filter(W, 3, mode='wrap')
        R = np.where(nanm & (den > 0), num / np.maximum(den, 1e-9), R)
    R = ndimage.gaussian_filter(R, (1.6, 1.4), mode=('nearest', 'wrap'))
    return ys, ts, R
def sculpt(y, t):
    """radius change (units) for height y, angle t (deg, 0 = front, + = model +x)"""
    at = np.abs(t); d = 0.0
    d += 2.9 * g(at, 26, 17) * g(y, 117, 5.5)                  # pecs
    d -= 1.3 * g(at, 22, 26) * g(y, 110.5, 1.8)                 # the pecs' lower edge
    d -= 0.7 * g(at, 0, 4) * g(y, 115, 9)                       # sternum
    d -= 0.5 * g(at, 0, 3.5) * (g(y, 98, 10))                   # linea alba
    d -= 0.45 * g(at, 8, 9) * (g(y, 104, 1.2) + g(y, 99, 1.2) + g(y, 94, 1.2))  # ab lines (soft on the belly)
    d += 0.5 * g(at, 70, 10) * (g(y, 106, 1.5) + g(y, 110, 1.5)) # serratus
    d += 1.0 * g(at, 72, 16) * g(y, 90, 6)                      # obliques
    d -= 1.0 * g(at, 180, 6) * (y > 86) * (y < 132)             # spine groove
    d += 0.7 * g(at, 148, 16) * g(y, 116, 6)                    # shoulder blades
    d += 1.1 * g(at, 112, 18) * g(y, 108, 8)                    # lats
    d += 3.6 * g(at, 90, 24) * g(y, 124, 6.5)                   # deltoids / shoulder caps
    d += 1.4 * g(at, 160, 35) * g(y, 126, 5)                    # trapezius
    d += 0.8 * g(at, 165, 8) * g(y, 98, 10)                     # lower-back columns either side of the spine
    return d
def build(P_old, ring, shrink=0.8):
    """the torso mesh: rings from Y0 (inside the belt) to Y1 (inside the head's neck); top ring pulled to the neck"""
    ys, ts, R = vest_profile(P_old)
    pts = np.zeros((NY + 1, NT + 1, 3))
    for i, y in enumerate(ys):
        for j, t in enumerate(ts):
            r = R[i, j] - shrink + sculpt(y, t); tr = math.radians(t)
            # USER 12:12 (the back of the shoulder "still jutting out"): the upper back curves forward from y 102 up, most behind
            r -= 3.2 * float(np.clip((y - 102.0) / 16.0, 0, 1)) ** 1.6 * float(g(abs(t), 160, 45))
            pts[i, j] = (r * math.sin(tr), y, CZ + r * math.cos(tr))
    # the top (USER 11:46: "his head ... looks like its being swallowed by a circular hole"; the orc infantry's neck goes into its
    # shoulders): from YS the trapezius climbs - a concave slope - and the last row lies exactly on the head's lower edge (ring: the
    # chin at the front, the skull base at the back), one surface with the head
    YS = 118.0; iS = int(np.argmin(np.abs(ys - YS))); sh = pts[iS].copy()
    ra = np.degrees(np.arctan2(ring[:, 0], ring[:, 2] - CZ)); o = np.argsort(ra); ra = ra[o]; RP = ring[o]
    ra = np.r_[ra - 360, ra, ra + 360]; RP = np.r_[RP, RP, RP]
    top = np.array([[np.interp(t, ra, RP[:, k]) for k in range(3)] for t in ts])
    global N_UP
    n_up = len(ys) - 1 - iS; N_UP = n_up
    for k in range(1, n_up + 1):
        s = k / n_up; i = iS + k
        for j, t in enumerate(ts):
            q = top[j]; p0 = sh[j]; tr = math.radians(t)
            rq = math.hypot(q[0], q[2] - CZ); r0 = math.hypot(p0[0], p0[2] - CZ)
            side = float(g(abs(t), 90, 38))                    # 1 at the shoulders: a dome over the arm; 0 front / back: the traps' slope
            pe = 1.2 * (1 - side) + 2.6 * side; qe = 1.8 * (1 - side) + 0.9 * side
            f = (1 - s ** pe) ** qe; h = s ** (1 - 0.5 * side)
            y = YS + (q[1] - YS) * h
            r = rq + (r0 - rq) * f + sculpt(y, t) * f * 0.9
            ang = math.atan2(q[0], q[2] - CZ) * s + math.atan2(p0[0], p0[2] - CZ) * (1 - s) if abs(math.atan2(q[0], q[2] - CZ) - math.atan2(p0[0], p0[2] - CZ)) < math.pi else tr
            pts[i, j] = (r * math.sin(ang), y, CZ + r * math.cos(ang))
        if k == n_up: pts[i] = top
    # USER 12:07 ("a sharp point" at the back of the shoulder, side profile): relax the upper rows (the dome / traps / shoulder-blade
    # meeting) - Laplacian passes, wrap round, the head's edge (last row) and the rows below the chest stay
    lo = max(iS - 6, 1)
    for _ in range(10):
        Q = pts.copy()
        for i in range(lo, NY):
            nbr = (pts[i - 1] + pts[i + 1] + np.roll(pts[i], 1, 0) + np.roll(pts[i], -1, 0)) / 4
            Q[i] = pts[i] + 0.5 * (nbr - pts[i])
        Q[:, -1] = Q[:, 0]; pts = Q
    return ys, ts, pts[::-1]           # top row first
N_UP = 0
def weights_top(p, Bd, s):
    """the climbing rows: the automatic weights blended into the head (s = 1 on the head's edge)"""
    w = weights(p, Bd); h = s ** 2
    out = {}
    for a, x in w: out[a] = out.get(a, 0) + x * (1 - h)
    out['Bip01 Head'] = out.get('Bip01 Head', 0) + h
    return [(a, x) for a, x in out.items() if x > 1e-4]
BONES = [('Bip01 Pelvis', 'Bip01 Spine'), ('Bip01 Spine', 'Bip01 Spine1'), ('Bip01 Spine1', 'Bip01 Spine2'), ('Bip01 Spine2', 'Bip01 Neck'),
         ('Bip01 L Clavicle', 'Bip01 L UpperArm'), ('Bip01 R Clavicle', 'Bip01 R UpperArm'), ('Bip01 L UpperArm', 'Bip01 L Forearm'),
         ('Bip01 R UpperArm', 'Bip01 R Forearm')]
def weights(p, Bd):
    """automatic weights: inverse distance^4 to each bone segment (bind), top 3, normalised; the spine segments get a reach bonus"""
    ws = []
    for a, b in BONES:
        A = Bd[a][3, :3]; Bv = Bd[b][3, :3]; ab = Bv - A; s = np.clip((p - A) @ ab / (ab @ ab), 0, 1); d = np.linalg.norm(p - (A + ab * s))
        if 'UpperArm' in a: d += 4.0                             # the arm takes over only right at the shoulder
        if 'Clavicle' in a: d += 2.0
        ws.append((a, 1.0 / (d + 1.0) ** 4))
    ws.sort(key=lambda x: -x[1]); ws = ws[:3]; s = sum(w for _, w in ws)
    return [(a, w / s) for a, w in ws]
