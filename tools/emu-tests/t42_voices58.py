"""t42 - Test 58 (USER 2026-12-17 15:11, his own recordings from the script "Voice line scripts: Arein High Knights and Thane"):
  - Arein High Knights (job 71): W_AHK_Report.xwb (21 takes, assets/voice_src/highknight) + S_<R>_AK.xsb for the 4 reporters;
    voicetab[71] -> "AK" (was the Knights' "HK");
  - Thane: W_THN_Voice.xwb (16 takes, assets/voice_src/thane) + S_PLR_THANE.xsb (Rupert's 32 cues, his 14 voiced cues on his own
    takes; was Iddy's dwarf takes in W_DWF_Report);
  - dw_load loads both banks after the dwarves' and the Elf Rangers'; the installer puts every file in place."""
import struct, subprocess, sys, os, json
from emu import *
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); import thane_voice as TV
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
def xwb(path):
    x = open(path, 'rb').read(); seg = struct.unpack_from('<10I', x, 12); nw = struct.unpack_from('<I', x, seg[0] + 4)[0]
    fm = [struct.unpack_from('<6I', x, seg[2] + 24 * i) for i in range(nw)]
    return x[seg[0] + 8:seg[0] + 72].split(b'\0')[0], [round(f[3] / 2 / 22050, 2) for f in fm], \
        all(f[1] & 3 == 0 and (f[1] >> 2) & 7 == 1 and (f[1] >> 5) & 0x3FFFF == 22050 for f in fm), x[:4]
def cues(d):
    """cue name -> wave indices, bank names, CRC ok, sound bank name"""
    nsim = struct.unpack_from('<H', d, 19)[0]; nb = d[0x1B]
    o_sim, _, o_nm, _, _, _, o_wbn, o_hash, o_hv, o_snd = struct.unpack_from('<10I', d, 34)
    out = {}
    for i in range(nsim):
        _, so = struct.unpack_from('<BI', d, o_sim + 5 * i); no = struct.unpack_from('<I', d, o_hv + 6 * i)[0]
        nm = d[no:d.index(b'\0', no)].decode()
        if d[so] == 0: out[nm] = [struct.unpack_from('<H', d, so + 9)[0]]
        elif d[so + 20] == 3: k = struct.unpack_from('<H', d, so + 33)[0]; out[nm] = [struct.unpack_from('<H', d, so + 41 + 5 * j)[0] for j in range(k)]
        else: out[nm] = []
    banks = [d[o_wbn + 64 * i:o_wbn + 64 * i + 64].split(b'\0')[0] for i in range(nb)]
    return out, banks, TV.crc_x25(d[18:]) == struct.unpack_from('<H', d, 8)[0], d[74:138].split(b'\0')[0]
srcs = lambda k: sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, 'assets/voice_src', k)))
# ---- High Knights
H = os.path.join(ROOT, 'assets/voices/highknight')
nm, dur, pcm, mg = xwb(os.path.join(H, 'W_AHK_Report.xwb'))
check('W_AHK_Report.xwb: WBND, bank name, 21 takes (one per recorded line), PCM 22.05 kHz mono, each 0.4-3 s',
      (mg, nm, len(dur), pcm, all(0.4 < d_ < 3 for d_ in dur)), (b'WBND', b'W_AHK_Report', 21, True, True))
check('the recordings: 21 hk_*.mp3', len(srcs('highknight')), 21)
GRP = {'attack': 2, 'attacked': 1, 'attacked_c': 1, 'attack_c': 2, 'critical': 1, 'critical_c': 1, 'defeated': 1, 'defeated_c': 1,
       'frm_max': 1, 'frm_min': 1, 'frm_norm': 1, 'melee': 2, 'melee_c': 2, 'move': 2, 'retreat': 1, 'select': 2, 'select_c': 2,
       'special1': 0, 'special2': 0, 'special3': 0, 'stop': 1, 'stop_attack': 0, 'victory': 2, 'victory_c': 2}
for r in ('HIR', 'VEL', 'ECL', 'HEX'):
    cw, banks, crc, sb = cues(open(os.path.join(H, 'S_%s_AK.xsb' % r), 'rb').read())
    check('S_%s_AK.xsb: name, CRC, bank W_AHK_Report, the 24 troop cues in order, takes per cue, every wave in the bank, every take used' % r,
          (sb, crc, banks, list(cw) == list(GRP), {c: len(v) for c, v in cw.items()}, max(w for v in cw.values() for w in v) < 21,
           sorted({w for v in cw.values() for w in v})),
          (('S_%s_AK' % r).encode(), True, [b'W_AHK_Report'], True, GRP, True, list(range(21))))
    check('S_%s_AK: the second report lines differ from the first (attacked / critical / defeated _c)' % r,
          [cw[c] != cw[c + '_c'] for c in ('attacked', 'critical', 'defeated')], [True] * 3)
# ---- Thane
T = os.path.join(ROOT, 'assets/voices/thane')
nm, dur, pcm, mg = xwb(os.path.join(T, 'W_THN_Voice.xwb'))
check('W_THN_Voice.xwb: bank name, 16 takes (his 16 hero lines; shouts / pain not here), PCM 22.05 kHz mono, each 0.4-3.5 s',
      (mg, nm, len(dur), pcm, all(0.4 < d_ < 3.5 for d_ in dur)), (b'WBND', b'W_THN_Voice', 16, True, True))
check('the recordings: 25 thane_*.mp3 (16 lines + 6 shouts + 3 pain)', len(srcs('thane')), 25)
cw, banks, crc, sb = cues(open(os.path.join(T, 'S_PLR_THANE.xsb'), 'rb').read())
RP = {'attack': 2, 'attack_c': 2, 'frm_max': 1, 'frm_min': 1, 'frm_norm': 1, 'melee': 1, 'melee_c': 1, 'move': 3, 'retreat': 1,
      'select': 3, 'select_c': 1, 'stop': 1, 'victory': 1, 'victory_c': 1}   # = S_PLR_RUPERT's waves per cue
check('S_PLR_THANE.xsb: name, CRC, bank W_THN_Voice, Rupert\'s 32 cues in order; voiced cues as Rupert\'s (16 waves), the rest silent',
      (sb, crc, banks, list(cw) == TV.CUES, {c: len(v) for c, v in cw.items() if v}, sorted({w for v in cw.values() for w in v})),
      (b'S_PLR_THANE', True, [b'W_THN_Voice'], True, RP, list(range(16))))
check('S_PLR_THANE: select_c (clicked in battle) is its own line, not one of the select takes', set(cw['select_c']) & set(cw['select']), set())
# ---- exe / installer
VT = int(open(os.path.join(ROOT, 'out/patch_heroes_multi_lobby.py')).read().split('VOICETAB_VA = ')[1].split()[0], 16)
code = lambda j: bytes(mu.mem_read(r32(VT + 4 * j), 4)).split(b'\0')[0]
check('voicetab: job 71 (High Knights) -> "AK"; 56 Dwarves "DW", 65 Elf Rangers "ER", 5 Knights "HK" as before', [code(j) for j in (71, 56, 65, 5)], [b'AK', b'DW', b'ER', b'HK'])
asm = open(os.path.join(ROOT, 'newcode/kuf.asm')).read()
dl = asm.split('dw_load:')[1].split('ds_spr:')[0]
check('dw_load: four banks (dwarves, Elf Rangers, High Knights, Thane) through one load routine (dwl_one), then back to 0x6A3FD0',
      ([ls_[i - 1].split('mov eax,')[1].strip() for ls_ in [dl.split('dwl_one:')[0].splitlines()] for i in range(len(ls_)) if 'call dwl_one' in ls_[i]],
       dl.count('call 0x772A60'),
       dl.split('dwl_one:')[0].strip().endswith('jmp 0x6A3FD0'), dl.strip().endswith('ret')),
      (['dw_fmt', 'er_fmt', 'ak_fmt', 'th_fmt'], 1, True, True))
# emulate dw_load from the battle loader's call at 0x6A1ED6: four sprintf + load calls, the frame untouched, then on to 0x6A3FD0
from unicorn import *
from unicorn.x86_const import *
rd_ = lambda a, k: bytes(mu.mem_read(a, k))
assert rd_(0x6A1ED6, 1) == b'\xe8'; DL = 0x6A1ED6 + 5 + struct.unpack('<i', rd_(0x6A1ED7, 4))[0]
STK_ = 0x2F000000; mu.mem_map(STK_, 0x100000); FR = STK_ + 0x80000
w32(FR - 0x10c, STK_ + 0x1000); mu.mem_write(STK_ + 0x1000 + 0x9e, b'.\\data\\\0')
mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, FR - 0x200); w32(FR - 0x200, 0x6A1EDB)
CALLS = []
def stub(uc, a, z, u):
    sp = uc.reg_read(UC_X86_REG_ESP); r = r32(sp)
    if a == 0x4321A0: fmt = rd_(r32(sp + 8), 64).split(b'\0')[0]; CALLS.append(('fmt', fmt, r32(sp + 4) == FR - 0x104, r32(sp + 12) == STK_ + 0x1000 + 0x9e))
    else: CALLS.append(('load', r32(sp + 4) == FR - 0x104, r32(sp + 8), r32(sp + 12), uc.reg_read(UC_X86_REG_ECX) == r32(0xA75104))); uc.reg_write(UC_X86_REG_ESP, sp + 12)
    uc.reg_write(UC_X86_REG_EIP, r); uc.reg_write(UC_X86_REG_ESP, uc.reg_read(UC_X86_REG_ESP) + 4)
hs = [mu.hook_add(UC_HOOK_CODE, stub, begin=a_, end=a_) for a_ in (0x4321A0, 0x772A60)]
END = {}
he = mu.hook_add(UC_HOOK_CODE, lambda uc, a_, z, u: (END.__setitem__('sp', uc.reg_read(UC_X86_REG_ESP)), uc.emu_stop()), begin=0x6A3FD0, end=0x6A3FD0)
mu.emu_start(DL, 0, count=400)
for h_ in hs + [he]: mu.hook_del(h_)
check('dw_load (emulated): the four banks in order, each sprintf\'d into the loader\'s buffer with the data root and loaded streaming (1, 0) by the sound manager; then 0x6A3FD0 with the stack as on entry',
      (CALLS, END.get('sp') == FR - 0x200, mu.reg_read(UC_X86_REG_EBP) == FR),
      ([x for f_ in (b'W_DWF_Report', b'W_ELR_Cmd', b'W_AHK_Report', b'W_THN_Voice') for x in
        (('fmt', b'%ssysvoice\\' + f_ + b'.xwb', True, True), ('load', True, 1, 0, True))], True, True))
img = open(os.path.join(ROOT, 'dist/Heroes_MP_v1.5.1.exe'), 'rb').read()
check('exe: both bank paths', (b'%ssysvoice\\W_AHK_Report.xwb\0' in img, b'%ssysvoice\\W_THN_Voice.xwb\0' in img), (True, True))
inst = open(os.path.join(ROOT, 'scripts/exe_patcher.py')).read()
check('installer: both banks, S_<R>_AK in every language, S_PLR_THANE from assets/voices/thane',
      all(s_ in inst for s_ in ("assets/voices/highknight/W_AHK_Report.xwb", "assets/voices/thane/W_THN_Voice.xwb", "S_%s_AK.xsb' % (_l, _r)",
                                 "assets/voices/thane/S_PLR_THANE.xsb")), True)

# USER 2026-12-19 13:47 ("iddys dwarf voice lines now sound too quiet ... match thanes gain level"): the dwarf banks' 20 voiced
# sounds play at Thane's cue volume 0xB4 (0 dB, S_PLR_THANE / Rupert's); the High Knights keep the troop banks' 0xA0; CRCs valid
def _vols(p_):
    d_ = open(p_, 'rb').read(); o_ = struct.unpack_from('<I', d_, 34)[0]; v_ = []
    for i_ in range(struct.unpack_from('<H', d_, 19)[0]):
        q_ = struct.unpack_from('<I', d_, o_ + 5 * i_ + 1)[0]
        if d_[q_] == 0 or (d_[q_] == 1 and d_[q_ + 20] == 3): v_.append(d_[q_ + 3])
    c_ = 0xFFFF
    for b_ in d_[18:]:
        c_ ^= b_
        for _ in range(8): c_ = (c_ >> 1) ^ 0x8408 if c_ & 1 else c_ >> 1
    return sorted(set(v_)), len(v_), struct.unpack_from('<H', d_, 8)[0] == c_ ^ 0xFFFF
check('dwarf voice volume: S_<R>_DW 20 voiced sounds at 0xB4 (Thane\'s level), S_<R>_AK at 0xA0, CRCs valid',
      [_vols(os.path.join(ROOT, 'assets', d_, 'S_%s_%s.xsb' % (r_, c_))) for d_, c_ in (('dwarf', 'DW'), ('voices/highknight', 'AK')) for r_ in ('HIR', 'VEL', 'ECL', 'HEX')],
      [([0xB4], 20, True)] * 4 + [([0xA0], 20, True)] * 4)
print('t42: %d checks, %d FAIL' % (n, bad))
