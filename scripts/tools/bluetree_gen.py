#!/usr/bin/env python3
"""Test 55 (USER 2026-12-15): the Elf Rangers' Tree of Healing in a blue hue. USER: "tree of healing with a lighter glow (is that
possible) it has a red aura currently for the dark elves, if you're able to change the effect color to a blue hue then do so".

The tree is the effect script data\\fx\\HealingTree.fxb (script id 21, loose file in the game's Data\\FX). Its red comes from the
two "energy" lines (line 2, 3: class 63 UVNORMALMESH, model elfTreeEnergy): their textures elfTreeEnergy(2).tga come with
<name>_ramp.tga colour ramps that run dark red -> white (data3.dat data\\fx\\), and line 3's keys tint (0.5, 0.2, 0.3). Every
other line is already green / cyan / white, and the heal sparkles (particle 37 DE_Heal.spf) go green -> cyan.

  HealingTreeB.fxb          HealingTree.fxb with lines 2 and 3 on textures elfTreeEnergy2B / elfTreeEnergyB and line 3's key
                            colour (0.5, 0.2, 0.3) -> (0.2, 0.35, 0.6); everything else byte-identical.
  elfTreeEnergyB.dds,       copies of the game's elfTreeEnergy.DDS / elfTreeEnergy2.DDS (the class loads <name> and
  elfTreeEnergy2B.dds       <name>_ramp, so the ramp's new name needs the texture under the new name too)
  elfTreeEnergyB_ramp.dds,  the ramps with every reddish pixel (hue within 0.12 of red, saturation > 0.15) turned to blue
  elfTreeEnergy2B_ramp.dds  (hue 0.6), saturation / brightness / alpha kept: dark blue -> cyan -> white. DXT1 like the originals.
mauler.c ht_load loads it as script id 31 (the script table is std::array<int, 40>; the game uses 0-30) whenever it loads the
tree, and ht_cast gives an Elf Ranger troop's (job 65) tree id 31. Installed to Data\\FX (loose files are read before data3.dat).

  bluetree_gen.py DATA3_DAT FX_DIR OUTDIR          (FX_DIR = the game's Data\\FX with HealingTree.fxb)
"""
import sys, os, struct, io, colorsys, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack
from PIL import Image

LINES = {2: 'elfTreeEnergy2B.tga', 3: 'elfTreeEnergyB.tga'}
RED, BLUE = (0.5, 0.2, 0.3), (0.2, 0.35, 0.6)

def lines(d):
    n = struct.unpack_from('<I', d, 0x20)[0]; p = 0x24; out = []
    for i in range(n):
        nk = struct.unpack_from('<I', d, p + 0xDA)[0]; out.append((p, nk)); p += 0xDE + 64 * nk
    assert p == len(d)
    return out
def fxb(d):
    d = bytearray(d)
    for i, (p, nk) in enumerate(lines(d)):
        if i in LINES:
            old = d[p + 0x8A:p + 0xCA].split(b'\0')[0].decode('latin1'); new = LINES[i].encode('latin1')
            assert old.lower() == LINES[i].lower().replace('b.tga', '.tga'), old
            d[p + 0x8A:p + 0x8A + len(new) + 1] = new + b'\0'
        if i == 3:
            for k in range(nk):
                q = p + 0xDE + 64 * k + 0x28
                assert tuple(round(x, 2) for x in struct.unpack_from('<3f', d, q)) == RED
                struct.pack_into('<3f', d, q, *BLUE)
    return bytes(d)
def blue_ramp(dds):
    im = Image.open(io.BytesIO(dds)).convert('RGBA'); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s > 0.15 and (h < 0.12 or h > 0.88):
                r, g, b = colorsys.hsv_to_rgb(0.6, s, v); px[x, y] = (int(r * 255 + .5), int(g * 255 + .5), int(b * 255 + .5), a)
    with tempfile.TemporaryDirectory() as t:
        pn = os.path.join(t, 'r.png'); dn = os.path.join(t, 'r.dds'); im.save(pn)
        subprocess.run(['convert', pn, '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=0', dn], check=True)
        out = open(dn, 'rb').read()
    assert out[84:88] == b'DXT1' and len(out) == len(dds), (len(out), len(dds))
    return out, im

def main(data3, fxdir, outdir):
    P = pack.Pack(data3); F = 'data\\fx\\'
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'HealingTreeB.fxb'), 'wb').write(fxb(open(os.path.join(fxdir, 'HealingTree.fxb'), 'rb').read()))
    for base in ('elfTreeEnergy', 'elfTreeEnergy2'):
        open(os.path.join(outdir, base + 'B.dds'), 'wb').write(P.read(base + '.dds', folder=F))
        out, im = blue_ramp(P.read(base + '_ramp.dds', folder=F))
        open(os.path.join(outdir, base + 'B_ramp.dds'), 'wb').write(out)
    print('written', sorted(os.listdir(outdir)))

if __name__ == '__main__':
    main(*sys.argv[1:4])
