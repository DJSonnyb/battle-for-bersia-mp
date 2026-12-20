#!/usr/bin/env python3
"""USER 2026-12-16 15:56 / 18:07: the Arein High Knights' looks - the same three Arein armours (Soldier / Captain / High Elf) on the
game's male elf (body type 33 "Dark Elf Male": C_DL_ME00 on C_DARK_ELF_MALE.SAF, here with Gerald's motions appended by
highknight_gen.py). USER 16:58: "perhaps the slightly bigger head size helmet size, will be good for when you do the male elf
versions of these, as they're going to be slightly stockier, slightly wider anyway".

arein_gen.py builds every piece from the body it dresses; its few fixed heights are the light elf's, mapped here (Y: piecewise
linear through the two skeletons' joints, the head's top), the fixed widths x XS (shoulders 17.2 / 13.0), the neck / hip centre
depths and the helm centre from the bones. What goes from C_DL_ME00: its shoulder pads (the clavicle pieces - the Arein pauldrons
take their place), the long hair (Ponytail1/11/12 - Ponytail2 is his jaw: under the helm, it would cut through the cape), the
head under the helm and the
ears. Its team-coloured trousers / loincloth (Morene's team texture) become its own material (the cape is the look's only team
colour). Repainted: the skin pale (a light elf), its dark ornate armour pieces (greaves, waist, sleeves) into the look's metal,
the gold filigree into the look's trim.

The cape: arein_cape.py with this body's anchors (between the shoulder blades), segment length (to the same height above the
ground) and collision capsules fitted to this body (limbs: their vertices round the bone; torso: one per 8 units of height).

  arein_male.py DATA1_DAT OUTDIR SAF_IN   (SAF_IN: assets/highknight/base/C_DARK_ELF_MALE.SAF; OUTDIR assets/highknight/units; writes C_HL_AK0-2.SMFX, their
                                           textures, C_DARK_ELF_MALE.SAF + the cape bones, item pictures)
"""
import sys, os, io, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf, smfw
import arein_gen as A

JOINTS = ['Bip01 Foot', 'Bip01 Calf', 'Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Neck', 'Bip01 Head']
def joint_y(W, n):
    if n in W: return W[n][3, 1]
    return W[n.replace('Bip01 ', 'Bip01 L ')][3, 1]
def setup(pk, saf_d=None):
    """arein_gen / arein_cape profile for the male elf"""
    import arein_cape as AC
    _, HF = saf.read_saf(pk.read('C_HUMAN_ELF_LEADER.SAF')); _, HM = saf.read_saf(saf_d or pk.read('C_DARK_ELF_MALE.SAF'))
    WF = saf.pose(HF, None, 0); WM = saf.pose(HM, None, 0)
    fy = [0.0] + [joint_y(WF, j) for j in JOINTS] + [174.0]
    my = [0.0] + [joint_y(WM, j) for j in JOINTS] + [195.5]
    A.YMAP = (np.array(fy), np.array(my)); A.XS = 1.25
    A.BASE = 'male'
    # USER 2026-12-16 19:18 ("some clipping issues too"; arein_clip.py MALE: the cuirass through the pauldrons already in the bind
    # pose - their fit hit the female cap - and the body through the cuirass in Gerald's big swings): pauldrons may grow to 1.85
    # (2.4 ballooned them), the cuirass sits 0.8 off the body (female 0.6), the tassets hang from one thigh each; arein_gen
    # build_geometry leaves the torso under the cuirass out of the drawn body (keep_vis)
    A.PAUL_CAP = 1.85; A.CUIR_OFF = 0.8; A.TASSET_SIDE = True
    A.NECK_Z = WM['Bip01 Neck'][3, 2] - 0.4
    A.HIP_Z = 1.5 + (WM['Bip01 L Thigh'][3, 2] - WF['Bip01 L Thigh'][3, 2])
    A.ZOFF = WM['Bip01 Spine2'][3, 2] - WF['Bip01 Spine2'][3, 2]
    A.HELM_C = WM['Bip01 Head'][3, :3] + np.array([0.0, 10.1, 0.5])
    A.HB = (0.80, 1.25, 2.5, 3.3, -7.0)        # his wider, longer face: a wider opening, cheek guards ending at the cheekbones
    return WM

def body_parts(o):
    """T, classes (unused), first-vertex bone per triangle, parts {head, drape}, keep"""
    T = smfw.tris(o); bn = A.vbones(o); v = o['vb'][:, :3]
    b0 = np.array([bn[t[0]] for t in T])
    pony = np.array([any(bn[i] in ('Bip01 Ponytail1', 'Bip01 Ponytail11', 'Bip01 Ponytail12') for i in t) for t in T])   # the hair (Ponytail2 is his JAW)
    pads = np.isin(b0, ['Bip01 L Clavicle', 'Bip01 R Clavicle'])
    parts = dict(head=np.isin(b0, ['Bip01 Head', 'Bip01 Ponytail2']), drape=np.zeros(len(T), bool))
    hc = A.HELM_C[1]
    locks = (b0 == 'Bip01 Head') & (v[T, 1].min(1) < hc - 9.0) & (np.abs(v[T, 0]).max(1) > 4.0)   # the side locks hanging from the temples past the jaw
    uvc = o['vb'][:, 6:8][T].mean(1)
    clasps = (uvc[:, 0] > 0.29) & (uvc[:, 0] < 0.43) & (uvc[:, 1] < 0.22)   # the two long hair clasps hanging past the jaw (texture top middle)
    # USER 2026-12-16 19:17 (the face): the dark elf's ornate temple pieces (gold leaf plates beside the helm's cheek guards) and his
    # collar clasp at the throat (above the gorget) - dark elf jewellery, not the Arein knight's
    temples = (uvc[:, 0] > 0.64) & (uvc[:, 0] < 0.77) & (uvc[:, 1] > 0.31) & (uvc[:, 1] < 0.53) & np.isin(b0, ['Bip01 Head', 'Bip01 Ponytail2'])
    collar = (uvc[:, 0] > 0.42) & (uvc[:, 0] < 0.545) & (uvc[:, 1] > 0.575) & (uvc[:, 1] < 0.64)
    print('male body: temple pieces %d tris, collar clasp %d tris' % (temples.sum(), collar.sum()))
    keep = ~(pony | pads | locks | clasps | temples | collar)
    return T, np.array(['other'] * len(T)), b0, parts, keep

def proxies(o, lim, W0, keep, T):
    """collision capsules for arein_cape (bind world): limbs round their bones, the torso every 8 units"""
    bn = A.vbones(o); v = o['vb'][:, :3].astype(float); used = np.unique(T[keep].ravel())
    lb = A.vbones(lim); lv = lim['vb'][:, :3].astype(float)
    V = np.r_[v[used], lv]; B = np.r_[bn[used], lb]
    out = []
    for b, ch in (('Bip01 L Thigh', 'Bip01 L Calf'), ('Bip01 R Thigh', 'Bip01 R Calf'), ('Bip01 L Calf', 'Bip01 L Foot'), ('Bip01 R Calf', 'Bip01 R Foot'),
                  ('Bip01 L Foot', None), ('Bip01 R Foot', None), ('Bip01 L UpperArm', 'Bip01 L Forearm'), ('Bip01 R UpperArm', 'Bip01 R Forearm')):
        s = V[B == b]; j = W0[b][3, :3]; e = W0[ch][3, :3] if ch else j + W0[b][0, :3] * 12
        ax = e - j; L = np.linalg.norm(ax); ax /= L; t = (s - j) @ ax; r = np.linalg.norm((s - j) - np.outer(t, ax), axis=1)
        out.append((b, None, None, float(np.percentile(r, 90)) + (1.0 if 'Calf' in b or 'Foot' in b else 2.0)))
    torso = np.isin(B, ['Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2'])
    ys = np.arange(A.Y(84.0), A.Y(144.0), 8.0)
    tb = [(n, W0[n][3, 1]) for n in ('Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2')]
    for y in ys:
        q = V[torso & (np.abs(V[:, 1] - y) < 4)]
        if len(q) < 6: continue
        zc = (q[:, 2].min() + q[:, 2].max()) / 2; r = (q[:, 2].max() - q[:, 2].min()) / 2; w = np.abs(q[:, 0]).max()
        hw = max(w - r, 0.0); bone = min((n for n, by in tb if by <= y + 2), key=lambda n: abs(dict(tb)[n] - y), default='Bip01 Pelvis')
        out.append((bone, (-hw, y, zc), (hw, y, zc), r + 1.5))
    return out

def face_skin(src, res):
    """USER 2026-12-16 19:17 ("the face ... very washed out almost no detail at all"): the skin keeps the source's modelling. The
    dark elf's tattoo lines (forehead, cheek to ear) are painted out with the local median; the luminance is stretched over the
    face's own range (2nd .. 98th percentile) with a gamma that puts its mid-tones on the skin's mid-tone, so brow, eyelids, nose,
    lips and jaw keep their shading; the brow ridge's pale strokes become blond brows, the eye pale grey-blue with a dark lid line.
    Regions in texture pixels of the 1024 texture (the face is the top-left 300 x 390, its centre line at x 0)."""
    from PIL import ImageFilter
    k = res / 1024.0
    L = src @ np.array([0.30, 0.55, 0.15])
    Li = Image.fromarray((np.clip(L, 0, 1) * 255).astype(np.uint8))
    med = np.asarray(Li.filter(ImageFilter.MedianFilter(15))).astype(float) / 255
    yy, xx = np.mgrid[0:res, 0:res] / k
    face = (xx < 300) & (yy < 390)
    tat = face & (med - L > 0.03) & ((yy < 92) | ((xx >= 140) & (yy >= 100) & (yy <= 210)))
    tat = np.asarray(Image.fromarray((tat * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0
    Lc = np.where(tat, med, L)
    f = Lc[face & (Lc > 0.08)]; lo, hi = np.percentile(f, [2, 98])
    t = np.clip((Lc - lo) / (hi - lo), 0, 1) ** 0.5
    t = np.asarray(Image.fromarray((t * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0 * k))).astype(float) / 255
    t = 0.12 + 0.78 * t                                                   # no black pits, no blown-out cheeks
    # the throat (below the chin, y >= 300): the dark elf's choker there - smooth skin with a soft shade instead
    throat = face & (yy >= 300)
    tb = np.asarray(Image.fromarray((t * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10 * k))).astype(float) / 255
    t[throat] = 0.42 + 0.25 * tb[throat]
    out = ramp3(((0.30, 0.19, 0.14), (0.80, 0.62, 0.50), (0.98, 0.86, 0.75)), t)
    brow = face & (L - med > 0.035) & (xx >= 88) & (xx <= 142) & (yy >= 66) & (yy <= 152)
    brow = np.asarray(Image.fromarray((brow * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    out[brow] = (np.array([0.46, 0.37, 0.25]) * (0.8 + 0.3 * t[brow, None]))
    eye = face & (xx >= 55) & (xx <= 118) & (yy >= 150) & (yy <= 164)
    iris = eye & (L - med > 0.05); lid = eye & (med - L > 0.09)
    out[iris] = np.array([0.80, 0.84, 0.88]) * (0.75 + 0.25 * t[iris, None]); out[lid] = np.array([0.24, 0.15, 0.11])
    face_skin.throat = throat
    return out.clip(0, 1)

def ramp3(c, t):
    c = np.asarray(c, float); t = np.clip(t, 0, 1)[..., None]
    return np.where(t < 0.5, c[0] + (c[1] - c[0]) * (t / 0.5), c[1] + (c[2] - c[1]) * ((t - 0.5) / 0.5))

def paint_body(style, obj):
    """C_DL_ME00's body texture (the texture pack's 1024 upscale) repainted: pale skin, the ornate dark armour in the look's metal,
    its gold filigree in the look's trim; the hair (what is left of it) silver"""
    import arein_tex as AT, matplotlib.colors as mc
    src = np.asarray(Image.open(os.path.join(A.TEXPACK, 'C_DL_ME00_BODY.dds')).convert('RGB')).astype(float) / 255
    res = src.shape[0]; pos, nrm, bn, cover = AT.raster_obj(obj, res)
    hsv = mc.rgb_to_hsv(src); H_, S_, V_ = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    L = src @ np.array([0.30, 0.55, 0.15]); Ln = np.clip((L - 0.02) / 0.6, 0, 1)
    pal = AT.PALETTES[style]; TR = AT.gold if pal['trim'] == 'gold' else AT.silver
    bstr = bn.astype(str); head = (bstr == 'Bip01 Head') | (bstr == 'Bip01 Ponytail2')   # Ponytail2: the jaw
    gold = (H_ > 0.07) & (H_ < 0.18) & (S_ > 0.30) & (V_ > 0.35)
    yy, xx = np.mgrid[0:res, 0:res] * (1024.0 / res); facer = (xx < 300) & (yy < 390)
    hair = head & (S_ < 0.15) & (V_ > 0.55) & ~facer   # USER 19:17: the dark elf's skin is grey - its bright cheeks / nose were taken
                                                     # for hair (silver patches); the face rectangle has none
    neck = bstr == 'Bip01 Neck'
    skin = (head | (neck & (pos[..., 1] > A.gorget()[0] - 1.0))) & ~hair & ~gold & (V_ < 0.75)   # face, jaw and throat (above the gorget's foot)
    out = AT.ramp3(pal['metal'], 0.15 + 0.95 * Ln)                     # the dark elf armour -> the look's metal
    if style == 'high':
        cloth = (S_ < 0.25) & (V_ < 0.25) & ~head                    # its black cloth stays black silk for the High Elf
        out[cloth] = AT.ramp3(((0.01, 0.01, 0.012), (0.07, 0.07, 0.08), (0.25, 0.25, 0.28)), 0.2 + Ln)[cloth]
    out[gold] = TR(np.clip(Ln[gold] * 1.1, 0, 1))
    skin = (head | (neck & (pos[..., 1] > A.gorget()[0] - 1.0))) & ~hair & ~(gold & ~neck)   # (the V < 0.75 limit dropped: highlights)
    fs = face_skin(src, res); skin |= face_skin.throat & (head | neck) & ~hair   # the throat: skin even where the choker had gold
    out[skin] = fs[skin]
    # the neck above the gorget: the dark elf's collar there (a brown band with a gold clasp) -> smooth skin
    from PIL import ImageFilter
    nk = neck & (pos[..., 1] > A.gorget()[0] - 1.0) & cover
    Lb = np.asarray(Image.fromarray((np.clip(Ln, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12 * res / 1024))).astype(float) / 255
    out[nk] = ramp3(((0.30, 0.19, 0.14), (0.80, 0.62, 0.50), (0.98, 0.86, 0.75)), 0.48 + 0.2 * Lb)[nk]
    skin |= nk
    # the skin islands' borders: the texture's dark gutter round them showed as a dark seam along the jaw - skin colour carried
    # 6 texels out over the uncovered gutter
    from scipy.ndimage import distance_transform_edt
    dist, (iy, ix) = distance_transform_edt(~skin, return_indices=True)
    gut = ~cover & (dist <= 6 * res / 1024)
    out[gut] = out[iy[gut], ix[gut]]
    out[hair] = AT.ramp3(((0.30, 0.30, 0.32), (0.78, 0.78, 0.80), (0.98, 0.97, 0.94)), Ln)[hair]
    spec = np.full((res, res), 0.75); spec[gold] = 0.95; spec[skin | hair] = 0.08
    return out.clip(0, 1), spec.clip(0, 1)

def paint_limbs(style, obj):
    """the trousers / loincloth (Morene's team texture layout) - the look's undersuit cloth, its trims in the look's trim"""
    import arein_tex as AT
    src = np.asarray(Image.open(os.path.join(A.TEXPACK, 'c_ds_mr_team.dds')).convert('RGB')).astype(float) / 255
    L = src @ np.array([0.30, 0.55, 0.15]); Ln = np.clip((L - 0.03) / 0.7, 0, 1)
    UNDER = {'soldier': ((0.015, 0.018, 0.026), (0.09, 0.10, 0.13), (0.30, 0.33, 0.40)), 'captain': ((0.02, 0.012, 0.01), (0.11, 0.07, 0.05), (0.34, 0.24, 0.18)),
             'high': ((0.01, 0.01, 0.012), (0.07, 0.07, 0.08), (0.20, 0.20, 0.23))}[style]
    out = AT.ramp3(UNDER, 0.2 + 0.8 * Ln)
    return out.clip(0, 1), np.full(L.shape, 0.12)

MALE_NAMES = ['C_HL_AK%d' % k for k in range(3)]     # Arein High Knights looks 3-5 of the male elf body (eq.c ea_variants)
def generate(data1, outdir, saf_in, looks=(0, 1, 2), saf_cache=None):
    import arein_cape as AC, arein_tex as AT
    pk = pack.Pack(data1); os.makedirs(outdir, exist_ok=True)
    base_saf = open(saf_in, 'rb').read()
    WM = setup(pk, base_saf)
    # cape: this body's anchors / segment / capsules
    g0 = A.build_geometry(pk, 'soldier')
    yb = A.Y(141.5); back = g0['body']['vb'][:, :3]; bz = back[(np.abs(back[:, 1] - yb) < 3) & (np.abs(back[:, 0]) < 6), 2].min()
    AC.ANCH = np.array([[-9.5 * A.XS, yb, bz - 1.0], [0.0, yb + 0.5, bz - 2.0], [9.5 * A.XS, yb, bz - 1.0]])
    AC.SEG = (yb - A.Y(27.0)) / 4
    AC.PROXY = proxies(g0['body'], g0['limbs'], WM, g0['keep'], g0['T'])
    if saf_cache and os.path.exists(saf_cache):
        sM = open(saf_cache, 'rb').read()
    else:
        sM, _ = AC.build_saf(base_saf, 'LEADER')
        if saf_cache: open(saf_cache, 'wb').write(sM)
    open(os.path.join(outdir, 'C_DARK_ELF_MALE.SAF'), 'wb').write(sM)
    _, HM = saf.read_saf(sM); W2 = saf.pose(HM, None, 0)
    cape_bind = np.array([[W2[AC.NAMES[c][kk]][3, :3] for kk in range(AC.J - 1)] + [W2[AC.NAMES[c][AC.J - 2]][3, :3] + W2[AC.NAMES[c][AC.J - 2]][0, :3] * AC.SEG] for c in range(AC.CH)])
    out = {}
    for k in looks:
        style = A.STYLES[k]; nm = MALE_NAMES[k]
        mesh, g = build_mesh(pk, k, cape_bind, nm)
        open(os.path.join(outdir, nm + '.SMFX'), 'wb').write(smfw.write(mesh))
        col, spec = AT.paint_armour(style, g['armour'].arrays(), g['armour'].part)
        A.save_dds(col, os.path.join(outdir, nm + '_ARM.dds')); A.save_dds(spec, os.path.join(outdir, nm + '_ASPEC.dds'), (1024, 1024))
        bt, bs = paint_body(style, g['body']); A.save_dds(bt, os.path.join(outdir, nm + '_BODY.dds')); A.save_dds(bs, os.path.join(outdir, nm + '_BSPEC.dds'), (512, 512))
        lt, ls = paint_limbs(style, g['limbs']); A.save_dds(lt, os.path.join(outdir, nm + '_LIMB.dds')); A.save_dds(ls, os.path.join(outdir, nm + '_LSPEC.dds'), (512, 512))
        for n in range(1, 7): A.save_dds(AT.paint_cape(style, n), os.path.join(outdir, nm + '_TEAM_%d.dds' % n))
        out[k] = dict(mesh=mesh, g=g, tex=(col, spec, bt, bs, lt, ls))
        print('male look %d (%s): %d armour verts; cape %d verts' % (k, style, len(mesh['objs'][3]['vb']), len(mesh['objs'][0]['vb'])), flush=True)
    item_pictures(outdir, os.path.join(outdir, '..', '..', 'itemimage'), looks)
    return out

HK_KEY, HK_LOOK0 = 30, 3     # eq.c: the High Knights' look items (key HK_KEY, looks 3-5 on the armour page, type 49 A_HL_EL)
def item_pictures(outdir, itemdir, looks=(0, 1, 2)):
    """Barracks item pictures A_HL_EL<0x4C00 + HK_KEY*16 + 3 + k>.dds (19939-19941): the look's upper body front-on on black, from
    the written mesh and textures (cape in team colour 1), 128 x 128 DXT1 like the game's"""
    import render_s as RS
    from PIL import ImageEnhance
    os.makedirs(itemdir, exist_ok=True); ims = []
    for k in looks:
        nm = MALE_NAMES[k]; m = smfw.read(open(os.path.join(outdir, nm + '.SMFX'), 'rb').read()); ob = []
        for o in m['objs']:
            t = smfw.mat_tex(o['mat'], 0).rsplit('.', 1)[0]; sp = smfw.mat_tex(o['mat'], 1).rsplit('.', 1)[0]
            tx = RS.load(os.path.join(outdir, t + '.dds'))
            spt = np.asarray(Image.open(os.path.join(outdir, sp + '.dds')).convert('L').resize(tx.shape[1::-1])).astype(np.float32) / 255 if sp else None
            ob.append(dict(verts=o['vb'][:, :3].astype(float), nrm=o['vb'][:, 3:6].astype(float), uvs=o['vb'][:, 6:8], tris=smfw.tris(o), tex=tx, spec=spt))
        v = m['objs'][1]['vb'][:, :3]; top = v[:, 1].max()
        im = RS.render(ob, 256, 256, 172, 5, (np.array([0.0, top - 31.0, 1.0]), 35.0), bg=(0, 0, 0)).resize((128, 128), Image.LANCZOS)
        im = ImageEnhance.Brightness(im).enhance(1.2); ims.append(im)
        im.save(os.path.join(itemdir, 'A_HL_EL%02d.dds' % (0x4C00 + HK_KEY * 16 + HK_LOOK0 + k)), pixel_format='DXT1')
    return ims

def build_mesh(pk, k, cape_bind, nm):
    """arein_gen.build_mesh with this look's names (C_HL_AK<k>)"""
    import arein_cape as AC
    style = A.STYLES[k]; g = A.build_geometry(pk, style)
    src = g['src']; o = g['body']; lim = g['limbs']; bmat = o['mat']
    if style == 'high': cV, cN, cUV, cB, cT = A.robe_mesh(g, cape_bind)
    else: cV, cN, cUV, cB, cT = AC.cape_mesh(cape_bind)
    cape = A.new_obj(cV, cN, cUV, cB, cT, nm + '_cape', smfw.mat_set(bmat, name=nm + '_TEAM', tex={0: nm + '_TEAM_1.bmp', 1: ''}))
    body = A.obj_from(o, g['keep_vis'], nm + '_body', smfw.mat_set(bmat, name=nm + '_BODY', tex={0: nm + '_BODY.bmp', 1: nm + '_BSPEC.bmp'}))
    limbs = A.obj_from(lim, np.ones(len(smfw.tris(lim)), bool), nm + '_limbs', smfw.mat_set(bmat, name=nm + '_LIMB', tex={0: nm + '_LIMB.bmp', 1: nm + '_LSPEC.bmp'}))
    P, N, UV, B, T = g['armour'].arrays()
    arm = A.new_obj(P, N, UV, B, T, nm + '_armour', smfw.mat_set(bmat, name=nm + '_ARM', tex={0: nm + '_ARM.bmp', 1: nm + '_ASPEC.bmp'}))
    objs = [cape, body, limbs, arm]
    allp = np.concatenate([x['vb'][:, :3] for x in objs])
    return dict(head=src['head'], objs=objs, bbox=np.r_[allp.min(0), allp.max(0)].astype(np.float32)), g

if __name__ == '__main__':
    if sys.argv[1] == '--pictures':   # arein_male.py --pictures OUTDIR: only the item pictures, from the written looks
        sh = Image.new('RGB', (384, 128))
        for i, im in enumerate(item_pictures(sys.argv[2], os.path.join(sys.argv[2], '..', '..', 'itemimage'))): sh.paste(im, (i * 128, 0))
        sh.save('/tmp/hk_items.png'); sys.exit()
    generate(sys.argv[1], sys.argv[2], sys.argv[3], saf_cache=os.environ.get('AREIN_MALE_SAF_CACHE'))
