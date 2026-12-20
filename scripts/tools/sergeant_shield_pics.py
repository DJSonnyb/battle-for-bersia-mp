"""Test 55 (USER 2026-12-15 15:12, "are there any other shield looks you can add?"): Barracks pictures of the Sergeant Spearmen's
five extra shields. The shield item (type 1) has model E_HU_SS, so the items with variants SH_MARK 0x4E20-0x4E24 (eq.c) show
Data\\Interface\\ItemImage\\E_HU_SS20000-20004.dds = the game's own pictures of those hero shields, e_hs_tm_l00-04 (data4.dat),
copied byte for byte; + E_HU_SS20005-20008 = Walter's shields e_hp_wt_l00-03 (USER 15:47).   usage: sergeant_shield_pics.py DATA4_DAT OUTDIR"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'looks'))
import pack
P = pack.Pack(sys.argv[1])
for i in range(5):
    d = P.read('e_hs_tm_l%02d.dds' % i, 'data\\interface\\itemimage\\'); assert d and d[:4] == b'DDS ', i
    open(os.path.join(sys.argv[2], 'E_HU_SS%d.dds' % (20000 + i)), 'wb').write(d)
for i in range(4):   # USER 15:47: Walter's shields, variants 0x4E25-0x4E28
    d = P.read('e_hp_wt_l%02d.dds' % i, 'data\\interface\\itemimage\\'); assert d and d[:4] == b'DDS ', i
    open(os.path.join(sys.argv[2], 'E_HU_SS%d.dds' % (20005 + i)), 'wb').write(d)
print('wrote E_HU_SS20000-20008.dds')
