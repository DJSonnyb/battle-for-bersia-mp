"""the Slayer's bare hands on the dwarf hand island (the same layout as dwarf_hands: back of the hand, knuckles at the 4 old studs,
fingers between the old finger gaps, thumb pieces, palm): knuckles, finger separations, joint creases, nails, tendons, veins, hair,
palm lines - painted over the shaded skin (only texels under hand triangles)"""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np, math
from scipy import ndimage
import dwarf_hands as DH, skintex
OX, OY = DH.OX, DH.OY
def paint(col, mask, seed=5):
    res = col.shape[0]; k = res / 1024; S = 4
    x0, y0, x1, y1 = OX + 40, OY + 35, OX + 330, OY + 192
    X0, Y0, X1, Y1 = [int(round(v * k)) for v in (x0, y0, x1, y1)]
    h, w = (Y1 - Y0) * S, (X1 - X0) * S
    yy, xx = np.mgrid[0:h, 0:w].astype(float); cx = (x0 + xx / (S * k)) - OX; cy = (y0 + yy / (S * k)) - OY
    src = np.kron(col[Y0:Y1, X0:X1], np.ones((S, S, 1)))[:h, :w]
    rng = np.random.default_rng(seed)
    dark = np.zeros((h, w)); lite = np.zeros((h, w)); nail = np.zeros((h, w)); red = np.zeros((h, w)); vein = np.zeros((h, w))
    def line_h(yc, xa, xb, wdt=0.6, amt=1.0, curve=0.0):
        m = (cx > xa) & (cx < xb); yl = yc + curve * ((cx - (xa + xb) / 2) / ((xb - xa) / 2 + 1e-6)) ** 2
        d = cy - yl; dark[m] = np.maximum(dark[m], amt * np.exp(-(d[m] / wdt) ** 2)); lite[m] = np.maximum(lite[m], 0.5 * amt * np.exp(-((d[m] - 1.4) / 0.9) ** 2))
    gaps = (85, 117, 142, 165, 205)
    # finger separations: deep shadow lines
    for gx in gaps[1:-1]:
        m = (cy > 112) & (cy < 186); d = cx - gx; dark[m] = np.maximum(dark[m], np.exp(-(d[m] / 1.1) ** 2))
    for a, b in zip(gaps[:-1], gaps[1:]):
        mid = (a + b) / 2; wd = (b - a)
        m = (cx > a) & (cx < b) & (cy > 112) & (cy < 186); u = (cx - a) / wd
        lite[m] = np.maximum(lite[m], 0.35 * np.sin(np.pi * u[m]) ** 3)                          # rounded fingers
        for yc in (136.0, 158.0):                                                                  # joint creases: 2-3 wrinkles
            for o in (-1.2, 0.0, 1.2): line_h(yc + o + rng.normal(0, 0.3), a + 3, b - 3, 0.35, 0.55, curve=-1.0)
        # nail near the tip
        nx = np.abs(cx - mid) / (wd * 0.32); ny = (cy - 176.0) / 6.0
        nm = (nx ** 2 + np.clip(ny, -1, None) ** 2 < 1) & (cy > 170) & (cy < 183)
        nail[nm] = 1
        rim = np.abs(np.sqrt(nx ** 2 + np.clip(ny, -1, None) ** 2) - 1) < 0.12
        dark[rim & (cy > 170) & (cy < 183)] = np.maximum(dark[rim & (cy > 170) & (cy < 183)], 0.6)
        # knuckle: a bump with folds
        kx = mid; ky = 107.0; r = np.hypot((cx - kx) / 7.0, (cy - ky) / 5.0)
        lite = np.maximum(lite, 0.45 * np.clip(1 - r, 0, 1) * (cy < ky + 1)); red = np.maximum(red, 0.35 * np.clip(1 - r, 0, 1))
        for o in (-2.0, 0.0, 2.0):
            arc = np.abs(np.hypot((cx - kx) / 6.0, (cy - ky - 1.5) / 3.0) - 0.7 - o * 0.08) < 0.05
            dark[arc & (np.abs(cx - kx) < 5)] = np.maximum(dark[arc & (np.abs(cx - kx) < 5)], 0.45)
    # back of the hand: tendons to each knuckle, veins, sparse hair
    for a, b in zip(gaps[:-1], gaps[1:]):
        mid = (a + b) / 2; m = (cy > 45) & (cy < 101); d = cx - (145 + (mid - 145) * (cy - 45) / 60)
        lite[m] = np.maximum(lite[m], 0.25 * np.exp(-(d[m] / 2.2) ** 2))
    for k_ in range(3):
        x_ = 120 + 25 * k_ + 6 * np.sin(cy / 9.0 + k_ * 2); m = (cy > 48) & (cy < 98)
        vein[m] = np.maximum(vein[m], np.exp(-((cx[m] - x_[m]) / 1.0) ** 2) * 0.8)
    hair = np.zeros((h, w))
    for _ in range(140):
        hx = rng.uniform(90, 200); hy = rng.uniform(45, 100); ang = rng.uniform(-0.4, 0.4) + math.pi / 2; L = rng.uniform(2.5, 4.5)
        dxv = cx - hx; dyv = cy - hy; t = dxv * math.cos(ang) + dyv * math.sin(ang); pp = -dxv * math.sin(ang) + dyv * math.cos(ang)
        hm = (np.abs(t) < L / 2) & (np.abs(pp) < 0.35); hair[hm] = 0.8
    # thumb pieces: crease + nail
    for ta, tb in ((44, 84), (292, 325)):
        for o in (-1.0, 0.0, 1.0): line_h(118 + o, ta + 4, tb - 4, 0.35, 0.5, curve=1.0)
        nm = (np.hypot((cx - (ta + tb) / 2) / ((tb - ta) * 0.3), (cy - 143) / 6.5) < 1); nail[nm] = 1
    # palm: three lines
    m = (cx > 210) & (cx < 290)
    for (ya, yb, xa) in ((70, 120, 215), (60, 95, 225), (90, 150, 250)):
        tt = np.clip((cy - ya) / (yb - ya), 0, 1); xl = xa + 40 * np.sin(tt * 1.6) ; d = (cx - xl)
        mm = m & (cy > ya) & (cy < yb); dark[mm] = np.maximum(dark[mm], 0.7 * np.exp(-(d[mm] / 0.8) ** 2))
    out = src.copy()
    out = out * (1 + 0.12 * lite[..., None]); out = out * (1 - 0.18 * red[..., None]) + np.array([0.80, 0.38, 0.30]) * 0.18 * red[..., None]
    out = out * (1 - 0.30 * vein[..., None]) + np.array([0.42, 0.30, 0.40]) * 0.30 * vein[..., None]
    out = out * (1 - 0.55 * dark[..., None]) + np.array([0.30, 0.12, 0.08]) * 0.55 * dark[..., None]
    nc = np.array([0.90, 0.70, 0.62]) * (0.85 + 0.15 * np.cos((cy - 176) / 4))[..., None]
    out = out * (1 - 0.85 * nail[..., None]) + nc * 0.85 * nail[..., None]
    out = out * (1 - 0.7 * hair[..., None]) + np.array([0.75, 0.30, 0.08]) * 0.7 * hair[..., None]
    o = out.reshape(h // S, S, w // S, S, 3).mean((1, 3))
    mk = mask[Y0:Y1, X0:X1]; blk = col[Y0:Y1, X0:X1]; blk[mk] = np.clip(o, 0, 1)[mk]
    return col
