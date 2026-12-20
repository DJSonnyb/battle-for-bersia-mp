import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pack import Pack; from smf import read_smf; import render as R
p = Pack('/mnt/user-data/uploads/data1.dat')
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
BODIES = {
 'Orc': (['C_DU_ON','C_DU_OL','C_DU_OH','C_DL_OL00','C_DL_OL01','C_DL_OL02','C_DL_OH00','C_DL_OH01','C_DL_OH02'], 'Orc Infantry, Axemen, Riders, Sappers, banner, Orc Leader'),
 'Human': (['C_HU_NR','C_HU_LI','C_HU_HV','C_HU_FL','C_HL_L00','C_HL_L01','C_HL_L02','C_HL_H00','C_HL_H01','C_HL_H02','C_HL_F00','C_HL_F01','C_HL_F02','c_hu_Hugh','C_HU_GK','C_HU_PP','C_HU_WD'], 'Infantry, Archers, Spearmen, Sappers, Mortar, Cavalry, Knights'),
 'Elf': (['C_DU_EL','C_DU_EH','C_DL_EL00','C_DL_EL01','C_DL_EL02','C_DL_ER02','C_DL_ER01','C_DL_ER00'], 'Dark Elf Archers, Fighters, Cavalry and the rest'),
 'Paladin': (['C_HU_PL','C_HL_P00','C_HL_P01','C_HL_P02','C_HU_WT'], 'Paladins'),
 'Ogre': (['C_DS_UK','C_DL_OG00','C_DL_OG01','C_DL_OG02'], 'Ogres'),
}
OFFERED = {'Orc': {0,1,2}, 'Human': {0,1,2}, 'Elf': {0,1,2}, 'Paladin': {0,1,2}, 'Ogre': {0,1,2}}
def tile(mesh):
    o = read_smf(p.read(mesh + '.SMFX') or p.read(mesh + '.SMF'))
    body = max((x for x in o if not x['marker']), key=lambda x: len(x['verts']))
    lo, hi = body['verts'].min(0), body['verts'].max(0)
    full = R.render(p, o, 230, 330, 160, pitch=6, focus=((lo + hi) / 2 * np.array([1, 1, 1]), (hi[1] - lo[1]) * 0.58))
    hv = body['verts'][body['verts'][:, 1] > hi[1] - (hi[1] - lo[1]) * 0.22]
    hc = (hv.min(0) + hv.max(0)) / 2
    head = R.render(p, o, 230, 230, 155, pitch=4, focus=(hc, max(hv.max(0)[1] - hv.min(0)[1], 30) * 0.75))
    return full, head
for name, (meshes, users) in BODIES.items():
    cols = 5 if len(meshes) > 9 else min(len(meshes), 5); rows = (len(meshes) + cols - 1) // cols
    TW, TH = 240, 330 + 230 + 48
    sheet = Image.new('RGB', (cols * TW + 10, rows * TH + 56), (24, 25, 30)); d = ImageDraw.Draw(sheet)
    d.text((10, 8), '%s body - looks the game has (used by: %s)' % (name, users), font=F, fill=(235, 225, 190))
    d.text((10, 32), 'Looks 0-2 are offered in the Barracks today; the others are the officer/elite looks. Models shown in their T-pose (plumes and hair hang down in game).', font=f2, fill=(170, 170, 170))
    for i, m in enumerate(meshes):
        full, head = tile(m); x = 5 + (i % cols) * TW; y = 56 + (i // cols) * TH
        sheet.paste(full, (x + 5, y + 40)); sheet.paste(head, (x + 5, y + 40 + 330))
        d.text((x + 8, y + 4), 'Look %d' % i, font=F, fill=(255, 210, 120) if i not in OFFERED[name] else (150, 200, 150))
        d.text((x + 8, y + 24), m + ('  (in Barracks now)' if i in OFFERED[name] else ''), font=f2, fill=(190, 190, 190))
    sheet.save('/home/claude/work/looks/looks_%s.png' % name.lower()); print(name, sheet.size)
