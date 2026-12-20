"""Test 55 (USER 2026-12-15 15:12, Rupert's hammers / the Mauler axes for the Dwarves): Barracks pictures of the Dwarves' eight
extra weapons. The dwarf weapon item (type 44) has model E_HL_DA, so the items with variants DM_MARK 0x4E30-0x4E37 (eq.c) show
Data\\Interface\\ItemImage\\E_HL_DA20016-20023.dds: 20016-20020 = the game's pictures of Rupert's five hammers e_hs_rp_r00-04
(data4.dat), 20021-20023 = the Maulers' axe pictures E_HS_RP_R19984-19986 (assets/itemimage), byte for byte.
usage: dwarf_mauler_pics.py DATA4_DAT ITEMIMAGE_DIR"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'looks'))
import pack
P = pack.Pack(sys.argv[1]); out = sys.argv[2]
for i in range(5):
    d = P.read('e_hs_rp_r%02d.dds' % i, 'data\\interface\\itemimage\\'); assert d and d[:4] == b'DDS ', i
    open(os.path.join(out, 'E_HL_DA%d.dds' % (20016 + i)), 'wb').write(d)
for i in range(3):
    d = open(os.path.join(out, 'E_HS_RP_R%d.dds' % (19984 + i)), 'rb').read()
    open(os.path.join(out, 'E_HL_DA%d.dds' % (20021 + i)), 'wb').write(d)
print('wrote E_HL_DA20016-20023.dds')
