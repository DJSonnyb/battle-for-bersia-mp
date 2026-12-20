"""TEST51 (USER 2026-12-14: the officer-look items show "no preview image"): Barracks item pictures for the 22 look items.
The troop info menu loads Data\\Interface\\ItemImage\\<ItemTypeInfo model><variant %02d>.dds (K2MenuTrpInfoAndBrck, Dr.dray's
decomp: sprintf("%s%02d.dds", name, item->field_0xc)); a look item's variant is 0x4C00 + body*16 + look (net/eq.c lk_items), so
e.g. Spike Helmet Orc on Orc light armour asks for A_DU_OE19477.dds. A loose file wins over data4.dat (codex files-and-folders).
Format as the game's own item pictures: DXT1 128x128, no mip-maps (8320 bytes). Picture = the look rendered front-on, upper
body, on black. Writes assets/itemimage/*.dds + assets/itemimage/preview.png. Needs data1.dat (DATA1 env or argv[1])."""
import os, sys, numpy as np
from PIL import Image, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pack import Pack; from smf import read_smf; import render as R
OUT = os.path.join(HERE, '..', '..', 'assets', 'itemimage')
p = Pack(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('DATA1', '/mnt/user-data/uploads/data1.dat'))
# (body, look, mesh) - must match net/eq.c lk_items; mesh per look from the codex unit-assembly body lists
LOOKS = [(1, 3, 'C_DL_OL00'), (1, 4, 'C_DL_OL01'), (1, 5, 'C_DL_OL02'), (1, 6, 'C_DL_OH00'), (1, 7, 'C_DL_OH01'), (1, 8, 'C_DL_OH02'),
         (0, 3, 'C_HU_FL'), (0, 4, 'C_HL_L00'), (0, 5, 'C_HL_L01'), (0, 6, 'C_HL_L02'), (0, 7, 'C_HL_H00'), (0, 8, 'C_HL_H01'),
         (0, 9, 'C_HL_H02'), (0, 10, 'C_HL_F00'), (0, 11, 'C_HL_F01'), (0, 12, 'C_HL_F02'),
         (2, 3, 'C_DL_EL00'), (2, 4, 'C_DL_EL01'), (2, 5, 'C_DL_EL02'), (2, 6, 'C_DL_ER02'), (2, 7, 'C_DL_ER01'),
         (6, 3, 'C_HL_P02')]
# troop armour item types (ItemTypeInfo model) -> bodies whose units wear them
TYPES = {'A_HU_NR': (0, 6), 'A_HU_LI': (0, 6), 'A_HU_HV': (0, 6), 'A_HU_FL': (0, 6), 'A_HU_PL': (0, 6),   # types 15-19
         'A_DU_ON': (1,), 'A_DU_OE': (1,), 'A_DU_OH': (1,),                                                   # 32-34
         'A_DU_EN': (2,), 'A_DU_EL': (2,)}                                                                    # 35-36
# Test 51: job-own looks (net/eq.c lk_items with a job): (armour type model, body, look, mesh). The Elf Archer wears the Longbow's
# armour (A_HU_LI) on the Elf body, the Elf Warrior the elf leader's (A_HL_EL) on the Human Elf Leader body; the pictures show the
# light-elf bodies as the game ships them (the looks' own meshes differ only in skeleton / material name).
JOB_LOOKS = [('A_HU_LI', 2, 8, 'C_HL_E00'), ('A_HU_LI', 2, 9, 'C_HL_E01'), ('A_HU_LI', 2, 10, 'C_HL_E02'),
             ('A_HL_EL', 29, 3, 'C_HL_E00'), ('A_HL_EL', 29, 4, 'C_HL_E01'), ('A_HL_EL', 29, 5, 'C_HL_E02')]
HIDE_TEAM = {'C_DL_OH02'}   # its big team-colour plume stands straight up in the T-pose and hides the helmet (hangs down in game)
def pic(mesh, frac=0.62):
    o = read_smf(p.read(mesh + '.SMFX') or p.read(mesh + '.SMF'))
    if mesh in HIDE_TEAM: o = [x for x in o if 'team' not in (x['tex'] or '').lower()]
    body = max((x for x in o if not x['marker']), key=lambda x: len(x['verts']))
    lo, hi = body['verts'].min(0), body['verts'].max(0); H = hi[1] - lo[1]
    c = np.array([(lo[0] + hi[0]) / 2, hi[1] - H * frac / 2, (lo[2] + hi[2]) / 2])
    im = R.render(p, o, 256, 256, 172, pitch=5, focus=(c, H * frac * 0.5), bg=(0, 0, 0)).resize((128, 128), Image.LANCZOS)
    return ImageEnhance.Brightness(im).enhance(1.25)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.dds'): os.remove(os.path.join(OUT, f))
    pics = {(b, l): pic(m) for b, l, m in LOOKS}
    n = 0
    for base, bodies in TYPES.items():
        for (b, l), im in pics.items():
            if b in bodies: im.save(os.path.join(OUT, '%s%02d.dds' % (base, 0x4C00 + b * 16 + l)), pixel_format='DXT1'); n += 1
    for base, b, l, m in JOB_LOOKS:
        im = pic(m); pics[(b, l)] = im
        im.save(os.path.join(OUT, '%s%02d.dds' % (base, 0x4C00 + b * 16 + l)), pixel_format='DXT1'); n += 1
    sheet = Image.new('RGB', (128 * 11, 128 * 3))
    for i, ((b, l), im) in enumerate(pics.items()): sheet.paste(im, ((i % 11) * 128, (i // 11) * 128))
    sheet.save(os.path.join(OUT, 'preview.png'))
    print(n, 'pictures in', os.path.normpath(OUT))
