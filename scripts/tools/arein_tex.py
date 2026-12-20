"""Arein looks: textures (arein_gen.py geometry). Everything painted from the bind-pose 3D position / normal of each texel."""
import os, sys, io, math
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import arein_gen as A
import dwarf_harness_gen as D
from scipy import ndimage

def rasterize(P, N, UV, T, labels, res, tri_labels=None):
    """per texel: 3D position, normal, label index (-1 none) of the triangle covering it, chart coordinates filled outward"""
    pos = np.zeros((res, res, 3)); nrm = np.zeros((res, res, 3)); lab = -np.ones((res, res), int)
    uv = UV * res
    for ti, t in enumerate(T):
        p = uv[t]; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, res - 1), min(y1, res - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12: continue
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den; w2 = 1 - w0 - w1
        m = (w0 >= -0.01) & (w1 >= -0.01) & (w2 >= -0.01)
        if not m.any(): continue
        ys, xs = np.nonzero(m)
        pos[ys + y0, xs + x0] = w0[m, None] * P[t[0]] + w1[m, None] * P[t[1]] + w2[m, None] * P[t[2]]
        nn = w0[m, None] * N[t[0]] + w1[m, None] * N[t[1]] + w2[m, None] * N[t[2]]
        nrm[ys + y0, xs + x0] = nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9)
        lab[ys + y0, xs + x0] = labels[t[0]] if tri_labels is None else tri_labels[ti]
    miss = lab < 0
    if miss.any() and (~miss).any():
        _, (iy, ix) = ndimage.distance_transform_edt(miss, return_indices=True)
        pos = pos[iy, ix]; nrm = nrm[iy, ix]; lab2 = lab[iy, ix]
    else: lab2 = lab
    return pos, nrm, lab2, ~miss

def lerp(a, b, t): t = np.clip(t, 0, 1)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t
PALETTES = {
    # metal (shadow, mid, highlight), trim metal, cloth (robe), cloth trim, leather
    'soldier': dict(metal=((0.025, 0.032, 0.045), (0.27, 0.31, 0.38), (0.84, 0.89, 0.97)), trim='silver',
                    robe=((0.05, 0.07, 0.11), (0.30, 0.38, 0.50)), robe_trim='silver', sleeve=((0.05, 0.04, 0.035), (0.30, 0.22, 0.17))),
    'captain': dict(metal=((0.10, 0.06, 0.02), (0.56, 0.40, 0.18), (1.00, 0.90, 0.62)), trim='gold',
                    robe=((0.10, 0.03, 0.02), (0.45, 0.14, 0.08)), robe_trim='gold', sleeve=((0.05, 0.035, 0.03), (0.30, 0.20, 0.14))),
    'high': dict(metal=((0.14, 0.08, 0.02), (0.66, 0.48, 0.17), (1.00, 0.93, 0.66)), trim='gold',
                 robe=((0.012, 0.012, 0.016), (0.16, 0.16, 0.19)), robe_trim='gold', sleeve=((0.015, 0.015, 0.02), (0.16, 0.16, 0.19))),
}
def ramp3(c, L):
    lo, mid, hi = c; L = np.clip(L, 0, 1)
    return np.where((L < 0.5)[..., None], lerp(lo, mid, L / 0.5), lerp(mid, hi, (L - 0.5) / 0.5))
def gold(L): return ramp3(((0.14, 0.08, 0.02), (0.74, 0.54, 0.18), (1.0, 0.95, 0.70)), L)
def silver(L): return ramp3(((0.06, 0.065, 0.075), (0.62, 0.65, 0.70), (1.0, 1.0, 1.0)), L)
LIGHT = np.array([-0.35, 0.80, 0.48]); LIGHT /= np.linalg.norm(LIGHT)
def env(nrm, strength=1.0):
    """baked polished-metal reflection from the bind normal: sky above, dark horizon band, a bright streak"""
    ny = nrm[..., 1]; nz = nrm[..., 2]; nx = nrm[..., 0]
    sky = 0.50 + 0.22 * ny
    hor = -0.22 * np.exp(-((ny + 0.05) / 0.16) ** 2)
    streak = 0.30 * np.exp(-((nrm @ LIGHT - 0.86) / 0.10) ** 2)
    rim = 0.10 * np.exp(-((nz - 0.15) / 0.2) ** 2) * (np.abs(nx) > 0.6)
    return sky + strength * (hor + streak + rim)

def relief_line(g, period, width):
    """raised line every period along g: +1 on its upper half (lit), -1 on its lower half (shadow), 0 elsewhere"""
    f = (g / period) % 1.0; d = np.minimum(f, 1 - f) * period
    s = np.where(f < 0.5, -1.0, 1.0)
    return np.where(d < width, s * (1 - d / width), 0.0)
def groove(g, period, width):
    f = (g / period) % 1.0; d = np.minimum(f, 1 - f) * period
    return np.clip(1 - d / width, 0, 1)
def chart(rect, res):
    x0, y0, x1, y1 = rect; k = res / A.AW
    yy, xx = np.mgrid[0:res, 0:res] / k + 0.5 / k
    m = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    return m, (xx - x0) / (x1 - x0), (yy - y0) / (y1 - y0)

def paint_armour(style, arr, parts_v, res=A.AW_OUT):
    P, N, UV, B, T = arr
    names = sorted(set(parts_v)); lab_v = np.array([names.index(p) for p in parts_v])
    pos, nrm, lab, cover = rasterize(P, N, UV, T, lab_v, res)
    pal = PALETTES[style]; TR = gold if pal['trim'] == 'gold' else silver
    x, y, z = pos[..., 0] / A.XS, A.Yinv(pos[..., 1]), pos[..., 2] - A.ZOFF   # patterns in the light elf's measures (A.Y profile)
    E = env(nrm)
    n1 = D.vnoise(res, res, max(2, res // 40), 1); n2 = D.vnoise(res, res, max(2, res // 200), 2)
    L = E + 0.04 * (n1 - 0.5) + 0.02 * (n2 - 0.5)
    trim = np.zeros((res, res), bool); relief = np.zeros((res, res)); dark = np.zeros((res, res)); gem = np.zeros((res, res), bool)
    high = style == 'high'
    # ---------------- cuirass
    m, u, v = chart(A.R_CUIR, res)
    front = m & (z > 2.0)
    ax_ = np.abs(x)
    if not high:
        # breast: raised feather ribs sweeping down and out from the sternum (USER's render), each a lit ridge over a dark groove
        gch = (y - 141.0) + 0.30 * ax_ ** 1.35
        rib = relief_line(gch, 2.7, 0.75); grv = groove(gch + 1.35, 2.7, 0.35)
        chest = front & (y > 112.5) & (y < 141.0) & (ax_ < 12.5)
        fade = np.clip((12.5 - ax_) / 3, 0, 1) * np.clip((ax_ - 0.7) / 0.6, 0, 1)
        relief[chest] += (1.05 * rib * fade)[chest]; dark[chest] = np.maximum(dark[chest], (0.45 * grv * fade)[chest])
        # abdomen: three overlapping lames pointed down at the middle, each with a lit lower bevel
        ab = m & (y > 96) & (y <= 113.0) & (z > -1)
        g = y + 2.2 * np.clip(1 - ax_ / 12, 0, 1)
        relief[ab] += 0.9 * relief_line(g, 4.6, 1.1)[ab]; dark[ab] = np.maximum(dark[ab], (0.5 * groove(g, 4.6, 0.3))[ab])
        trim |= m & (np.abs(y - 113.0) < 0.5) & (z > -1)
        trim |= front & (ax_ < 0.45) & (y > 113)                      # sternum ridge
        # an emblem at the top of the sternum: a leaf in trim metal with a gem
        ex = x / 2.2; ey = (y - 136.5) / 3.6
        leaf = front & (np.abs(ey) < 1) & (np.abs(ex) < np.clip(1 - np.abs(ey) ** 1.6, 0, 1) ** 0.8)
        trim |= leaf; relief[leaf] += 0.6 * (0.5 - np.abs(ex[leaf]))
        gem |= front & (np.hypot(x / 0.9, (y - 136.5) / 1.1) < 1)
        back = m & (z <= 2.0)
        gb = (y - 140) + 0.55 * ax_ ** 1.2
        relief[back] += (0.6 * relief_line(gb, 6.0, 0.7) * (ax_ > 1.5))[back]
        trim |= back & (ax_ < 0.45) & (y > 100)
    else:
        # lamellar: rows of narrow plates (2.4 tall), staggered, dark lacing gaps; two diagonal bands crossing the chest
        row = np.floor((y - 90) / 2.4); s_ = np.arctan2(x, z - 2) * 11.0 + 0.5 * (row % 2)
        fr_y = ((y - 90) / 2.4) % 1.0; fr_s = s_ % 1.0
        lam = m & (y < 141)
        relief[lam] += (0.6 * (fr_y - 0.5) - 0.25 * (np.abs(fr_s - 0.5) > 0.42))[lam]
        dark[lam] = np.maximum(dark[lam], ((fr_y < 0.10) | (np.abs(fr_s - 0.5) > 0.47))[lam] * 0.75)
        for sgn in (1, -1):
            bd = m & front & (np.abs((y - 122) - sgn * 0.95 * x) < 2.3) & (y > 99)
            trim |= bd; dark[bd] = 0
            relief[bd] += 0.4 * relief_line((y - 122) - sgn * 0.95 * x, 9.9, 1.0)[bd]
    trim |= m & (v < 0.035)                                          # lower rim
    trim |= m & (y > 141.5) & (y < 142.8)                            # shoulder line
    # ---------------- gorget
    m, u, v = chart(A.R_GORG, res); trim |= m & ((v < 0.2) | (v > 0.8)); relief[m] += 0.4 * relief_line(y, 1.2, 0.3)[m]
    # ---------------- pauldrons: three lames, feathered, trimmed tips
    m, u, v = chart(A.R_PAUL, res); band = np.minimum((v * 3).astype(int), 2); vb = v * 3 - band
    if not high:
        feather = relief_line(u * 30 + (vb * 2.6) * np.sign(u - 0.5), 1.0, 0.22)
        relief[m] += 0.85 * feather[m] * (vb[m] > 0.2)
        dark[m] = np.maximum(dark[m], (0.35 * groove(u * 30 + (vb * 2.6) * np.sign(u - 0.5) + 0.5, 1.0, 0.08) * (vb > 0.2))[m])
        relief[m] += 0.6 * (vb[m] - 0.5)
    else:
        relief[m] += (0.55 * (((vb * 3) % 1.0) - 0.5))[m]; dark[m] = np.maximum(dark[m], ((((vb * 3) % 1.0) < 0.1) * 0.7)[m])
    trim |= m & (vb > 0.86)
    # ---------------- vambraces
    m, u, v = chart(A.R_VAMB, res)
    relief[m] += 0.5 * relief_line(v * 6.0, 1.0, 0.16)[m] if high else 0.45 * relief_line(v * 4 + 0.8 * np.abs(np.sin(u * math.pi * 2)), 1.0, 0.12)[m]
    trim |= m & ((v < 0.10) | (v > 0.93))
    # ---------------- hip plates: a leaf, a central vein, side veins, trimmed outline
    m, u, v = chart(A.R_TAS, res)
    cu = np.abs(u - 0.5) * 2
    if not high:
        relief[m] += (0.95 * relief_line(v * 7 - cu * 2.4, 1.0, 0.2) * (cu > 0.1))[m]
        dark[m] = np.maximum(dark[m], (0.4 * groove(v * 7 - cu * 2.4 + 0.5, 1.0, 0.07) * (cu > 0.1))[m])
        trim |= m & (cu < 0.07)
    else:
        relief[m] += (0.6 * (((v * 9) % 1.0) - 0.5))[m]; dark[m] = np.maximum(dark[m], ((((v * 9) % 1.0) < 0.12) * 0.7)[m])
    trim |= m & ((cu > 0.88) | (v > 0.95))
    relief[m] -= 0.25 * cu[m] ** 2
    # ---------------- helm
    m, u, v = chart(A.R_HELM, res)
    relief[m] += (0.45 * relief_line(u * 16 + 0.0 * v, 1.0, 0.10) * (v > 0.35) * (v < 0.8))[m] if not high else (0.4 * relief_line(v * 10, 1.0, 0.15))[m]
    trim |= m & (v > 0.90)                                           # lower edge (brow, cheek guards, nape)
    trim |= m & (u < 0.03)                                           # the middle line front to back (under the crest)
    m2, u2, v2 = chart(A.R_HCAP, res); rr = np.hypot(u2 - 0.5, v2 - 0.5) * 2
    trim |= m2 & (np.abs(u2 - 0.5) < 0.04)
    m3, u3, v3 = chart(A.R_CREST, res); trim |= m3; relief[m3] += 0.4 * relief_line(u3 * 30, 1.0, 0.2)[m3]
    # brow gem
    gm = (np.abs(x) < 0.9) & (np.abs(y - 166.8) < 0.9) & (z > 10) & chart(A.R_HELM, res)[0]
    gem |= gm
    # ---------------- lining
    mL, _, _ = chart(A.R_LIN, res)
    # ---------------- colour
    Lm = L + 0.22 * relief
    col = ramp3(pal['metal'], Lm)
    col[trim] = TR(np.clip(Lm[trim] * 0.85 + 0.05, 0, 1))
    col = col * (1 - 0.85 * dark[..., None])
    col[mL] = lerp((0.03, 0.025, 0.02), (0.16, 0.11, 0.08), n1[mL])
    gc = (0.15, 0.55, 0.95) if style == 'soldier' else ((0.85, 0.08, 0.06) if style == 'captain' else (0.10, 0.75, 0.45))
    col[gem] = lerp(np.array(gc) * 0.35, np.array(gc) * 1.2, np.clip(0.4 + 0.6 * nrm[gem] @ LIGHT, 0, 1))
    spec = np.full((res, res), 0.85); spec[trim] = 0.95; spec[mL] = 0.05; spec *= (1 - 0.7 * dark); spec[gem] = 1.0
    # grime / wear from the knight plate, then the dwarf atlas finishing (hammered grain, embossed trim, engraved grooves)
    kd = D.knight_detail(res, res, res / 2048.0 * 1.0, 13)
    met = ~mL & ~gem
    col[met] += (0.55 * kd[met])[:, None]
    col, spec = D.fine_detail(col.clip(0, 1), spec, res, res / 1024.0)
    img = Image.fromarray((col.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    sp = Image.fromarray((spec.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    return np.asarray(img).astype(float) / 255, np.asarray(sp).astype(float) / 255

def raster_obj(obj, res, classes=None):
    """per texel of an object's own UV layout: bone name, 3D bind position, normal (nearest-filled); + triangle class"""
    T = smfw_tris(obj); P = obj['vb'][:, :3].astype(float); N = obj['vb'][:, 3:6].astype(float); UV = obj['vb'][:, 6:8].astype(float)
    bn = A.vbones(obj); names = sorted(set(bn)); lab = np.array([names.index(b) for b in bn])
    pos, nrm, l, cover = rasterize(P, N, UV, T, lab, res)
    if classes is None: return pos, nrm, np.array(names)[l], cover
    cn = sorted(set(classes)); ci = np.array([cn.index(c) for c in classes])
    _, _, lc, _ = rasterize(P, N, UV, T, lab, res, tri_labels=ci)
    return pos, nrm, np.array(names)[l], cover, np.array(cn)[lc]
def smfw_tris(o):
    import smfw; return smfw.tris(o)
def fabric(res, seed, scale=1.0):
    a = D.vnoise(res, res, max(2, int(res / 300 * scale)), seed); b = D.vnoise(res, res, max(2, int(res / 60 * scale)), seed + 1)
    yy, xx = np.mgrid[0:res, 0:res]
    weave = 0.5 + 0.5 * np.sin(xx * math.pi * 0.9) * np.sin(yy * math.pi * 0.9)
    return 0.6 * a + 0.3 * b + 0.1 * weave
def paint_body(style, obj, drape_mask_fn=None):
    """the E00 body texture repainted part by part (the texture pack's 1024 upscale as the source of folds / shading)"""
    src = np.asarray(Image.open(os.path.join(A.TEXPACK, 'C_HL_E00_body.dds')).convert('RGB')).astype(float) / 255
    res = src.shape[0]
    _, cls_t = A.tri_class(obj, src)
    pos, nrm, bn, cover, cl = raster_obj(obj, res, cls_t)
    import matplotlib.colors as mc
    hsv = mc.rgb_to_hsv(src); H_, S_, V_ = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    L = src @ np.array([0.30, 0.55, 0.15]); Ln = np.clip((L - 0.04) / 0.7, 0, 1)
    pal = PALETTES[style]; TR = gold if pal['trim'] == 'gold' else silver
    green = (S_ > 0.30) & (H_ > 0.15) & (H_ < 0.42)
    goldm = (H_ > 0.09) & (H_ <= 0.17) & (S_ > 0.35) & (V_ > 0.45)
    bstr = bn.astype(str)
    head = bstr == 'Bip01 Head'
    neck = bstr == 'Bip01 Neck'
    arm = np.char.endswith(bstr, 'UpperArm') | np.char.endswith(bstr, 'Forearm') | np.char.endswith(bstr, 'Hand') | np.char.endswith(bstr, 'Clavicle')
    leg = np.char.endswith(bstr, 'Thigh') | np.char.endswith(bstr, 'Calf') | np.char.endswith(bstr, 'Foot') | np.char.endswith(bstr, 'Toe0')
    drape = np.char.startswith(bstr, 'BoxBone0')
    torso = np.isin(bstr, ['Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Pelvis'])
    skirt = (bstr == 'Bip01 Pelvis') & (pos[..., 1] < 97)
    out = src.copy()
    fab = fabric(res, 31)
    # undersuit: torso (under the cuirass), legs - close-woven cloth, the original folds kept
    Lc = 0.35 + 0.55 * Ln + 0.15 * (fab - 0.5)
    under = (torso & ~skirt) | leg | neck
    UNDER = {'soldier': ((0.015, 0.018, 0.026), (0.09, 0.10, 0.13), (0.30, 0.33, 0.40)), 'captain': ((0.02, 0.012, 0.01), (0.11, 0.07, 0.05), (0.34, 0.24, 0.18)),
             'high': ((0.01, 0.01, 0.012), (0.07, 0.07, 0.08), (0.20, 0.20, 0.23))}[style]
    out[under] = ramp3(UNDER, Lc)[under]
    # sleeves: leather
    Ls = 0.30 + 0.6 * Ln + 0.12 * (D.vnoise(res, res, max(2, res // 120), 41) - 0.5)
    out[arm] = ramp3((pal['sleeve'][0], tuple((np.array(pal['sleeve'][0]) + np.array(pal['sleeve'][1])) / 2), pal['sleeve'][1]), Ls)[arm]
    # robe panels (front drape, back skirt): scale cloth (soldier / captain) or plain black silk (High Elf); trims from the dress's gold
    rob = drape | skirt
    if style == 'high':
        Lr = 0.25 + 0.6 * Ln + 0.1 * (fab - 0.5)
        out[rob] = ramp3(((0.008, 0.008, 0.01), (0.06, 0.06, 0.07), (0.30, 0.30, 0.34)), Lr)[rob]
    else:
        x, y = pos[..., 0], pos[..., 1]
        row = np.floor(y / 1.5); sx = (x / 1.3 + 0.5 * (row % 2)) % 1.0; sy = (y / 1.5) % 1.0
        scale = np.clip(1.0 - np.hypot(sx - 0.5, (sy - 0.15) * 1.3) * 1.6, 0, 1)        # round scales, lit at the bottom
        Lr = 0.22 + 0.55 * Ln + 0.35 * scale - 0.15 * (sy < 0.12) + 0.08 * (fab - 0.5)
        out[rob] = ramp3(pal['metal'], Lr * 0.85)[rob] if style == 'captain' else ramp3(((0.03, 0.04, 0.06), (0.25, 0.32, 0.44), (0.80, 0.88, 1.0)), Lr * 0.9)[rob]
    # trims: the dress's gold edging becomes the look's trim metal
    tm = (cl == 'gold') & goldm & ~head & ~arm & ~leg
    out[tm] = TR(np.clip(Ln[tm] * 1.15, 0, 1))
    # the face / hair stay; the dress cloth left on the head (the green hood rim) -> the sleeve leather
    spec = np.full((res, res), 0.08); spec[tm] = 0.9; spec[rob & ~(np.zeros_like(rob))] = 0.35 if style != 'high' else 0.2
    sp_src = np.asarray(Image.open(os.path.join(A.TEXPACK, 'C_HL_E00_spec.dds')).convert('L')).astype(float) / 255
    spec[head] = sp_src[head]
    return out.clip(0, 1), spec.clip(0, 1)

def paint_limbs(style, obj):
    """gloves and boots (the C_HS_ir_team layout): dark leather gloves, brown leather boots, trim-metal studs"""
    src = np.asarray(Image.open(os.path.join(A.TEXPACK, 'C_HS_ir_team.dds')).convert('RGB')).astype(float) / 255
    res = src.shape[0]
    pos, nrm, bn, cover = raster_obj(obj, res)
    L = src @ np.array([0.30, 0.55, 0.15]); Ln = np.clip((L - L[cover].min()) / (np.percentile(L[cover], 99) - L[cover].min() + 1e-6), 0, 1)
    pal = PALETTES[style]; TR = gold if pal['trim'] == 'gold' else silver
    bstr = bn.astype(str); hand = np.char.endswith(bstr, 'Hand') | np.char.endswith(bstr, 'Forearm')
    boots = ~hand
    n = D.vnoise(res, res, max(2, res // 100), 51)
    out = np.zeros_like(src)
    boot = ((0.06, 0.035, 0.02), (0.30, 0.18, 0.10), (0.62, 0.45, 0.30)) if style != 'high' else ((0.01, 0.01, 0.012), (0.08, 0.075, 0.08), (0.30, 0.28, 0.27))
    glove = (pal['sleeve'][0], tuple((np.array(pal['sleeve'][0]) + np.array(pal['sleeve'][1])) / 2), pal['sleeve'][1])
    Lb = 0.25 + 0.55 * Ln + 0.15 * (n - 0.5)
    out[boots] = ramp3(boot, Lb)[boots]; out[hand] = ramp3(glove, Lb)[hand]
    # the bright pattern lines of the original (its swirls) become stitched trim
    hi = Ln > 0.86
    out[hi] = out[hi] * 0.5 + TR(np.clip(Ln[hi] * 0.7, 0, 1)) * 0.5
    spec = np.full((res, res), 0.12); spec[hi] = 0.5
    return out.clip(0, 1), spec

TEAM_HUE = {1: 0.585, 2: 0.125, 3: 0.012, 4: 0.33, 5: 0.792, 6: 0.069}    # elf_gen's team hues (blue, yellow, red, green, purple, orange)
def team_rgb(n, v=0.55, s=0.80):
    import colorsys; return np.array(colorsys.hsv_to_rgb(TEAM_HUE[n], s, v))
def paint_cape(style, n, W=512, H=1024):
    """team texture n of the look's cape (cape_mesh UVs: outside v 0..0.78, lining 0.80..0.99): woven cloth in the team colour
    with long soft folds, a trim band (embroidered leaves) along the hem and the sides; High Elf: black robe, team-colour bands"""
    yy, xx = np.mgrid[0:H, 0:W]; u = (xx + 0.5) / W; v = (yy + 0.5) / H
    outside = v < 0.79; t = np.clip(v / 0.78, 0, 1); tl = np.clip((v - 0.80) / 0.19, 0, 1)
    fold = 0.5 + 0.5 * np.sin(u * math.pi * 7.0 + 0.6 * np.sin(t * 3.0)) * (0.35 + 0.65 * t)     # folds widen towards the hem
    fold2 = 0.5 + 0.5 * np.sin(u * math.pi * 17.0 + 2.0 * t)
    weave = 0.5 + 0.5 * np.sin(xx * math.pi / 1.5) * np.sin(yy * math.pi / 1.5)
    nz = D.vnoise(H, W, 24, 61 + n) * 0.6 + D.vnoise(H, W, 6, 71 + n) * 0.4
    L = 0.55 + 0.25 * (fold - 0.5) + 0.08 * (fold2 - 0.5) + 0.05 * (weave - 0.5) + 0.10 * (nz - 0.5) - 0.12 * (1 - t) ** 6
    tc = team_rgb(n)
    pal = PALETTES[style]; TR = gold if pal['trim'] == 'gold' else silver
    if style == 'high':
        base = lerp((0.006, 0.006, 0.008), (0.17, 0.17, 0.2), L * 0.9)
    else:
        base = lerp(tc * 0.12, np.minimum(tc * 1.45, 1), L)
    col = base.copy()
    # bands: hem (t > 0.93), sides (u < 0.035 / > 0.965); High Elf: a team-colour band inside the gold hem and up the sides
    hem = outside & (t > 0.935); side = outside & ((u < 0.03) | (u > 0.97))
    band = hem | side
    leaf = (np.abs(((u * 26) % 1.0) - 0.5) < 0.18 + 0.12 * np.sin(((t - 0.935) / 0.065) * math.pi)) & hem
    Lb = 0.55 + 0.25 * (fold - 0.5) + 0.25 * leaf
    col[band] = TR(np.clip(Lb, 0, 1))[band] * 0.95
    if style == 'high':
        tb = outside & (((t > 0.86) & (t < 0.925)) | (((u > 0.04) & (u < 0.075)) | ((u > 0.925) & (u < 0.96))))
        col[tb] = lerp(tc * 0.25, np.minimum(tc * 1.5, 1), L * 1.1)[tb]
    # lining: darker, plain
    lin = ~outside
    col[lin] = (lerp((0.03, 0.03, 0.035), (0.18, 0.17, 0.17), 0.4 + 0.4 * nz) if style == 'high' else lerp(tc * 0.07, tc * 0.6, 0.4 + 0.4 * nz))[lin]
    return col.clip(0, 1)
