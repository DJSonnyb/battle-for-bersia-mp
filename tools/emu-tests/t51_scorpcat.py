"""t51 - Scorpion Catapult (USER 2026-12-19 20:52 - 2026-12-20 09:18: job 74, soldier character 79 on the mortar man's classes,
K2UnitJob 78 = the Scorpion body + C_SCORPION_CATAPULT.K2A, look 1 C_DU_SC0). The built exe's real code on the game's files:
  sox_fopen: TroopInfo 74 = the Scorpion's row 29 + the approved stats (troop type 9); JobInfo 74 col 3 row 2 (the Scorpion's old
             spot), N Scorpion / S Mammoth, Melee 6 + Teamwork 9 + Taming 6; the orc tree (USER 09:18): Sapper / Scorpion one row up,
             every job on its own square, no line through a job or a free square, links in their direction slots; AbilityByJob
             74 = Shock Wave + Fire at Will; CharInfo 79 = the Scorpion's row 30, model / model3 78, class 12, turn 28 / 50;
  eq.c / mauler.c: nch_case / nch_src 79, nj_map 74 -> look 1, uj_get 78, the Barracks layout (2 scorpions);
  tank.c / mortardiag.c / scorpcat.c: every new exe site jumps to its stub; the nine mortar tests and the model-switch guard take
             79; the blast 450, the boulder pool type 3, the low launch, the boulder's start at the cup, no hit reactions, planting,
             the deploy direction, Shock Wave (the stomp event, the ability order, the turn-then-stomp tick);
  files:     assets/scorpcat/units, teamInfo C_DU_ON_TEAM + C_DU_SC0, job icon / picture / Barracks pictures.
usage: t51_scorpcat.py [SOX_DIR]"""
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

# ---- tables
t = table('TroopInfo.sox'); cnt = struct.unpack_from('<i', t, 4)[0]
rows = [struct.unpack_from('<37i', t, 8 + 148 * i) for i in range(cnt)]
want = list(rows[29]); want[0] = 74
for k, v in {1: 9, 2: 85, 3: 20, 5: 150, 6: 2500, 7: 10000, 8: 1500, 10: 250, 11: 200, 14: 50, 15: 25, 16: 100, 17: 270, 18: 250, 19: 180,
             20: 80, 21: 80, 22: 80, 23: 0, 25: 1400, 26: 0, 27: 2, 28: 1, 29: 70, 13: 2200}.items(): want[k] = v   # 64i: spacing 2200, no jitter
check('TroopInfo: 75 rows, 74 = the Scorpion row with the approved stats (troop type 9 K2MortarTroop, 2 x 1, HP 1400 +70, speed 85, turn 20, sight 2500, range 1500-10000, melee 250, boulder 200, damage taken 50 / 25 / 100 / 270 / 250 / 180 / 80 x3 / 0), the Scorpion\'s skills',
      (cnt, list(rows[74]), rows[74][30:36] == rows[29][30:36]), (75, want, True))
check('TroopInfo: the Scorpion (29) unchanged (1 x 1, type 15)', (rows[29][1], rows[29][27], rows[29][28]), (15, 1, 1))
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[74]
check('JobInfo 74: col 3 row 2, links N Scorpion (29) / S Mammoth (30), Melee 6 + Teamwork 9 + Taming 6, tag, picture',
      (f[1], f[2], f[3:11], f[11:17], tag, pic), (3, 2, (29, -1, -1, -1, 30, -1, -1, -1), (0, 6, 4, 9, 7, 6), '@(J_ScorpCat)', 'IL_job_J_ScorpCat.tga'))
check('JobInfo (USER 09:18): Sapper col 3 row 0 (W Infantry, E Ghoul, SE Dirigible, S Scorpion), Scorpion col 3 row 1 (N Sapper, S Catapult), Mammoth N Catapult, Infantry E Sapper, Ghoul W Sapper',
      [(jr[k][0][1], jr[k][0][2], jr[k][0][3:11]) for k in (28, 29, 30, 23, 33)],
      [(3, 0, (-1, -1, 33, 31, 29, -1, 23, -1)), (3, 1, (28, -1, -1, -1, 74, -1, -1, -1)), (3, 3, (74, -1, -1, -1, -1, -1, -1, -1)),
       (2, 0, (-1, -1, 28, -1, 26, 24, -1, -1)), (4, 0, (-1, -1, -1, -1, -1, -1, 28, -1))])
ORC = list(range(23, 35)) + [51, 52, 53, 54, 59, 60, 66, 74]
pos = {k: (jr[k][0][1], jr[k][0][2]) for k in ORC}
check('orc tree: every job on its own square (the Bone Dragon 34 keeps col 2 row 3)', (len(set(pos.values())), len(ORC), pos[34]), (len(ORC), len(ORC), (2, 3)))
DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
segs = []; dirbad = []
for a in ORC:
    for s_, b in enumerate(jr[a][0][3:11]):
        if b < 0 or b not in pos: continue
        pa, pb = pos[a], pos[b]
        dx, dy = (pb[0] > pa[0]) - (pb[0] < pa[0]), (pb[1] > pa[1]) - (pb[1] < pa[1])
        if (dx, dy) != DIRS[s_]: dirbad.append((a, b, s_))
        segs.append((pa, pb))
check('orc tree: each new / moved link sits in its direction slot (the game\'s own odd ones: Ghoul\'s - now W only; Dirigible NW of a cell 2 rows up)', [x for x in dirbad if x not in ((31, 28, 7), (28, 31, 3))], [])
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q != (x1, y1) and q != (x2, y2)
check('orc tree: no link line runs through another job\'s square', [(sg, k) for sg in segs for k, q in pos.items() if on(sg, q)], [])
check('orc tree: both ends of the Catapult\'s links listed (Scorpion S / Catapult N, Catapult S / Mammoth N)', (74 in jr[29][0][3:11], 29 in jr[74][0][3:11], 30 in jr[74][0][3:11], 74 in jr[30][0][3:11]), (True,) * 4)
ab = table('AbilityByJob.sox'); an = struct.unpack_from('<i', ab, 4)[0]; ar = {r_[0]: r_ for r_ in (struct.unpack_from('<6i', ab, 8 + 24 * i_) for i_ in range(an))}
check('AbilityByJob 74: Shock Wave (15) + Fire at Will (10); the Scorpion (29) keeps its row', (ar[74][1:], 15 in ar[29][1:]), ((15, 10, -1, -1, -1), True))
orig = open(os.path.join(SOX, 'CharInfo.sox'), 'rb').read(); c = table('CharInfo.sox')
cr = lambda d, i: list(struct.unpack_from('<35i', d, 8 + 140 * i))
w79 = cr(orig, 30); w79[0:4] = [79, 78, -1, 78]; w79[24] = 28; w79[16] = 50
check('CharInfo 79: the Scorpion\'s row 30 with model / model3 K2UnitJob 78, angle_div 28, turn speed 50', cr(c, 79), w79)
# ---- eq.c / mauler.c
check('nch_case / nch_src 79: the mortar man\'s class (12), the Scorpion\'s pictures (30)', (run(NM['nch_case'], (79,)), run(NM['nch_src'], (79,))), (12, 30))
check('nj_map: job 74 -> look 1 whatever it carries; the Scorpion (29) unchanged', ([run(NM['nj_map'], (74, l_)) for l_ in (0, 1, 3)], run(NM['nj_map'], (29, 0))), ([1, 1, 1], 0))
rd = lambda va, k: bytes(mu.mem_read(va, k))
def jmp_to(va): return (va + 5 + struct.unpack('<i', rd(va + 1, 4))[0]) & 0xFFFFFFFF if rd(va, 1) == b'\xe9' else None
SITES = [(0x5605CA, 'sc_ab1', 1), (0x5606EA, 'sc_ab2', 1), (0x55FC40, 'sc_upd', 1)]
check('exe: the 3 new sites (UseAbility\'s two troop-ability calls, the troop update) jump to their stubs + NOP', [(hex(va), jmp_to(va) == NM[s_], rd(va + 5, k) == b'\x90' * k) for va, s_, k in SITES],
      [(hex(va), True, True) for va, s_, k in SITES])
U = B + 0x300000; U2 = B + 0x302000; FRM = B + 0x310000; TR = B + 0x320000; VW = B + 0x330000
def stub(fn, regs, stop_at, start=None):
    sp_ = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp_)
    for r_, v_ in regs.items(): mu.reg_write(r_, v_)
    hit = {}
    def h(uc, a, sz, u_): hit['at'] = a; uc.emu_stop()
    hs = [mu.hook_add(UC_HOOK_CODE, h, begin=x, end=x) for x in stop_at]
    mu.emu_start(start or NM[fn], 0, count=20000)
    for x in hs: mu.hook_del(x)
    return hit.get('at'), mu.reg_read(UC_X86_REG_ESP) == sp_
check('tk_c1-9: drawn as 79 -> the "mortar man" branch',
      [(w32(U + 0x18, 79), stub(fn, {reg: U}, (eq_, ne_)))[1] for fn, reg, eq_, ne_ in [('tk_c1', UC_X86_REG_EDX, 0x5012FB, 0x501340), ('tk_c5', UC_X86_REG_EAX, 0x501518, 0x5015BC), ('tk_c9', UC_X86_REG_EDX, 0x5019B7, 0x5019A7)]],
      [(0x5012FB, True), (0x501518, True), (0x5019B7, True)])
check('tk_c1-9 (64i): drawn as the melee set 80 -> NOT the "mortar man" branch (the crew fights)',
      [(w32(U + 0x18, 80), stub(fn, {reg: U}, (eq_, ne_)))[1] for fn, reg, eq_, ne_ in [('tk_c1', UC_X86_REG_EDX, 0x5012FB, 0x501340), ('tk_c5', UC_X86_REG_EAX, 0x501518, 0x5015BC), ('tk_c9', UC_X86_REG_EDX, 0x5019B7, 0x5019A7)]],
      [(0x501340, True), (0x5015BC, True), (0x5019A7, True)])
import importlib.util as _iu
_spec = _iu.spec_from_file_location('oag', os.path.join(HERE, '../../scripts/tools/orc_archer_gen.py'))
try:
    sys.path.insert(0, os.path.join(HERE, '../../scripts/tools')); sys.path.insert(0, os.path.join(HERE, '../looks'))
    from orc_archer_gen import read_k2a as _rk
    _k = _rk(open(os.path.join(HERE, '../../assets/scorpcat/units/C_SCORPION_CATAPULT.K2A'), 'rb').read())
    _ev = [(struct.unpack_from('<H', e, 0)[0], e[3]) for e in _k['slots'][0x23][0][1]]
    check('K2A (64i): the weapon switch 0x23 applies the model switch (opcode 0x10) as the mortar man\'s does; 0x0B-0x0E (claws / sting) present',
          ((6, 0x10) in _ev, all(_k['slots'][a] for a in (0x0B, 0x0C, 0x0D, 0x0E))), (True, True))
except ImportError as _e:
    check('K2A reader available', str(_e), '')
def sw(own, cur, req):
    w32(U + 0x14, own); w32(U + 0x18, cur); w32(FRM - 4, U); w32(FRM + 8, req)
    at, ok = stub('tk_sw', {UC_X86_REG_EBP: FRM}, (0x586102,))
    return at, ok, bool(mu.reg_read(UC_X86_REG_EFLAGS) & 0x40)
def swr(own, cur, req):   # 64i: the request after tk_sw ([ebp+8])
    sw(own, cur, req); return r32(FRM + 8)
check('tk_sw (64i): the Scorpion Catapult (79) asked for the sword (2) -> its melee set 80, asked for the mortar man (12) -> 79; from 80 the same; the mortar man as the game',
      [swr(79, 79, 2), swr(79, 79, 12), swr(79, 80, 12), swr(79, 80, 2), sw(12, 12, 2)[2], sw(79, 80, 2)[2], sw(79, 79, 12)[2]], [80, 79, 79, 80, False, True, True])
def blast(job):
    w32(TR + 0x1890, job); w32(FRM - 4, TR); sp_ = STK + 0x70000
    at, ok = stub('tk_blast', {UC_X86_REG_EBP: FRM}, (0x4FD7C6,))
    return at, ok, round(struct.unpack('<f', rd(sp_, 4))[0], 3)
check('tk_blast: Scorpion Catapult troop (74) 450, the tank 420, the Mortar 250', [blast(74), blast(72), blast(13)], [(0x4FD7C6, True, 450.0), (0x4FD7C6, True, 420.0), (0x4FD7C6, True, 250.0)])
def ang(ch):
    w32(U + 0x14, ch); w32(VW + 0x10, U); w32(FRM - 0x20, VW)
    at, ok = stub('tk_angle', {UC_X86_REG_EBP: FRM}, (0x855EE8, 0x855F11))
    return at, ok, round(struct.unpack('<f', rd(FRM - 0x28, 4))[0], 4)
check('tk_angle: the Scorpion Catapult 0.34 rad then the game\'s random part (9 - 19 deg: under the tail), the tank 0.24, the mortar man 45 deg', [ang(79), ang(76), ang(12)],
      [(0x855EE8, True, 0.34), (0x855F11, True, 0.24), (0x855EE8, True, 0.7854)])
def spawn(ch, d):
    w32(U + 0x14, ch); mu.mem_write(U + 0x54, struct.pack('<2f', *d)); w32(VW + 0x10, U); w32(FRM - 0x20, VW)
    mu.mem_write(FRM - 0x10, struct.pack('<3f', 100.0, 50.0, -30.0))
    at, ok = stub('tk_spawn', {UC_X86_REG_EBP: FRM, UC_X86_REG_EBX: 0x1234}, (0x855EA9,))
    return at, ok, tuple(round(x, 1) for x in struct.unpack('<3f', rd(FRM - 0x10, 12))), mu.reg_read(UC_X86_REG_EBX)
check('tk_spawn: the boulder starts in the cup - 373 up, 84 behind the centre along the facing (normalised); the mortar man 70 up',
      [spawn(79, (0.0, 1.0)), spawn(79, (3.0, 4.0)), spawn(12, (0.0, 1.0))],
      [(0x855EA9, True, (100.0, 423.0, -114.0), 0x1234), (0x855EA9, True, (49.6, 423.0, -97.2), 0x1234), (0x855EA9, True, (100.0, 120.0, -30.0), 0x1234)])
def bomb(job):
    w32(TR + 0x1890, job); w32(U + 8, TR); w32(FRM - 4, U); sp_ = STK + 0x70000
    at, ok = stub('tk_bomb', {UC_X86_REG_EBP: FRM}, (0x863F88,))
    return at, mu.reg_read(UC_X86_REG_ESP) == sp_ - 8, r32(sp_ - 8), r32(sp_ - 4)
check('tk_bomb: projectile pool type 3 (K2CatapultProjectile) for job 74, 5 for the tank, 2 for the Mortar', [bomb(74), bomb(72), bomb(13)],
      [(0x863F88, True, 3, 0), (0x863F88, True, 5, 0), (0x863F88, True, 2, 0)])
RA_ = B + 0x366000
def react(ch):
    w32(U + 0x14, ch); sp_ = STK + 0x70000; w32(sp_, RA_)
    at, ok = stub('tk_react', {UC_X86_REG_ECX: U, UC_X86_REG_EAX: 0x111}, (RA_, 0x585A26))
    return at, mu.reg_read(UC_X86_REG_EAX) & 0xFF
check('tk_react: the Scorpion Catapult has no hit reactions (answers 0), others go on to the game\'s', [react(79), react(12)[0]], [(RA_, 0), 0x585A26])
def ddir(job):
    w32(TR + 0x1890, job); w32(FRM - 4, TR); mu.mem_write(FRM - 0x20, struct.pack('<2f', 0.6, 0.8)); mu.mem_write(TR + 0x1AB8, struct.pack('<2f', 9, 9))
    at, ok = stub('md_dir', {UC_X86_REG_EBP: FRM}, (0x4FDFFD,))
    return at, ok, tuple(round(x, 2) for x in struct.unpack('<2f', rd(TR + 0x1AB8, 8))), mu.reg_read(UC_X86_REG_EAX) == TR + 0x1AB8
check('md_dir: a job 74 troop sets up facing its target (the throw goes straight ahead); the Mortar keeps the game\'s', [ddir(74), ddir(13)[2]], [(0x4FDFFD, True, (0.6, 0.8), True), (9.0, 9.0)])
# md_vmsg: planting 0x48 forwarded to the unit for 79 (the view's ground mortar skipped)
fwd = []
def _f(uc, a, sz, u_):
    s_ = uc.reg_read(UC_X86_REG_ESP); fwd.append((r32(s_ + 4), r32(s_ + 8), r32(s_ + 12))); uc.reg_write(UC_X86_REG_ESP, s_ + 4 + 24); uc.reg_write(UC_X86_REG_EIP, r32(s_))
_hf = mu.hook_add(UC_HOOK_CODE, _f, begin=0x48D160, end=0x48D160)
_md = r32(NM['md_n']); w32(NM['md_n'], 10000)
def vmsg(ch, msg):
    fwd.clear(); w32(U + 0x14, ch); w32(VW + 0x10, U); w32(FRM - 0x20, VW); w32(FRM - 0x24, msg); w32(FRM + 8, 0x77)
    at, ok = stub('md_vmsg', {UC_X86_REG_EBP: FRM}, (0x855F80, 0x855DDC, 0x855CE3))
    return at, list(fwd)
check('md_vmsg: the Scorpion Catapult\'s planting (0x48) / freeing (0x47) go straight to the unit; the mortar man\'s to the view\'s own handling',
      [vmsg(79, 0x48), vmsg(79, 0x47), vmsg(12, 0x48)], [(0x855F80, [(U, 0x77, 0x48)]), (0x855F80, [(U, 0x77, 0x47)]), (0x855CE3, [])])
mu.hook_del(_hf)
# md_shot: 0x4B from the K2A - p0 0 (the stomp) -> Shock Wave via the ability factory, p0 1 consumed, p0 -1 (the throw) -> the shot
made = []
def _fac(uc, a, sz, u_):
    s_ = uc.reg_read(UC_X86_REG_ESP); rq = r32(s_ + 4); made.append((uc.reg_read(UC_X86_REG_ECX), [r32(rq + 4 * i) for i in range(10)]))
    uc.reg_write(UC_X86_REG_ESP, s_ + 8); uc.reg_write(UC_X86_REG_EIP, r32(s_)); uc.reg_write(UC_X86_REG_EAX, 0x999)
_hfa = mu.hook_add(UC_HOOK_CODE, _fac, begin=0x48BC70, end=0x48BC70)
w32(0xA61ED4, 0xFAC0)
def shot(ch, p0):
    made.clear(); w32(U + 0x14, ch); w32(U + 0x30, TR); w32(VW + 0x10, U); w32(FRM - 0x20, VW); w32(FRM + 0x10, p0 & 0xFFFFFFFF)
    at, ok = stub('md_shot', {UC_X86_REG_EBP: FRM}, (0x855E58, 0x855F5D))
    return at, ok, list(made), mu.reg_read(UC_X86_REG_ECX) == U if at == 0x855E58 else None
check('md_shot: the Scorpion Catapult\'s stomp event (p0 0) creates Shock Wave {15, troop, unit, 0..} as the Scorpion unit does and returns; its end (1) is consumed; the throw (-1) and the mortar man go on to the shot with ecx = the unit',
      [shot(79, 0), shot(79, 1), shot(79, -1), shot(12, 0)],
      [(0x855F5D, True, [(0xFAC0, [15, TR, U, 0, 0, 0, 0, 0, 0, 0])], None), (0x855F5D, True, [], None), (0x855E58, True, [], True), (0x855E58, True, [], True)])
mu.hook_del(_hfa); w32(NM['md_n'], _md)
# sc_ab1 / sc_ab2: UseAbility's call of the troop's +0x9C -> sc_use for ability 15 on a job 74 troop
VT = B + 0x360000; w32(VT + 0x9C, 0x564700); REQ = B + 0x361000
def ab(site, job, aid):
    w32(TR + 0x1890, job); w32(TR, VT); w32(REQ, aid); w32(FRM + 8, REQ); w32(FRM - 4, TR)
    regs = {UC_X86_REG_EBP: FRM, UC_X86_REG_ECX: TR, UC_X86_REG_EDX: VT} if site == 1 else {UC_X86_REG_EBP: FRM, UC_X86_REG_EDX: TR, UC_X86_REG_EAX: VT}
    at, ok = stub('sc_ab%d' % site, regs, (0x5605D0, 0x5606F0))
    return at, ok, (mu.reg_read(UC_X86_REG_EAX) if site == 1 else mu.reg_read(UC_X86_REG_ECX)) == NM['sc_use'], mu.reg_read(UC_X86_REG_EDX if site == 1 else UC_X86_REG_EAX) == VT
check('sc_ab1 / sc_ab2: Shock Wave (15) on a job 74 troop -> sc_use; another ability, or 15 on the Scorpion (29) -> the class\'s own (registers kept)',
      [ab(1, 74, 15), ab(1, 74, 10), ab(1, 29, 15), ab(2, 74, 15), ab(2, 13, 15)],
      [(0x5605D0, True, True, True), (0x5605D0, True, False, True), (0x5605D0, True, False, True), (0x5606F0, True, True, True), (0x5606F0, True, False, True)])
# sc_use + scc_tick: units of the troop (0x488C00 stood in), their vfns +0x48 face / +0x58 stomp / +0x64 stop logged
calls = []; UVT = B + 0x362000; FN = B + 0x363000
mu.mem_write(FN, b'\xc3' * 0x100)
for k_, off_ in enumerate((0x48, 0x58, 0x64)): w32(UVT + off_, FN + 0x10 * k_)
def _uv(uc, a, sz, u_):
    s_ = uc.reg_read(UC_X86_REG_ESP); k_ = (a - FN) // 0x10; e_ = uc.reg_read(UC_X86_REG_ECX)
    if k_ == 0: dp = r32(s_ + 4); calls.append(('face', e_, round(struct.unpack('<f', rd(dp, 4))[0], 2), round(struct.unpack('<f', rd(dp + 4, 4))[0], 2))); pop = 8
    else: calls.append(('stomp' if k_ == 1 else 'stop', e_, r32(s_ + 4))); pop = 4
    uc.reg_write(UC_X86_REG_ESP, s_ + 4 + pop); uc.reg_write(UC_X86_REG_EIP, r32(s_)); uc.reg_write(UC_X86_REG_EAX, 1)
_hu = [mu.hook_add(UC_HOOK_CODE, _uv, begin=FN + 0x10 * k_, end=FN + 0x10 * k_) for k_ in range(3)]
UNITS = {0: U, 1: U2}
def _gu(uc, a, sz, u_):
    s_ = uc.reg_read(UC_X86_REG_ESP); uc.reg_write(UC_X86_REG_EAX, UNITS.get(r32(s_ + 4), 0)); uc.reg_write(UC_X86_REG_ESP, s_ + 8); uc.reg_write(UC_X86_REG_EIP, r32(s_))
_hg = mu.hook_add(UC_HOOK_CODE, _gu, begin=0x488C00, end=0x488C00)
for u_, x_, z_ in ((U, 0.0, 0.0), (U2, 300.0, 0.0)):
    w32(u_, UVT); w32(u_ + 0x10, 1); mu.mem_write(u_ + 0x44, struct.pack('<2f', x_, z_)); mu.mem_write(u_ + 0x54, struct.pack('<2f', 1.0, 0.0))
w32(TR + 0x1890, 74); w32(TR + 0x18F4, 2); mu.mem_write(REQ + 0x18, struct.pack('<2f', 0.0, 1000.0)); w32(REQ, 15)
calls.clear(); r_ = run(NM['sc_use'], (REQ,)) if False else None
# thiscall: ecx = troop, the request on the stack, ret 4
CALL = B + 0x364000; mu.mem_write(CALL, b'\x68' + struct.pack('<I', REQ) + b'\xb9' + struct.pack('<I', TR) + b'\xe8' + struct.pack('<i', NM['sc_use'] - (CALL + 15)) + b'\x90')
def use():
    sp_ = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp_); mu.emu_start(CALL, CALL + 15, count=20000)
    return mu.reg_read(UC_X86_REG_EAX), mu.reg_read(UC_X86_REG_ESP) == sp_
calls.clear(); res_use = use()
check('sc_use: each scorpion stops and turns to the target (direction from its own position, normalised); no stomp yet; returns -1, pops the request',
      (res_use, calls), ((0xFFFFFFFF, True), [('stop', U, 0), ('face', U, 0.0, 1.0), ('stop', U2, 0), ('face', U2, -0.29, 0.96)]))
def tick(job=74):
    w32(TR + 0x1890, job); calls.clear(); sp_ = STK + 0x70000
    at, ok = stub('sc_upd', {UC_X86_REG_ECX: TR}, (0x55FC46,))
    ok = mu.reg_read(UC_X86_REG_ESP) == sp_ - 0x34 and mu.reg_read(UC_X86_REG_EBP) == sp_ - 4   # the game's prologue done: push ebp; mov ebp,esp; sub esp,0x30
    return at, ok, mu.reg_read(UC_X86_REG_ECX) == TR, list(calls)
t1 = tick()
mu.mem_write(U + 0x54, struct.pack('<2f', 0.0, 2.0))   # the first scorpion now faces the target
t2 = tick(); t3 = tick()
check('sc_upd / scc_tick: nothing while they still turn; a scorpion facing its target stomps (vfn +0x58(0) -> action 0x10) once; the game\'s update goes on (registers kept)',
      [t1, t2, t3], [(0x55FC46, True, True, []), (0x55FC46, True, True, [('stomp', U, 0)]), (0x55FC46, True, True, [])])
ts = [tick() for _ in range(50)]
check('scc_tick: one that never lines up stomps after the wait (45 updates), once; other troops untouched', ([x[3] for x in ts if x[3]], tick(13)[3]), ([[('stomp', U2, 0)]], []))
calls.clear(); w32(U2 + 0x10, 0xA); use(); n_face = len([c_ for c_ in calls if c_[0] == 'face'])
check('sc_use: a dead scorpion (state 0xA) is left alone', n_face, 1)
for h_ in _hu + [_hg]: mu.hook_del(h_)
# ---- the Barracks layout: two scorpions
def lay(ty):
    w32(FRM + 8, ty); w32(FRM + 0xC, OUT_); at, ok = stub('bfb_lay', {UC_X86_REG_EBP: FRM}, (0x714096, 0x713F1F))
    return at, r32(OUT_), mu.reg_read(UC_X86_REG_EAX)
OUT_ = B + 0x365000; w32(OUT_, 0)
r79 = lay(79)
check('bfb_lay: soldier type 79 -> a 2-scorpion layout of its own ((440, 244) 90 / 96 and (564, 290) 100 / 100)',
      (r79[0], r79[1], r79[2] == NM['bfb_sc2'], [round(x, 1) if isinstance(x, float) else x for x in (struct.unpack_from('<ffii', rd(NM['bfb_sc2'], 16)) + struct.unpack_from('<ffii', rd(NM['bfb_sc2'] + 16, 16)))]),
      (0x714096, 2, True, [440.0, 244.0, 90, 96, 564.0, 290.0, 100, 100]))
# ---- files
A = os.path.join(ROOT, 'assets')
fs = sorted(os.listdir(os.path.join(A, 'scorpcat/units')))
check('assets/scorpcat/units: the catapult look + textures, the Scorpion\'s new body + textures, the SAF, the K2A, K2UnitJob.txt',
      fs, ['C_DU_SC0.SMFX', 'C_DU_SC0_Body.dds', 'C_DU_SC0_Skull.dds', 'C_DU_SC0_Spec.dds', 'C_DU_SC0_Winch.dds', 'C_DU_SP.SMFX', 'C_DU_SP_Body.dds', 'C_DU_SP_Spec.dds',
           'C_SCORPION.SAF', 'C_SCORPION_CATAPULT.K2A', 'K2UnitJob.txt'])
tot = sum(os.path.getsize(os.path.join(A, 'scorpcat/units', x)) for x in fs if x.startswith('C_DU_SC0'))
check('the Scorpion Catapult model (mesh + textures) under 20 MB (Keaton\'s guide)', tot < 20 * 2 ** 20, True)
m = smfw.read(open(os.path.join(A, 'scorpcat/units/C_DU_SC0.SMFX'), 'rb').read())
check('C_DU_SC0.SMFX: 7 objects (body, wood, winch, team cloth, skulls, the winch orc in two)', [o['name'] for o in m['objs']],
      ['C_DU_SC0_Body', 'C_DU_SC0_Wood', 'C_DU_SC0_Winch', 'C_DU_SC0_Team', 'C_DU_SC0_Skull', 'C_DU_SC0_Orc5', 'C_DU_SC0_Orc6'])
uj = open(os.path.join(A, 'scorpcat/units/K2UnitJob.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').split('\n')
r78 = [l for l in uj[1:] if l.split('\t')[0] == '78']
check('K2UnitJob.txt: the Cannoneers\' rows + 78 = body 9 + C_SCORPION_CATAPULT.K2A', (len(r78), r78[0].split('\t')[1:3] if r78 else None), (1, ['9', 'C_SCORPION_CATAPULT.K2A']))
import pack
pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
fo, bo = saf.read_saf(pk.read('C_SCORPION.SAF')); fn_, bn = saf.read_saf(open(os.path.join(A, 'scorpcat/units/C_SCORPION.SAF'), 'rb').read())
check('C_SCORPION.SAF: the game\'s bones first in the same order, then SC_ARM / SC_DRUM / the orc\'s; 14 motions (the game\'s 9 + aim, throw, load, set up, pack)',
      ([b['name'] for b in bn[:len(bo)]] == [b['name'] for b in bo], [b['name'] for b in bn[len(bo):len(bo) + 2]], len(bn[0]['tracks']) if 'tracks' in bn[0] else None),
      (True, ['SC_ARM', 'SC_DRUM'], 14))
ti = open(os.path.join(A, 'elf/units/teamInfo.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').split('\n')
i_ = ti.index('C_DU_ON_TEAM'); grp = ti[i_ + 2:i_ + 2 + int(ti[i_ + 1])]
check('teamInfo: C_DU_ON_TEAM lists 19 models, the last C_DU_SC0 (the banners / shields take the team colour)', (int(ti[i_ + 1]), len(grp), grp[-1], ti[i_ + 2 + int(ti[i_ + 1])]), (19, 19, 'C_DU_SC0', ''))
check('pictures: job icon, job picture, Barracks pictures (looks 0 / 1)', [os.path.exists(os.path.join(ROOT, x)) for x in ('jobs/icons/Scorpion_Catapult.png', 'assets/job_illust/IL_job_J_ScorpCat.dds',
      'assets/body/UV_BFB_SCORPCAT_0_Bdy.dds', 'assets/body/UV_BFB_SCORPCAT_1_Bdy.dds')], [True] * 4)
inst = open(os.path.join(ROOT, 'scripts/exe_patcher.py')).read()
check('installer: assets/scorpcat/units installed; the Cannoneers\' K2UnitJob.txt no longer (the Scorpion Catapult\'s has their rows)',
      ("listdir(ROOT + 'assets/scorpcat/units')" in inst, "if _f == 'K2UnitJob.txt': continue   # USER 2026-12-20: the installed one is assets/scorpcat/units'" in inst), (True, True))
print('scorpion catapult: %d checks, %d problems' % (n, bad))
