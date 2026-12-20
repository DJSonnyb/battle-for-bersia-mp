"""shared skin detail at texel positions: pores / grain, freckles, body hair strokes, crisp tattoos"""
import sys, os; _H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np, math
from scipy import ndimage
import skintex
def freckles(P, seed=2, dens=0.35):
    """0..1 freckle cover at bind positions P (n, 3): 3D hash of 0.9-unit cells, denser on the shoulders / upper back"""
    c = np.floor(P / 0.9).astype(np.int64); h = (c[:, 0] * 73856093) ^ (c[:, 1] * 19349663) ^ (c[:, 2] * 83492791) ^ seed
    r = (h % 1000) / 1000.0; f = P - (c + 0.5) * 0.9; d = np.linalg.norm(f, axis=1)
    zone = np.clip((P[:, 1] - 100) / 20, 0, 1) * (0.4 + 0.6 * np.clip(np.abs(P[:, 0]) / 20, 0, 1))
    return (r < dens * zone) * np.clip(1 - d / (0.25 + 0.2 * ((h >> 10) % 100) / 100), 0, 1)
def hair_strokes(P, Nrm, zone, seed=3, length=1.6):
    """short body-hair strokes: 3D cells each holding a stroke along a down-ish direction; returns 0..1 cover"""
    cell = 0.7; c = np.floor(P / cell).astype(np.int64); out = np.zeros(len(P))
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for oz in (-1, 0, 1):
                cc = c + np.array([ox, oy, oz]); h = (cc[:, 0] * 73856093) ^ (cc[:, 1] * 19349663) ^ (cc[:, 2] * 83492791) ^ seed
                cen = (cc + 0.5 + ((np.stack([h % 97, (h >> 7) % 97, (h >> 14) % 97], 1) / 97.0) - 0.5) * 0.8) * cell
                ang = ((h >> 20) % 360) * math.pi / 180 * 0.35 - 0.17 * math.pi
                d = np.stack([np.sin(ang), -np.cos(ang), np.zeros(len(P))], 1)         # mostly downwards
                rel = P - cen; t = np.einsum('ij,ij->i', rel, d); perp = np.linalg.norm(rel - t[:, None] * d, axis=1)
                out = np.maximum(out, (np.abs(t) < length / 2) * np.clip(1 - perp / 0.09, 0, 1) * (((h >> 5) % 10) < 6))
    return out * zone
def tattoo(P):
    """crisp tattoo ink 0..1 (shoulder knot spirals, chest arcs, an armband of triangles on each upper arm)"""
    out = np.zeros(len(P)); x, y, z = P[:, 0], P[:, 1], P[:, 2]
    for sx in (-1, 1):
        c = np.array([sx * 21.0, 119.0, 3.0]); d = P - c
        e1 = np.array([0, 0, 1.0]) - np.array([sx * 0.5, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.array([0, 1.0, 0])
        a, b = d @ e1, d @ e2; rr = np.hypot(a, b); th = np.arctan2(b, a * sx)
        facing = (d @ np.array([sx, 0, 0.3])) > -2
        line = lambda q, w: np.clip(1 - np.abs(q) / w, 0, 1) ** 0.5
        out = np.maximum(out, facing * (rr < 8.5) * (rr > 1.2) * line(np.sin(rr / 1.35 - th) * 1.35, 0.32))
        out = np.maximum(out, facing * line(rr - 9.4, 0.38))
        out = np.maximum(out, facing * line(rr - 10.3, 0.22))
        for r0 in (7.6, 9.3):
            q = np.hypot(x - sx * 8.2, (y - 109.0) * 1.1); out = np.maximum(out, (z > 8) * (y > 107.5) * line(q - r0, 0.30))
    return out
def finish(col, P, Nrm, grain, seed=7, hair_zone=None, ink_on=True):
    """col (n, 3) shaded skin at positions P -> + grain / pores, freckles, hair, tattoos"""
    L = col.mean(1, keepdims=True)
    col = col * (1 + 0.10 * grain[:, None])
    fr = freckles(P)[:, None]; col = col * (1 - 0.35 * fr) + np.array([0.62, 0.30, 0.15]) * 0.35 * fr
    if hair_zone is not None:
        hs = hair_strokes(P, Nrm, hair_zone)[:, None]; col = col * (1 - 0.7 * hs) + np.array([0.78, 0.32, 0.08]) * 0.7 * hs
    if ink_on:
        k = tattoo(P)[:, None]; col = col * (1 - 0.85 * k) + np.array([0.10, 0.13, 0.19]) * 0.85 * k
    return np.clip(col, 0, 1)
