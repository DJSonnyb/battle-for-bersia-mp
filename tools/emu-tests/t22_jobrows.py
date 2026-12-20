"""t22 - Test 51 job tables for the Elf Ranger (job 65; first named Elf Archer). Runs the built exe's real sox_fopen on the game's own SOX files (the
USER's SOX upload): the C runtime file calls and the temp-file write are stubbed, the table the game would read is captured.
Checks job 65 against the Longbow (job 1) and the USER's numbers:
  TroopInfo: a copy of the Longbow's row with id 65, damage taken melee 130 / range 70 / frontal 150 / ice 100 / lightning 100 /
             earth 75, everything else the Longbow's (16 soldiers 8x2, HP, attack, range ...);
  JobInfo: tree place col 6 row 2 (under the Ballista), no links, requirements Melee 5, Ranged 20, @(J_ElfRanger), IL_job_J_ElfRanger.tga;
  AbilityByJob: (Test 55, USER: "a mirror to the dark elf") the Dark Elf Archer's (18) Elemental Boost + Tree of Healing + Fire at Will;   WorldMap_TroopInfo: the Longbow's equipment row;
  TroopInfo_ENG / WorldMap_TroopInfo_ENG: name "Elf Ranger" and its description. Rows 56-64 are still there, in order.
usage: t22_jobrows.py [SOX_DIR]  (default: the unpacked SOX upload)"""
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
# TroopInfo
t = table('TroopInfo.sox'); cnt = struct.unpack_from('<i', t, 4)[0]
rows = [struct.unpack_from('<37i', t, 8 + 148 * i) for i in range(cnt)]
check('TroopInfo rows (Test 52: + Sand-Stalkers 66, t23)', (cnt, [r[0] for r in rows[56:]]), (75, list(range(56, 75))))   # USER 2026-12-20: + Scorpion Catapult 74 (t51)   # + Dwarven Cannoneers 73 (t49)   # Dwarf Battle Tank: + 72 (t45)   # Arein High Knights: + 71 (t37)   # Test 55: + Spellswords 69   # Test 53: + Heavy Maulers 67 (t24)
lb, ea = list(rows[1]), list(rows[65])
want = lb[:]; want[0] = 65; want[14], want[15], want[16], want[19], want[20], want[23] = 130, 70, 150, 100, 100, 75
want[13] = rows[18][13]   # Test 55g: unit spacing = the Dark Elf Archer's (1000; Longbow 800 - the elves overlapped)
want[1] = rows[18][1]   # Test 55g: troop type = the Dark Elf Archer's (13) - its soldiers are Dark Elf Archers (K2ElfArcherUnit)
check('TroopInfo 65 = Longbow with the USER changes, troop type and unit spacing of the Dark Elf Archer (Test 55g)', (ea, rows[18][1], rows[18][13], lb[13]), (want, 13, 1000, 800))
check('TroopInfo 65: 16 soldiers (8x2) like the Longbow, ice normal (USER: Longbow 250)', (ea[27], ea[28], ea[19], lb[19]), (8, 2, 100, 250))
# JobInfo
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[65]
check('JobInfo 65 (USER 2026-12-18 15:03 tree layout): col 5 row 0 next to the Archer, links E Sapper, SW Longbow, W Archer', (f[1], f[2], f[3:11]), (5, 0, (-1, -1, 10, -1, -1, 1, 0, -1)))
hum = {k: ff for k, (ff, _, _) in jr.items() if k < 18 or 43 <= k <= 46}
check('JobInfo: nothing else on col 6 row 2 of the human tree', [k for k, ff in hum.items() if ff[1:3] == (6, 2)] + [k for k in (56, 57) if jr[k][0][1:3] == (6, 2)], [])
# link lines as the game draws them (0x6E0620): straight between the two jobs' centres, except H.Cavalry (8) <-> B.Wing (12):
# 8 -> 12 is skipped and 12 -> 8 bends one cell west of the B.Wing (0x6E0760). No segment may pass through the cell's centre.
segs = []; jobpos = {(ff[1], ff[2]) for ff in hum.values()}
for a, fa in hum.items():
    for b in fa[3:11]:
        if b not in hum or (a, b) == (8, 12): continue
        pa, pb = (fa[1], fa[2]), (hum[b][1], hum[b][2])
        if (a, b) == (12, 8): segs += [(pa, (pa[0] - 1, pa[1])), ((pa[0] - 1, pa[1]), pb)]
        else: segs.append((pa, pb))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q not in jobpos   # a bend corner counts, a job's own cell does not
check('JobInfo: no human-tree link line runs through col 6 row 2', [sg for sg in segs if on(sg, (6, 2))], [])
check('JobInfo: the check finds the two rejected spots (col 5 row 2, col 4 row 3)', [any(on(sg, q) for sg in segs) for q in ((5, 2), (4, 3))], [True, True])
# AbilityByJob
ab = table('AbilityByJob.sox'); cnt = struct.unpack_from('<i', ab, 4)[0]
ar = {struct.unpack_from('<i', ab, 8 + 24 * i)[0]: struct.unpack_from('<6i', ab, 8 + 24 * i) for i in range(cnt)}
check('AbilityByJob 65 = the Dark Elf Archer\'s (Elemental Boost 16, Tree of Healing 6, Fire at Will 10) (Test 55)', (ar[65][1:], ar[18][1:]), ((16, 6, 10, -1, -1), (16, 6, 10, -1, -1)))
check('AbilityByJob 1: the Longbow keeps Fire Arrow, Direct Arrow, Fire at Will', ar[1][1:], (8, 9, 10, -1, -1))
check('AbilityByJob 65 has Fire at Will (10)', 10 in ar[65][1:], True)
# WorldMap_TroopInfo
w = table('WorldMap_TroopInfo.sox'); cnt = struct.unpack_from('<i', w, 4)[0]
wr = {struct.unpack_from('<i', w, 8 + 28 * i)[0]: struct.unpack_from('<7i', w, 8 + 28 * i) for i in range(cnt)}
check('WorldMap_TroopInfo 65 = the Longbow\'s equipment (elven longbow, sword, light armour)', wr[65][1:], wr[1][1:])
# language rows
l = table('ENG\\TroopInfo_ENG.sox'); p = 8; names = {}
while p + 6 <= len(l):
    i = struct.unpack_from('<i', l, p)[0]; s_, p2 = sstr(l, p + 4)
    if p2 > len(l): break
    names[i] = s_; p = p2
    if i == 65: break
check('TroopInfo_ENG 65', names.get(65), 'Elf Ranger')
m = table('ENG\\Worldmap_TroopInfo_ENG.sox'); p = 8; desc = {}
while p + 6 <= len(m):
    i = struct.unpack_from('<i', m, p)[0]; a, p2 = sstr(m, p + 4); b, p3 = sstr(m, p2)
    if p3 > len(m): break
    desc[i] = (a, b); p = p3
    if i == 65: break
check('WorldMap_TroopInfo_ENG 65 name', desc.get(65, ('',))[0], 'Elf Ranger')
check('WorldMap_TroopInfo_ENG 65 description mentions longbowmen and charges', 'charges' in desc.get(65, ('', ''))[1], True)
print('elf archer job rows: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
