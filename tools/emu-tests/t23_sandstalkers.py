"""t23 - Test 52 Sand-Stalkers (orc archers, job 66). The built exe's real code on the game's own files (USER's SOX upload):
  sox_fopen: TroopInfo 66 = Orc Heavy (27) + the agreed changes (archer troop type, range 5000, arrows 17, melee taken 80,
             ranged taken 115, 5x5 ...), JobInfo place col 1 row 3 of the orc tree (no job there, no link line through it),
             requirements Melee 9 / Ranged 10, picture; abilities Enrage + Fire Arrow + Fire at Will (no Direct Arrow); equipment
             Dark Elf bow / orc axe / orc armour; English name and description;
  ch_fopen (Test 53): new characters 69 (Sand-Stalker = Orc Infantry soldier with model K2UnitJob 20, axe switch 9) and 70
             (Heavy Mauler = Knight soldier with model K2UnitJob 69) appended to CharInfo, UnitUVID, WorldMap_CharInfo and
             CharInfo_ENG; rows 0-68 (the javelineer's row 9 too) unchanged; other row counts left alone;
  hooks:     unit factory (new characters take an existing character's class), archer constructor (character passed, not 4),
             picture names (source character's); race / type maps for job 66;
  orcarch.c: the eight K2ArcherUnit stubs with characters 4 (human archer, as before), 9 (orc archer), 2 / 0x19 (sword sets);
  eq.c:      lk_job_body 66 -> orc body;
  files:     assets/orc_archer/units (C_ORC.SAF motions 0-76 unchanged + 77-91, C_ORC_ARCHER.K2A, K2UnitJob.txt row 20).
usage: t23_sandstalkers.py [SOX_DIR]"""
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

def sstr(d, p): l = struct.unpack_from('<h', d, p)[0]; return d[p + 2:p + 2 + max(l, 0)].decode('latin1'), p + 2 + max(l, 0)
# ---- TroopInfo
t = table('TroopInfo.sox'); cnt = struct.unpack_from('<i', t, 4)[0]
rows = [struct.unpack_from('<37i', t, 8 + 148 * i) for i in range(cnt)]
check('TroopInfo rows 56-73', (cnt, [r[0] for r in rows[56:]]), (75, list(range(56, 75))))   # USER 2026-12-20: + Scorpion Catapult 74 (t51)   # USER 2026-12-19: + Dwarven Cannoneers 73 (t49)   # Dwarf Battle Tank: + 72 (t45)   # Arein High Knights: + 71 (t37)   # Test 55: + Spellswords 69 (t27); Test 53: + Heavy Maulers 67 (t24); Test 54: + Javelineers 68 (t25)
oh, ss = list(rows[27]), list(rows[66])
want = oh[:]; want[0] = 66
for c, v in {1: 1, 6: 2000, 7: 5000, 8: 1500, 11: 17, 14: 80, 15: 115, 31: 10, 32: 1, 33: 10}.items(): want[c] = v
check('TroopInfo 66 = Orc Heavy with the agreed changes', ss, want)
check('TroopInfo 66: archer class, range 5000 (< D.Archer 6000 < Archer 7000), arrows 17 (< 19 / 20)', (ss[1], ss[7], ss[11], rows[18][7], rows[0][7], rows[18][11], rows[0][11]), (1, 5000, 17, 6000, 7000, 19, 20))
check('TroopInfo 66: melee taken 80 (Orc Heavy 100), ranged 115 (Orc Heavy 72), ice 250, 5x5 soldiers, HP 400 +20', (ss[14], ss[15], ss[19], ss[27], ss[28], ss[25], ss[29], oh[14], oh[15]), (80, 115, 250, 5, 5, 400, 20, 100, 72))
# ---- JobInfo
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[66]
check('JobInfo 66: col 1 row 3, no links, Melee 9 + Ranged 10, tag, picture', (f[1], f[2], f[3:11], f[11:17], tag, pic),
      (1, 3, (-1,) * 8, (0, 9, 1, 10, -1, -1), '@(J_SandStalker)', 'IL_job_J_SandStalker.tga'))
check('JobInfo 66 requirements: Orc Heavy melee (9) + 10 ranged', (f[11:13], jr[27][0][11:13]), ((0, 9), (0, 9)))
orc = {k: ff for k, (ff, _, _) in jr.items() if 23 <= k <= 34 or 51 <= k <= 54}
orc.update({k: jr[k][0] for k in (59, 60)})          # our Lich and Ogre (race 0x17)
check('orc tree: nothing else on col 1 row 3', [k for k, ff in orc.items() if ff[1:3] == (1, 3)], [])
segs = []; jobpos = {(ff[1], ff[2]) for ff in orc.values()}
for a, fa in orc.items():
    for b in fa[3:11]:
        if b in orc: segs.append(((fa[1], fa[2]), (orc[b][1], orc[b][2])))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q not in jobpos
check('orc tree: no link line through col 1 row 3', [sg for sg in segs if on(sg, (1, 3))], [])
# USER 2026-12-20 09:18 (Scorpion Catapult, t51): the Sapper moved up into col 3 row 0 (the old rejected spot X) - the Infantry - Ghoul line
# now runs Infantry - Sapper - Ghoul; the line check still finds a line through an empty cell (a made-up 2,0 - 4,0 segment)
check('orc tree: col 3 row 0 is the Sapper\'s own cell now (no line across it), the line check still finds one through an empty cell',
      ((orc[28][1], orc[28][2]), any(on(sg, (3, 0)) for sg in segs), ((2, 0), (4, 0)) in segs, on(((2, 4), (4, 4)), (3, 4))), ((3, 0), False, False, True))
# ---- AbilityByJob / WorldMap_TroopInfo / names
ab = table('AbilityByJob.sox'); cnt = struct.unpack_from('<i', ab, 4)[0]
ar = {struct.unpack_from('<i', ab, 8 + 24 * i)[0]: struct.unpack_from('<6i', ab, 8 + 24 * i) for i in range(cnt)}
check('AbilityByJob 66: Enrage, Fire Arrow, Fire at Will - no Direct Arrow (9)', ar[66][1:], (7, 8, 10, -1, -1))
check('AbilityByJob 27 (Orc Heavy) unchanged', ar[27][1:], (7, -1, -1, -1, -1))
w = table('WorldMap_TroopInfo.sox'); cnt = struct.unpack_from('<i', w, 4)[0]
wr = {struct.unpack_from('<i', w, 8 + 28 * i)[0]: struct.unpack_from('<7i', w, 8 + 28 * i) for i in range(cnt)}
check('WorldMap_TroopInfo 66: Dark Elf bow, orc axe, orc armour 32-34', wr[66][1:], (31, 20, -1, -1, 32, 34))
l = table('ENG\\TroopInfo_ENG.sox'); p = 8; names = {}
while p + 6 <= len(l):
    i = struct.unpack_from('<i', l, p)[0]; s_, p2 = sstr(l, p + 4)
    if p2 > len(l): break
    names[i] = s_; p = p2
    if i == 66: break
check('TroopInfo_ENG 66', names.get(66), 'Sand-Stalkers')
m = table('ENG\\Worldmap_TroopInfo_ENG.sox'); p = 8; desc = {}
while p + 6 <= len(m):
    i = struct.unpack_from('<i', m, p)[0]; a, p2 = sstr(m, p + 4); b, p3 = sstr(m, p2)
    if p3 > len(m): break
    desc[i] = (a, b); p = p3
    if i == 66: break
check('WorldMap_TroopInfo_ENG 66 name / description', (desc.get(66, ('', ''))[0], 'Hexter' in desc.get(66, ('', ''))[1]), ('Sand-Stalkers', True))
# ---- Test 53: new characters 69 (Sand-Stalker) and 70 (Heavy Mauler) appended; row 9 (javelineer) as shipped
def tab2(name):
    files.pop('Data\\SOX\\' + name, None); return table(name)
orig = open(os.path.join(SOX, 'CharInfo.sox'), 'rb').read(); c = tab2('CharInfo.sox')
cr = lambda d, i: list(struct.unpack_from('<35i', d, 8 + 140 * i))
w69 = cr(orig, 25); w69[0:4] = [69, 20, -1, 9]; w70 = cr(orig, 10); w70[0:4] = [70, 69, -1, -1]; w71 = cr(orig, 18); w71[0:4] = [71, 70, -1, -1]; w72 = cr(orig, 1); w72[0:4] = [72, 71, -1, -1]; w73 = cr(orig, 53); w73[0:4] = [73, 72, -1, -1]; w74 = cr(orig, 36); w74[0:4] = [74, 73, -1, -1]; w75 = cr(orig, 49); w75[0:4] = [75, 74, -1, -1]; w76 = cr(orig, 16); w76[0:4] = [76, 75, -1, 75]; w77 = cr(orig, 53); w77[0:4] = [77, 76, -1, 77]; w78 = cr(orig, 53); w78[0:4] = [78, 77, -1, -1]; w79 = cr(orig, 30); w79[0:4] = [79, 78, -1, 78]; w79[24] = 28; w79[16] = 50   # USER 2026-12-20: Scorpion Catapult (t51)   # USER 2026-12-19: Dwarven Cannoneers (cannon set 77, axe set 78)
w80 = cr(orig, 30); w80[0:4] = [80, 78, -1, -1]; w80[24] = 28; w80[16] = 50   # 64i: the Scorpion Catapult's melee set (same model 78, no model3)
w76[24] = 28   # Test 61e: the tank's own turn step (the catapult's 300 made it spin, never fire)
w76[16] = 35   # USER 2026-12-19 16:08: turn_speed 35 (the catapult's 400 = instant, "turning so quickly")
check('CharInfo: 81 rows, 69 = Orc Infantry soldier (model job 20, axe switch 9), 70 = Knight soldier (model job 69), 71 = Dark Elf Fighter soldier (model job 70), 72 = Infantry soldier (model job 71), 73 = Dwarf soldier (model job 72) (Test 55), 74 = Rupert\'s row, model job 73 (Thane), 75 = Dark Elf Guard row 49, model job 74 (Arein High Knights), 76 = the catapult engine row 16, model job 75, no crew, model3 75, turn step 28, turn speed 35 (Dwarf Battle Tank), 77 / 78 = the Dwarf soldier row 53, model jobs 76 (model3 77) / 77 (Dwarven Cannoneers), 79 = the Scorpion row 30, model job 78, model3 78, turn step 28, turn speed 50 (Scorpion Catapult), 80 = its melee set (64i: model job 78, no model3)', (struct.unpack_from('<i', c, 4)[0], cr(c, 69), cr(c, 70), cr(c, 71), cr(c, 72), cr(c, 73), cr(c, 74), cr(c, 75), cr(c, 76), cr(c, 77), cr(c, 78), cr(c, 79), cr(c, 80)), (81, w69, w70, w71, w72, w73, w74, w75, w76, w77, w78, w79, w80))
o9 = cr(orig, 9); o9[1] = 7
check('CharInfo: rows 0-68 and the trailer unchanged but row 9 (Test 54: the Javelineer gets its model K2UnitJob 7, the rest of its row kept)', (c[8:8 + 140 * 9] == orig[8:8 + 140 * 9], c[8 + 140 * 10:8 + 140 * 69] == orig[8 + 140 * 10:8 + 140 * 69], c[8 + 140 * 81:] == orig[8 + 140 * 69:], cr(c, 9), cr(orig, 9)[:4]), (True, True, True, o9, [9, -1, -1, 8]))
for nm_, rl, src in (('UnitUVID.sox', 72, (25, 10, 18, 1, 53, 36, 49, 16, 53, 53, 30, 30)), ('WorldMap_CharInfo.sox', 28, (25, 10, 18, 1, 53, 36, 49, 16, 53, 53, 30, 30))):
    ob = open(os.path.join(SOX, nm_), 'rb').read(); nb = tab2(nm_)
    want = b''.join(struct.pack('<i', 69 + k) + ob[8 + rl * src[k] + 4:8 + rl * (src[k] + 1)] for k in range(12))
    w9 = ob[8 + rl * 9:8 + rl * 10] if nm_ != 'UnitUVID.sox' else struct.pack('<i', 9) + ob[8 + rl * 3 + 4:8 + rl * 4]   # Test 54: UnitUVID 9 = the Spearman's pictures
    check('%s: rows 69 - 80 = rows %s, row 9 %s, the rest unchanged' % (nm_, ' / '.join(map(str, src)), 'as shipped' if nm_ != 'UnitUVID.sox' else '= row 3 (was all -1)'),
          (struct.unpack_from('<i', nb, 4)[0], nb[8 + rl * 69:8 + rl * 81] == want, nb[8:8 + rl * 9] == ob[8:8 + rl * 9], nb[8 + rl * 9:8 + rl * 10] == w9, nb[8 + rl * 10:8 + rl * 69] == ob[8 + rl * 10:8 + rl * 69], nb[8 + rl * 81:] == ob[8 + rl * 69:]),
          (81, True, True, True, True, True))
    if nm_ == 'UnitUVID.sox': check('UnitUVID 9 was all -1 in the game', struct.unpack_from('<17i', ob, 8 + rl * 9 + 4), (-1,) * 17)
ol = open(os.path.join(SOX, 'ENG', 'CharInfo_ENG.sox'), 'rb').read(); nl = tab2('ENG\\CharInfo_ENG.sox'); p_ = 8; nm = {}
for i in range(81):
    rid = struct.unpack_from('<i', nl, p_)[0]; s_, p_ = sstr(nl, p_ + 4); nm[rid] = s_
check('CharInfo_ENG: 81 rows, names of 69-80, javelineer kept, trailer after them', (struct.unpack_from('<i', nl, 4)[0], nm[69], nm[70], nm[71], nm[72], nm[73], nm[74], nm[75], nm[76], nm[77], nm[78], nm[79], nm[80], nm[9], nl[p_:p_ + 5]), (81, 'Sand-Stalker', 'Heavy Mauler', 'Spellsword', 'Sergeant', 'Dwarf', 'Thane', 'Arein High Knight', 'Dwarf Battle Tank', 'Dwarven Cannoneer', 'Dwarven Cannoneer', 'Scorpion Catapult', 'Scorpion Catapult', 'Javelineer', b'THEND'))
mod = bytearray(orig); struct.pack_into('<i', mod, 4, 70)     # someone else's CharInfo with a different row count: left alone
files['Data\\SOX\\CharInfo.sox'] = bytes(mod)
s_ = HEAP[0]; HEAP[0] += 0x200; mu.mem_write(s_, b'Data\\SOX\\CharInfo.sox\0'); m_ = HEAP[0]; HEAP[0] += 16; mu.mem_write(m_, b'rb\0')
captured.clear(); h = run(NM['sox_fopen'], (s_, m_))
check('a CharInfo without exactly 69 rows is opened unchanged', (h != 0x7777, captured), (True, []))
# ---- exe patches
rd = lambda va, n: bytes(mu.mem_read(va, n))
check('Test 53: javelineer (9) factory entry and picture names as shipped', (r32(0x592D08 + 9 * 4), rd(0xA4D2D4 + 9 * 0x44, 4)), (0x58F998, bytes(4)))
FB = HEAP[0]; HEAP[0] += 0x400
def fac(ch, och=0):
    w32(NM['oa_char'], 0x5555); sp = STK + 0x60000; mu.reg_write(UC_X86_REG_ESP, sp); mu.reg_write(UC_X86_REG_EBP, FB + 0x100)
    w32(FB + 0x100 - 0x14, ch); w32(FB + 0x100 + 0x10, ch); stops.clear(); mu.emu_start(0x58F925, 0, count=400)
    return stops.get('at'), r32(FB + 0x100 - 0x14), r32(NM['oa_char']), mu.reg_read(UC_X86_REG_ESP) == sp
stops = {}
def stop(uc, a, sz, u_): stops['at'] = a; uc.emu_stop()
hk = [mu.hook_add(UC_HOOK_CODE, stop, begin=x, end=x) for x in (0x58F92F, 0x592C27, 0x4FFCFC)]
check('factory: 69 -> archer case (switch copy 4), oa_char 69', fac(69), (0x58F92F, 4, 69, True))
check('factory: 70 -> knight case (switch copy 10), oa_char 70', fac(70), (0x58F92F, 10, 70, True))
check('factory: 4 / 25 unchanged, oa_char 0', [fac(x) for x in (4, 25)], [(0x58F92F, x, 0, True) for x in (4, 25)])
check('factory (Test 54): the Javelineer 9 -> archer case (switch copy 4), oa_char 9', fac(9), (0x58F92F, 4, 9, True))
check('factory (Test 55): 71 -> the Dark Elf Fighter case (switch copy 18), oa_char 71', fac(71), (0x58F92F, 18, 71, True))
check('factory (Test 55): 72 -> the Infantry case (switch copy 1), oa_char 72', fac(72), (0x58F92F, 1, 72, True))
check('factory (Test 55): 73 -> the dwarf case (switch copy 53), oa_char 73', fac(73), (0x58F92F, 53, 73, True))
check('factory (Thane): 74 -> Rupert\'s case (switch copy 36), oa_char 74', fac(74), (0x58F92F, 36, 74, True))
check('factory (Arein High Knights): 75 -> the Dark Elf Guard case (switch copy 49), oa_char 75', fac(75), (0x58F92F, 49, 75, True))
check('factory (Dwarf Battle Tank): 76 -> the mortar man case (switch copy 12), oa_char 76', fac(76), (0x58F92F, 12, 76, True))
check('factory (Dwarven Cannoneers): 77 / 78 -> the mortar man case (switch copy 12), oa_char 77 / 78', [fac(77), fac(78)], [(0x58F92F, 12, 77, True), (0x58F92F, 12, 78, True)])
check('factory (Scorpion Catapult): 79 -> the mortar man case (switch copy 12), oa_char 79', fac(79), (0x58F92F, 12, 79, True))
check('factory: an unknown 81 -> default case', fac(81), (0x592C27, 81, 0, True))
def ctor(oc, a10=0x1234):
    w32(NM['oa_char'], oc); sp = STK + 0x60000; mu.reg_write(UC_X86_REG_ESP, sp); mu.reg_write(UC_X86_REG_EBP, FB + 0x200); w32(FB + 0x200 + 0x10, a10)
    stops.clear(); mu.emu_start(0x4FFCF6, 0, count=100)
    e = mu.reg_read(UC_X86_REG_ESP); return stops.get('at'), r32(e), r32(e + 4), e == sp - 8, r32(NM['oa_char'])
check('archer constructor: character 69 passed (was always 4), oa_char cleared', ctor(69), (0x4FFCFC, 69, 0x1234, True, 0))
check('archer constructor: no new character -> 4 as before', ctor(0), (0x4FFCFC, 4, 0x1234, True, 0))
for h_ in hk: mu.hook_del(h_)
def pname(ch, which): a_ = run(0x81C8D0, (ch, which)); return bytes(mu.mem_read(a_, 24)).split(b'\0')[0] if a_ else None
check('picture names: portraits of 69 / 70 / 9 = the orc infantry\'s (25), the knight\'s (10), the spearman\'s (3, Test 54); bodies their own (Test 55c barracks previews); 25 / 10 as before',
      [pname(x, w) for x in (69, 70, 9) for w in (0, 1)] + [pname(x, 1) for x in (25, 10)],
      [pname(25, 0), b'UV_BFB_SANDSTALKER', pname(10, 0), b'UV_BFB_MAULER', pname(3, 0), b'UV_BFB_JAVELIN', pname(25, 1), pname(10, 1)])
check('picture names of 69: portrait the orc infantry\'s, body its own', (pname(69, 0), pname(69, 1)), (b'UV_DU_ORC_INFANTRY', b'UV_BFB_SANDSTALKER'))
for nm_, va, j_ in (('race', 0x583500, 27), ('troop type', 0x583F60, 0)):
    a1 = run(va, (66,)) & 0xFF; a2 = run(va, (j_,)) & 0xFF
    check('job 66 %s = job %d\'s' % (nm_, j_), a1, a2)
check('job 66 troop type is the Archer\'s, not the Orc Heavy\'s', (run(0x583F60, (66,)) & 0xFF) != (run(0x583F60, (27,)) & 0xFF), True)
# ---- K2ArcherUnit stubs
U = HEAP[0]; HEAP[0] += 0x200
stops = {}
def stop(uc, a, sz, u_): stops['at'] = a; uc.emu_stop()
TG = (0x4FFD79, 0x4FFD52, 0x4FFDC9, 0x4FFDA2, 0x4FFE19, 0x4FFDF2, 0x50035B, 0x500352, 0x500424, 0x500399, 0x5000B2, 0x5001C8, 0x5001A2, 0x5003F3)
hk = [mu.hook_add(UC_HOOK_CODE, stop, begin=x, end=x) for x in TG]
def at(site, reg, drawn, own=69):
    w32(U + 0x18, drawn); w32(U + 0x14, own); mu.reg_write(reg, U)
    sp = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp); mu.reg_write(UC_X86_REG_EBP, sp + 0x100); w32(sp + 0x100 - 8, U)
    stops.clear(); mu.emu_start(site, 0, count=200)
    return stops.get('at'), mu.reg_read(UC_X86_REG_ESP)
for site, reg, no, yes in ((0x4FFD4C, UC_X86_REG_EAX, 0x4FFD79, 0x4FFD52), (0x4FFD9C, UC_X86_REG_EAX, 0x4FFDC9, 0x4FFDA2), (0x4FFDEC, UC_X86_REG_EAX, 0x4FFE19, 0x4FFDF2),
                           (0x50034C, UC_X86_REG_EDX, 0x50035B, 0x500352), (0x50038F, UC_X86_REG_EDX, 0x500424, 0x500399), (0x5000A8, UC_X86_REG_ECX, 0x5000B2, 0x5001C8)):
    got = [at(site, reg, d)[0] for d in (4, 69, 9, 2, 0x19, 10)]
    check('archer test at %#x: drawn as 4 / 69 / 9 (Test 54) -> archer path, 2 / 0x19 / 10 -> the other' % site, got, [yes, yes, yes, no, no, no])
    check('archer test at %#x keeps the stack' % site, at(site, reg, 69)[1], STK + 0x70000)
for site, cont, a4, a9, aj in ((0x50019B, 0x5001A2, 4, 69, 9), (0x5003EC, 0x5003F3, 2, 0x19, 2)):
    for own, want_c in ((4, a4), (69, a9), (9, aj)):
        a_, sp = at(site, UC_X86_REG_EAX, 4, own)
        check('vfunction31 args at %#x for own character %d' % (site, own), (a_, r32(sp), r32(sp + 4), sp, mu.reg_read(UC_X86_REG_ECX)), (cont, want_c, 0, STK + 0x70000 - 8, U))
for h_ in hk: mu.hook_del(h_)
# ---- Barracks body
check('lk_job_body: Sand-Stalkers wear the orc looks (66 -> 1 like 27), Elf Ranger still 2', [(mu.reg_write(UC_X86_REG_ECX, j_), run(NM['lk_job_body']))[1] & 0xFF for j_ in (66, 27, 65)], [1, 1, 2])   # static: clang passes the job in ecx
# ---- unit files
R = os.path.join(HERE, '../../assets/orc_archer/units/')
sys.path.insert(0, os.path.join(HERE, '../../scripts/tools')); sys.path.insert(0, os.path.join(HERE, '../../tools/looks'))
import orc_archer_gen as G, pack as PK, saf as SF
d1 = '/mnt/user-data/uploads/data1.dat'
if os.path.exists(d1):
    og = PK.Pack(d1).read('C_ORC.SAF'); ns = open(R + 'C_ORC.SAF', 'rb').read()
    na, nb, raw0 = G.saf_raw(og); na2, nb2, raw1 = G.saf_raw(ns)
    check('C_ORC.SAF: 77 + 15 motions, bones unchanged, motions 0-76 byte-identical', (na, na2, nb == nb2, all(a[1] == b[1] and a[2][:77] == b[2][:77] for a, b in zip(raw0, raw1)), ns[0x34:0x34 + 4 * 77] == og[0x34:0x34 + 4 * 77]), (77, 92, True, True, True))
k = G.read_k2a(open(R + 'C_ORC_ARCHER.K2A', 'rb').read())
check('C_ORC_ARCHER.K2A: axe hidden on R hand (24), Dark Elf bow shown on L hand (20)', [hex(x) for x in k['eq']], ['0xd0018', '0x878014'])
check('C_ORC_ARCHER.K2A: every motion exists on the orc skeleton (0-91)', max(G.motions_of(k)) < 92, True)
uj = [l.split() for l in open(R + 'K2UnitJob.txt', encoding='latin1').read().splitlines() if l.strip()]
check('K2UnitJob.txt row 20 -> Orc body, C_ORC_ARCHER.K2A', [r for r in uj if r[:1] == ['20']], [['20', '1', 'C_ORC_ARCHER.K2A']])
print('sand-stalkers: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
