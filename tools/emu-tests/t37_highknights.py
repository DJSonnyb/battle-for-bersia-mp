"""t37 - Arein High Knights (USER 2026-12-16 15:56 / 18:07: male elves in the Arein armour with Gerald's AI moves; job 71, soldier
character 75, K2UnitJob 74). The built exe's real code on the game's own files (USER's SOX upload):
  sox_fopen: TroopInfo 71 = Knight (5) + the elite heavy changes, 4 x 4; JobInfo col 1 row 4 of the human tree (under the Elf Warrior,
             free, no link line through it), Melee 18 + Earth 8, tag, picture; AbilityByJob 71 = Elemental Boost + Tree of Healing;
             WorldMap_TroopInfo 71 = Gerald's sword (51) + the elf leader's armour (49); name;
  eq.c:      character 75 class / pictures (nch_case / nch_src = the Dark Elf Guard 49), lk_job_body (key 30), nj_map 71 -> looks
             3-5, the look items' names, the sword items' names (lk_rename_c HS_MARK);
  mauler.c:  eqr_fix character 75 (Gerald's blades -> their hand copies, the Arein greatsword kept / default), ht_cast (job 71 ->
             the blue tree 31), eg_ctor exe site;
  files:     assets/highknight/units (SAF 43 motions + the cape bones, K2A, looks, swords, WeaponList 374-378, K2UnitJob row 74),
             item / Barracks / job pictures, teamInfo groups.
usage: t37_highknights.py [SOX_DIR]"""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
SOX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(open('/tmp/ellscripts/soxdir').read().strip(), 'SOX')
B = 0x2E000000; mu.mem_map(B, 0x400000)
HEAP = [B + 0x100000]; STUBS = B + 0x3F0000
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, k=300): return bytes(mu.mem_read(a, k)).split(b'\0')[0].decode('latin1')
files = {}; opened = {}; captured = []
GTP, WF = STUBS + 0x100, STUBS + 0x200
def hook(uc, a, size, u):
    if a == 0x920B8E:                                                     # fopen(path, mode)
        pth = cstr(arg(0))
        if pth.startswith('C:\\T\\'): ret(0x7777, 0); return
        if pth not in files: ret(0, 0); return
        h = 0x1000 + len(opened); opened[h] = [files[pth], 0]; ret(h, 0)
    elif a == 0x91E4DB:                                                   # fread(buf, 1, n, f)
        buf, k, f = arg(0), arg(2), arg(3); d, pos = opened[f]; c = d[pos:pos + k]; mu.mem_write(buf, c); opened[f][1] += len(c); ret(len(c), 0)
    elif a == 0x91D8BA: ret(0, 0)                                         # fclose
    elif a == 0x8D5E88: k = (arg(0) + 15) & ~15; p = HEAP[0]; HEAP[0] += k; ret(p, 0)
    elif a == GTP: mu.mem_write(arg(1), b'C:\\T\\\0'); ret(5, 8)           # GetTempPathA
    elif a == WF: captured.append(bytes(mu.mem_read(arg(1), arg(2)))); w32(arg(3), arg(2)); ret(1, 0x14)   # WriteFile
    elif a == STUBS: ret(1, 4)                                            # GetModuleHandleA
    elif a == STUBS + 0x10: ret(GTP if cstr(arg(1)) == 'GetTempPathA' else WF, 8)   # GetProcAddress
    elif a == STUBS + 0x20: ret(0x66, 0x1C)                               # CreateFileA
    elif a == STUBS + 0x30: ret(1, 4)                                     # CloseHandle
for x in (0x920B8E, 0x91E4DB, 0x91D8BA, 0x8D5E88, GTP, WF, STUBS, STUBS + 0x10, STUBS + 0x20, STUBS + 0x30):
    mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
mu.mem_write(STUBS, b'\xc3' * 0x300)
w32(0x988170, STUBS); w32(0x98829C, STUBS + 0x10); w32(0x988134, STUBS + 0x20); w32(0x988144, STUBS + 0x30)
def run(fn, args=()):
    s_ = STK + 0x80000
    for x in reversed(args): s_ -= 4; w32(s_, x & 0xFFFFFFFF)
    s_ -= 4; w32(s_, RET); mu.reg_write(UC_X86_REG_ESP, s_); mu.reg_write(UC_X86_REG_EBP, 0)
    mu.emu_start(fn, RET, count=50000000)
    return mu.reg_read(UC_X86_REG_EAX)
def table(name):
    path = 'Data\\SOX\\' + name; files[path] = open(os.path.join(SOX, *name.split('\\')), 'rb').read()
    s = HEAP[0]; HEAP[0] += 0x200; mu.mem_write(s, path.encode() + b'\0'); m = HEAP[0]; HEAP[0] += 16; mu.mem_write(m, b'rb\0')
    captured.clear(); h = run(NM['sox_fopen'], (s, m))
    check(name + ': the game opens the rewritten table', h, 0x7777)
    return captured[0] if captured else b''

def sstr(d, p): l = struct.unpack_from('<h', d, p)[0]; return d[p + 2:p + 2 + max(l, 0)].decode('latin1'), p + 2 + max(l, 0)

ROOT = os.path.join(HERE, '../..')
sys.path.insert(0, os.path.join(ROOT, 'tools/looks')); import saf, smfw
# ---- TroopInfo
t = table('TroopInfo.sox'); cnt = struct.unpack_from('<i', t, 4)[0]
rows = [struct.unpack_from('<37i', t, 8 + 148 * i) for i in range(cnt)]
check('TroopInfo rows 56-71', (cnt, [r[0] for r in rows[56:]]), (75, list(range(56, 75))))   # USER 2026-12-20: + Scorpion Catapult 74 (t51)   # Dwarven Cannoneers: + 73 (t49)   # Dwarf Battle Tank: + 72 (t45)
kn, hk = list(rows[5]), list(rows[71])
want = kn[:]; want[0] = 71
for c, v in {2: 120, 10: 17, 14: 75, 15: 70, 16: 90, 20: 150, 23: 60, 25: 600, 27: 4, 28: 4, 29: 30}.items(): want[c] = v
check('TroopInfo 71 = Knight with the High Knights changes (16 soldiers, HP 600 +30, melee 17, taken 75 / 70 / 90, lightning 150, earth 60)', hk, want)
check('TroopInfo 71: the Knight\'s melee class; troop 9600 vs the Knight\'s 9750', (hk[1], hk[25] * hk[27] * hk[28], kn[25] * kn[27] * kn[28]), (kn[1], 9600, 9750))
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[71]
check('JobInfo 71: col 1 row 4, link N Elf Warrior (USER 2026-12-18), Melee 18 + Earth 8, tag, picture', (f[1], f[2], f[3:11], f[11:17], tag, pic),
      (1, 4, (57, -1, -1, -1, -1, -1, -1, -1), (0, 18, 12, 8, -1, -1), '@(J_AreinHK)', 'IL_job_J_AreinHK.tga'))
hu = {k: ff for k, (ff, _, _) in jr.items() if (k < 18 and k != 15) or k in (43, 44, 45, 46, 56, 57, 65, 67, 68, 70)}
check('human tree: nothing else on col 1 row 4; the Elf Warrior right above it (1, 3)', ([k for k, ff in hu.items() if ff[1:3] == (1, 4)], jr[57][0][1:3]), ([], (1, 3)))
segs = []
for a, fa in hu.items():
    for b in fa[3:11]:
        if b in hu: segs.append(((fa[1], fa[2]), (hu[b][1], hu[b][2])))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q not in seg
check('human tree: no link line through col 1 row 4', [sg_ for sg_ in segs if on(sg_, (1, 4))], [])
ab = table('AbilityByJob.sox'); cnt = struct.unpack_from('<i', ab, 4)[0]
arw = {struct.unpack_from('<i', ab, 8 + 24 * i)[0]: struct.unpack_from('<6i', ab, 8 + 24 * i) for i in range(cnt)}
check('AbilityByJob 71 = Elemental Boost (16) + Tree of Healing (6)', arw[71][1:], (16, 6, -1, -1, -1))
w = table('WorldMap_TroopInfo.sox'); cnt = struct.unpack_from('<i', w, 4)[0]
wr = {struct.unpack_from('<i', w, 8 + 28 * i)[0]: struct.unpack_from('<7i', w, 8 + 28 * i) for i in range(cnt)}
check('WorldMap_TroopInfo 71: Gerald\'s sword item 51, the elf leader\'s armour 49 (the Elf Warrior\'s)', (wr[71][1:], wr[57][5:7]), ((51, -1, -1, -1, 49, 49), (49, 49)))
l = table('ENG\\TroopInfo_ENG.sox'); p = 8; names = {}
while p + 6 <= len(l):
    i = struct.unpack_from('<i', l, p)[0]; s_, p2 = sstr(l, p + 4)
    if p2 > len(l): break
    names[i] = s_; p = p2
    if i == 71: break
check('TroopInfo_ENG 71', names.get(71), 'Arein High Knights')
# ---- characters / looks
check('nch_case / nch_src: 75 -> the Dark Elf Guard (49)', (run(NM['nch_case'], (75,)), run(NM['nch_src'], (75,))), (49, 49))
check('lk_job_body 71 -> key 30 (Elf Warrior 57 -> 29)', [(mu.reg_write(UC_X86_REG_ECX, j_), run(NM['lk_job_body']))[1] & 0xFF for j_ in (71, 57)], [30, 29])
check('nj_map 71: looks 3-5 kept, 0-2 -> 3-5, others -> 3; Elf Warrior unchanged', [run(NM['nj_map'], (71, k)) for k in range(8)] + [run(NM['nj_map'], (57, 7))], [3, 4, 5, 3, 4, 5, 3, 3, 7])
SL = B + 0x203000
def eqr(ch, m0, m1, m2=-1):
    w32(SL + 4, m0 & 0xFFFFFFFF); w32(SL + 0x10, m1 & 0xFFFFFFFF); w32(SL + 0x1C, m2 & 0xFFFFFFFF); run(NM['eqr_fix'], (ch, SL))
    sg_ = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    return sg_(r32(SL + 4)), sg_(r32(SL + 0x10)), sg_(r32(SL + 0x1C))
check('eqr_fix 75: Gerald\'s blades 27 / 197 / 201 / 202 (any slot) -> the hand copies 375-378 in slot 0',
      [eqr(75, 27, -1), eqr(75, -1, 197), eqr(75, -1, -1, 201), eqr(75, 202, -1)], [(375, -1, -1), (376, -1, -1), (377, -1, -1), (378, -1, -1)])
check('eqr_fix 75: the Arein greatsword 374 and the copies pass; nothing / anything else -> 374', [eqr(75, 374, -1), eqr(75, 376, -1), eqr(75, -1, -1), eqr(75, 9, -1)], [(374, -1, -1), (376, -1, -1), (374, -1, -1), (374, -1, -1)])
check('eqr_fix: the Dark Elf Guard (49) untouched', eqr(49, 69, 95), (69, 95, -1))
IT = B + 0x209000
def rename(var):
    mu.mem_write(IT, bytes(0xC0)); mu.mem_write(IT + 0x0C, struct.pack('<h', var)); run(NM['lk_rename_c'], (0, IT, 0))
    return bytes(mu.mem_read(IT + 0x40, 24)).split(b'\0')[0].decode()
check('lk_rename_c: the sword items 0x4E50 / 0x4E51, the look items (key 30, looks 3-5)', [rename(0x4E50), rename(0x4E51)] + [rename(0x4C00 + 30 * 16 + k) for k in (3, 4, 5)],
      ['Arein Greatsword', "Gerald's Sword", 'Arein Soldier Armor', 'Arein Captain Armor', 'Arein High Elf Armor'])
# ---- exe sites
rd = lambda va, k: bytes(mu.mem_read(va, k))
def jmp_to(va): return va + 5 + struct.unpack('<i', rd(va + 1, 4))[0] if rd(va, 1) == b'\xe9' else None
check('eg_ctor: the Dark Elf Guard constructor\'s `push 0x31` (0x4CD2A7) jumps to eg_ctor', jmp_to(0x4CD2A7), NM['eg_ctor'])
check('ht_cast still hooked (0x483F1A)', jmp_to(0x483F1A), NM['ht_cast'])
# ---- files
U = os.path.join(ROOT, 'assets/highknight/units')
fr, H = saf.read_saf(open(os.path.join(U, 'C_DARK_ELF_MALE.SAF'), 'rb').read())
names_ = [b['name'] for b in H]
check('C_DARK_ELF_MALE.SAF: 45 motions (26 + 17 of Gerald\'s + the 2 combo copies), 25 bones + 12 cape bones', (len(fr), len(H), sum(n_.startswith('AR_Cape') for n_ in names_)), (45, 37, 12))
# officer combos (USER 2026-12-17 13:39, highknight_combo.py): 43 / 44 = motions 16 / 18 with only the sword hand turned; 0x25 = Gerald's combo
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools'))
from orc_archer_gen import saf_raw, read_k2a
_na, _nb, raw_ = saf_raw(open(os.path.join(U, 'C_DARK_ELF_MALE.SAF'), 'rb').read())
check('combo copies 43 / 44: every bone but Bip01 R Hand byte-identical to motions 16 / 18; the hand differs',
      [(nm_, tr_[43] == tr_[16], tr_[44] == tr_[18]) for nm_, _, tr_ in raw_ if (tr_[43] == tr_[16] and tr_[44] == tr_[18]) == (nm_ == 'Bip01 R Hand')], [])
check('combo copies keep the frame counts', (fr[43], fr[44]), (fr[16], fr[18]))
kk = read_k2a(open(os.path.join(U, 'C_ELF_HIGHKNIGHT.K2A'), 'rb').read())
mot = lambda sl: [struct.unpack_from('<i', e, 4)[0] for ln_, ev_ in kk['slots'][sl] for e in ev_ if e[3] == 0]
ops = lambda sl: sorted({e[3] for ln_, ev_ in kk['slots'][sl] for e in ev_})
check('K2A: 0x24 / 0x26 play the copies 43 / 44', (mot(0x24), mot(0x26)), ([43], [44]))
check('K2A: 0x25 = Gerald\'s combo (motion 37, 96 frames) + the officer events, no sword hide / arrow',
      (mot(0x25), [ln_ for ln_, _ in kk['slots'][0x25]], [o for o in (0x05, 0x0A, 0x0B, 0x19, 0x1A) if o in ops(0x25)],
       [tuple(struct.unpack_from('<2i', e, 4)) for ln_, ev_ in kk['slots'][0x25] for e in ev_ if e[3] == 9]), ([37], [96], [], [(2, 1)]))
check('K2A: every motion it plays exists in the SAF', [m_ for sl in range(60) if kk['slots'][sl] for m_ in mot(sl) if not 0 <= m_ < len(fr)], [])
wl = open(os.path.join(U, 'WeaponList.txt'), 'rb').read().decode('latin1').split('\r\n')
check('WeaponList: the Dwarves\' + 374-378', (wl[-6:-1], int(wl[0]) == len([x for x in wl[1:] if x])),
      (['374\tE_HK_SW.SMF', '375\tE_HK_GR.SMF', '376\tE_HK_GR2.SMF', '377\tE_HK_GR3.SMF', '378\tE_HK_GR4.SMF'], True))
uj = open(os.path.join(U, 'K2UnitJob.txt'), 'rb').read().decode('latin1').split('\r\n')
check('K2UnitJob: row 74 = body 33 + C_ELF_HIGHKNIGHT.K2A, count 75', (uj[0], [x for x in uj if x][-1]), ('75', '74\t33\tC_ELF_HIGHKNIGHT.K2A'))
for k in range(3):
    m = smfw.read(open(os.path.join(U, 'C_HL_AK%d.SMFX' % k), 'rb').read())
    mats = [smfw.mat_tex(o['mat'], 0) for o in m['objs']]
    bones = set(b for o in m['objs'] for b in o['bones'])
    check('C_HL_AK%d: cape / body / limbs / armour, textures present, bones in the SAF' % k,
          ([o['name'] for o in m['objs']], all(os.path.exists(os.path.join(U, t_.rsplit('.', 1)[0] + '.dds')) for t_ in mats), bones <= set(names_)),
          (['C_HL_AK%d_%s' % (k, s_) for s_ in ('cape', 'body', 'limbs', 'armour')], True, True))
ti = open(os.path.join(ROOT, 'assets/elf/units/teamInfo.txt'), 'rb').read().decode('latin1')
check('teamInfo: groups C_HL_AK0-2_TEAM', all('C_HL_AK%d_TEAM' % k in ti for k in range(3)), True)
pics = ['itemimage/A_HL_EL%d.dds' % (0x4C00 + 30 * 16 + k) for k in (3, 4, 5)] + ['itemimage/E_HP_GR20048.dds', 'itemimage/E_HP_GR20049.dds', 'job_illust/IL_job_J_AreinHK.dds'] + ['body/UV_BFB_HIGHKNIGHT_%d_Bdy.dds' % k for k in (3, 4, 5)]
check('pictures: look items, sword items, job, Barracks', [p_ for p_ in pics if not os.path.exists(os.path.join(ROOT, 'assets', p_))], [])
print('arein high knights: %d checks, %d problems' % (n, bad))
