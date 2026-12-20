#!/usr/bin/env python3
"""Barracks / troop-info preview pictures (Body pictures of the 2D formation) for the new troops (USER 2026-12-15 16:06:
"there's no unit ... we need the barracks previews as well ... use the human ones, add the weapons onto them, same scale, same
size ... the spell swords, the elf units").

The formation (K2UI2DFormation, SetupUnitPreviewSlot 0x7125D0) draws every soldier with the picture
Data\\Interface\\Body\\<name>_<variant>_Bdy (name: 0x81C8D0, variant = the troop's soldier look, roster +0x38) in the body
rectangle of its UnitUVInfo row (UnitUVID[soldier type][variant]). Each new troop gets one picture per look it can wear, rendered
from its own model, look mesh, stand pose (K2A slot 0x00, frame 0) and default weapons (K2A equipment shown at spawn), all at
the same scale (PX px per model unit; a human soldier ~ 76 px tall, as the game's infantry pictures), facing left like the game's.
Canvas CW x CH, feet at (FX, FY); DXT5 (ImageMagick) like the game's DXT3 pictures.

Test 55g (USER 2026-12-16, Iddy's video 1:43 / 2:29: the new troops' previews "look as if they are laying down"): the formation
draws only the texture's TOP-LEFT w x h pixels (DrawUnitPreviewSlot 0x7135A0 -> DrawTextureRect(0, 0, w, h, ...)), w x h x layout %
big, feet at (px, py) - the game's soldiers are ~44-67 x 84-88 in the top-left of a 64x128 / 128x128 texture. Ours claimed the
whole 128 x 128, so each soldier was drawn up to three times the game's size over its neighbours. Now each troop's pictures are
cropped to the union of its looks' outlines, placed top-left in the smallest power-of-two texture that holds it, and the rectangle
+ feet go to net/bfb_rect.inc (eq.c bfb_uv writes them into the troop's UnitUVInfo row).

  barracks_pics.py DATA1_DAT ASSETS_DIR OUTDIR [--preview PNG] [--rect net/bfb_rect.inc]
"""
import argparse, os, struct, subprocess, sys, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import smfx_render as R
from orc_archer_gen import read_k2a

CW, CH, FX, FY = 256, 256, 128, 236   # Test 55g: big canvas, cropped afterwards (crop_unit)
PX = 0.47                                  # pixels per model unit (a human soldier ~ 80 px, as uv_hu_infantry_0_bdy)
YAW_DWARF = 150                            # the dwarf's stand pose faces the other way: front three-quarter, facing left (as uv_hu_hero_dwarf_0_bdy)
YAW, PITCH = 150, -15                      # Test 58b (USER 2026-12-17 17:55: "the default infantry and elf archers feet are more grounded
                                           # foward facing almost as if we are looking down on them - the previews you've done are almost
                                           # arched upwards/backwards"; 18:11 approved, "remember this for future use of the previews"):
                                           # a POSITIVE pitch here puts the camera BELOW the figure (looking up), so Test 58's fit (searched
                                           # pitch 0..60 only) and every earlier camera looked up at the troops. Refitted by outline against
                                           # the game's own pictures rendered from their own models: uv_hu_infantry_0 IoU 0.80 -> 0.91,
                                           # uv_du_dark_archer_0 0.68 -> 0.79 with yaw 150, pitch -15 (from above) and a perspective camera.
PERSP, PCY = 300.0, 90.0                   # Test 58b: perspective camera distance (model units; None = orthographic), aim height
BRIGHT = 1.35                              # the game's pictures are lit brighter than this renderer's key light
SS = 3
SLOT = 0                                   # K2A slot whose first motion is the pose (0x00 stand)
HUMAN = ['C_HU_NR', 'C_HU_LI', 'C_HU_HV', 'C_HU_FL', 'C_HL_L00', 'C_HL_L01', 'C_HL_L02', 'C_HL_H00', 'C_HL_H01', 'C_HL_H02',
         'C_HL_F00', 'C_HL_F01', 'C_HL_F02']
ORC = ['C_DU_ON', 'C_DU_OL', 'C_DU_OH', 'C_DL_OL00', 'C_DL_OL01', 'C_DL_OL02', 'C_DL_OH00', 'C_DL_OH01', 'C_DL_OH02']
ELF = ['C_DU_EL', 'C_DU_EH', 'C_DL_EL00', 'C_DL_EL01', 'C_DL_EL02', 'C_DL_ER02', 'C_DL_ER01', 'C_DL_ER00']
# name, skeleton (relative to ASSETS or game), action file, looks {variant: mesh}
UNITS = [
    ('UV_BFB_JAVELIN',     'sergeant/units/C_HUMAN.SAF',    'javelin/units/C_HUMAN_JAVELIN.K2A',      dict(enumerate(HUMAN))),
    ('UV_BFB_MAULER',      'sergeant/units/C_HUMAN.SAF',    'mauler/units/C_HUMAN_MAULER.K2A',        dict(enumerate(HUMAN))),
    ('UV_BFB_SERGEANT',    'sergeant/units/C_HUMAN.SAF',    'sergeant/units/C_HUMAN_SERGEANT.K2A',    dict(enumerate(HUMAN))),
    ('UV_BFB_SANDSTALKER', 'orc_archer/units/C_ORC.SAF',    'orc_archer/units/C_ORC_ARCHER.K2A',      dict(enumerate(ORC))),
    ('UV_BFB_SPELLSWORD',  'spellsword/units/C_ELF.SAF',    'spellsword/units/C_ELF_SPELLSWORD.K2A',  dict(enumerate(ELF))),
    ('UV_DU_DARK_ARCHER',  'arein/units/C_ELF.SAF',         '@C_ELF_ARCHER.K2A',                      {8: 'C_HL_EA0', 9: 'C_HL_EA1', 10: 'C_HL_EA2',
                                                                                                   11: 'C_HL_AA0', 12: 'C_HL_AA1', 13: 'C_HL_AA2'}),   # + the Arein looks (USER 2026-12-16)
    # Battle Harness (USER 2026-12-16): the Dwarf's look 3 (the game's own picture name; looks 0-2 keep the game's pictures)
    ('UV_HU_HERO_DWARF',   'dwarfmauler/units/C_DWARF.SAF', '@C_DWARF.K2A',                           {3: 'C_HL_DH0', 4: 'C_HL_DH1'}, dict(yaw=YAW_DWARF, solid_team=True, bright=1.45)),
    # Thane (USER 2026-12-16 12:55): the hero 74 in his look 5 (C_HL_DH2) with his hammer (C_THANE.K2A); the dwarf's picture name
    # (eq.c nch_src / bfb_t: UV_HU_HERO_DWARF_5_Bdy) but a rectangle of its own (bfb_t entry 74)
    ('UV_HU_HERO_DWARF',   'dwarfmauler/units/C_DWARF.SAF', 'dwarfmauler/units/C_THANE.K2A',          {5: 'C_HL_DH2'}, dict(yaw=YAW_DWARF, solid_team=True, bright=1.45, key='THANE')),
    # Arein High Knights (USER 2026-12-16): soldier type 75 in the Arein looks 3-5 (C_HL_AK0-2) with the Arein greatsword
    ('UV_BFB_HIGHKNIGHT',  'highknight/units/C_DARK_ELF_MALE.SAF', 'highknight/units/C_ELF_HIGHKNIGHT.K2A', {3: 'C_HL_AK0', 4: 'C_HL_AK1', 5: 'C_HL_AK2'},
     dict(scale=0.9)),   # Test 58b (USER 17:21 "the knights still looks abit big"; 18:11 approved at 0.9)
    # Test 58b (USER 2026-12-17 17:21: "Barracks preview for elf warriors in the new armor looks doesn't show"): the Elf Warriors'
    # soldiers are the Human Elf Leader (type 45), whose looks 3-8 (light elf C_HL_EW0-2, Arein C_HL_AW0-2) had no body picture -
    # the game's own name UV_HU_HERO_ELF_LEADER_<look>_Bdy (looks 0-2 keep the game's pictures)
    ('UV_HU_HERO_ELF_LEADER', 'arein/units/C_HUMAN_ELF_LEADER.SAF', '@C_HUMAN_ELF_LEADER.K2A',
     {3: 'C_HL_EW0', 4: 'C_HL_EW1', 5: 'C_HL_EW2', 6: 'C_HL_AW0', 7: 'C_HL_AW1', 8: 'C_HL_AW2'}, dict(key='EW')),
    # Test 60 (USER 2026-12-18): the Dwarf's look 6, the Worn Battle Harness (C_HL_DH3) - its own bfb_t row / rectangle (the beard)
    ('UV_HU_HERO_DWARF',   'dwarfmauler/units/C_DWARF.SAF', '@C_DWARF.K2A',                           {6: 'C_HL_DH3'}, dict(yaw=YAW_DWARF, solid_team=True, bright=1.45, key='WORN')),
    # Dwarf Battle Tank (USER 2026-12-18): soldier type 76, the catapult body's look 1 (C_HU_DT0) in its stand (motion 10); no Bip01 -
    # the chassis bone is the root; drawn smaller than a soldier's scale (the game's catapult picture is 216 x 256, feet 115, 188)
    ('UV_BFB_TANK',        'tank/units/C_CATAPULT.SAF',     'tank/units/C_DWARF_TANK.K2A',            {0: 'C_HU_DT0', 1: 'C_HU_DT0'}, dict(root='BoxBone05', scale=0.42, solid_team=True, bright=1.2, persp=1300.0, pcy=200.0)),
    # Scorpion Catapult (USER 2026-12-20): soldier type 79, the Scorpion body's look 1 (C_DU_SC0) in its idle (slot 0x00, the arm
    # upright); root BoxBone01; about the game's Scorpion picture size (UV_DU_SCORPION_0_Bdy 211 x 256, feet 140, 165)
    ('UV_BFB_SCORPCAT',    'scorpcat/units/C_SCORPION.SAF', 'scorpcat/units/C_SCORPION_CATAPULT.K2A', {0: 'C_DU_SC0', 1: 'C_DU_SC0'}, dict(root='BoxBone01', scale=0.40, solid_team=True, bright=1.2, persp=1600.0, pcy=260.0)),
]

class Src:
    """game pack + the repository's assets (loose files win, as in the game)"""
    def __init__(self, data1, assets, units):
        self.pk = R.pack_index(data1); self.assets = assets; self.units = units
        self.loose = {}
        for root, _, fs in os.walk(assets):
            if os.path.relpath(root, assets).split(os.sep)[0] == 'src': continue   # assets/src: generator inputs, not installed files
            for f in fs: self.loose.setdefault(f.lower(), os.path.join(root, f))
    def read(self, name):
        p = self.loose.get(name.lower())
        if p: return open(p, 'rb').read()
        p = os.path.join(self.units, name)
        if os.path.exists(p): return open(p, 'rb').read()
        return R.pack_read(self.pk, name)

def weapon_files(src):
    # every WeaponList.txt of the assets (each is the game's + its own rows; Thane: the dwarf hammers 360-367 of dwarfmauler)
    fs = [os.path.join(r, f) for r, _, n in os.walk(src.assets) for f in n if f.lower() == 'weaponlist.txt']
    out = {}
    for d in [src.read('WeaponList.txt')] + [open(f, 'rb').read() for f in sorted(fs)]:
        wl = d.decode('latin1').replace('\r\n', '\n').split('\n')[1:]
        for l in wl:
            if l.strip(): out.setdefault(int(l.split()[0]), l.split()[1].rsplit('.', 1)[0])
    return out

def world_from_skin(saf, skin):
    return {b['name']: np.linalg.inv(b['inv']) @ skin[b['name']] for b in saf['bones']}

def figure(src, wf, saf_d, k2a, mesh, root_bone='Bip01'):
    saf = R.parse_saf(saf_d); k = read_k2a(k2a)
    m = [struct.unpack_from('<i', e, 4)[0] for ln, es in k['slots'][SLOT] for e in es if e[3] == 0][0]
    skin = R.pose_skin(saf, m, 0); W = world_from_skin(saf, skin); bn = [b['name'] for b in saf['bones']]
    objs = R.parse_smfx(src.read(mesh + '.SMFX')); R.apply_pose(objs, skin)
    for x in k['eq']:
        mid, fl, bone = x >> 16, (x >> 12) & 15, x & 0xFFF
        if not fl & 8 or mid == 0xFFFF: continue
        wo = R.parse_smfx(src.read(wf[mid] + '.SMFX'))
        M = W[bn[bone]]
        for o in wo:
            o['pos'] = (np.c_[o['pos'], np.ones(len(o['pos']))] @ M)[:, :3]; o['nrm'] = o['nrm'] @ M[:3, :3]; o['bones'] = []; o['parent'] = None
        objs += wo
    root = W[root_bone][3, :3]
    for o in objs: o['pos'] = o['pos'] - np.array([root[0], 0, root[2]])
    return objs

def draw(objs, pk, src=None, yaw=None, solid_team=False, bright=1.0, scale=1.0, persp=None, pcy=None):
    """smfx_render.render's rasteriser with a FIXED scale: model x/z 0, y 0 (the feet) at (FX, FY), PX px per unit"""
    W2, H2 = CW * SS, CH * SS
    yaw = YAW if yaw is None else yaw
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); cp, sp = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
    M = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])
    scale = PX * SS * scale; ox = FX * SS; oy = FY * SS   # scale: per race, as the game's (orcs 84 px / our 75, dwarf 80 / 75)
    col = np.zeros((H2, W2, 4), np.float32); zb = np.full((H2, W2), np.inf, np.float32)
    L = np.array([-0.45, 0.75, -0.5]); L /= np.linalg.norm(L)
    for o in [o for o in objs if not o['marker'] and len(o['tris'])]:
        tex = None
        if src is not None and o['tex']:   # loose files first (the repository's assets), as the game does
            p_ = src.loose.get(o['tex'].rsplit('.', 1)[0].lower() + '.dds')
            if p_: tex = np.asarray(Image.open(p_).convert('RGBA')).astype(np.float32) / 255.0
        if tex is None: tex = R.load_tex(pk, o['tex'])
        p = o['pos'] @ M.T; n = o['nrm'] @ M.T
        PD = persp or PERSP; PY = PCY if pcy is None else pcy   # (the tank: a camera further off - it is 4 x a soldier's size)
        if PD:   # Test 58b: a perspective camera PERSP model units from the figure's middle (PCY up), as the game's pictures
            c = M @ np.array([0.0, PY, 0.0]); q = p - c; f = PD / (PD + q[:, 2])
            p = np.c_[c[0] + q[:, 0] * f, c[1] + q[:, 1] * f, p[:, 2]]
        sx = ox + p[:, 0] * scale; syy = oy - p[:, 1] * scale; z = p[:, 2]
        shade = 0.45 + 0.75 * np.clip(n @ (M @ L), 0, 1)
        for a, b, c in o['tris']:
            xs = sx[[a, b, c]]; ys = syy[[a, b, c]]
            x0, x1 = int(max(0, math.floor(xs.min()))), int(min(W2 - 1, math.ceil(xs.max())))
            y0, y1 = int(max(0, math.floor(ys.min()))), int(min(H2 - 1, math.ceil(ys.max())))
            if x0 > x1 or y0 > y1: continue
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
            w2 = 1 - w0 - w1
            ins = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not ins.any(): continue
            zz = w0 * z[a] + w1 * z[b] + w2 * z[c]
            sub = zb[y0:y1 + 1, x0:x1 + 1]; vis = ins & (zz < sub)
            if not vis.any(): continue
            sh = w0 * shade[a] + w1 * shade[b] + w2 * shade[c]
            if tex is not None:
                u = w0 * o['uv'][a, 0] + w1 * o['uv'][b, 0] + w2 * o['uv'][c, 0]; v = w0 * o['uv'][a, 1] + w1 * o['uv'][b, 1] + w2 * o['uv'][c, 1]
                th, tw = tex.shape[:2]
                c4 = tex[(np.mod(v, 1.0) * th).astype(int).clip(0, th - 1), (np.mod(u, 1.0) * tw).astype(int).clip(0, tw - 1)]
            else:
                c4 = np.ones(gx.shape + (4,), np.float32) * 0.6
            if not (solid_team and 'team' in (o['tex'] or '').lower()): vis &= c4[..., 3] > 0.35   # the game draws team cloth solid
            sub[vis] = zz[vis]; dst = col[y0:y1 + 1, x0:x1 + 1]
            dst[vis, :3] = (c4[..., :3] * sh[..., None])[vis]; dst[vis, 3] = 1.0
    col[..., :3] *= BRIGHT * bright
    return Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8), 'RGBA').resize((CW, CH), Image.LANCZOS)

def p2(n, lo):
    v = lo
    while v < n: v *= 2
    return v

def crop_unit(ims):
    """union outline of a troop's pictures -> (images placed top-left in a power-of-two texture, (w, h, px, py))"""
    bb = [im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox() for im in ims]   # Test 58: faint fringe (DXT5 drops it) not counted
    bb = [b for b in bb if b]
    x0 = min(b[0] for b in bb); y0 = min(b[1] for b in bb); x1 = max(b[2] for b in bb); y1 = max(b[3] for b in bb)
    w, h = x1 - x0, y1 - y0; tw, th = p2(w, 64), p2(h, 128)
    out = []
    for im in ims:
        t = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); t.alpha_composite(im.crop((x0, y0, x1, y1)), (0, 0)); out.append(t)
    return out, (w, h, FX - x0, FY - y0)

def save_dds(im, fn):
    tmp = fn + '.png'; im.save(tmp)
    subprocess.run(['convert', tmp, '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=0', fn], check=True); os.remove(tmp)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('data1'); ap.add_argument('assets'); ap.add_argument('out'); ap.add_argument('--units', default='/tmp/uz/Units')
    ap.add_argument('--preview'); ap.add_argument('--only'); ap.add_argument('--rect')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    src = Src(a.data1, a.assets, a.units); wf = weapon_files(src); prev = []; rects = {}
    for name, sk, k2, looks, *yw in UNITS:
        o = dict(yw[0]) if yw else {}; key = o.pop('key', name); rb = o.pop('root', 'Bip01')
        if a.only and a.only not in (name, key): continue
        saf_d = open(os.path.join(a.assets, sk), 'rb').read()
        k2a = src.read(k2[1:]) if k2.startswith('@') else open(os.path.join(a.assets, k2), 'rb').read()
        vs = list(looks.items()); ims = [draw(figure(src, wf, saf_d, k2a, mesh, rb), src.pk, src, **o) for v, mesh in vs]
        ims, rc = crop_unit(ims); rects[key] = rc
        for (v, mesh), im in zip(vs, ims):
            save_dds(im, os.path.join(a.out, '%s_%d_Bdy.dds' % (name, v))); prev.append((name, v, im, rc))
        print(name, 'texture %dx%d' % ims[0].size, 'rect w %d h %d feet %d,%d' % rc)
    if a.rect and rects:
        order = ['UV_BFB_JAVELIN', 'UV_BFB_SANDSTALKER', 'UV_BFB_MAULER', 'UV_BFB_SPELLSWORD', 'UV_BFB_SERGEANT', 'UV_DU_DARK_ARCHER', 'UV_HU_HERO_DWARF', 'THANE', 'UV_BFB_HIGHKNIGHT', 'EW', 'EW', 'EW', 'WORN', 'UV_BFB_TANK', 'UV_BFB_SCORPCAT']   # eq.c bfb_t order
        with open(a.rect, 'w') as f:
            f.write('/* generated by scripts/tools/barracks_pics.py: body rectangle w, h and feet x, y of each bfb_t troop (eq.c) */\n')
            f.write('static short bfb_rect[][4] __attribute__((section(".ktext_d"))) = {\n')
            for n in order: f.write('    { %d, %d, %d, %d },   /* %s */\n' % (rects[n] + ({'THANE': 'UV_HU_HERO_DWARF_5 (Thane)', 'EW': 'UV_HU_HERO_ELF_LEADER_3-8 (Elf Warriors)', 'WORN': 'UV_HU_HERO_DWARF_6 (Worn Battle Harness)'}.get(n, n),)))
            f.write('};\n')
    if a.preview and prev:
        # as the formation draws them: the rectangle only, at the size the game gives a soldier (no extra scale)
        cols = 13; cw = max(r[0] for *_, r in prev) + 8; ch = max(r[1] for *_, r in prev) + 8
        rows = math.ceil(len(prev) / cols); sh = Image.new('RGBA', (cols * cw, rows * ch), (60, 62, 70, 255))
        for i, (_, _, im, r) in enumerate(prev): sh.alpha_composite(im.crop((0, 0, r[0], r[1])), ((i % cols) * cw + 4, (i // cols) * ch + 4))
        sh.save(a.preview)

if __name__ == '__main__':
    main()
