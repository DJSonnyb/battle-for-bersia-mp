#!/usr/bin/env python3
"""Pictures for Kendal's KUF2 look: kendal_pics.py UNITS_DIR DATA1_DAT ASSETS_DIR
  itemimage/A_HP_KD20064.dds   the armour item (variant KX_MARK 0x4E60), as the game's A_HP_KD00: upper body front-on on black, 128 DXT1
  body/UV_HU_HERO_KENDAL_1_Bdy.dds      Barracks figure (look 1), his stand with both weapons, 64 x 128 with alpha
  portrait/UV_HU_HERO_KENDAL_1_Prt.dds  portrait (look 1), the helmet front-on in the top half of 128 x 256, as his _0_ one"""
import sys, os, io, numpy as np, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools', 'looks'))
import kendal_preview as KP, pack
from PIL import Image, ImageEnhance
KX_MARK = 0x4E60
def save(im, path, fmt):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t: im.save(t.name)
    subprocess.run(['convert', t.name, '-define', 'dds:compression=%s' % fmt, '-define', 'dds:mipmaps=0', path], check=True, env=dict(os.environ, MAGICK_THREAD_LIMIT='1'))
    os.remove(t.name)
def pop(im):   # the game's pictures are bright and contrasty
    a = im.getchannel('A') if im.mode == 'RGBA' else None
    rgb = ImageEnhance.Contrast(ImageEnhance.Brightness(im.convert('RGB')).enhance(1.55)).enhance(1.3)
    if a is not None: rgb.putalpha(a)
    return rgb
def crop_fit(im, W, H, top=4, feet=126):
    """as the game's UV_HU_HERO_KENDAL_0_Bdy: the figure as large as fits between rows top..feet, feet on row feet (the game draws
    his look-1 picture in the same rectangle as look 0's)"""
    a = np.asarray(im)[..., 3]; ys, xs = np.nonzero(a > 8)
    box = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)); s = min(W / box.width, (feet - top + 1) / box.height)
    box = box.resize((max(1, int(box.width * s)), max(1, int(box.height * s))), Image.LANCZOS)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.paste(box, ((W - box.width) // 2, feet + 1 - box.height), box); return out
def main(units, data1, assets):
    Pk = pack.Pack(data1); safd = Pk.read('C_KENDAL.SAF')
    if os.path.exists(os.path.join(units, 'C_KENDAL.SAF')): safd = open(os.path.join(units, 'C_KENDAL.SAF'), 'rb').read()   # + the cloth bones
    sm = open(os.path.join(units, 'C_HP_KDX0.SMFX'), 'rb').read()
    def dds(b): return np.asarray(Image.open(io.BytesIO(b)).convert('RGBA'))
    texs = {'c_hp_kdx0_body': dds(open(os.path.join(units, 'C_HP_KDX0_Body.dds'), 'rb').read()),
            'c_hp_kdx0_team': dds(open(os.path.join(units, 'C_HP_KDX0_TEAM.dds'), 'rb').read()),
            'e_hp_kd1_r': dds(Pk.read('E_HP_KD1_R.dds')), 'e_hp_kd': dds(Pk.read('E_HP_KD.dds'))}
    tmp = tempfile.mkdtemp()
    # item picture: bind pose, front, upper body (helmet .. waist), black
    o = KP.posed(sm, safd, 0, 0)   # his stand (arms down), no weapons
    for x in o: x['yaw'] = 0
    KP.render([(o, texs, '')], tmp + '/item.png', W=512, H=512, zoom=(0, 1.68, 1.2), bg=(0, 0, 0))
    im = pop(Image.open(tmp + '/item.png').convert('RGB')).resize((128, 128), Image.LANCZOS)
    save(im, os.path.join(assets, 'itemimage', 'A_HP_KD%d.dds' % KX_MARK), 'dxt1')
    # body picture: stand (motion 0) with the weapons, turned a little, alpha
    o = KP.posed(sm, safd, 0, 0) + KP.weapon(Pk.read('E_HP_KD1_R.SMFX'), safd, 0, 0, 'Dummy08_Rhand') + KP.weapon(Pk.read('E_HP_KD2_L.SMFX'), safd, 0, 0, 'Dummy07_Lhand')
    for x in o: x['yaw'] = 25
    KP.render([(o, texs, '')], tmp + '/body.png', W=600, H=900, zoom=(0, 1.25, 3.4), transparent=True)
    im = pop(Image.open(tmp + '/body.png').convert('RGBA'))
    save(crop_fit(im, 64, 128), os.path.join(assets, 'body', 'UV_HU_HERO_KENDAL_1_Bdy.dds'), 'dxt5')
    # portrait: helmet front-on, top half of 128 x 256
    o = KP.posed(sm, safd, None, 0)
    for x in o: x['yaw'] = 10
    KP.render([(o, texs, '')], tmp + '/prt.png', W=512, H=512, zoom=(0, 2.0, 0.72), transparent=True)
    im = pop(Image.open(tmp + '/prt.png').convert('RGBA')).resize((128, 128), Image.LANCZOS)
    out = Image.new('RGBA', (128, 256), (0, 0, 0, 0)); out.paste(im, (0, 0), im)
    save(out, os.path.join(assets, 'portrait', 'UV_HU_HERO_KENDAL_1_Prt.dds'), 'dxt5')
    # weapon item pictures (as the game's E_HP_KD_R00 / _L00: the weapon diagonal, head up-right, on black, 128 DXT1)
    for wn, pic in (('E_HP_KDX_R', 'E_HP_KD_R%d' % 0x4E70), ('E_HP_KDX_L', 'E_HP_KD_L%d' % (0x4E70 + 1))):
        import smfw
        m = smfw.read(open(os.path.join(units, wn + '.SMFX'), 'rb').read())
        o = [x for x in m['objs'] if not x['name'].startswith('booking')][0]
        P = o['vb'][:, :3].astype(float); up = 1 if abs(P[:, 1].max()) > abs(P[:, 1].min()) else -1   # the head end
        a = np.radians(45); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        P = (P * [1, up, 1]) @ R.T; P -= (P.max(0) + P.min(0)) / 2
        t = np.asarray(Image.open(os.path.join(units, wn + '.dds')).convert('RGBA'))
        fig = dict(P=P, N=o['vb'][:, 3:6].astype(float) * [1, up, 1] @ R.T, uv=o['vb'][:, 6:8].astype(float), T=smfw.tris(o)[:, ::up], tex=wn.lower(), yaw=0)
        span = float(np.ptp(P[:, :2], 0).max()) * 0.01 * 1.08
        KP.render([([fig], {wn.lower(): t}, '')], tmp + '/w.png', W=512, H=512, zoom=(0, 0, span), bg=(0, 0, 0))
        save(pop(Image.open(tmp + '/w.png').convert('RGB')).resize((128, 128), Image.LANCZOS), os.path.join(assets, 'itemimage', pic + '.dds'), 'dxt1')
    return tmp
if __name__ == '__main__': print(main(*sys.argv[1:4]))
