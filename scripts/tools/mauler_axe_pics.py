"""Test 55 (USER 2026-12-15 14:22): Barracks pictures of the Maulers' long-handled dwarf axes, Data\\Interface\\ItemImage\\E_HS_RP_R
<variant>.dds (item type 54 model E_HS_RP_R, variants 0x4E11 = 19985 single blade, 0x4E12 = 19986 double blade; 19984, the
two-handed axe, is the game's own e_hu_2s01). Each mesh of assets/mauler/units (head up again), front-on, background keyed to
black, turned 38 deg like the game's weapon pictures, brightness x 2.1 / contrast x 1.15 to match them, 128 x 128 DXT1 no mip-maps.
Run from /home/claude/work/orcarch (rt.py); writes the two .dds into assets/itemimage."""
from rt import *
import smf, subprocess
from PIL import ImageEnhance
U = '/home/claude/battle-for-bersia-mp/assets/mauler/units/'; O = '/home/claude/battle-for-bersia-mp/assets/itemimage/'
for n, var in (('E_HS_MAULER_DX', 19985), ('E_HS_MAULER_DX2', 19986)):
    o = smf.read_smf(open(U + n + '.SMFX', 'rb').read())
    for x in o: x['verts'] = x['verts'] * np.array([1, -1, -1])
    v = np.concatenate([x['verts'] for x in o]); c = (v.min(0) + v.max(0)) / 2; r = np.abs(v - c).max()
    im = render.render(P, o, 256, 256, 180, pitch=0, focus=(c, r * 1.02))
    if not isinstance(im, Image.Image): im = Image.fromarray((np.clip(im, 0, 1) * 255).astype('uint8'))
    im = im.convert('RGB'); k = im.getpixel((0, 0)); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if abs(p[0] - k[0]) + abs(p[1] - k[1]) + abs(p[2] - k[2]) < 14: px[x, y] = (0, 0, 0)
    im = im.rotate(-38, resample=Image.BICUBIC, fillcolor=(0, 0, 0)).resize((128, 128), Image.LANCZOS)
    im = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(2.1)).enhance(1.15)
    im.save('/tmp/axpic.png')
    subprocess.run(['convert', '/tmp/axpic.png', '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=0', O + 'E_HS_RP_R%d.dds' % var], check=True)
