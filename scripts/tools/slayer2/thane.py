"""Test 60, the Thane's face (USER 2026-12-18 12:40: "refresh thanes face based on what you've done for the slayer"; 13:23 "go for it
with thanes beard/facial hair you can keep it short like how it is now").

thane_face(mesh, info, ...) on thane_gen.build()'s mesh (team + plume, body, armour with the open helm): the old face mask and beard
(body triangles on Bip01 Head / the beard bones) off; a NEW head object: the Slayer's head (headgen: brow, nose, eyes, cheeks) and short
facial hair (hairgen: brows, moustache, a short full beard of three layers of locks, two side braids with silver beads), all built at
the Slayer's size and then scaled by S about headgen.C into the helm's opening (C_T) - the face in the opening, the skull inside the
helm; auburn hair, no shaved crest / tattoos / ear rings (under the helm)."""
import sys, os, math
_H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_H, os.path.join(_H, '..'), os.path.join(_H, '..', '..', '..', 'tools', 'looks')]
import numpy as np
import smfw
import headgen, hairgen, headtex
from s2common import dom
import dwarf_worn_gen as WG

S = 0.82                                    # the head inside the helm (helm inside ~ +-11.5 wide; the Slayer's head 12.2)
C_T = np.array([0.0, 145.5, 11.8])          # where headgen.C goes: the face front (brow) at z ~22.5, as the old face mask's
OLD = ['Bip01 Head', 'BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04', 'BoxBone05', 'Bip01 Ponytail1', 'Bip01 Ponytail2', 'Bip01 Ponytail21']
AUBURN = dict(BRD_COLS=((0.36, 0.12, 0.05), (0.72, 0.36, 0.16)), BRAID_COL=(0.55, 0.22, 0.09))

def to_real(p): return C_T + S * (np.asarray(p) - headgen.C)
def beard(m, zat, seed=31):
    """short and full (USER: "keep it short like how it is now"): a beard shell from the sideburns / jaw / under the lip down to the top
    of the chest plate (real y ~112), bulging out, covered in overlapping short locks (rows like scales, two layers) - volume, no gaps"""
    rng = np.random.default_rng(seed)
    def shell(u, h, extra=0.0):
        au = abs(u) / 62.0
        top = headgen.surf(u, 121.0 + 28.0 * au ** 1.2)          # (USER 13:3x: the sides clipped the helm's cheek guards - start below them)
        out = (top - headgen.C) / np.linalg.norm(top - headgen.C)
        yb = headgen.C[1] + (112.0 + 3.5 * au ** 2 - C_T[1]) / S
        xb = top[0] * 0.74
        zb = zat(xb, yb) + 2.6 * (1 - 0.6 * au) + 0.8
        bot = np.array([xb, yb, zb])
        p = top * (1 - h) + bot * h
        p = p + out * (0.4 + 3.2 * math.sin(math.pi * min(h * 1.25, 1)) * (1 - 0.5 * au) + extra)
        return p
    us = np.linspace(-62, 62, 21)
    for layer, (extra, rows) in enumerate(((0.0, np.linspace(0.0, 0.92, 9)), (1.1, np.linspace(0.05, 0.95, 8)))):
        for h0 in rows:
            for u in us + rng.normal(0, 1.8, len(us)):
                h = float(np.clip(h0 + rng.normal(0, 0.035), 0, 0.97))
                p0 = shell(u, h, extra); p1 = shell(u, min(h + rng.uniform(0.26, 0.38), 1.12), extra)
                d = p1 - p0; L = np.linalg.norm(d) * rng.uniform(0.95, 1.2); d = d / (np.linalg.norm(d) + 1e-9)
                tw = np.array([1.0, 0, 0])
                P = np.array([p0 + d * L * t + np.array([rng.normal(0, 0.15), 0, 0]) * t for t in np.linspace(0, 1, 5)])
                wdt = np.linspace(6.4, 3.6, 5) * rng.uniform(0.9, 1.15)
                hairgen.ribbon(m, P, np.tile(tw, (5, 1)), wdt, hairgen.R_BRD, int(rng.integers(0, 2)), 2,
                               lambda p: hairgen.fallw(to_real(p)[1], 128.0, 114.0), raise_c=0.25)
def moustache(m, seed=32):
    """shorter, drooping into the beard"""
    rng = np.random.default_rng(seed)
    for sx in (-1, 1):
        for layer in (0, 1):
            for k in range(7):
                u = sx * (1.5 + 2.2 * k + rng.normal(0, 0.5)); root = headgen.surf(u, 114.5 + layer * 1.3)
                out = (root - headgen.C) / np.linalg.norm(root - headgen.C)
                L = (5.0 + 0.6 * k) * rng.uniform(0.85, 1.15)
                P = np.array([root - out * 0.3 + np.array([sx * L * t * 0.55, -L * t * 0.95, 0]) + out * (1.2 + 0.4 * layer) * math.sin(math.pi * t * 0.8) for t in np.linspace(0, 1, 5)])
                hairgen.ribbon(m, P, np.tile(np.array([0, 0.2, 1.0]), (5, 1)), np.linspace(3.4, 1.8, 5) * rng.uniform(0.9, 1.15), hairgen.R_BRD, int(rng.integers(0, 2)), 2, lambda p: hairgen.HEADW)
def brows(m, seed=33):
    """bushy but neat: shorter locks along the brow ridge"""
    rng = np.random.default_rng(seed)
    for sx in (-1, 1):
        for layer in (0, 1):
            for k in range(11):
                u = sx * (4 + 3.2 * k + rng.normal(0, 0.6)); root = headgen.surf(u, 82.5 + layer * 0.8)
                out = (root - headgen.C) / np.linalg.norm(root - headgen.C)
                d = out * 0.55 + np.array([sx * (0.55 + 0.03 * k), 0.30 + 0.03 * k, 0.1]); d /= np.linalg.norm(d)
                L = (2.0 + 0.18 * k) * rng.uniform(0.85, 1.15)
                P = np.array([root - out * 0.3 + d * L * t + out * 0.6 * math.sin(math.pi * t) for t in np.linspace(0, 1, 4)])
                hairgen.ribbon(m, P, np.tile(np.array([0, 0.3, 1.0]), (4, 1)), np.linspace(2.4, 1.1, 4), hairgen.R_BRD, int(rng.integers(0, 2)), 2, lambda p: hairgen.HEADW)
def side_braids(m, zat):
    """the two braids at the sides of the beard (as the old face's), silver beads"""
    for u in (-40, 40):
        root = headgen.surf(u, 146); n = 12
        yend = headgen.C[1] + (106.0 - C_T[1]) / S; P = []
        for i in range(n):
            t = i / (n - 1); y = root[1] + (yend - root[1]) * t; x = root[0] * (1 + 0.05 * t)
            z = max(zat(x, y) + 2.4, root[2] - 1.0 + 1.0 * t) if y < root[1] - 4 else root[2] - 1.0 + 1.0 * t
            P.append((x, y, z))
        P = np.array(P); rad = [1.3 * (1 - 0.3 * (i / (n - 1)) ** 2) for i in range(n)]
        wf = lambda p: hairgen.fallw(to_real(p)[1], 128.0, 114.0)
        hairgen.tube(m, P, rad, hairgen.R_BRAID, wf, NA=10)
        tg = P[-1] - P[-2]; tg /= np.linalg.norm(tg)
        hairgen.ribbon(m, np.array([P[-1] + tg * 4.0 * s for s in np.linspace(0, 1, 5)]), np.tile(np.array([1.0, 0, 0]), (5, 1)), np.linspace(2.8, 1.4, 5), hairgen.R_BRD, 0, 2, wf)
        for s in (0.55, 0.85):
            i = int(s * (n - 1)); hairgen.bead(m, P[i], P[min(i + 1, n - 1)] - P[i - 1], r=1.6, wts=wf)
def build_head(zat_real):
    """the head + facial hair, scaled into the helm; zat_real(x, y) = the chest's front z (real)"""
    def zat(x, y):                          # in the Slayer-sized space
        xr, yr = to_real((x, y, 0))[:2]; return headgen.C[2] + (zat_real(xr, yr) - C_T[2]) / S
    m, info = headgen.build(None, ears_on=False)          # (USER 13:3x: hide the ears - under the helm)
    brows(m); moustache(m); beard(m, zat); side_braids(m, zat)
    P = np.array(m.P); m.P = list(to_real(P))
    return m
def atlas():
    old = (headtex.CREST, headtex.TATTOO, hairgen.BRD_COLS, hairgen.BRAID_COL, hairgen.ROOT_ROUND)
    headtex.CREST = False; headtex.TATTOO = False; hairgen.BRD_COLS = AUBURN['BRD_COLS']; hairgen.BRAID_COL = AUBURN['BRAID_COL']; hairgen.ROOT_ROUND = 0.22
    try: A = hairgen.paint(headtex.atlas())
    finally: headtex.CREST, headtex.TATTOO, hairgen.BRD_COLS, hairgen.BRAID_COL, hairgen.ROOT_ROUND = old
    A[1024:, :, :3] = 0.5; A[1024:, :, 3] = 1          # (the Slayer's torso region: unused here)
    x0, y0, x1, y1 = hairgen.R_SILV; gx0, gy0, gx1, gy1 = hairgen.R_GOLD
    A[gy0:gy1, gx0:gx1] = A[y0:y1, x0:x1]               # the Thane's beads: silver (his armour's trims are silver)
    return A
def thane_face(mesh, info, name):
    import rework
    team, body, arm = mesh['objs']
    body = rework.with_tris(body, ~np.isin(dom(body), OLD)[smfw.tris(body)].any(1))
    TRI = np.concatenate([o['vb'][:, :3].astype(float)[smfw.tris(o)] for o in (body, arm)])
    TRI = TRI[TRI[:, :, 1].mean(1) < 134]               # the chest plate / mail (not the helm)
    Zs = WG.surface(TRI)
    hm = build_head(lambda x, y: WG.zat(Zs, x, y))
    head = rework._mesh_obj(hm, arm, name + '_head', smfw.mat_set(body['mat'], name=name + '_HEAD', tex={0: name + '_HEAD.bmp', 1: name + '_HEADSPEC.bmp'}))
    HA = atlas(); hs = np.full(HA.shape[:2], 0.12)
    for R, sv in ((hairgen.R_BRD, 0.18), (hairgen.R_BRAID, 0.2), (hairgen.R_GOLD, 0.8), (hairgen.R_SILV, 0.8), (headgen.EYE, 0.6)):
        x0, y0, x1, y1 = R; hs[y0:y1, x0:x1] = sv
    out = dict(mesh, objs=[team, body, arm, head])
    allp = np.concatenate([o['vb'][:, :3] for o in out['objs']])
    out['bbox'] = np.r_[np.minimum(mesh['bbox'][:3], allp.min(0)), np.maximum(mesh['bbox'][3:], allp.max(0))].astype(np.float32)
    return out, HA, hs, dict(head_v=len(head['vb']), head_t=len(head['idx']) // 3)
