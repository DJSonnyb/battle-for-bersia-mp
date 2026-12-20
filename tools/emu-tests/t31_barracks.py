"""t31 - Test 55c barracks previews of the new troops (USER 2026-12-15 16:06: "there's no unit ... we need the barracks previews").
The built exe's real code:
  bfb_lay (0x713F19): the soldier layout of the Javelineer (9) and 69-73 = their class's (nch_case), others unchanged;
  bfb_name via 0x81C8D0 (oa_names): body names UV_BFB_* for 9 / 69-72, portraits and other types as before;
  bfb_uv: one UnitUVInfo row per troop (body 128 x 128 @ 64, 122; portrait rectangle of the source), UnitUVID looks -> it,
          idempotent, again after the tables are reloaded; enca_uv keeps its own row;
  bfb_pic / enca_pic (0x81C680): portraits of those looks -> the source's first look; bodies untouched;
  files: assets/body (59 pictures, 128 x 128 DXT5, figure standing on the feet point).
usage: t31_barracks.py [SOX_DIR]"""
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
import pefile, capstone, glob
pe = pefile.PE(EXE, fast_load=True)
def rd(va, n_): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + n_]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
# ---- layout
CNT = B + 0x200000
def lay(t):
    w32(CNT, 0x7777); r = run(0x713F10, (t, CNT)); return r, r32(CNT)
check('layout: the Javelineer (9) and the new types take their class\'s (9 / 69 -> archers 4, 70 -> knights 10, 71 -> dark elf fighters 18, 72 -> infantry 1, 73 -> dwarf 53)',
      [lay(t) for t in (9, 69, 70, 71, 72, 73)], [lay(t) for t in (4, 4, 10, 18, 1, 53)])
check('layout: the shown counts (archers 12, knights / infantry / fighters / dwarves 20)', [lay(t)[1] for t in (9, 69, 70, 71, 72, 73)], [12, 12, 20, 20, 20, 20])
check('layout: other types unchanged (1 infantry 20, 4 archers 12, 26 ogre, 8 ballista 3), 74 and 0 none', [lay(t) for t in (1, 4, 26, 8)] + [lay(74)[0], lay(0)[0]],
      [(0xA4C770, 20), (0xA4C8B0, 12), lay(26), (0xA4CAB0, 3), 0, 0])
check('layout (USER 2026-12-19 16:08 "displaying multiple tanks"): the tank 76 one soldier (type 11\'s place), the Cannoneers 77 eight (bfb_cn8: two ranks of four from the mortar men\'s)',
      (lay(76), lay(77)[1], lay(77)[0] == NM['bfb_cn8'], [struct.unpack('<2f2i', bytes(mu.mem_read(NM['bfb_cn8'] + 16 * k, 16))) for k in (0, 3, 4, 7)]),
      (lay(11), 8, True, [(441.0, 249.0, 75, 92), (540.0, 290.0, 90, 98), (423.0, 261.0, 80, 94), (525.0, 305.0, 95, 100)]))
i0 = next(md.disasm(rd(0x713F19, 5), 0x713F19))
check('exe: 0x713F19 jmp bfb_lay + nop, 0x713F1F as shipped', (i0.mnemonic, int(i0.op_str, 16) == NM['bfb_lay'], rd(0x713F1E, 1).hex(), rd(0x713F1F, 3).hex()), ('jmp', True, '90', '8b4dfc'))
# ---- names
def nm(t, k):
    mu.reg_write(UC_X86_REG_ECX, 0x1234); a = run(0x81C8D0, (t, k)); return cstr(a) if a else None
check('names (Thane): hero 74 has the dwarf\'s picture names', [nm(74, 0), nm(74, 1)], ['UV_HU_HERO_DWARF', 'UV_HU_HERO_DWARF'])
check('names: body pictures of 9 / 69-72 are ours', [nm(t, 1) for t in (9, 69, 70, 71, 72)], ['UV_BFB_JAVELIN', 'UV_BFB_SANDSTALKER', 'UV_BFB_MAULER', 'UV_BFB_SPELLSWORD', 'UV_BFB_SERGEANT'])
check('names: their portraits stay the source\'s; the dwarf 73 / Dark Elf Archer 17 / Archer 4 / Knight 10 as before',
      [nm(t, 0) for t in (9, 69, 70, 71, 72)] + [nm(73, 1), nm(17, 1), nm(4, 1), nm(10, 1), nm(10, 0)],
      ['UV_HU_INFANTRY', 'UV_DU_ORC_INFANTRY', 'UV_HU_KNIGHT', 'UV_DU_DARK_INFANTRY', 'UV_HU_INFANTRY', 'UV_HU_HERO_DWARF', 'UV_DU_DARK_ARCHER', 'UV_HU_ARCHER', 'UV_HU_KNIGHT', 'UV_HU_KNIGHT'])
# ---- tables: UnitUVID (as the game loads it after ch_fopen: 74 rows) and UnitUVInfo (132 rows) at 0xA75198 +0x5D4 / +0x5D8
def sox(name): d = open(os.path.join(SOX, name), 'rb').read(); return struct.unpack_from('<i', d, 4)[0], d[8:]
nu, ud = sox('UnitUVID.sox'); ni, idd = sox('UnitUVInfo.sox')
urows = [bytearray(ud[72 * i:72 * (i + 1)]) for i in range(nu)]
urows[9][4:] = urows[3][4:]                                               # ch_fopen: row 9 = row 3's pictures
for c, src_ in ((69, 25), (70, 10), (71, 18), (72, 1), (73, 53), (74, 36), (75, 49), (76, 16), (77, 53), (78, 53), (79, 30)): r_ = bytearray(urows[src_]); struct.pack_into('<i', r_, 0, c); urows.append(r_)
UT = B + 0x210000; UI = B + 0x220000; UB = B + 0x230000; IB = B + 0x240000
def tables():
    mu.mem_write(UB, b''.join(urows)); mu.mem_write(IB, idd[:ni * 36])
    w32(UT, UB); w32(UT + 4, len(urows)); w32(UI, IB); w32(UI + 4, ni); w32(0xA75198 + 0x5d4, UT); w32(0xA75198 + 0x5d8, UI)
tables()
U = lambda t, v: struct.unpack('<i', bytes(mu.mem_read(r32(UT) + t * 0x48 + 4 + v * 4, 4)))[0]
I = lambda r: list(struct.unpack('<9i', bytes(mu.mem_read(r32(UI) + r * 0x24, 36))))
before = {(t, v): U(t, v) for t in range(len(urows)) for v in range(17)}; ib = [I(r) for r in range(ni)]
run(NM['bfb_uv'])
n2 = r32(UI + 4)
own = {9: (0, 12), 69: (0, 8), 70: (0, 12), 71: (0, 7), 72: (0, 12), 17: (8, 13), 53: (3, 4), 74: (5, 5), 75: (3, 5), 45: (3, 8), 76: (0, 1), 79: (0, 1)}   # USER 2026-12-20: + the Scorpion Catapult, soldier 79 looks 0-1   # Dwarf Battle Tank: soldier 76 looks 0-1 (Test 61b: the Barracks shows look 0)
ENT = [(9, 0, 12), (69, 0, 8), (70, 0, 12), (71, 0, 7), (72, 0, 12), (17, 8, 13), (53, 3, 4), (74, 5, 5), (75, 3, 5), (45, 3, 3), (45, 4, 4), (45, 5, 8), (53, 6, 6), (76, 0, 1), (79, 0, 1)]   # + the Scorpion Catapult 79 looks 0-1   # Dwarf Battle Tank: + 76 looks 0-1 (Test 61b)   # Test 60: + the dwarf's look 6 (Worn Battle Harness)   # Test 58b: + the Elf Warriors' soldier 45, looks 3 / 4 / 5-8
NE = len(ENT)   # Arein High Knights: soldier 75 looks 3-5   # Thane: hero 74 look 5   # Battle Harness: + the dwarf's look 3; Slayer: + look 4
rowof = {t: U(t, own[t][0]) for t in own}
check('bfb_uv: UnitUVInfo + %d rows (132 -> %d), the first 132 copied' % (NE, 132 + NE), (n2, [I(r) for r in range(ni)] == ib), (ni + NE, True))
check('bfb_uv: each entry\'s looks -> its own new row', [sorted({U(t, v) for v in range(lo, hi + 1)}) for t, lo, hi in ENT], [[ni + k] for k in range(NE)])
import re as _re
RECT = [list(map(int, m)) for m in _re.findall(r'\{ (\d+), (\d+), (\d+), (\d+) \}', open(os.path.join(ROOT, 'net/bfb_rect.inc')).read())]   # Test 55g
check('bfb_uv: new rows = id, the source\'s portrait rectangle, body rectangle / feet from net/bfb_rect.inc (Test 55g)',
      [I(ni + k) for k in range(NE)], [[ni + k] + ib[before[(s_, v_)]][1:5] + RECT[k] for k, (s_, v_) in enumerate(((3, 0), (25, 0), (10, 3), (18, 0), (1, 0), (17, 0), (53, 3), (53, 3), (49, min(v for v in range(17) if before[(49, v)] >= 0)),
                                                                                         (45, 3), (45, 4), (45, 0), (53, 3), (16, 0), (30, 0)))])   # Scorpion Catapult: the Scorpion's portrait rectangle   # Dwarf Battle Tank: the catapult's portrait rectangle   # Test 60: + the worn look (the dwarf look 3 portrait rectangle)   # 58b: the elf leader's 3 / 4 keep the game's rows 111 / 112 portraits
check('58b: the Elf Warriors\' looks 3 / 4 / 5-8 had no body picture in the game; their portrait rows were 111 / 112 / none', [before[(45, v)] for v in range(3, 9)], [111, 112, -1, -1, -1, -1])
check('Battle Harness: the dwarf\'s look 3 row keeps the portrait rectangle of the game\'s row 114 (UV_HU_HERO_DWARF_3_Prt 128 x 128)', (before[(53, 3)], I(ni + 6)[1:5]), (114, ib[114][1:5]))
check('bfb_uv: every other UnitUVID entry unchanged (the Dark Elf Archers\' 0-1, the dwarf 73, the sources)',
      [k for k, v in before.items() if U(*k) != v and not (k[0] in own and own[k[0]][0] <= k[1] <= own[k[0]][1]) and k != (53, 6)], [])   # Test 60: (53, 6) is its own entry
run(NM['bfb_uv'])
check('bfb_uv twice: nothing more appended, same rows', (r32(UI + 4), {t: U(t, own[t][0]) for t in own}), (ni + NE, rowof))
tables(); run(NM['bfb_uv'])
check('bfb_uv after the tables are loaded again: added to the new block', (r32(UI + 4), U(70, 5), U(17, 9), I(ni + 2)[5:], U(53, 3), U(74, 5)), (ni + NE, ni + 2, ni + 5, RECT[2], ni + 6, ni + 7))
# ---- Test 64f (USER 20:27: Elf Rangers drawn as Dark Elf Archers in the troop screen): every formation preview slot (0x7125D0) runs
#      bfb_uv first, so the entries are there even when a menu reloaded the tables without skill_fix
tables()
_FR = B + 0x260000
mu.reg_write(UC_X86_REG_ESP, _FR); mu.reg_write(UC_X86_REG_EBP, 0x1234)
mu.emu_start(0x7125D0, 0x7125D6, count=200000)
check('0x7125D0 (preview slot): fresh tables -> Elf Ranger looks 8-13 have their own row again before the game looks them up; '
      'frame as the game (ebp = esp + 0, esp moved by 4 + 0x4c)',
      ([U(17, v) for v in (8, 10, 13)], U(17, 0) == before[(17, 0)], mu.reg_read(UC_X86_REG_EBP) == _FR - 4, mu.reg_read(UC_X86_REG_ESP) == _FR - 4 - 0x4c),
      ([ni + 5] * 3, True, True, True))
# ---- USER 2026-12-19 21:04 (Cannoneers' platform in the top-left corner): the soldiers' platform point is picked by layout count
#      (0x71369F); 8 (bfb_cn8) had no case -> (0, 0). bfb_ring: 8 -> the 12-soldier point; every other count as the game
import struct as _st
def ring(cnt):
    SL = B + 0x270000; mu.mem_write(SL, bytes(0x40)); w32(SL + 0x20, cnt)
    mu.reg_write(UC_X86_REG_EBX, B + 0x271000); w32(B + 0x271000 + 0xc, SL)
    mu.reg_write(UC_X86_REG_EBP, B + 0x272000); mu.reg_write(UC_X86_REG_ESP, B + 0x271F00)
    st = {}; hs = [mu.hook_add(UC_HOOK_CODE, lambda uc, a_, z, u_: (st.__setitem__('at', a_), uc.emu_stop()), begin=x, end=x) for x in (0x7137C0,)]
    mu.emu_start(0x71368D, 0x713800, count=200)
    for h in hs: mu.hook_del(h)
    return st.get('at'), [round(v) for v in _st.unpack('<2f', bytes(mu.mem_read(B + 0x272000 - 0x1c, 8)))]
check('platform point: 8 soldiers (Cannoneers) -> the 12-soldier point (not 0, 0); 12 / 20 / 1 as the game; 7 still (0, 0) (no game layout)',
      [ring(8)[1], ring(12)[1], ring(20)[1], ring(1)[1]], [ring(12)[1], ring(12)[1], ring(20)[1], ring(1)[1]])
check('platform point: 8 is not (0, 0)', ring(8)[1] != [0, 0], True)
# ---- portraits: bfb_pic and the enca_pic stub at 0x81C680
ARGS = B + 0x250000
def pic(t, v, k):
    mu.mem_write(ARGS, struct.pack('<3i', t, v, k)); run(NM['bfb_pic'], (ARGS,)); return list(struct.unpack('<3i', bytes(mu.mem_read(ARGS, 12))))
check('bfb_pic: portraits of the new looks -> the source\'s first look with a portrait (70 -> 3, 9 -> 0, 17 8-10 -> 0)',
      [pic(70, 0, 0), pic(70, 3, 0), pic(70, 12, 0), pic(9, 5, 0), pic(9, 1, 0), pic(17, 9, 0), pic(17, 1, 0), pic(69, 4, 0)],
      [[70, 3, 0], [70, 3, 0], [70, 3, 0], [9, 0, 0], [9, 1, 0], [17, 0, 0], [17, 1, 0], [69, 0, 0]])
check('bfb_pic: bodies and other types untouched', [pic(70, 5, 1), pic(17, 9, 1), pic(4, 7, 0), pic(10, 0, 0)], [[70, 5, 1], [17, 9, 1], [4, 7, 0], [10, 0, 0]])
check('58b bfb_pic: Elf Warrior (45) portraits 0-4 kept (the game has them), 5-8 -> look 0; bodies untouched', [pic(45, v, 0) for v in range(9)] + [pic(45, 7, 1)],
      [[45, v, 0] for v in range(5)] + [[45, 0, 0]] * 4 + [[45, 7, 1]])
check('bfb_pic: the dwarf\'s portraits untouched (looks 0-3 all have one)', [pic(53, v, 0) for v in range(4)], [[53, v, 0] for v in range(4)])
print('slayer portrait ->', pic(53, 4, 0), 'body ->', pic(53, 4, 1))
check('bfb_pic: Thane\'s portrait / body look 5 untouched (his own UV_HU_HERO_DWARF_5_Prt / _Bdy)', [pic(74, 5, 0), pic(74, 5, 1)], [[74, 5, 0], [74, 5, 1]])
def stub(t, v, k):
    sp_ = STK + 0x80000 - 16; w32(sp_, 0xDEAD); mu.mem_write(sp_ + 4, struct.pack('<3i', t, v, k)); mu.reg_write(UC_X86_REG_ESP, sp_)
    mu.reg_write(UC_X86_REG_ECX, 0x4242); mu.reg_write(UC_X86_REG_EBP, 0x5151); mu.reg_write(UC_X86_REG_EBX, 0x6161)
    st = {}; h = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (st.__setitem__('at', a), uc.emu_stop()), begin=0x81C686, end=0x81C686)
    mu.emu_start(0x81C680, 0, count=5000); mu.hook_del(h)
    return st.get('at'), list(struct.unpack('<3i', bytes(mu.mem_read(sp_ + 4, 12)))), mu.reg_read(UC_X86_REG_ECX) == 0x4242, mu.reg_read(UC_X86_REG_EBX) == 0x6161, mu.reg_read(UC_X86_REG_ESP) == sp_ - 4 - 0x1c, r32(sp_ - 4) == 0x5151
check('0x81C680 (picture file): the portrait look fixed on the stack, then the game\'s prologue; registers kept',
      [stub(70, 0, 0), stub(70, 0, 1), stub(39, 2, 1)], [(0x81C686, [70, 3, 0], True, True, True, True), (0x81C686, [70, 0, 1], True, True, True, True), (0x81C686, [39, 2, 1], True, True, True, True)])
# ---- files
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools'))
import barracks_pics as bp
fs = sorted(os.listdir(os.path.join(ROOT, 'assets/body')))
want = sorted(['%s_%d_Bdy.dds' % (u[0], v) for u in bp.UNITS for v in u[3]] + ['UV_HU_HERO_KENDAL_1_Bdy.dds'])   # + Kendal's KUF2 look (kendal_pics.py)
check('assets/body: one picture per troop and look (%d)' % len(want), (fs, len(fs)), (want, 80))   # + UV_BFB_SCORPCAT_0 / _1_Bdy   # Test 61b: + UV_BFB_TANK_0_Bdy   # Dwarf Battle Tank: + UV_BFB_TANK_1_Bdy   # Test 60: + UV_HU_HERO_DWARF_6_Bdy   # 58b: + UV_HU_HERO_ELF_LEADER_3-8   # Arein High Knights: + UV_BFB_HIGHKNIGHT_3-5   # Arein: + UV_DU_DARK_ARCHER_11-13   # Thane: + UV_HU_HERO_DWARF_5_Bdy   # Battle Harness: + UV_HU_HERO_DWARF_3_Bdy; Slayer: + _4_Bdy
bad_ = []
names_ = ['UV_BFB_JAVELIN', 'UV_BFB_SANDSTALKER', 'UV_BFB_MAULER', 'UV_BFB_SPELLSWORD', 'UV_BFB_SERGEANT', 'UV_DU_DARK_ARCHER', 'UV_HU_HERO_DWARF', '(Thane)', 'UV_BFB_HIGHKNIGHT', 'UV_HU_HERO_ELF_LEADER']   # eq.c bfb_t order (58b: the Elf Warriors' three entries share one rectangle)
union_ = {}
for f in fs:
    if f == 'UV_HU_HERO_KENDAL_1_Bdy.dds': continue   # a hero picture in the game's own rectangle (look 0's) - checked below
    d = open(os.path.join(ROOT, 'assets/body', f), 'rb').read()
    h, w = struct.unpack_from('<II', d, 12); fourcc = d[84:88]
    subprocess.run(['convert', os.path.join(ROOT, 'assets/body', f), '/tmp/_b.png'], check=True)
    a = np.asarray(Image.open('/tmp/_b.png').convert('RGBA'))[..., 3]
    ys, xs = np.nonzero(a > 128)
    # Test 55g (USER: previews "as if they are laying down"): the formation draws only the TOP-LEFT w x h of the picture, so the
    # figure lies inside its troop's rectangle, a power-of-two texture, standing on the feet point, at least 60 px tall
    nm_ = f.rsplit('_', 2)[0]; r_ = RECT[names_.index(nm_)] if nm_ in names_ else None
    if f == 'UV_HU_HERO_DWARF_5_Bdy.dds': nm_ = 'THANE'; r_ = RECT[7]
    if nm_ == 'UV_BFB_SCORPCAT': r_ = RECT[14]   # Scorpion Catapult: bfb_t entry 14
    if nm_ == 'UV_BFB_TANK': r_ = RECT[13]   # Dwarf Battle Tank: bfb_t entry 13   # Thane: bfb_t entry 74, a rectangle of its own
    ok_ = w in (64, 128, 256) and h in (128, 256) and fourcc == b'DXT5' and len(ys) and xs.max() < r_[0] and ys.max() < r_[1] and ys.max() - ys.min() >= 60 \
          and abs(ys.max() - r_[3]) <= (24 if nm_ in ('UV_BFB_TANK', 'UV_BFB_SCORPCAT') else 8) and 0 <= r_[2] < r_[0]   # the tank: its feet point is its middle; the near wheels sit lower
    if not ok_: bad_.append((f, w, h, fourcc, r_, (xs.min(), ys.min(), xs.max(), ys.max()) if len(ys) else None))
    y0_, x0_ = np.nonzero(a > 0)
    if len(y0_): u_ = union_.setdefault(nm_, [999, 999]); u_[0] = min(u_[0], x0_.min()); u_[1] = min(u_[1], y0_.min())
check('pictures: power-of-two DXT5, the figure inside its troop\'s rectangle (top-left), at least 60 px tall, feet on the feet point', bad_, [])
subprocess.run(['convert', os.path.join(ROOT, 'assets/body/UV_HU_HERO_KENDAL_1_Bdy.dds'), '/tmp/_b.png'], check=True)
_k = open(os.path.join(ROOT, 'assets/body/UV_HU_HERO_KENDAL_1_Bdy.dds'), 'rb').read(); _a = np.asarray(Image.open('/tmp/_b.png').convert('RGBA'))[..., 3]; _y, _x = np.nonzero(_a > 128)
check('Kendal look 1 picture: 64 x 128 DXT5 as his look 0 (game rectangle), feet on row 126 +- 3, at least 100 px tall',
      (struct.unpack_from('<II', _k, 12), _k[84:88], abs(int(_y.max()) - 126) <= 3, int(_y.max() - _y.min()) >= 100), ((128, 64), b'DXT5', True, True))
check('pictures: each troop\'s looks together start at the rectangle\'s top-left (no wasted margin)', sorted(k for k, u in union_.items() if max(u) > 2), [])
check('rects: about the game\'s soldiers\' size (game: 44-67 x 84-88, dwarf 43 x 80; ours carry long weapons)', [r for r in RECT[:13] if not (40 <= r[0] <= 110 and 74 <= r[1] <= 110)], [])   # (the tank, RECT[13], is a vehicle: the game's catapult picture is 216 x 256)
print('barracks previews: %d checks, %d problems' % (n, bad))
