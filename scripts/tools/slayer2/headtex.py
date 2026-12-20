"""the Slayer's HEAD atlas (2048 RGBA): skin by the head grid's (u, v), ears, eyes; hair / braid / gold regions added by hairgen"""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np, math
from scipy import ndimage
import headgen as H, skintex
def g(x, mu, s): return np.exp(-((x - mu) / s) ** 2)
CREST = True        # the Slayer's shaved mohawk strip (the Thane: False - under his helm)
TATTOO = True       # the scalp tattoos
def skin_region(res=1024, seed=4):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:res, 0:res] + 0.5
    u = xx / res * 360 - 180; i = yy / res * (H.NV + 3); VE = np.vectorize(H.vend)(u); v = np.where(i <= H.NV, i / H.NV * VE, VE + (i - H.NV) * 6)
    au = np.abs(u)
    L = 0.58 + 0.05 * ndimage.gaussian_filter(rng.random((res, res)), 18)                   # mottling
    import dwarf_slayer_gen as S
    det, sp = S.ogre_skin(res); L = L + 0.018 * ndimage.gaussian_filter(det, 1.0)
    pores = ndimage.gaussian_filter(rng.random((res, res)), 0.7); pores = (pores - pores.mean()) / (pores.std() + 1e-9); L = L + 0.025 * pores
    # shading by form (soft AO)
    L -= 0.28 * g(v, 93, 6) * g(au, 23, 10)                     # eye sockets
    L -= 0.10 * g(v, 100, 6) * g(au, 30, 8) - 0.08 * g(v, 104, 6) * g(au, 40, 10)   # under-eye / cheek light
    L -= 0.10 * g(v, 88, 3) * g(au, 0, 40)                      # under the brow ridge
    L += 0.06 * g(v, 82, 4) * g(au, 0, 40)                      # the brow ridge catches light
    L -= 0.15 * g(v, 114, 2.5) * g(au, 0, 10)                   # under the nose tip
    L -= 0.12 * (v > 140) * np.clip((v - 140) / 12, 0, 1)      # under the jaw / neck in shadow
    col = skintex.pale(np.clip(L, 0, 1))
    fr = (rng.random((res, res)) < 0.004).astype(float); fr = np.clip(ndimage.gaussian_filter(fr, 1.1) * 9, 0, 1) * (v < 115)
    col = col * (1 - 0.35 * fr[..., None]) + np.array([0.62, 0.30, 0.15]) * 0.35 * fr[..., None]
    red = 0.45 * g(v, 104, 8) * g(au, 36, 12) + 0.6 * g(v, 104, 9) * g(au, 0, 9) + 0.25 * g(v, 84, 6) * g(au, 0, 25)
    col = col * (1 - 0.25 * red[..., None]) + np.array([0.80, 0.36, 0.30]) * 0.25 * red[..., None]
    # lips (under the moustache): a dark red line
    lip = g(v, 121, 1.6) * g(au, 0, 14); col = col * (1 - 0.6 * lip[..., None]) + np.array([0.45, 0.16, 0.14]) * 0.6 * lip[..., None]
    # shaved scalp: a fine orange stubble on the crest (the mohawk's root strip, |u| < 14) and faint everywhere above the ears
    # the mohawk's root strip along the midline (|x| < ~3 units): front from the hairline over the top, down the back
    ur, vr = np.radians(u), np.radians(v); xs = np.abs(np.sin(vr) * np.sin(ur))
    crest = np.clip(1 - xs / 0.26, 0, 1) * (((au < 90) & (v < 44)) | ((au >= 90) & (v < 128)))
    st = rng.random((res, res)); stub = (st > 0.55) * (0.5 * crest + 0.16 * (v < 100) * (crest < 0.1) * ((au > 60) | (v < 40)))
    if CREST:
        col = col * (1 - 0.5 * stub[..., None]) + np.array([0.70, 0.28, 0.08]) * 0.5 * stub[..., None]
        col = col * (1 - 0.7 * crest[..., None]) + np.array([0.60, 0.21, 0.05]) * 0.7 * crest[..., None]
    # tribal tattoos on the sides of the scalp: interlocking curls (dark blue-grey ink)
    ink = np.zeros((res, res))
    for sgn in (-1, 1):
        cu, cv = sgn * 78, 58
        du, dv = (u - cu), (v - cv); rr = np.hypot(du, dv * 1.2); th = np.arctan2(dv, du * sgn)
        spiral = np.abs(np.sin(rr / 3.2 - th * 1.0)) < 0.18
        ink += spiral * (rr < 22) * (rr > 4)
        band = (np.abs(v - (36 + 0.25 * (au - 40))) < 1.6) * (au > 30) * (au < 120)
        ink += band
        for k in range(5):
            ink += (np.hypot(u - (cu + sgn * (-18 + 9 * k)), v - 90 + 0.12 * k) < 1.5)
    ink = ndimage.gaussian_filter(np.clip(ink, 0, 1), 0.8)
    if not TATTOO: ink = ink * 0
    col = col * (1 - 0.7 * ink[..., None]) + np.array([0.16, 0.20, 0.26]) * 0.7 * ink[..., None]
    return np.clip(col, 0, 1)
def ear_region(w=256, h=256):
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None] if False else np.mgrid[0:h, 0:w]
    x = (xx + 0.5) / w - 0.5; y = (yy + 0.5) / h - 0.5
    rr = np.hypot(x / 0.5, y / 0.5)
    L = 0.62 - 0.25 * np.exp(-((rr - 0.25) / 0.18) ** 2) + 0.05 * np.exp(-((rr - 0.85) / 0.1) ** 2)
    col = skintex.pale(np.clip(L, 0, 1)); red = np.exp(-((rr - 0.9) / 0.2) ** 2) * 0.5
    col = col * (1 - 0.3 * red[..., None]) + np.array([0.82, 0.38, 0.32]) * 0.3 * red[..., None]
    return col
def eye_region(w=256, h=256):
    yy, xx = np.mgrid[0:h, 0:w]; x = (xx + 0.5) / w - 0.5; y = (yy + 0.5) / h - 0.5; r = np.hypot(x, y) / 0.45   # 1 = the eyeball's edge
    col = np.ones((h, w, 3)) * np.array([0.90, 0.86, 0.80])
    col = col * (1 - 0.35 * np.clip(r - 0.5, 0, 1)[..., None])
    iris = r < 0.36; ring = (r > 0.30) & (r < 0.36)
    ang = np.arctan2(y, x); fib = 0.85 + 0.15 * np.sin(ang * 40)
    col[iris] = (np.array([0.36, 0.50, 0.58]) * fib[..., None])[iris]; col[ring] = np.array([0.15, 0.20, 0.24])
    col[r < 0.15] = 0.04
    hl = np.exp(-(((x + 0.06) ** 2 + (y + 0.07) ** 2) / 0.0012)); col = col + 0.8 * hl[..., None]
    return np.clip(col, 0, 1)
def atlas():
    A = np.zeros((2048, 2048, 4)); A[..., 3] = 1
    A[0:1024, 0:1024, :3] = skin_region()
    x0, y0, x1, y1 = H.EAR; A[y0:y1, x0:x1, :3] = ear_region(x1 - x0, y1 - y0)
    x0, y0, x1, y1 = H.EYE; A[y0:y1, x0:x1, :3] = eye_region(x1 - x0, y1 - y0)
    return A
if __name__ == '__main__':
    from PIL import Image
    A = atlas(); Image.fromarray((A * 255).astype(np.uint8)).save('/home/claude/work/slayer/head_atlas.png')
    Image.fromarray((A[:1024, :1024, :3] * 255).astype(np.uint8)).resize((512, 512)).save('/home/claude/work/slayer/head_skin_s.png')
