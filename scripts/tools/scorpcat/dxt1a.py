"""DXT1 with 1-bit alpha (the game's own Scorpion texture uses it for the cut-out claw teeth and spikes).
ImageMagick writes opaque DXT1 only; save_dxt1a() lets it encode the colour (cluster fit, full mip chain) and then re-encodes,
on every mip level, the 4x4 blocks that hold a transparent texel in DXT1's 3-colour mode (colour0 <= colour1, index 3 =
transparent). Deterministic (no threading, no randomness)."""
import os, subprocess, tempfile, struct, numpy as np
from PIL import Image

def _565(c):
    c = np.clip(np.rint(np.asarray(c, np.float64) * [31, 63, 31]), 0, [31, 63, 31]).astype(np.int64)
    return (c[..., 0] << 11) | (c[..., 1] << 5) | c[..., 2]
def _rgb(v):
    return np.stack([((v >> 11) & 31) / 31.0, ((v >> 5) & 63) / 63.0, (v & 31) / 31.0], -1)

def _block3(px, op):
    """px (16,3) 0..1, op (16,) bool opaque -> 8 bytes (3-colour mode)"""
    c = px[op] if op.any() else np.zeros((1, 3))
    lum = c @ np.array([0.3, 0.59, 0.11])
    lo, hi = c[lum.argmin()], c[lum.argmax()]
    a, b = int(_565(lo)), int(_565(hi))
    if a > b: a, b = b, a
    pal = np.stack([_rgb(np.int64(a)), _rgb(np.int64(b)), (_rgb(np.int64(a)) + _rgb(np.int64(b))) / 2])
    idx = 0
    for i in range(16):
        k = 3 if not op[i] else int(((pal - px[i]) ** 2).sum(1).argmin())
        idx |= k << (2 * i)
    return struct.pack('<HHI', a, b, idx)

def save_dxt1a(rgba, path):
    """rgba float (H, W, 4) 0..1, alpha < 0.5 = cut out"""
    a8 = (np.clip(rgba, 0, 1) * 255).astype(np.uint8)
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t: Image.fromarray(a8[..., :3]).save(t.name)
    subprocess.run(['convert', t.name, '-define', 'dds:compression=dxt1', '-define', 'dds:cluster-fit=true', path], check=True,
                   env=dict(os.environ, MAGICK_THREAD_LIMIT='1'))
    os.remove(t.name)
    d = bytearray(open(path, 'rb').read()); assert d[84:88] == b'DXT1'
    H, W = rgba.shape[:2]; mips = struct.unpack_from('<I', d, 28)[0] or 1
    img = rgba.astype(np.float64); p = 128; patched = 0
    for lv in range(mips):
        h, w = max(1, H >> lv), max(1, W >> lv); bh, bw = max(1, (h + 3) // 4), max(1, (w + 3) // 4)
        if lv: img = img.reshape(img.shape[0] // 2, 2, img.shape[1] // 2, 2, 4).mean((1, 3)) if img.shape[0] >= 2 and img.shape[1] >= 2 else img
        cut = img[..., 3] < 0.5
        if cut.any() and h >= 4 and w >= 4:
            ys, xs = np.nonzero(cut.reshape(bh, 4, bw, 4).any((1, 3)))
            for by, bx in zip(ys, xs):
                blk = img[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4]
                d[p + (by * bw + bx) * 8:p + (by * bw + bx) * 8 + 8] = _block3(blk[..., :3].reshape(16, 3), blk[..., 3].reshape(16) >= 0.5)
                patched += 1
        p += bh * bw * 8
    assert p == len(d), (p, len(d))
    open(path, 'wb').write(bytes(d))
    return patched
