"""Painted-style hero portraits (USER 2026-12-16 14:22: "the portrait for lobby/menu screens is usually a 2d drawing"): the game's
UV_*_Prt pictures are hand-painted busts (100 x 84 / 100 x 100 inside a 128 texture, the bust fading out at the bottom). painted()
turns a 3D render of a look into that style; used by scripts/tools/dwarf_slayer_gen.py / thane_gen.py portrait()."""
import numpy as np, cv2
from scipy import ndimage
def painted(ra, out=100, fade=0.16):
    """a 3D render (RGBA uint8, square) -> a painted-style portrait like the game's hand-drawn ones: flattened shading (edge-
    preserving), dark ink lines on the forms, stronger value contrast and a warm grade, the bust fading out at the bottom"""
    ra = ra.astype(np.float32); a0 = ra[..., 3] / 255; rgb = ra[..., :3]
    _, (iy, ix) = ndimage.distance_transform_edt(a0 < 0.7, return_indices=True); rgb = rgb[iy, ix]
    img = np.clip(rgb, 0, 255).astype(np.uint8)
    flat = cv2.xphoto.oilPainting(img, 2, 1)
    flat = cv2.edgePreservingFilter(flat, flags=cv2.RECURS_FILTER, sigma_s=12, sigma_r=0.25)
    flat = cv2.detailEnhance(flat, sigma_s=8, sigma_r=0.12)
    f = flat.astype(np.float32) / 255
    # ink: difference of gaussians on luminance (XDoG-like), thin dark lines on the edges of forms and the outline
    L = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    g1 = cv2.GaussianBlur(L, (0, 0), 1.6); g2 = cv2.GaussianBlur(L, (0, 0), 1.6 * 1.7)
    d = g1 - 0.985 * g2
    ink = np.where(d < -0.012, 1 - np.tanh(-d * 26) * 0.75, 1.0).astype(np.float32)
    ink = cv2.GaussianBlur(ink, (0, 0), 0.7)
    oa = cv2.GaussianBlur(a0, (0, 0), 1.5); rim = np.clip((oa - a0) * -1, 0, 1)   # inner edge of the silhouette
    edge = np.clip(np.abs(cv2.Laplacian(cv2.GaussianBlur(a0, (0, 0), 1.2), cv2.CV_32F)) * 6, 0, 1)
    ink = ink * (1 - 0.55 * edge)
    f = f * ink[..., None]
    # value: an S curve, warm grade (shadows to umber, lights to ochre), a little desaturation as the game's paintings
    lum = f.mean(-1, keepdims=True)
    f = lum + (f - lum) * 0.72
    s = 1 / (1 + np.exp(-(f - 0.5) * 5)); s0 = 1 / (1 + np.exp(0.5 * 5)); s1 = 1 / (1 + np.exp(-0.5 * 5)); f = (s - s0) / (s1 - s0)
    f = f * np.array([1.0, 0.97, 0.86]) + np.array([0.02, 0.02, 0.01])
    f = np.clip(f, 0, 1)
    # alpha: the outline, faded out over the bottom of the bust; slightly soft edge
    H = a0.shape[0]; yy = np.arange(H)[:, None] / (H - 1.0)
    xx = np.arange(H)[None, :] / (H - 1.0)
    r = np.sqrt(((xx - 0.5) / 0.64) ** 2 + (np.maximum(yy - 0.45, 0) / 0.56) ** 2)   # the bust fades out low and at the sides
    al = cv2.GaussianBlur(a0, (0, 0), 0.8) * np.clip((1.0 - r) / fade, 0, 1)
    im = np.dstack([f * 255, al * 255]).astype(np.float32)
    small = cv2.resize(im, (out, out), interpolation=cv2.INTER_AREA)
    # a light sharpen after the size change (the game's paintings are crisp)
    bl = cv2.GaussianBlur(small[..., :3], (0, 0), 0.8); small[..., :3] = small[..., :3] + (small[..., :3] - bl) * 0.6
    return np.clip(small, 0, 255).astype(np.uint8)
