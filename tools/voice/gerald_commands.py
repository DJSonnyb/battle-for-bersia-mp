"""Gerald's troop command lines in Heroes -> his Crusaders recordings (USER 2026-12-09: selection / move / attack orders to use only
the Crusaders voice). Heroes plays them through SysVoice\\<LANG>\\S_PLR_GERALD.xsb from W_PLR_Gerald.xwb (14 waves); Crusaders plays
the same 32 cues through S_HIR_PL.xsb from W_HU_Cmd.xwb. The report / spell lines (W_HIR_Report 182-202) are already the
Crusaders recordings in Heroes (same takes, re-encoded) - unchanged. The cue lists are matched by name, wave by wave; the
.xsb is untouched; the Crusaders entries (xWMA, same format settings) are copied as stored, with their seek tables.
usage: gerald_commands.py HEROES_SYSVOICE_DIR CRUSADERS_SYSVOICE_DIR OUT.xwb"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_lines import xsb_cues
from replace_waves import raw_entry, swap_entries
H, C, out = sys.argv[1:4]
hc, hb = xsb_cues(os.path.join(H, 'S_PLR_GERALD.xsb')); cc, cb = xsb_cues(os.path.join(C, 'S_HIR_PL.xsb'))
assert hb[0] == 'W_PLR_Gerald' and cb[0] == 'W_HU_Cmd'
cmd = os.path.join(C, 'W_HU_Cmd.xwb'); repl = {}; plan = []
for cue in sorted(hc):
    hw = [w for bk, w in hc[cue] if bk == 0]
    if not hw: continue
    cw = [w for bk, w in cc[cue] if bk == 0]
    assert len(cw) == len(hw), (cue, hw, cw)
    for a, b in zip(hw, cw):
        assert a not in repl or repl[a][3] == b, ('wave used by two cues with different Crusaders lines', cue)
        repl[a] = raw_entry(cmd, b) + (b,); plan.append((cue, a, b))
nb = swap_entries(os.path.join(H, 'W_PLR_Gerald.xwb'), {k: v[:3] for k, v in repl.items()})
open(out, 'wb').write(nb)
for cue, a, b in plan: print('  %-9s Heroes wave %2d <- Crusaders W_HU_Cmd wave %3d' % (cue, a, b))
print('%d of 14 waves replaced, %d bytes' % (len(repl), len(nb)))
