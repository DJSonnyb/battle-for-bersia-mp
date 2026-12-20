"""paint the torso region of the HEAD atlas (R_TORSO) from the torso grid G (top row first): form shading by the sculpt, detail"""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np, math
from scipy import ndimage
import torsogen as TG, skintex, skindetail as SD
def paint(A, G, seed=8):
    x0, y0, x1, y1 = TG.R_TORSO; W, H = x1 - x0, y1 - y0
    R_, C_ = G.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; fi = (yy + 0.5) / H * (R_ - 1); fj = (xx + 0.5) / W * (C_ - 1)
    P = np.stack([ndimage.map_coordinates(G[..., k], [fi.ravel(), fj.ravel()], order=1, mode='nearest') for k in range(3)], 1)
    t = (xx.ravel() + 0.5) / W * 360 - 180; y = P[:, 1]; at = np.abs(t)
    # form shading: lit from above-front (the sculpt's slope in height), creases from its negative parts
    sc = lambda yv: np.array([TG.sculpt(a, b) for a, b in zip(yv, t)]) if False else None
    def S(yv): return TG.sculpt(yv, t)
    s0 = S(y); slope = (S(y + 0.8) - S(y - 0.8)) / 1.6
    rng = np.random.default_rng(seed)
    mot = ndimage.gaussian_filter(rng.random((H, W)), 30).ravel(); mot = (mot - mot.mean()) / (mot.std() + 1e-9)
    import dwarf_slayer_gen as S_
    det, _ = S_.ogre_skin(2048); det = det[:H, :W].ravel()
    pores = ndimage.gaussian_filter(rng.random((H, W)), 0.7).ravel(); pores = (pores - pores.mean()) / (pores.std() + 1e-9)
    L = 0.60 - 0.28 * slope * 0 + 0.10 * np.tanh(-slope * 1.2) + 0.13 * np.tanh(np.minimum(s0, 0) * 1.4) + 0.04 * np.tanh(np.maximum(s0, 0))
    L += 0.03 * mot - 0.05 * np.clip((96 - y) / 12, 0, 1) * (at > 60)          # sides of the belly into shadow
    # painted muscle definition: crease lines (dark) with a lit edge above them
    g = TG.g; cr = np.zeros_like(L); lit = np.zeros_like(L)
    def crease(dist, w=0.35, amt=1.0):
        nonlocal cr, lit
        cr = np.maximum(cr, amt * np.exp(-(dist / w) ** 2)); lit = np.maximum(lit, amt * np.exp(-((dist - 0.9) / 0.6) ** 2))
    crease((y - 110.6) / 1.0, 0.45, g(at, 22, 22))                                         # under the pecs
    crease(np.abs(t) * 0.20, 0.35, ((y > 108) & (y < 124)).astype(float))                  # sternum line
    crease(np.abs(t) * 0.20, 0.30, ((y > 86) & (y < 108)) * 0.8)                          # linea alba
    for yl in (94.0, 99.0, 104.0): crease(y - yl, 0.30, g(at, 8, 9) * 0.8)              # ab blocks
    crease((at - 13) * 0.25, 0.30, ((y > 90) & (y < 107)) * 0.6)
    for k in range(4):                                                                     # serratus
        yc = 103 + 3.0 * k; crease((y - yc) - (at - 66) * 0.25, 0.30, g(at, 66, 8) * 0.7)
    dd = np.hypot((at - 90) / 24 * 6.5, y - 123.5); crease(dd - 6.6, 0.40, ((at > 55) & (at < 130)).astype(float) * 0.9)   # deltoids
    crease((at - 160) * 0.25, 0.35, ((y > 110) & (y < 126)) * 0.8)                       # shoulder blades' inner edge
    crease(np.abs(y - 112.0) * 0.6 + 0 * at, 0.0001, 0)                                     # (placeholder)
    lat = 96 + (at - 150) * (-0.62); crease((y - lat) * 0.8, 0.35, ((at > 112) & (at < 152)).astype(float) * 0.7)   # lats' edge
    crease((at - 172) * 0.25, 0.30, ((y > 86) & (y < 104)) * 0.7)                         # lower-back columns
    L = L - 0.16 * cr + 0.05 * lit
    col = skintex.pale(np.clip(L, 0, 1))
    # nipples, navel
    for sx in (-1, 1):
        q = np.hypot(t - sx * 24, (y - 114.5) * 3.2); col = col * (1 - 0.35 * np.clip(1 - q / 3.5, 0, 1)[:, None]) + np.array([0.62, 0.30, 0.25]) * 0.35 * np.clip(1 - q / 3.5, 0, 1)[:, None]
    q = np.hypot(t * 0.9, (y - 92.0) * 3.0); col = col * (1 - 0.6 * np.clip(1 - q / 3.0, 0, 1)[:, None]) + np.array([0.30, 0.12, 0.08]) * 0.6 * np.clip(1 - q / 3.0, 0, 1)[:, None]
    grain = 0.6 * det + 0.5 * pores
    hz = np.clip(1 - at / 22, 0, 1) * ((y > 104) & (y < 126)) * 0.9 + np.clip(1 - at / 6, 0, 1) * ((y > 90) & (y <= 104)) * 0.8
    col = SD.finish(col, P, None, grain, hair_zone=hz)
    A[y0:y1, x0:x1, :3] = col.reshape(H, W, 3); A[y0:y1, x0:x1, 3] = 1
    return A
