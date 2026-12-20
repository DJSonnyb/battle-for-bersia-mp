"""the Slayer's skin colours (USER 2026-12-18: pale like the reference, then "a bit too pale" -> tanned, ruddy)"""
import numpy as np
def pale(L):
    """fair, ruddy skin as the reference Slayer: deep shade -> shadow -> mid -> highlight by the light value L (0..1)"""
    L = np.clip(L, 0, 1)[..., None]
    stops = [(0.0, (0.20, 0.07, 0.04)), (0.30, (0.46, 0.21, 0.12)), (0.58, (0.72, 0.43, 0.29)), (0.82, (0.86, 0.60, 0.45)), (1.0, (0.95, 0.76, 0.62))]   # USER: 'a bit too pale' -> tanned   # warm, ruddy (USER: 'too pasty')
    out = np.zeros(L.shape[:-1] + (3,))
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        t = np.clip((L[..., 0] - a) / (b - a), 0, 1)[..., None]; m = ((L[..., 0] >= a) & (L[..., 0] <= b))[..., None]
        out = np.where(m, np.array(ca) + (np.array(cb) - np.array(ca)) * t, out)
    return out
