"""t45 - Dwarf Battle Tank (USER 2026-12-18: job 72, soldier character 76 on the mortar man's classes, K2UnitJob 75 = the catapult
body type + C_DWARF_TANK.K2A, look 1 C_HU_DT0) and the job tree layout (USER 15:03). The built exe's real code on the game's files:
  sox_fopen: TroopInfo 72 = Mortar (13) + the tank's 24 values; JobInfo 72 col 7 row 2 (under the Catapult), Melee 12 + Ranged 12 +
             Gunpowder 15, tag, picture; the moved jobs (Elf Ranger col 5 row 0, Javelineers col 6 row 2) and the new link lines
             (both ends; tl_fix on the game's rows); no two jobs share a square and no link line runs through another job;
  eq.c:      nch_case / nch_src 76, nj_map 72 -> look 1;
  tank.c:    every exe patch site jumps to its stub; the nine "drawn as the mortar man" tests (12 and 76 pass, anything else not),
             the model-switch guard, the blast radius, the launch angle, the shell start, the constructor's character;
  files:     assets/tank/units (SMFX objects / bones / textures, SAF: the game's 10 catapult motions byte for byte + 11, K2A slots
             and motion numbers, K2UnitJob row 75), teamInfo group C_HU_W1_Team, job icon / picture / Barracks picture.
usage: t45_tank.py [SOX_DIR]"""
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
want = list(rows[13]); want[0] = 72
for k, v in {2: 75, 3: 20, 6: 3000, 7: 9000, 8: 800, 10: 60, 11: 200, 13: 2500, 14: 0, 15: 0, 16: 0, 17: 270, 18: 100, 20: 400, 22: 100,
             23: 100, 24: 11, 25: 10000, 27: 1, 28: 1, 29: 500, 31: 5, 33: 9, 35: 3}.items(): want[k] = v
check('TroopInfo: 75 rows, 72 = the Mortar row with the tank\'s numbers (troop type 9, 1 x 1, HP 10000 +500, damage taken melee / ranged / frontal 0, explosion 270, lightning 400)',
      (cnt, list(rows[72]), rows[72][1]), (75, want, 9))   # + Scorpion Catapult 74 (t51)
check('TroopInfo: the Mortar (13) unchanged by it (still 8 x 2, 400 HP)', (rows[13][27], rows[13][28], rows[13][25]), (8, 2, 400))
# 64g (USER 2026-12-20 08:34: "add fire at will to the cannoneers and the tank"): AbilityByJob 72 / 73 get Fire at Will (10) as the Mortar
_ab = table('AbilityByJob.sox'); _n = struct.unpack_from('<i', _ab, 4)[0]; _ar = {r_[0]: r_ for r_ in (struct.unpack_from('<6i', _ab, 8 + 24 * i_) for i_ in range(_n))}
check('AbilityByJob: Fire at Will (10) for the Dwarf Battle Tank (72), the Dwarven Cannoneers (73) and the Mortar (13), as before for the Archer (0)',
      [10 in _ar[k_][1:] for k_ in (72, 73, 13, 0)], [True] * 4)
# ---- JobInfo
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
o = open(os.path.join(SOX, 'JobInfo.sox'), 'rb').read(); p = 8; jo = {}
for i in range(56):
    f = struct.unpack_from('<17i', o, p); p += 68; a, p = sstr(o, p); b, p = sstr(o, p); jo[f[0]] = (f, a, b)
f, tag, pic = jr[72]
check('JobInfo 72: col 7 row 2 (under the Catapult), no links, Melee 12 + Ranged 12 + Gunpowder 15, tag, picture', (f[1], f[2], f[3:11], f[11:17], tag, pic),
      (7, 2, (-1,) * 8, (0, 12, 1, 12, 6, 15), '@(J_DwarfTank)', 'IL_job_J_DwarfTank.tga'))
LN = {0: {2: 65}, 1: {1: 65}, 2: {6: 67}, 3: {7: 70}, 10: {6: 65}}   # game rows: new link per direction slot
# USER 2026-12-20 09:18 (orc tree for the Scorpion Catapult, t51): Sapper (28) row 1 -> 0, Scorpion (29) row 2 -> 1, lines redone
MV = {28: {2: 0, 9: 23, 5: 33, 10: -1}, 29: {2: 1, 7: 74}, 23: {5: 28, 6: -1}, 33: {3: -1, 9: 28}, 30: {3: 74}}   # JobInfo int index: new value
got = {}; wnt = {}
for r_ in range(56):
    w_ = list(jo[r_][0])
    for d_, t_ in LN.get(r_, {}).items(): w_[3 + d_] = t_
    for i_, t_ in MV.get(r_, {}).items(): w_[i_] = t_
    if list(jr[r_][0]) != w_: got[r_] = jr[r_][0][1:11]; wnt[r_] = tuple(w_[1:11])
check('JobInfo game rows: only the new link ends changed (Archer E, Longbow NE, Infantry W, Spearmen NW, Sapper W; the orc Sapper / Scorpion moved up a row, t51) - names, other places, requirements kept', (got, [jr[r_][1:] == jo[r_][1:] for r_ in range(56)].count(False)), ({}, 0))
check('JobInfo moved / linked new jobs: Elf Ranger col 5 row 0 (W Archer, E Sapper, SW Longbow), Javelineers col 6 row 2, Elf Warrior S -> 71, High Knights N -> 57, Heavy Maulers E -> 2, Sergeants SE -> 3',
      [(jr[k][0][1], jr[k][0][2], jr[k][0][3:11]) for k in (65, 68, 57, 71, 67, 70)],
      [(5, 0, (-1, -1, 10, -1, -1, 1, 0, -1)), (6, 2, (-1,) * 8), (1, 3, (-1, -1, -1, -1, 71, -1, -1, -1)), (1, 4, (57, -1, -1, -1, -1, -1, -1, -1)),
       (1, 0, (-1, -1, 2, -1, -1, -1, -1, -1)), (0, 0, (-1, -1, -1, 3, -1, -1, -1, -1))])
HUMAN = [k for k in range(18) if k != 15] + [43, 44, 45, 46, 56, 57, 65, 67, 68, 70, 71, 72]
pos = {k: (jr[k][0][1], jr[k][0][2]) for k in HUMAN}
check('human tree: every job on its own square', len(set(pos.values())), len(HUMAN))
DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
segs = []; dirbad = []
for a in HUMAN:
    for s_, b in enumerate(jr[a][0][3:11]):
        if b < 0 or b not in pos or (a, b) == (8, 12): continue
        pa, pb = pos[a], pos[b]
        dx, dy = (pb[0] > pa[0]) - (pb[0] < pa[0]), (pb[1] > pa[1]) - (pb[1] < pa[1])
        if (dx, dy) != DIRS[s_] and (a, b) != (12, 8): dirbad.append((a, b, s_))   # the game's B.Wing -> H.Cavalry bend (W)
        if (a, b) == (12, 8): segs += [(pa, (pa[0] - 1, pa[1])), ((pa[0] - 1, pa[1]), pb)]
        else: segs.append((pa, pb))
check('human tree: each link sits in the slot of its direction (N, NE, E, SE, S, SW, W, NW) - the game\'s rows follow that order', dirbad, [])
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q != (x1, y1) and q != (x2, y2)
check('human tree: no link line runs through another job\'s square', [(sg, k) for sg in segs for k, q in pos.items() if on(sg, q)], [])
def cross(s1, s2):
    (a, b), (c, d) = s1, s2
    if len({a, b, c, d}) < 4: return False
    o_ = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o_(a, b, c) * o_(a, b, d) < 0 and o_(c, d, a) * o_(c, d, b) < 0
check('human tree: no two link lines cross', sorted({tuple(sorted((s1, s2))) for s1 in segs for s2 in segs if cross(s1, s2)}), [])
check('human tree: both ends of every new link listed (Elf Ranger - Archer / Sapper / Longbow, Infantry - Heavy Mauler, Spearmen - Sergeant, Elf Warrior - High Knights)',
      all(b_ in jr[a_][0][3:11] and a_ in jr[b_][0][3:11] for a_, b_ in ((65, 0), (65, 10), (65, 1), (67, 2), (70, 3), (57, 71))), True)
# ---- eq.c
check('nch_case / nch_src: 76 -> the mortar man\'s class (12), the catapult engine\'s pictures (16)', (run(NM['nch_case'], (76,)), run(NM['nch_src'], (76,))), (12, 16))
check('nj_map: job 72 -> look 1 whatever look it carries; other jobs unchanged', ([run(NM['nj_map'], (72, l_)) for l_ in (0, 1, 5)], run(NM['nj_map'], (13, 0)), run(NM['nj_map'], (16, 0))), ([1, 1, 1], 0, 0))
# ---- exe patches
rd = lambda va, k: bytes(mu.mem_read(va, k))
def jmp_to(va): return (va + 5 + struct.unpack('<i', rd(va + 1, 4))[0]) & 0xFFFFFFFF if rd(va, 1) == b'\xe9' else None
SITES = [(0x501126, 'tk_ctor', 1), (0x5012F5, 'tk_c1', 1), (0x50135C, 'tk_c2', 1), (0x50139C, 'tk_c3', 1), (0x5013EC, 'tk_c4', 1), (0x50150E, 'tk_c5', 5),
         (0x501636, 'tk_c6', 1), (0x5016BF, 'tk_c7', 1), (0x501820, 'tk_c8', 1), (0x5019A1, 'tk_c9', 1), (0x5860F9, 'tk_sw', 4), (0x4FD7B9, 'tk_blast', 8),
         (0x855EDB, 'tk_angle', 8), (0x855E97, 'tk_spawn', 13), (0x690627, 'tk_pool', 9)]
check('exe: the 15 tank sites jump to their stubs, the rest of each replaced instruction run is NOPs', [(hex(va), jmp_to(va) == NM[s_], rd(va + 5, k) == b'\x90' * k) for va, s_, k in SITES],
      [(hex(va), True, True) for va, s_, k in SITES])
U = B + 0x300000; FRM = B + 0x310000
def stub(fn, regs, stop_at):
    sp_ = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp_)
    for r_, v_ in regs.items(): mu.reg_write(r_, v_)
    hit = {}
    def h(uc, a, sz, u_): hit['at'] = a; uc.emu_stop()
    hs = [mu.hook_add(UC_HOOK_CODE, h, begin=x, end=x) for x in stop_at]
    mu.emu_start(NM[fn], 0, count=2000)
    for x in hs: mu.hook_del(x)
    return hit.get('at'), mu.reg_read(UC_X86_REG_ESP) == sp_
CMPS = [('tk_c1', UC_X86_REG_EDX, 0x5012FB, 0x501340), ('tk_c2', UC_X86_REG_EAX, 0x501362, 0x501380), ('tk_c3', UC_X86_REG_EAX, 0x5013A2, 0x5013C0),
        ('tk_c4', UC_X86_REG_ECX, 0x5013F2, 0x501427), ('tk_c5', UC_X86_REG_EAX, 0x501518, 0x5015BC), ('tk_c6', UC_X86_REG_EAX, 0x50163C, 0x501645),
        ('tk_c7', UC_X86_REG_EDX, 0x5016C5, 0x50173B), ('tk_c8', UC_X86_REG_EAX, 0x501839, 0x501826), ('tk_c9', UC_X86_REG_EDX, 0x5019B7, 0x5019A7)]
res = []; wnt = []
for fn, reg, eq_, ne_ in CMPS:
    for ch, w_ in ((12, eq_), (76, eq_), (2, ne_), (0x19, ne_), (75, ne_)):
        w32(U + 0x18, ch); res.append(stub(fn, {reg: U}, (eq_, ne_))); wnt.append((w_, True))
check('tk_c1-9: drawn as 12 or 76 -> the game\'s "mortar man" branch, anything else (2 sword, 0x19, 75) -> the other one; stack kept', res, wnt)
def sw(own, cur, req):
    w32(U + 0x14, own); w32(U + 0x18, cur); w32(FRM - 4, U); w32(FRM + 8, req)
    at, ok = stub('tk_sw', {UC_X86_REG_EBP: FRM}, (0x586102,))
    return at, ok, bool(mu.reg_read(UC_X86_REG_EFLAGS) & 0x40), mu.reg_read(UC_X86_REG_EAX) == U
check('tk_sw: the tank (76) asked for the sword (2) or anything -> "already that model" (ZF); others compare as the game: 12 asked for 2 -> not equal, 2 asked for 2 -> equal',
      [sw(76, 76, 2), sw(76, 76, 12), sw(12, 12, 2), sw(12, 2, 2), sw(4, 4, 2)], [(0x586102, True, True, True), (0x586102, True, True, True), (0x586102, True, False, True), (0x586102, True, True, True), (0x586102, True, False, True)])
swlog = []
def _swl(uc, a, sz, u_):
    sp_ = uc.reg_read(UC_X86_REG_ESP); swlog.append((r32(sp_ + 4), r32(sp_ + 8))); uc.reg_write(UC_X86_REG_ESP, sp_ + 4); uc.reg_write(UC_X86_REG_EIP, r32(sp_))
_h = mu.hook_add(UC_HOOK_CODE, _swl, begin=NM['ss_swlog'], end=NM['ss_swlog'])
def sw2(own, cur, req):
    r_ = sw(own, cur, req); return r_ + (r32(FRM + 8), mu.reg_read(UC_X86_REG_ECX))
check('tk_sw (Test 61d): a Sand-Stalker (69) asked for the human sword (2) -> orc infantry 0x19, for the human archer (4) -> its own 69 (the request itself rewritten, so the game stores it); anything else as the game; the tank as before',
      [sw2(69, 69, 2), sw2(69, 0x19, 4), sw2(69, 0x19, 0x19), sw2(69, 69, 69), sw2(4, 4, 2), sw2(76, 76, 2)],
      [(0x586102, True, False, True, 0x19, 0x19), (0x586102, True, False, True, 69, 69), (0x586102, True, True, True, 0x19, 0x19),
       (0x586102, True, True, True, 69, 69), (0x586102, True, False, True, 2, 2), (0x586102, True, True, True, 2, 76)])
check('tk_sw (Test 61d): each Sand-Stalker redirect logged (asked, given)', swlog, [(2, 0x19), (4, 69)])
mu.hook_del(_h)
TR = B + 0x320000
def blast(job):
    w32(TR + 0x1890, job); w32(FRM - 4, TR); sp_ = STK + 0x70000
    at, ok = stub('tk_blast', {UC_X86_REG_EBP: FRM}, (0x4FD7C6,))
    return at, ok, round(struct.unpack('<f', rd(sp_, 4))[0], 3)
check('tk_blast: tank troop (job 72) blast radius 420, a Mortar troop (13) and others the game\'s 250', [blast(72), blast(13), blast(65)], [(0x4FD7C6, True, 420.0), (0x4FD7C6, True, 250.0), (0x4FD7C6, True, 250.0)])
VW = B + 0x330000
def ang(ch):
    w32(U + 0x14, ch); w32(VW + 0x10, U); w32(FRM - 0x20, VW)
    at, ok = stub('tk_angle', {UC_X86_REG_EBP: FRM}, (0x855EE8, 0x855F11))   # Test 64f: the tank skips the random part (0x855F11)
    return at, ok, round(struct.unpack('<f', rd(FRM - 0x28, 4))[0], 4)
check('tk_angle: the tank launches at 0.24 rad (Test 64f: no random part), the mortar man and others at the game\'s 45 degrees', [ang(76), ang(12)], [(0x855F11, True, 0.24), (0x855EE8, True, 0.7854)])
check('tk_angle (64g): a tank shot arms the shared aim (tk_aim_on), the mortar man\'s does not', [(w32(NM['tk_aim_on'], 0), ang(76), r32(NM['tk_aim_on']))[2], (w32(NM['tk_aim_on'], 0), ang(12), r32(NM['tk_aim_on']))[2]], [1, 0])
# 64g (USER 2026-12-20 08:34: the tank's shells "still going in different directions"): 0x690840 scatters each shell's aim inside the
# target troop's area; tk_aim (0x6908FA, after the scatter) gives the second shell of a volley (same frame, same target) the first's point
AF = B + 0x350000
def aim(on, x, z, tgt, frame):
    w32(NM['tk_aim_on'], on); w32(0xA62390, frame); mu.mem_write(AF - 0x1c, struct.pack('<f', x)); mu.mem_write(AF - 0x14, struct.pack('<f', z)); w32(AF + 0x18, tgt)
    sp_ = STK + 0x70000
    at, ok = stub('tk_aim', {UC_X86_REG_EBP: AF, UC_X86_REG_ECX: 0x77}, (0x690900,))
    return (at, mu.reg_read(UC_X86_REG_ESP) == sp_ - 4, r32(sp_ - 4) == 0x77, round(struct.unpack('<f', rd(AF - 0x1c, 4))[0], 1), round(struct.unpack('<f', rd(AF - 0x14, 4))[0], 1),
            round(struct.unpack('<f', bytes(mu.reg_read(UC_X86_REG_XMM0).to_bytes(16, 'little')[:4]))[0], 1), r32(NM['tk_aim_on']))
check('tk_aim: shell 1 keeps its point, shell 2 (same frame + target) takes it, a new frame / target / non-tank shot keeps its own; ecx pushed and xmm0 = z as the game; the flag cleared',
      [aim(1, 100, 200, 0x5000, 7), aim(1, 140, 260, 0x5000, 7), aim(1, 50, 60, 0x5000, 8), aim(1, 70, 80, 0x6000, 8), aim(0, 90, 95, 0x6000, 8)],
      [(0x690900, True, True, 100.0, 200.0, 200.0, 0), (0x690900, True, True, 100.0, 200.0, 200.0, 0), (0x690900, True, True, 50.0, 60.0, 60.0, 0),
       (0x690900, True, True, 70.0, 80.0, 80.0, 0), (0x690900, True, True, 90.0, 95.0, 95.0, 0)])
check('exe: 0x6908FA (after the shell scatter) jumps to tk_aim + 1 NOP', (jmp_to(0x6908FA) == NM['tk_aim'], rd(0x6908FF, 1)), (True, b'\x90'))
def spawn(ch, d):
    w32(U + 0x14, ch); mu.mem_write(U + 0x54, struct.pack('<2f', *d)); w32(VW + 0x10, U); w32(FRM - 0x20, VW)
    mu.mem_write(FRM - 0x10, struct.pack('<3f', 100.0, 50.0, -30.0))
    at, ok = stub('tk_spawn', {UC_X86_REG_EBP: FRM, UC_X86_REG_EBX: 0x1234}, (0x855EA9,))
    return at, ok, tuple(round(x, 1) for x in struct.unpack('<3f', rd(FRM - 0x10, 12))), mu.reg_read(UC_X86_REG_EBX)
w32(NM['tk_side'], 0)
check('tk_spawn: the tank\'s two shells of a shot start at the two muzzles (205 up, 620 along its facing, 50 either side, facing normalised), alternating; the mortar man 70 up as the game and the side untouched; registers kept',
      [spawn(76, (0.0, 1.0)), spawn(76, (0.0, 1.0)), spawn(76, (0.6, -0.8)), spawn(76, (0.6, -0.8)), spawn(76, (3.0, 4.0)), spawn(12, (0.0, 1.0)), r32(NM['tk_side'])],
      [(0x855EA9, True, (150.0, 255.0, 590.0), 0x1234), (0x855EA9, True, (50.0, 255.0, 590.0), 0x1234),
       (0x855EA9, True, (432.0, 255.0, -556.0), 0x1234), (0x855EA9, True, (512.0, 255.0, -496.0), 0x1234),
       (0x855EA9, True, (512.0, 255.0, 436.0), 0x1234), (0x855EA9, True, (100.0, 120.0, -30.0), 0x1234), 1])
# tk_half: the game's indirect attack (0x55E900, x87 result) stood in by `fld [ATK]; ret`
ATK = B + 0x340000; CODE = B + 0x341000; OUT = B + 0x342000
mu.mem_write(CODE, b'\xd9\x05' + struct.pack('<I', ATK) + b'\xc3')
def _atk(uc, a, sz, u_): uc.reg_write(UC_X86_REG_EIP, CODE)
_ha = mu.hook_add(UC_HOOK_CODE, _atk, begin=0x55E900, end=0x55E900)
CALLER = B + 0x343000
mu.mem_write(CALLER, b'\xb9' + struct.pack('<I', TR) + b'\xe8' + struct.pack('<i', NM['tk_half'] - (CALLER + 10)) + b'\xd9\x1d' + struct.pack('<I', OUT) + b'\x90')
def half(job, atk):
    w32(TR + 0x1890, job); mu.mem_write(ATK, struct.pack('<f', atk)); sp_ = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp_)
    mu.emu_start(CALLER, CALLER + 16, count=200)
    return round(struct.unpack('<f', rd(OUT, 4))[0], 3), mu.reg_read(UC_X86_REG_ESP) == sp_, mu.reg_read(UC_X86_REG_ECX) == TR
check('tk_half: a tank troop\'s (job 72) shell does half the indirect attack, a Mortar troop (13) and others the full value; stack and ecx kept',
      [half(72, 120.0), half(13, 120.0), half(65, 33.0)], [(60.0, True, True), (120.0, True, True), (33.0, True, True)])
mu.hook_del(_ha)
check('exe: the three indirect-attack calls of K2MortarTroop::vfunction50 (ground blast, object hit, direct hit) call tk_half',
      [(rd(va, 1) == b'\xe8' and (va + 5 + struct.unpack('<i', rd(va + 1, 4))[0]) & 0xFFFFFFFF == NM['tk_half']) for va in (0x4FD79C, 0x4FD7F2, 0x4FD819)], [True] * 3)
def pool(job, units):
    w32(TR + 0x1890, job); w32(TR + 0x18F4, units); w32(FRM + 8, TR); w32(FRM + 0x10, 0)
    at, ok = stub('tk_pool', {UC_X86_REG_EBP: FRM}, (0x690635,))
    return at, ok, r32(FRM + 0x10)
check('tk_pool: a tank troop\'s shell pool holds 6 (two shells a shot), other troops unit count + 1 as the game',
      [pool(72, 1), pool(13, 8), pool(13, 1), pool(72, 9)], [(0x690635, True, 6), (0x690635, True, 9), (0x690635, True, 2), (0x690635, True, 10)])
def ctor(oc):
    w32(NM['oa_char'], oc); w32(FRM + 0x10, 0xABCD); sp_ = STK + 0x70000
    at, ok = stub('tk_ctor', {UC_X86_REG_EBP: FRM}, (0x50112C,))
    return at, r32(sp_ - 8), r32(sp_ - 4), r32(NM['oa_char'])
check('tk_ctor: K2MortarUnit gets the remembered character (76) or the game\'s 12, oa_char cleared', [ctor(76), ctor(0)], [(0x50112C, 76, 0xABCD, 0), (0x50112C, 12, 0xABCD, 0)])
# ---- files
A = os.path.join(ROOT, 'assets')
import pack
pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
m = smfw.read(open(os.path.join(A, 'tank/units/C_HU_DT0.SMFX'), 'rb').read())
check('C_HU_DT0.SMFX: two skinned objects - C_HU_DT0 (C_HU_DT0_body / _spec, chassis + 4 wheels + barrels on the catapult bones) and C_HU_DT0_team (C_HU_W1_Team, BoxBone05)',
      [(o['name'], o['flags'], smfw.mat_tex(o['mat'], 0), smfw.mat_tex(o['mat'], 1), o['bones'], len(o['vb']) < 65536, float(o['w']['w'].min())) for o in m['objs']],
      [('C_HU_DT0', 1, 'C_HU_DT0_body.bmp', 'C_HU_DT0_spec.BMP', ['BoxBone05', 'BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04', 'BoxBone06'], True, 1.0),
       ('C_HU_DT0_team', 1, 'C_HU_W1_Team.BMP', '', ['BoxBone05'], True, 1.0)])
check('C_HU_DT0 textures present (1024 body, 512 spec)', [os.path.exists(os.path.join(A, 'tank/units', x)) for x in ('C_HU_DT0_body.dds', 'C_HU_DT0_spec.dds')], [True, True])
og = pk.read('C_CATAPULT.SAF'); ng = open(os.path.join(A, 'tank/units/C_CATAPULT.SAF'), 'rb').read()
fo, bo = saf.read_saf(og); fn_, bn = saf.read_saf(ng)
import numpy as np
check('C_CATAPULT.SAF: the game\'s 10 motions and every bone unchanged, 21 motions (tank 10-20)',
      (fn_[:10] == fo, len(fn_), all(a['name'] == b_['name'] and np.array_equal(a['ib'], b_['ib']) and all(np.array_equal(a['tracks'][k][0], b_['tracks'][k][0]) and np.array_equal(a['tracks'][k][1], b_['tracks'][k][1]) for k in range(10)) for a, b_ in zip(bo, bn))),
      (True, 21, True))
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); from orc_archer_gen import read_k2a
k = read_k2a(open(os.path.join(A, 'tank/units/C_DWARF_TANK.K2A'), 'rb').read())
need = list(range(0x00, 0x0F)) + list(range(0x11, 0x1F)) + list(range(0x22, 0x29))
mots = sorted({struct.unpack_from('<i', e, 4)[0] for vs in k['slots'] if vs for ln, es in vs for e in es if e[3] == 0})
chains = [(s_, struct.unpack_from('<i', e, 4)[0]) for s_, vs in enumerate(k['slots']) if vs for ln, es in vs for e in es if e[3] == 8]
uev27 = [e for ln, es in k['slots'][0x27] for e in es if e[3] == 9]
check('C_DWARF_TANK.K2A: the mortar man\'s slots + melee / deaths / turns, every motion one of the tank\'s (10-20), the fire slot 0x27 has its TWO unit events (a shell per barrel, USER 2026-12-19 11:18), chains only to 0x00 / 0x25, no equipment',
      ([s_ for s_ in need if not k['slots'][s_]], mots[0] >= 10 and mots[-1] <= 20, len(uev27), sorted({c for _, c in chains}), k['eq'], k['snd']), ([], True, 2, [0, 0x25], [], [9, 3]))   # + 3 W_Catapult (death sound, USER 2026-12-19)
uj = open(os.path.join(A, 'tank/units/K2UnitJob.txt'), 'rb').read().decode('latin1').split('\r\n')
hk = open(os.path.join(A, 'highknight/units/K2UnitJob.txt'), 'rb').read().decode('latin1').split('\r\n')
check('K2UnitJob.txt: the High Knights\' rows + 75 = body 8 (catapult) C_DWARF_TANK.K2A, count 76', (uj[0], uj[1:76] == hk[1:76], uj[76]), ('76', True, '75\t8\tC_DWARF_TANK.K2A'))
ti = open(os.path.join(A, 'elf/units/teamInfo.txt'), 'rb').read().decode('latin1').split('\r\n'); g = ti.index('C_HU_W1_Team')
check('teamInfo: C_HU_DT0 in the Battaloon\'s team group (7 meshes)', (ti[g + 1], ti[g + 2:g + 2 + int(ti[g + 1])][-1]), ('7', 'C_HU_DT0'))
check('job icon / job picture / Barracks picture present', [os.path.exists(os.path.join(ROOT, x)) for x in ('jobs/icons/Dwarf_Battle_Tank.png', 'assets/job_illust/IL_job_J_DwarfTank.dds', 'assets/body/UV_BFB_TANK_1_Bdy.dds')], [True, True, True])
# USER 2026-12-19 10:46: the tank's troop sounds = the Catapult's row (move loop hu_SiegeTroopMove), not its base Mortar's footsteps
_sj = lambda j: run(NM['snd_job_c'], (j,))
check('troop sounds: tank (72) -> Catapult 16; Javelineers (68) / a job past the table -> as before', [(_sj(72) & 0xFFFFFFFF), (_sj(68) & 0xFFFFFFFF), (_sj(200) & 0xFFFFFFFF)], [16, 0, 2])   # 68 Javelineers: base 0 (Archer)
# USER 2026-12-19 10:53 (death "both yes"): the catapult's break-up sound, two fires attached to the hull with no lifetime, DEATH_DONE kept
_d = [(struct.unpack_from('<H', e, 0)[0], e[3], struct.unpack_from('<8h', e, 4)) for e in k['slots'][0x1A][0][1]]
check('death 0x1A: sound 144 hu_cp_die at f0; ATTACH_EFFECT (bone 0, no lifetime) + FIRE 35 / REG_FIRE 6; DEATH_DONE f95; 0x1B-0x1E the same',
      ([s[0] for f, op, s in _d if op == 1], [(s[0], s[6]) for f, op, s in _d if op == 0x14], [_d[i + 1][2][0] for i, (f, op, s) in enumerate(_d) if op == 0x14], [f for f, op, s in _d if op == 0x0D],
       all(k['slots'][x] == k['slots'][0x1A] for x in (0x1B, 0x1C, 0x1D, 0x1E))), ([144], [(0, -1), (0, -1)], [35, 6], [95], True))
print('dwarf battle tank: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
