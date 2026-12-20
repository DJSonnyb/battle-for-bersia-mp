"""preview renderer closer to the game: smooth (per-vertex normal) shading + specular from the material's spec map
(the engine: texture * light, + spec map * specular). objs: verts, nrm, uvs, tris, tex (RGBA float), spec (gray float or None)"""
import math, numpy as np
from PIL import Image
L_DIR = np.array([-0.45, 0.75, -0.5]); L_DIR = L_DIR / np.linalg.norm(L_DIR)
def render(objs, W, H, yaw, pitch=8, focus=None, bg=(38, 40, 46), amb=0.42, dif=0.70, spk=0.85, shin=22, ss=2, alpha=False):
    """alpha=True: an RGBA picture, the outline's coverage in alpha (box-filtered, colour not premultiplied)"""
    W2, H2 = W * ss, H * ss
    c, rad = focus
    a, b = math.radians(yaw), math.radians(pitch)
    fwd = np.array([math.sin(a) * math.cos(b), -math.sin(b), math.cos(a) * math.cos(b)])
    eye = c - fwd * rad * 3.2
    right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
    f = (H2 / 2) / math.tan(math.radians(18))
    img = np.zeros((H2, W2, 3), np.float32); img[:] = np.array(bg) / 255
    zb = np.full((H2, W2), np.inf, np.float32)
    Lc = L_DIR
    for o in objs:
        tx = o['tex']; sp = o.get('spec'); v = o['verts'] - eye; nr = o['nrm']
        cx, cy, cz = v @ right, v @ up, v @ fwd
        sx = W2 / 2 + f * cx / cz; sy = H2 / 2 - f * cy / cz
        for i0, i1, i2 in o['tris']:
            z0, z1, z2 = cz[i0], cz[i1], cz[i2]
            if min(z0, z1, z2) <= 1: continue
            x0, y0, x1, y1, x2, y2 = sx[i0], sy[i0], sx[i1], sy[i1], sx[i2], sy[i2]
            if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0: continue    # back face (the game culls them)
            minx, maxx = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, W2 - 1)
            miny, maxy = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, H2 - 1)
            if minx > maxx or miny > maxy: continue
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9: continue
            X, Y = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
            w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den; w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den; w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any(): continue
            iz = w0 / z0 + w1 / z1 + w2 / z2; z = 1 / iz
            ys, xs = np.nonzero(m); Y0 = ys + miny; X0 = xs + minx; zz = z[m]; ok = zz < zb[Y0, X0]
            if not ok.any(): continue
            ys, xs, Y0, X0, zz = ys[ok], xs[ok], Y0[ok], X0[ok], zz[ok]
            p0, p1, p2 = w0[ys, xs] / z0 * zz, w1[ys, xs] / z1 * zz, w2[ys, xs] / z2 * zz
            uv = o['uvs']
            u = p0 * uv[i0, 0] + p1 * uv[i1, 0] + p2 * uv[i2, 0]; vv = p0 * uv[i0, 1] + p1 * uv[i1, 1] + p2 * uv[i2, 1]
            if tx.shape[2] == 4:                        # alpha test, as the engine's 1-bit alpha (the Slayer's / Worn look's hair cards)
                th_, tw_ = tx.shape[:2]
                keep = tx[(np.mod(vv, 1) * th_).astype(int).clip(0, th_ - 1), (np.mod(u, 1) * tw_).astype(int).clip(0, tw_ - 1), 3] >= 0.5
                if not keep.all():
                    ys, xs, Y0, X0, zz, p0, p1, p2, u, vv = ys[keep], xs[keep], Y0[keep], X0[keep], zz[keep], p0[keep], p1[keep], p2[keep], u[keep], vv[keep]
                    if not len(zz): continue
            n = p0[:, None] * nr[i0] + p1[:, None] * nr[i1] + p2[:, None] * nr[i2]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            P = p0[:, None] * o['verts'][i0] + p1[:, None] * o['verts'][i1] + p2[:, None] * o['verts'][i2]
            V = eye - P; V /= np.linalg.norm(V, axis=1, keepdims=True); Hh = V + Lc; Hh /= np.linalg.norm(Hh, axis=1, keepdims=True)
            th, tw = tx.shape[:2]; tu = (np.mod(u, 1) * tw).astype(int).clip(0, tw - 1); tv = (np.mod(vv, 1) * th).astype(int).clip(0, th - 1)
            col = tx[tv, tu, :3]
            nd = np.clip(n @ Lc, 0, 1); lit = col * (amb + dif * nd)[:, None]
            if sp is not None:
                sh, sw = sp.shape[:2]; s_ = sp[(np.mod(vv, 1) * sh).astype(int).clip(0, sh - 1), (np.mod(u, 1) * sw).astype(int).clip(0, sw - 1)]
                lit = lit + (spk * s_ * np.clip((n * Hh).sum(1), 0, 1) ** shin * (nd > 0))[:, None]
            img[Y0, X0] = lit; zb[Y0, X0] = zz
    if alpha:
        cov = np.isfinite(zb).astype(np.float32); pm = img.clip(0, 1) * cov[..., None]
        pm = pm.reshape(H, ss, W, ss, 3).mean((1, 3)); cv = cov.reshape(H, ss, W, ss).mean((1, 3))
        rgb = pm / np.maximum(cv, 1e-6)[..., None]
        return Image.fromarray((np.dstack([rgb, cv]).clip(0, 1) * 255).astype(np.uint8), 'RGBA')
    return Image.fromarray((img.clip(0, 1) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
def load(path): return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255
