"""t49 - Dwarven Cannoneers (USER 2026-12-19 13:57 - 14:31: job 73, characters 77 (cannon set) / 78 (axe set) on the mortar man's
classes, K2UnitJob 76 / 77 = the dwarf body + C_DWARF_CANNONEER(_AXE).K2A, scripts/tools/cannoneer, net/cannoneer.c + tank.c hooks).
The built exe's real code on the game's files:
  sox_fopen: TroopInfo 73 = Mortar (13) + the Cannoneers' values (8 soldiers, range 800-3000, indirect 62 = 2 x a mortar shell, weak
             to melee); JobInfo 73 col 6 row 3, Melee 8 + Gunpowder 10 + Teamwork 6, tag, picture; the human tree still has one job per
             square and no link line through a job or across another;
  eq.c:      nch_case / nch_src 77 / 78, nj_map 73 keeps the look, snd_job 73 -> the Dwarves' (4); make_kuf voicetab 73 -> "DW";
  hooks:     the nine "drawn as the mortar man" tests pass 77 (not 78); tk_sw: a Cannoneer asked for the sword soldier 2 -> 78, for the
             mortar man 12 -> 77; launch angle 0.20 rad; shell start 85 up / 30 ahead; cn_spd: SET_SPEED 7300 -> 100 + 2 % per
             Teamwork level above 1 (max 200), other values untouched; uj_get rows 76 / 77 have entries of their own;
  files:     assets/cannoneer/units (SAF: the 52 motions before byte for byte + 5; K2A slots / events; back cannon 381; K2UnitJob /
             WeaponList rows), installer order, job icon / picture.
usage: t49_cannoneers.py [SOX_DIR]"""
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
want = list(rows[13]); want[0] = 73
for k, v in {2: 105, 6: 3000, 7: 3000, 8: 800, 10: 15, 11: 62, 14: 125, 15: 90, 20: 130, 25: 450, 27: 4, 28: 2, 29: 22,
             30: 0, 31: 4, 32: 6, 33: 7, 34: 4, 35: 3}.items(): want[k] = v
check('TroopInfo: 75 rows, 73 = the Mortar row with the Cannoneers\' values (troop type 9, 4 x 2, range 800-3000, indirect 62 = 2 x 31, melee taken 125, skills Melee .4 / Gunpowder .7 / Teamwork .3)',
      (cnt, list(rows[73]), rows[73][1]), (75, want, 9))   # + Scorpion Catapult 74 (t51)
check('TroopInfo: the Mortar (13) and the tank (72) unchanged by it', (rows[13][27], rows[13][28], rows[13][11], rows[72][25]), (8, 2, 31, 10000))
check('balance: troop damage per volley = the Mortar\'s (8 x 62 = 16 x 31)', 8 * rows[73][11], rows[13][27] * rows[13][28] * rows[13][11])
# ---- JobInfo
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[73]
check('JobInfo 73: col 6 row 3 (under the Javelineers), no links, Melee 8 + Gunpowder 10 + Teamwork 6, tag, picture', (cnt, f[1], f[2], f[3:11], f[11:17], tag, pic),
      (75, 6, 3, (-1,) * 8, (0, 8, 6, 10, 4, 6), '@(J_DwarfCannon)', 'IL_job_J_DwarfCannon.tga'))   # 75 rows: + Scorpion Catapult 74 (t51)
HUMAN = [k for k in range(18) if k != 15] + [43, 44, 45, 46, 56, 57, 65, 67, 68, 70, 71, 72, 73]
pos = {k: (jr[k][0][1], jr[k][0][2]) for k in HUMAN}
check('human tree: every job on its own square (with the Cannoneers)', len(set(pos.values())), len(HUMAN))
segs = []
for a in HUMAN:
    for s_, b in enumerate(jr[a][0][3:11]):
        if b < 0 or b not in pos or (a, b) == (8, 12): continue
        pa, pb = pos[a], pos[b]
        if (a, b) == (12, 8): segs += [(pa, (pa[0] - 1, pa[1])), ((pa[0] - 1, pa[1]), pb)]
        else: segs.append((pa, pb))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q != (x1, y1) and q != (x2, y2)
def near(seg, q):   # a line passing within half a square of the job (e.g. H.Cavalry - B.Wing past col 4 row 3)
    (x1, y1), (x2, y2) = seg; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    t_ = max(0, min(1, ((q[0] - x1) * dx + (q[1] - y1) * dy) / L)); px, py = x1 + t_ * dx, y1 + t_ * dy
    return (px - q[0]) ** 2 + (py - q[1]) ** 2 < 0.25 and q not in ((x1, y1), (x2, y2))
check('human tree: no link line runs through or close past the Cannoneers\' square', [sg for sg in segs if on(sg, pos[73]) or near(sg, pos[73])], [])
# ---- eq.c / make_kuf
check('nch_case / nch_src: 77 / 78 -> the mortar man\'s class (12), the Dwarf soldier\'s pictures (53)', [(run(NM['nch_case'], (c_,)), run(NM['nch_src'], (c_,))) for c_ in (77, 78)], [(12, 53), (12, 53)])
check('nj_map: job 73 keeps the troop\'s look (the Dwarves\' looks)', [run(NM['nj_map'], (73, l_)) for l_ in (0, 2, 3, 6)], [0, 2, 3, 6])
check('snd_job: job 73 -> the Dwarves\' troop sounds (row 4); the tank still 16, the Dwarves (56) 4', [run(NM['snd_job_c'], (j_,)) for j_ in (73, 72, 56)], [4, 16, 4])
mk = open(os.path.join(ROOT, 'scripts/make_kuf.py')).read(); jg = open(os.path.join(ROOT, 'scripts/jobs_gen.py')).read()
check('voices: make_kuf voicetab gives jobs 56 and 73 Iddy\'s "DW" banks; kuf.bin job base tables now in net (njob_base / njob_tbase = jobs 56-73)',
      ("' dd vt_dw' if _j['id'] in (56, 73)" in mk, "jbase: dd" in mk, [r32(NM['njob_base'] + 4 * k) for k in (0, 16, 17)], [r32(NM['njob_tbase'] + 4 * k) for k in (10, 17)]),
      (True, False, [4, 13, 13], [0, 13]))
# ---- exe patches / hooks
rd = lambda va, k: bytes(mu.mem_read(va, k))
def jmp_to(va): return (va + 5 + struct.unpack('<i', rd(va + 1, 4))[0]) & 0xFFFFFFFF if rd(va, 1) == b'\xe9' else None
check('exe: 0x82AC89 (SET_SPEED decode) jumps to cn_spd, 9 NOPs after', (jmp_to(0x82AC89) == NM['cn_spd'], rd(0x82AC8E, 9)), (True, b'\x90' * 9))
U = B + 0x300000; FRM = B + 0x310000
def stub(fn, regs, stop_at):
    sp_ = STK + 0x70000; mu.reg_write(UC_X86_REG_ESP, sp_)
    for r_, v_ in regs.items(): mu.reg_write(r_, v_)
    hit = {}
    def h(uc, a, sz, u_): hit['at'] = a; uc.emu_stop()
    hs = [mu.hook_add(UC_HOOK_CODE, h, begin=x, end=x) for x in stop_at]
    mu.emu_start(NM[fn], 0, count=400000)   # uj_get's first call builds the extra entries (the game's constructor x 6)
    for x in hs: mu.hook_del(x)
    return hit.get('at'), mu.reg_read(UC_X86_REG_ESP) == sp_
CMPS = [('tk_c1', UC_X86_REG_EDX, 0x5012FB, 0x501340), ('tk_c2', UC_X86_REG_EAX, 0x501362, 0x501380), ('tk_c3', UC_X86_REG_EAX, 0x5013A2, 0x5013C0),
        ('tk_c4', UC_X86_REG_ECX, 0x5013F2, 0x501427), ('tk_c5', UC_X86_REG_EAX, 0x501518, 0x5015BC), ('tk_c6', UC_X86_REG_EAX, 0x50163C, 0x501645),
        ('tk_c7', UC_X86_REG_EDX, 0x5016C5, 0x50173B), ('tk_c8', UC_X86_REG_EAX, 0x501839, 0x501826), ('tk_c9', UC_X86_REG_EDX, 0x5019B7, 0x5019A7)]
res = []; wnt = []
for fn, reg, eq_, ne_ in CMPS:
    for ch, w_ in ((77, eq_), (78, ne_), (12, eq_), (76, eq_), (2, ne_)):
        w32(U + 0x18, ch); res.append(stub(fn, {reg: U}, (eq_, ne_))); wnt.append((w_, True))
check('tk_c1-9: drawn as the cannon set 77 -> the "mortar man" branch, the axe set 78 -> the other one (as the sword soldier); 12 / 76 / 2 as before', res, wnt)
def sw(own, cur, req):
    w32(U + 0x14, own); w32(U + 0x18, cur); w32(FRM - 4, U); w32(FRM + 8, req)
    at, ok = stub('tk_sw', {UC_X86_REG_EBP: FRM}, (0x586102,))
    return at, ok, bool(mu.reg_read(UC_X86_REG_EFLAGS) & 0x40), r32(FRM + 8), mu.reg_read(UC_X86_REG_ECX)
check('tk_sw: a Cannoneer (77) asked for the sword soldier 2 -> its axe set 78 (request rewritten, not equal = switch), asked for the mortar man 12 while drawn as 78 -> 77 (switch back), asked for 12 while 77 -> equal, asked for 2 while already 78 -> equal; the mortar man / tank as before',
      [sw(77, 77, 2), sw(77, 78, 12), sw(77, 77, 12), sw(77, 78, 2), sw(12, 12, 2), sw(76, 76, 2)],
      [(0x586102, True, False, 78, 78), (0x586102, True, False, 77, 77), (0x586102, True, True, 77, 77), (0x586102, True, True, 78, 78),
       (0x586102, True, False, 2, 2), (0x586102, True, True, 2, 76)])
VW = B + 0x330000
def angle(ch):
    w32(U + 0x14, ch); w32(VW + 0x10, U); w32(FRM - 0x20, VW)
    at, ok = stub('tk_angle', {UC_X86_REG_EBP: FRM}, (0x855EE8, 0x855F11))   # Test 64f: the tank skips the random part (0x855F11)
    return at, ok, round(struct.unpack('<f', rd(FRM - 0x28, 4))[0], 3)
check('tk_angle: Cannoneer (77) 0.20 rad, the tank 0.24, the mortar man the game\'s 45 degrees', [angle(77), angle(76), angle(12)],
      [(0x855EE8, True, 0.2), (0x855F11, True, 0.24), (0x855EE8, True, round(struct.unpack('<f', rd(0x989194, 4))[0], 3))])
def spawn(ch, d):
    w32(U + 0x14, ch); mu.mem_write(U + 0x54, struct.pack('<2f', *d)); w32(VW + 0x10, U); w32(FRM - 0x20, VW)
    mu.mem_write(FRM - 0x10, struct.pack('<3f', 100.0, 50.0, -30.0))
    at, ok = stub('tk_spawn', {UC_X86_REG_EBP: FRM, UC_X86_REG_EBX: 0x1234}, (0x855EA9,))
    return at, ok, tuple(round(x, 1) for x in struct.unpack('<3f', rd(FRM - 0x10, 12))), mu.reg_read(UC_X86_REG_EBX)
w32(NM['tk_side'], 0)
check('tk_spawn: a Cannoneer\'s shell starts 85 up and 30 along its facing (normalised), the tank\'s side toggle untouched; the mortar man 70 up',
      [spawn(77, (0.0, 1.0)), spawn(77, (3.0, -4.0)), r32(NM['tk_side']), spawn(12, (0.0, 1.0))],
      [(0x855EA9, True, (100.0, 135.0, 0.0), 0x1234), (0x855EA9, True, (118.0, 135.0, -54.0), 0x1234), 0, (0x855EA9, True, (100.0, 120.0, -30.0), 0x1234)])
# cn_spd: the player state at [ebp-0xb8], its view at +0x3c, the unit at view +0x10, the troop by 0x488C50 (unit -> troop)
PL = B + 0x340000; EV = B + 0x342000; TRP = B + 0x344000
mu.mem_write(TRP + 0x1998, b'\xff' * 96)
def _troop(uc, a, sz, u_):
    sp_ = uc.reg_read(UC_X86_REG_ESP); uc.reg_write(UC_X86_REG_EAX, TRP); uc.reg_write(UC_X86_REG_ESP, sp_ + 4); uc.reg_write(UC_X86_REG_EIP, r32(sp_))
_ht = mu.hook_add(UC_HOOK_CODE, _troop, begin=0x488C50, end=0x488C50)
def speed(p0, ch=77, tw=None):
    w32(PL + 0x3c, VW); w32(VW + 0x10, U); w32(U + 0x14, ch); w32(FRM - 0xb8, PL)
    mu.mem_write(TRP + 0x1998, b'\xff' * 96)
    if tw is not None: w32(TRP + 0x1998 + 8 * 3, 4); w32(TRP + 0x199C + 8 * 3, tw); w32(TRP + 0x1998, 0); w32(TRP + 0x199C, 30)
    w32(EV + 4, p0 & 0xFFFFFFFF)
    at, ok = stub('cn_spd', {UC_X86_REG_EBP: FRM, UC_X86_REG_EDX: EV, UC_X86_REG_ECX: 0, UC_X86_REG_ESI: 0x55}, (0x82AC97,))
    x = struct.unpack('<f', bytes(mu.reg_read(UC_X86_REG_XMM0).to_bytes(16, 'little'))[:4])[0]
    return at, ok, round(x, 3), mu.reg_read(UC_X86_REG_EDX) == EV, mu.reg_read(UC_X86_REG_ESI) == 0x55
check('cn_spd: SET_SPEED 7300 on a Cannoneer -> 1.00 / 1.00 / 1.20 / 1.50 / 2.00 / 2.00 at Teamwork none / 1 / 11 / 26 / 51 / 80 (other skills ignored); a normal value (140) -> 1.40; 7300 on a non-Cannoneer -> 1.00; registers kept',
      [speed(7300, tw=None), speed(7300, tw=1), speed(7300, tw=11), speed(7300, tw=26), speed(7300, tw=51), speed(7300, tw=80), speed(140, tw=26), speed(7300, ch=12, tw=26)],
      [(0x82AC97, True, v, True, True) for v in (1.0, 1.0, 1.2, 1.5, 2.0, 2.0, 1.4, 1.0)])
mu.hook_del(_ht)
# uj_get: rows 72-77 get entries of their own (the game's array holds 72)
UM = B + 0x350000
def uj(row):
    w32(FRM - 4, UM); w32(FRM + 8, row)
    at, ok = stub('uj_get', {UC_X86_REG_EBP: FRM}, (0x6C3028,))
    return at, ok, mu.reg_read(UC_X86_REG_EAX)
a71, a72, a76, a77, a78 = (uj(r_)[2] for r_ in (71, 72, 76, 77, 79))   # USER 2026-12-20: 78 = the Scorpion Catapult's (t51); 79 the first past the block
check('uj_get: row 71 in the game\'s array (+0x3DE0), 72 / 76 / 77 in the extra block (0x228 apart), 79 back to the array formula', (a71 == UM + 0x3DE0 + 71 * 0x228, a76 - a72, a77 - a76, a78 == UM + 0x3DE0 + 79 * 0x228),
      (True, 4 * 0x228, 0x228, True))
# ---- files
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools'))
from orc_archer_gen import read_k2a, saf_raw
CU = os.path.join(ROOT, 'assets/cannoneer/units')
sd = open(os.path.join(CU, 'C_DWARF.SAF'), 'rb').read(); dm = open(os.path.join(ROOT, 'assets/dwarfmauler/units/C_DWARF.SAF'), 'rb').read()
na, nb_, ra = saf_raw(dm); nn, nb2, rb_ = saf_raw(sd); fr2, _ = saf.read_saf(sd)
check('C_DWARF.SAF: the Maulers\' / Thane\'s 52 motions and every bone record byte for byte, + 5 (deploy 35, aim 40, fire 30, reload 54, pack 26 = the deploy backwards)',
      (na, nn, nb_ == nb2, all(x[0] == y[0] and x[1] == y[1] and x[2] == y[2][:na] for x, y in zip(ra, rb_)), sd[:0x20] == dm[:0x20], fr2[52:]),
      (52, 57, True, True, True, [35, 40, 30, 54, 26]))
k = read_k2a(open(os.path.join(CU, 'C_DWARF_CANNONEER.K2A'), 'rb').read()); ka = read_k2a(open(os.path.join(CU, 'C_DWARF_CANNONEER_AXE.K2A'), 'rb').read())
def evs(kk, s): return [(struct.unpack_from('<H', e, 0)[0], e[3], struct.unpack_from('<2i', e, 4)) for ln, ev in (kk['slots'][s] or []) for e in ev]
uev = lambda kk: sorted({s for s, vs in enumerate(kk['slots']) for ln, ev in (vs or []) for e in ev if e[3] == 0x09})
deaths = lambda kk: [any(e[3] == 0x0D for ln, ev in kk['slots'][s] for e in ev) for s in (0x1A, 0x1B, 0x1C, 0x1D, 0x1E)]
check('cannon set K2A: eq = hand cannon 174 (R Hand, hidden; eqr_fix: the item\'s look) / axe 150 hidden, back cannon 381 on Spine2 shown; meshes 174 / 381 + the looks 382-393; bank 9; unit events only in the fire action (the mortar view makes every one a shot); deaths end (DEATH_DONE); no melee attack slots',
      ([hex(x) for x in k['eq']], k['mesh'], k['snd'], uev(k), deaths(k), [bool(k['slots'][s]) for s in (0x0C, 0x0D, 0x11, 0x12)]),
      (['0xae001c', '0x960018', '0x17d800a'], [174, 381] + list(range(382, 394)), [9], [0x27], [True] * 5, [False] * 4))
check('cannon set: deploy 0x24 plays 52, back cannon off + hand cannon on at f16 (USER 15:16 clipping), chains to aim; aim 0x25 plays 53 looping; reload 0x26 plays 55 at the Teamwork speed mark 7300; fire 0x27 plays 54, sound 119 + one shot + flash at f2; pack 0x28 plays 56, hand off / back on at f13 (the pack = the deploy backwards, USER 15:28); 0x23 hands over to the axe set (event 0x10)',
      ([e for e in evs(k, 0x24) if e[1] in (0, 0x1A, 0x19, 0x08)], [e for e in evs(k, 0x25) if e[1] in (0, 0x05)], [e for e in evs(k, 0x26) if e[1] in (0, 0x0E, 0x08)],
       [e for e in evs(k, 0x27) if e[1] in (0, 0x01, 0x09)], [e for e in evs(k, 0x28) if e[1] in (0, 0x1A, 0x19)], [e[1] for e in evs(k, 0x23)]),
      ([(0, 0, (52, -1)), (16, 0x1A, (2, 10)), (16, 0x19, (0, 28)), (34, 0x08, (0x25, 0))], [(0, 0, (53, -1)), (39, 0x05, (0, -1))],
       [(0, 0, (55, -1)), (0, 0x0E, (7300, -1)), (53, 0x08, (0x25, 0))], [(0, 0, (54, -1)), (2, 0x01, (119, -1)), (2, 0x09, (-1, -1))],
       [(0, 0, (56, -1)), (13, 0x1A, (0, 28)), (13, 0x19, (2, 10))], [0, 0x1A, 0x19, 0x10]))
check('axe set K2A: the axes 151 / 150 and the back cannon shown, no unit events, no officer assists (0x24 / 0x25), melee attacks 0x0C / 0x0D kept, deaths end; 0x22 axes on, 0x23 axes off + event 0x10',
      ([hex(x) for x in ka['eq']], uev(ka), bool(ka['slots'][0x24]), bool(ka['slots'][0x25]), bool(ka['slots'][0x0C]), bool(ka['slots'][0x0D]), deaths(ka), [e[1] for e in evs(ka, 0x22)], [e[1] for e in evs(ka, 0x23)]),
      (['0x97801c', '0x968018', '0x17d800a'], [], False, False, True, True, [True] * 5, [0, 0x19, 0x19], [0, 0x1A, 0x1A, 0x10]))
mx = max(struct.unpack_from('<i', e, 4)[0] for kk in (k, ka) for vs in kk['slots'] for ln, ev in (vs or []) for e in ev if e[3] == 0)
check('both K2As only play motions the SAF has', mx < len(fr2), True)
bm = smfw.read(open(os.path.join(CU, 'E_HL_D3_B.SMFX'), 'rb').read())
check('E_HL_D3_B.SMFX: the hand cannon (1 object, 522 vertices) re-based for the back, the game\'s texture E_HL_D3_R', [(len(o['vb']), smfw.mat_tex(o['mat'], 0).upper()) for o in bm['objs']], [(522, 'E_HL_D3_R.BMP')])
import numpy as np
lk = [(smfw.read(open(os.path.join(CU, 'E_HL_DC%d_R.SMFX' % i), 'rb').read()), smfw.read(open(os.path.join(CU, 'E_HL_DC%d_B.SMFX' % i), 'rb').read())) for i in range(1, 7)]
g0 = smfw.read(open(os.path.join(CU, 'E_HL_D3_B.SMFX'), 'rb').read())['objs'][0]['vb']
check('cannon looks (USER 14:59): 4 recolours = the cannon\'s shape with textures E_HL_DC1-4 (DXT1 256 x 128; spec kept), their back copies where E_HL_D3_B is; '
      'Long / Blunderbuss reshaped (the game\'s texture), longer / wider than the cannon; hand and back copies the same size',
      ([(smfw.mat_tex(h['objs'][0]['mat'], 0).upper(), smfw.mat_tex(h['objs'][0]['mat'], 1).upper(), len(h['objs'][0]['vb'])) for h, b_ in lk],
       [bool(np.allclose(b_['objs'][0]['vb'][:, :3], g0[:, :3], atol=1e-3)) for h, b_ in lk[:4]],
       [open(os.path.join(CU, 'E_HL_DC%d.dds' % i), 'rb').read(128)[84:88] + bytes([open(os.path.join(CU, 'E_HL_DC%d.dds' % i), 'rb').read(128)[12]]) for i in range(1, 5)],
       [float(np.sort(np.ptp(lk[4][0]['objs'][0]['vb'][:, :3], 0))[2]) > 86 * 1.2, float(np.ptp(lk[5][0]['objs'][0]['vb'][:, :3], 0)[[0, 2]].sum()) > 1.15 * float(np.ptp(lk[0][0]['objs'][0]['vb'][:, :3], 0)[[0, 2]].sum())],
       [bool(np.isclose(np.ptp(h['objs'][0]['vb'][:, :3], 0).max(), np.ptp(b_['objs'][0]['vb'][:, :3], 0).max(), rtol=0.25)) for h, b_ in lk]),
      ([('E_HL_DC%d.BMP' % i, 'E_HL_D3_R_SPEC.BMP', 522) for i in range(1, 5)] + [('E_HL_D3_R.BMP', 'E_HL_D3_R_SPEC.BMP', 522)] * 2, [True] * 4,
       [b'DXT1\x80'] * 4, [True, True], [True] * 6))
uj_t = open(os.path.join(CU, 'K2UnitJob.txt'), 'rb').read().decode('latin1').split('\r\n'); wl = open(os.path.join(CU, 'WeaponList.txt'), 'rb').read().decode('latin1').split('\r\n')
tk_uj = open(os.path.join(ROOT, 'assets/tank/units/K2UnitJob.txt'), 'rb').read().decode('latin1').split('\r\n'); kd_wl = open(os.path.join(ROOT, 'assets/kendal/units/WeaponList.txt'), 'rb').read().decode('latin1').split('\r\n')
check('K2UnitJob.txt = the tank\'s + 76 / 77 (dwarf body 34); WeaponList.txt = Kendal\'s + 381 E_HL_D3_B + the cannon looks 382-387 E_HL_DC1-6_R / 388-393 _B',
      (uj_t[0], uj_t[1:len(tk_uj) - 1] == tk_uj[1:-1], uj_t[-3:], wl[0], wl[1:len(kd_wl) - 1] == kd_wl[1:-1], wl[-14:]),
      ('78', True, ['76\t34\tC_DWARF_CANNONEER.K2A', '77\t34\tC_DWARF_CANNONEER_AXE.K2A', ''], str(int(kd_wl[0]) + 13), True, ['381\tE_HL_D3_B.SMF'] + ['%d\tE_HL_DC%d_R.SMF' % (382 + i, i + 1) for i in range(6)] + ['%d\tE_HL_DC%d_B.SMF' % (388 + i, i + 1) for i in range(6)] + ['']))
ep = open(os.path.join(ROOT, 'scripts/exe_patcher.py')).read()
check('installer: assets/cannoneer installed after Kendal\'s; the older C_DWARF.SAF / K2UnitJob.txt / WeaponList.txt skipped',
      (ep.index("listdir(ROOT + 'assets/cannoneer/units')") > ep.index("listdir(ROOT + 'assets/kendal/units')"), "if _f == 'C_DWARF.SAF': continue" in ep, "the installed one is assets/cannoneer/units' (these rows + 76 / 77)" in ep, "the installed one is assets/cannoneer/units' (these + 381)" in ep),
      (True, True, True, True))
check('job icon / picture present', (os.path.exists(os.path.join(ROOT, 'jobs/icons/Dwarven_Cannoneers.png')), os.path.getsize(os.path.join(ROOT, 'assets/job_illust/IL_job_J_DwarfCannon.dds'))), (True, 8320))
sz = sum(os.path.getsize(os.path.join(CU, f_)) for f_ in os.listdir(CU) if f_ not in ('C_DWARF.SAF', 'K2UnitJob.txt', 'WeaponList.txt')) + len(sd) - len(dm)
check('size: the Cannoneers\' own data (motions added + K2As + back cannon) well under the 20 MB per model (Keaton)', sz < 1 << 20, True)
print('dwarven cannoneers: %d checks, %d problems' % (n, bad))
