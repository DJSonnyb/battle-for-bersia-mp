"""DXT1 with 1-bit (punch-through) alpha, as the game's own hair / fur textures (Lucretia's hair, the orc and elf furs):
dwarf_harness_gen.save_dds (ImageMagick, cluster fit, full mip chain) writes the colours; every 4 x 4 block that has a transparent
texel (alpha < 0.5, in each mip level - alpha box-filtered) is then re-encoded in DXT1's 3-colour mode (colour0 <= colour1:
indices 0 / 1 / 2 = c0, c1, their mean; 3 = transparent black), endpoints from the block's opaque texels' extremes along their
main colour axis."""
import numpy as np
def _565(c):
    c = np.clip(np.round(c * np.array([31, 63, 31])), 0, [31, 63, 31]).astype(int); return (c[0] << 11) | (c[1] << 5) | c[2]
def _from565(v): return np.array([(v >> 11) & 31, (v >> 5) & 63, v & 31], float) / np.array([31, 63, 31])
def _block(rgb, a):
    """rgb (16, 3) 0..1, a (16,) bool opaque -> 8 bytes, 3-colour mode"""
    if not a.any(): return bytes([0, 0, 0, 0]) + (0xFFFFFFFF).to_bytes(4, 'little')
    p = rgb[a]; m = p.mean(0); d = p - m
    ax = np.linalg.svd(d)[2][0] if len(p) > 1 and np.abs(d).max() > 1e-6 else np.array([1.0, 1.0, 1.0]) / 3 ** 0.5
    t = d @ ax; e0, e1 = m + ax * t.min(), m + ax * t.max()
    c0, c1 = _565(e0), _565(e1)
    if c0 > c1: c0, c1 = c1, c0
    pal = np.array([_from565(c0), _from565(c1), (_from565(c0) + _from565(c1)) / 2])
    idx = np.where(a, np.argmin(((rgb[:, None, :] - pal[None]) ** 2).sum(-1), 1), 3)
    bits = 0
    for k in range(16): bits |= int(idx[k]) << (2 * k)
    return int(c0).to_bytes(2, 'little') + int(c1).to_bytes(2, 'little') + bits.to_bytes(4, 'little')
def patch(path, rgba):
    """patch the DXT1 file at path (written from rgba[..., :3]) with rgba[..., 3]'s transparency in every mip level"""
    d = bytearray(open(path, 'rb').read()); assert d[84:88] == b'DXT1'
    h, w = int.from_bytes(d[12:16], 'little'), int.from_bytes(d[16:20], 'little'); nm = max(1, int.from_bytes(d[28:32], 'little'))
    rgb = np.clip(rgba[..., :3], 0, 1).astype(float); al = np.clip(rgba[..., 3], 0, 1).astype(float); off = 128; n = 0
    for lv in range(nm):
        bh, bw = max(1, h // 4), max(1, w // 4)
        if lv:
            rgb = rgb.reshape(rgb.shape[0] // 2, 2, rgb.shape[1] // 2, 2, 3).mean((1, 3)) if rgb.shape[0] >= 2 and rgb.shape[1] >= 2 else rgb
            al = al.reshape(al.shape[0] // 2, 2, al.shape[1] // 2, 2).mean((1, 3)) if al.shape[0] >= 2 and al.shape[1] >= 2 else al
        if h >= 4 and w >= 4:
            A = al < 0.5
            blocks = np.argwhere(A.reshape(bh, 4, bw, 4).any((1, 3)))
            for by, bx in blocks:
                p = rgb[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4].reshape(16, 3); a = ~A[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4].reshape(16)
                o = off + (by * bw + bx) * 8; d[o:o + 8] = _block(p, a); n += 1
        off += bh * bw * 8; h, w = max(1, h // 2), max(1, w // 2)
    open(path, 'wb').write(bytes(d)); return n
