"""Tiny software renderer: textured, z-buffered, simple lighting. Model space: +Y up, units ~1 cm."""
import io, math, numpy as np
from PIL import Image
from smf import read_smf
_tc = {}
def texture(pack, name):
    if not name: return None
    base = name.rsplit('.', 1)[0]
    if base.lower() in _tc: return _tc[base.lower()]
    d = pack.read(base + '.dds')
    im = None
    if d:
        try: im = np.asarray(Image.open(io.BytesIO(d)).convert('RGBA')).astype(np.float32) / 255
        except Exception as e: print('texture', base, e)
    _tc[base.lower()] = im; return im
def render(pack, objs, W, H, yaw, pitch=8, focus=None, dist=None, bg=(38, 40, 46)):
    allv = np.concatenate([o['verts'] for o in objs if not o['marker']])
    lo, hi = allv.min(0), allv.max(0)
    if focus is None: focus = ((lo + hi) / 2, (hi - lo).max() * 0.62)
    c, rad = focus
    a, b = math.radians(yaw), math.radians(pitch)
    fwd = np.array([math.sin(a) * math.cos(b), -math.sin(b), math.cos(a) * math.cos(b)])  # camera looks along fwd
    eye = c - fwd * (dist or rad * 3.2)
    right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
    f = (H / 2) / math.tan(math.radians(18))
    img = np.zeros((H, W, 3), np.float32); img[:] = np.array(bg) / 255
    zb = np.full((H, W), np.inf, np.float32)
    L = np.array([-0.4, 0.75, -0.55]); L /= np.linalg.norm(L)
    for o in objs:
        if o['marker'] or len(o['tris']) == 0: continue
        tx = texture(pack, o['tex'])
        v = o['verts'] - eye
        cx, cy, cz = v @ right, v @ up, v @ fwd
        sx = W / 2 + f * cx / cz; sy = H / 2 - f * cy / cz
        for t in o['tris']:
            i0, i1, i2 = t
            z0, z1, z2 = cz[i0], cz[i1], cz[i2]
            if min(z0, z1, z2) <= 1: continue
            x0, y0, x1, y1, x2, y2 = sx[i0], sy[i0], sx[i1], sy[i1], sx[i2], sy[i2]
            minx, maxx = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, W - 1)
            miny, maxy = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, H - 1)
            if minx > maxx or miny > maxy: continue
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9: continue
            n = np.cross(o['verts'][i1] - o['verts'][i0], o['verts'][i2] - o['verts'][i0]); nl = np.linalg.norm(n)
            if nl == 0: continue
            n /= nl
            shade = 0.38 + 0.62 * abs(float(n @ L))
            X, Y = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
            w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
            w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any(): continue
            iz = w0 / z0 + w1 / z1 + w2 / z2; z = 1 / iz
            ys, xs = np.nonzero(m); ys0 = ys + miny; xs0 = xs + minx
            zz = z[m]; ok = zz < zb[ys0, xs0]
            if not ok.any(): continue
            ys0, xs0, ys, xs = ys0[ok], xs0[ok], ys[ok], xs[ok]
            if tx is not None:
                uv = o['uvs']; ww0, ww1, ww2 = w0[ys, xs] / z0, w1[ys, xs] / z1, w2[ys, xs] / z2
                zz2 = z[ys, xs]
                u = (ww0 * uv[i0, 0] + ww1 * uv[i1, 0] + ww2 * uv[i2, 0]) * zz2
                vv = (ww0 * uv[i0, 1] + ww1 * uv[i1, 1] + ww2 * uv[i2, 1]) * zz2
                th, tw = tx.shape[:2]
                tu = (np.mod(u, 1) * tw).astype(int).clip(0, tw - 1); tv = (np.mod(vv, 1) * th).astype(int).clip(0, th - 1)
                col = tx[tv, tu]
                keep = col[:, 3] > 0.35
                ys0, xs0, col = ys0[keep], xs0[keep], col[keep]
                rgb = col[:, :3] * shade
                zb[ys0, xs0] = zz[ok][keep]
            else:
                rgb = np.array([0.7, 0.7, 0.7]) * shade; zb[ys0, xs0] = zz[ok]
            img[ys0, xs0] = rgb
    return Image.fromarray((img.clip(0, 1) * 255).astype(np.uint8))
