"""t27 - Test 55 Spellswords (job 69, soldier character 71) and Elemental Assault (AbilityInfo row 20). The built exe's real
code on the game's own files (USER's SOX upload):
  sox_fopen: TroopInfo 69 = D.Fighter (20) + the agreed changes (speed 160, melee 10, elemental taken 75, earth 200, 5 x 4); JobInfo
             place col 3 row 2 of the dark elf tree (free, no link line through it), Melee 12, tag, picture; AbilityByJob 69 =
             Elemental Assault + Tree of Healing; WorldMap_TroopInfo 69 = Lucretia's swords + the D.Fighter's armour; name;
  abil_fopen: AbilityInfo / _ENG row 20 (the cut Null) = Elemental Assault (Elemental Boost's row, id 20); the others kept;
  eq.c:      character 71 class / pictures (nch_case / nch_src), looks (lk_job_body);
  mauler.c:  ea_mod (+0.75 attack for a Spellsword troop's Elemental Boost status, +0.5 everyone else); exe sites;
  files:     assets/spellsword/units (C_ELF.SAF 0-95 unchanged + 96-113, C_ELF_SPELLSWORD.K2A, K2UnitJob.txt row 70).
  (CharInfo / UnitUVID / WorldMap_CharInfo row 71 and the factory: t23; Font2 icons: t19)
usage: t27_spellswords.py [SOX_DIR]"""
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

# ---- TroopInfo
t = table('TroopInfo.sox'); cnt = struct.unpack_from('<i', t, 4)[0]
rows = [struct.unpack_from('<37i', t, 8 + 148 * i) for i in range(cnt)]
check('TroopInfo rows 56-69', (cnt, [r[0] for r in rows[56:]]), (75, list(range(56, 75))))   # USER 2026-12-20: + Scorpion Catapult 74 (t51)   # Dwarven Cannoneers: + 73 (t49)   # Dwarf Battle Tank: + 72 (t45)   # Arein High Knights: + 71 (t37)
df, sw = list(rows[20]), list(rows[69])
want = df[:]; want[0] = 69
for c, v in {2: 160, 10: 10, 18: 75, 19: 75, 20: 75, 21: 75, 22: 75, 23: 200, 27: 5, 28: 4}.items(): want[c] = v
check('TroopInfo 69 = D.Fighter with the Spellsword changes', sw, want)
check('TroopInfo 69: melee class, speed 160 (D.Fighter 120), melee attack 10 (D.Fighter 11, D.Knight 12), 20 soldiers (5 x 4), HP 350 +18, earth still a weakness (200 > 100)',
      (sw[1], sw[2], df[2], sw[10], df[10], rows[21][10], sw[27], sw[28], sw[25], sw[29], sw[23] > 100), (0, 160, 120, 10, 11, 12, 5, 4, 350, 18, True))
check('TroopInfo 69: elemental taken 75 (D.Fighter 90), physical taken the D.Fighter\'s', (sw[18:23], df[18:23], sw[14:18] == df[14:18]), ([75] * 5, [90] * 5, True))
# ---- JobInfo
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[69]
check('JobInfo 69: col 3 row 2, no links, Melee 12 + any magic (-2) 5, tag, picture', (f[1], f[2], f[3:11], f[11:17], tag, pic),
      (3, 2, (-1,) * 8, (0, 12, -2, 5, -1, -1), '@(J_Spellsword)', 'IL_job_J_Spellsword.tga'))
_sk = open(os.path.join(SOX, 'SkillInfo.sox'), 'rb').read(); _sl = open(os.path.join(SOX, 'ENG', 'SkillInfo_ENG.sox'), 'rb').read()
check('the game\'s SkillInfo / _ENG have the row -2 "Elemental" / "Any Elemental." the requirement line shows', (b'\xfe\xff\xff\xff' in _sk, b'Elemental' in _sl and b'Any Elemental.' in _sl), (True, True))
de = {k: ff for k, (ff, _, _) in jr.items() if k in (18, 19, 20, 21, 22, 58, 69)}
check('dark elf tree: nothing else on col 3 row 2', [k for k, ff in de.items() if ff[1:3] == (3, 2) and k != 69], [])
segs = []; jobpos = {(ff[1], ff[2]) for ff in de.values()}
for a, fa in de.items():
    for b in fa[3:11]:
        if b in de: segs.append(((fa[1], fa[2]), (de[b][1], de[b][2])))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q not in (seg[0], seg[1])
check('dark elf tree: no link line through col 3 row 2', [sg for sg in segs if on(sg, (3, 2))], [])
ab = table('AbilityByJob.sox'); cnt = struct.unpack_from('<i', ab, 4)[0]
arw = {struct.unpack_from('<i', ab, 8 + 24 * i)[0]: struct.unpack_from('<6i', ab, 8 + 24 * i) for i in range(cnt)}
check('AbilityByJob 69: Elemental Assault (20) + Tree of Healing (6); D.Fighter 20 / D.Knight 21 keep Elemental Boost + Tree', (arw[69][1:], arw[20][1:], arw[21][1:]), ((20, 6, -1, -1, -1), (16, 6, -1, -1, -1), (16, 6, -1, -1, -1)))
check('AbilityByJob: no other job has 20', [k for k, v in arw.items() if 20 in v[1:] and k != 69], [])
w = table('WorldMap_TroopInfo.sox'); cnt = struct.unpack_from('<i', w, 4)[0]
wr = {struct.unpack_from('<i', w, 8 + 28 * i)[0]: struct.unpack_from('<7i', w, 8 + 28 * i) for i in range(cnt)}
check('WorldMap_TroopInfo 69: Lucretia\'s right / left swords (85 / 86), the D.Fighter\'s armour range 35-36', (wr[69][1:], wr[20][5:7]), ((85, 86, -1, -1, 35, 36), (35, 36)))
l = table('ENG\\TroopInfo_ENG.sox'); p = 8; names = {}
while p + 6 <= len(l):
    i = struct.unpack_from('<i', l, p)[0]; s_, p2 = sstr(l, p + 4)
    if p2 > len(l): break
    names[i] = s_; p = p2
    if i == 69: break
check('TroopInfo_ENG 69', names.get(69), 'Spellswords')
# ---- AbilityInfo row 20 = Elemental Assault
def arows(d, k):
    n_ = struct.unpack_from('<i', d, 4)[0]; p = 8; out = []
    for i in range(n_):
        p0 = p
        if k == 'I': f = struct.unpack_from('<15i', d, p); p += 60
        else: f = struct.unpack_from('<i', d, p); p += 4
        a, p = sstr(d, p); b, p = sstr(d, p); out.append((f, a, b, d[p0:p]))
    return out, d[p:]
oi, ot = arows(open(os.path.join(SOX, 'AbilityInfo.sox'), 'rb').read(), 'I')
ni, nt = arows(table('AbilityInfo.sox'), 'I')
check('AbilityInfo: the game\'s row 20 was the cut Null (flag 2, picture "N")', (oi[20][0][0], oi[20][0][2], oi[20][1], oi[20][2]), (20, 2, '@(Null)', 'N'))
check('AbilityInfo 20 = Elemental Boost\'s row 16 with id 20 (immediate, 200 SP, any elemental 1), tag, Elemental Boost picture',
      (ni[20][0][0], ni[20][0][1:], ni[20][1], ni[20][2]), (20, oi[16][0][1:], '@(ElementalAssault)', 'IL_ABL_ELEMENTAL_BOOST.TGA'))
check('AbilityInfo: rows 10 / 14 still Fire at Will / War Cry, every other row byte-identical, trailer', (ni[10][1], ni[14][1], [i for i in range(len(oi)) if i not in (10, 14, 20) and oi[i][3] != ni[i][3]], nt == ot), ('@(FireAtWill)', '@(WarCry)', [], True))
ol, olt = arows(open(os.path.join(SOX, 'ENG', 'AbilityInfo_ENG.sox'), 'rb').read(), 'N')
nl, nlt = arows(table('ENG\\AbilityInfo_ENG.sox'), 'N')
check('AbilityInfo_ENG 20: name, description (75%, elemental)', (nl[20][0], nl[20][1], '75%' in nl[20][2] and 'elemental' in nl[20][2]), ((20,), 'Elemental Assault', True))
check('AbilityInfo_ENG: rows 10 / 14 kept, every other row byte-identical, trailer', (nl[10][1], nl[14][1], [i for i in range(len(ol)) if i not in (10, 14, 20) and ol[i][3] != nl[i][3]], nlt == olt), ('Fire at Will', 'War Cry', [], True))
# ---- characters / looks
check('nch_case / nch_src: character 71 -> the Dark Elf Fighter (18) class and pictures', (run(NM['nch_case'], (71,)), run(NM['nch_src'], (71,)), run(NM['nch_case'], (81,)) & 0xFFFFFFFF), (18, 18, 0xFFFFFFFF))   # 79: the Scorpion Catapult now (t51)   # 77 / 78: the Cannoneers (t49)   # (75: the High Knights, t37)
check('lk_job_body: Spellswords wear the Elf looks (69 -> 2 like 20 / 21)', [(mu.reg_write(UC_X86_REG_ECX, j_), run(NM['lk_job_body']))[1] & 0xFF for j_ in (69, 20, 21)], [2, 2, 2])
check('eq_tier: Spellswords get the D.Fighter\'s + D.Knight\'s look tiers (0x6B | 0xFF), D.Fighter / Knight / Elf Ranger as before', [(mu.reg_write(UC_X86_REG_ECX, j_), run(NM['eq_tier']))[1] for j_ in (69, 20, 21, 65, 67)], [0xFF, 0x6B, 0xFF, 0, 0])
# ---- ea_mod (status setter, Elemental Boost case)
ST = B + 0x203000; TR = B + 0x204000; STOP = {}
def eam(troop, job):
    w32(ST, troop)
    if troop: w32(troop + 0x1890, job)
    mu.reg_write(UC_X86_REG_EAX, ST); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000); STOP.clear()
    mu.reg_write(UC_X86_REG_XMM0, 0)
    h_ = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (STOP.__setitem__('at', a), uc.emu_stop()), begin=0x49A719, end=0x49A719)
    mu.emu_start(NM['ea_mod'], RET, count=200); mu.hook_del(h_)
    x = mu.reg_read(UC_X86_REG_XMM0) & 0xFFFFFFFF
    return STOP.get('at'), round(struct.unpack('<f', struct.pack('<I', x))[0], 4), mu.reg_read(UC_X86_REG_EAX) == ST, mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000
check('the game\'s Elemental Boost constant 0x989034 is 0.5', round(struct.unpack('<f', bytes(mu.mem_read(0x989034, 4)))[0], 4), 0.5)
check('ea_mod: a Spellsword troop (69) -> +0.75, back at 0x49A719 with eax = the status object', eam(TR, 69), (0x49A719, 0.75, True, True))
check('ea_mod: D.Fighters, D.Knights, D.Archers, Elf Rangers, others -> +0.5', [eam(TR, j_)[1] for j_ in (20, 21, 18, 22, 65, 0, 67)], [0.5] * 7)
check('ea_mod: no troop -> +0.5', eam(0, 0)[:2], (0x49A719, 0.5))
import pefile, capstone
pe = pefile.PE(EXE, fast_load=True)
def rd(va, n_): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + n_]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
i0 = next(md.disasm(rd(0x49A711, 5), 0x49A711))
check('exe: 0x49A711 -> ea_mod + 3 nops, the store to +0x5C after it unchanged', (i0.mnemonic, int(i0.op_str, 16), rd(0x49A716, 3).hex(), rd(0x49A719, 5).hex()), ('jmp', NM['ea_mod'], '909090', 'f30f11405c'))
jt = struct.unpack('<30I', rd(0x48C57C, 120))
check('exe: ability factory - 20 -> Elemental Boost\'s case (as 16), 14 -> Enrage\'s (War Cry), 6 / 7 / 16 as shipped', (hex(jt[20 - 6]), hex(jt[16 - 6]), hex(jt[14 - 6]), hex(jt[7 - 6]), hex(jt[6 - 6])), ('0x48be57', '0x48be57', '0x48bdb7', '0x48bdb7', '0x48bd67'))
check('exe: the Elemental Boost case builds the Elemental Boost class (ctor 0x47C990, its base row push 0x10)', (rd(0x48BE57, 2).hex(), rd(0x47C9B6, 2).hex()), ('6a2c', '6a10'))
# ---- requirement -2 = any magic skill 8-13 (rq_chg / rq_tree / rq_show), skill removal (sw_req_c), AI (ai_ea)
FR2 = B + 0x205000
def stop_at(fn, ends, setup, count=300):
    st = {}
    mu.reg_write(UC_X86_REG_ESP, STK + 0x80000); mu.reg_write(UC_X86_REG_EBP, FR2); setup()
    hs = [mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (st.__setitem__('at', a), uc.emu_stop()), begin=e, end=e) for e in ends]
    mu.emu_start(NM[fn], RET, count=count)
    for h_ in hs: mu.hook_del(h_)
    return st.get('at'), mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000
def w32s(a_, v): w32(a_, v & 0xFFFFFFFF)
CASES = [(0, 0), (12, 12), (-2, 8), (-2, 9), (-2, 10), (-2, 11), (-2, 12), (-2, 13), (-2, 0), (-2, 7), (-2, 14), (-2, -1), (8, 9), (0, 1), (-2, -2)]
WANT = [r == k or (r == -2 and 8 <= k <= 13) for r, k in CASES]
def chg(r, k): return stop_at('rq_chg', (0x704973, 0x704991), lambda: (w32s(FR2 - 0x16C, r), w32s(FR2 - 0x170, k)))
check('rq_chg (job change): -2 matches a troop skill 8-13 only, other requirements exactly as before; registers / stack',
      [chg(r, k) for r, k in CASES], [(0x704973 if w else 0x704991, True) for w in WANT])
TB = B + 0x206000
def tree(r, k):
    def su(): w32s(FR2 - 0x18, r); mu.reg_write(UC_X86_REG_EAX, TB); mu.reg_write(UC_X86_REG_EDX, 2); w32s(TB + 2 * 4 + 0xFE8, k)
    return stop_at('rq_tree', (0x6DFFA2, 0x6DFFBE), su)
check('rq_tree (promotion tree): the same', [tree(r, k) for r, k in CASES], [(0x6DFFA2 if w else 0x6DFFBE, True) for w in WANT])
def show(r, k):
    def su(): mu.reg_write(UC_X86_REG_ECX, 1); w32s(FR2 - 0x128 + 8, r); w32s(FR2 - 0x534, k)
    return stop_at('rq_show', (0x701F27, 0x701F8A), su)
check('rq_show (requirement colour): the same', [show(r, k) for r, k in CASES], [(0x701F27 if w else 0x701F8A, True) for w in WANT])
BODY = B + 0x207000; TRP = B + 0x208000
def aie(ab, job, troop=True):
    def su(): w32s(FR2 + 0x10, BODY); w32s(BODY + 0x2C, ab); w32s(FR2 + 8, TRP if troop else 0); w32s(TRP + 0x1890, job); w32s(NM['ab_n'], 60)   # Test 64g: refusal log full (no file I/O here; t50 checks the log)
    at = stop_at('ai_ea', (0x573642, 0x57363B), su)
    return at[0], r32(BODY + 0x2C), at[1]
check('ai_ea: a Spellsword troop\'s Elemental Boost (16) -> its Elemental Assault (20), goes on to the cost / owns-it checks', aie(16, 69), (0x573642, 20, True))
check('ai_ea: D.Fighters / D.Archers keep 16; an order for 20 goes on for a Spellsword troop (Test 64g), refused for others / no troop; other abilities go on',
      [aie(16, 20), aie(16, 18), aie(20, 69), aie(20, 20), aie(20, 69, False), aie(6, 69), aie(7, 27), aie(16, 69, False)],
      [(0x573642, 16, True), (0x573642, 16, True), (0x573642, 20, True), (0x57363B, 20, True), (0x57363B, 20, True), (0x573642, 6, True), (0x573642, 7, True), (0x573642, 16, True)])
# sw_req_c(ui, job, skill) with the game's helpers stood in for
UI = B + 0x209000; ENT = B + 0x20A000; SKL = B + 0x20B000; REQS = {69: [(0, 12), (-2, 5), (-1, -1)], 21: [(0, 7), (-1, -1), (-1, -1)]}
STATE = {}
def thret(v, pop):
    e = mu.reg_read(UC_X86_REG_ESP); ra = r32(e); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, e + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def hk_sw(uc, a, s_, u):
    e = mu.reg_read(UC_X86_REG_ESP); a1, a2 = r32(e + 4), r32(e + 8)
    if a == 0x703310: thret(1 if any(rq[0] == (a2 if a2 < 0x80000000 else a2 - (1 << 32)) for rq in REQS.get(a1, [])) else 0, 8)
    elif a == 0x6E1B20: thret(0x1234, 0)
    elif a == 0x6E1B60: thret(REQS.get(a1, [(-1, -1)] * 3)[a2][0], 8)
    elif a == 0x6E1B90: thret(REQS.get(a1, [(-1, -1)] * 3)[a2][1], 8)
    elif a == 0x554050: w32(SKL + 0x100, ENT); thret(SKL + 0x100, 4)
    elif a == 0x6AFD90: thret(SKL + a1 * 4, 4)
hks = [mu.hook_add(UC_HOOK_CODE, hk_sw, begin=x, end=x) for x in (0x703310, 0x6E1B20, 0x6E1B60, 0x6E1B90, 0x554050, 0x6AFD90)]
def swr(job, skill, skills):
    for k in range(4):
        sid, lv = skills[k] if k < len(skills) else (-1, 0)
        mu.mem_write(SKL + k * 4, struct.pack('<hh', sid, lv))
    return run(NM['sw_req_c'], (UI, job, skill))
check('sw_req_c: Melee still protected (the game\'s own answer); the only magic skill at 5+ protected; a second one at 5+ frees both; below 5 free; other jobs as the game',
      [swr(69, 0, [(0, 12), (8, 5)]), swr(69, 8, [(0, 12), (8, 5)]), swr(69, 8, [(0, 12), (8, 5), (10, 6)]), swr(69, 10, [(0, 12), (8, 5), (10, 6)]),
       swr(69, 10, [(0, 12), (8, 5), (10, 3)]), swr(69, 8, [(0, 12), (8, 4)]), swr(21, 8, [(0, 7), (8, 5)]), swr(21, 0, [(0, 7)])],
      [1, 1, 0, 0, 0, 0, 0, 1])
for h_ in hks: mu.hook_del(h_)
check('exe: the requirement / AI sites jump to rq_chg / rq_tree / rq_show / ai_ea, 0x6FAA37 calls sw_req',
      [(next(md.disasm(rd(va, 5), va)).mnemonic, int(next(md.disasm(rd(va, 5), va)).op_str, 16)) for va in (0x704965, 0x6DFF96, 0x701F18, 0x573632, 0x6FAA37)],
      [('jmp', NM['rq_chg']), ('jmp', NM['rq_tree']), ('jmp', NM['rq_show']), ('jmp', NM['ai_ea']), ('call', NM['sw_req'])])
# ---- files
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); sys.path.insert(0, os.path.join(ROOT, 'tools/looks'))
import spellsword_gen as sg, orc_archer_gen as og, pack, saf, numpy as np
A = os.path.join(ROOT, 'assets/spellsword/units')
check('assets/spellsword/units files', sorted(os.listdir(A)), ['C_ELF.SAF', 'C_ELF_SPELLSWORD.K2A', 'K2UnitJob.txt'])
PK = pack.Pack('/mnt/user-data/uploads/data1.dat'); ge = PK.read('C_ELF.SAF'); gl = PK.read('C_LUCRETIA.SAF')
nb_ = open(os.path.join(A, 'C_ELF.SAF'), 'rb').read()
na0, _, r0 = og.saf_raw(ge); na1, _, r1 = og.saf_raw(nb_)
check('C_ELF.SAF: the game\'s 96 motions byte-identical + 18, header kept', (na0, na1, all(a[1] == b[1] and a[2][:96] == b[2][:96] for a, b in zip(r0, r1)), nb_[:0x20] == ge[:0x20]), (96, 114, True, True))
fr, E = saf.read_saf(nb_); frL, L = saf.read_saf(gl)
check('C_ELF.SAF: new motions 96-113 = Lucretia motions (frame counts)', fr[96:], [frL[m] for m in sg.MOTS])
def travel(m):
    rt_ = E[0]['tracks'][m][0]['v']; return float(np.hypot(*(rt_[-1, [0, 2]] - rt_[0, [0, 2]]))), float(rt_[:, 1].max())
tr_ = {m: travel(96 + i) for i, m in enumerate(sg.MOTS)}
check('dashes shortened: no new motion travels more than 250 (Lucretia: 679 / 601 / 282 / 258)', [m for m, (d, h) in tr_.items() if d > 250.5], [])
check('leap slam (her 26): peak 530 -> below 320; short moves kept (17: 141 x SC)', (tr_[26][1] < 320, abs(tr_[17][0] - 141 * sg.SC) < 3), (True, True))
pose = lambda m, f: saf.pose(E, m, f)
check('stand pose: the hands hold at hip height, feet on the ground (Bip01 Footsteps)', 70 < pose(96, 0)['Bip01 R Hand'][3, 1] < 120, True)
kb = og.read_k2a(open(os.path.join(A, 'C_ELF_SPELLSWORD.K2A'), 'rb').read())
kl = og.read_k2a(open('/tmp/uz/Units/C_LUCRETIA.K2A', 'rb').read()); kf = og.read_k2a(open('/tmp/uz/Units/C_ELF_INFANTRY.K2A', 'rb').read())
ev = lambda k, s: [(struct.unpack_from('<H', e, 0)[0], struct.unpack_from('<b', e, 3)[0] & 0xFF, struct.unpack_from('<8h', e, 4)) for ln, es in (k['slots'][s] or []) for e in es]
check('K2A: equipment R sword 96 on R Hand (20), L sword 95 on L Hand (16), shown; the D.Fighter\'s sound bank 4', ([(x >> 16, (x >> 12) & 0xF, x & 0xFFF) for x in kb['eq']], kb['snd']), ([(96, 8, 20), (95, 8, 16)], [4]))
check('K2A: 5 attack combos in 0x0D, same in 0x0C', (len(kb['slots'][0x0D]), kb['slots'][0x0C] == kb['slots'][0x0D]), (5, True))
hits = [e for s in (0x0C, 0x0D) for e in ev(kb, s) if e[1] == 0x03]
check('K2A: hits - damage 1 (finishing slam 2), no knock-into-the-air (type 1), reach x SC', (sorted({h[2][2] for h in hits}), [h for h in hits if h[2][0] == 1], len(hits)), ([1, 2], [], 2 * len([e for e in ev(kl, 0x0D) if e[1] == 0x03])))
check('K2A: no unit events, trails, rumble, camera in the moves taken from Lucretia', [e for s in sg.LUC_SLOTS for e in ev(kb, s) if e[1] in sg.DROP], [])
check('K2A: every sound in her slots is from the D.Fighter\'s bank (0 swing, 2 block, 5 hurt, 101 taunt)', sorted({e[2][0] for s in sg.LUC_SLOTS for e in ev(kb, s) if e[1] == 0x01}), [0, 2, 5, 101])
check('K2A: motions of her slots are the new ones 96-113, deaths / knock-downs / burn the D.Fighter\'s (with DEATH_DONE)',
      (sorted({e[2][0] for s in sg.LUC_SLOTS for e in ev(kb, s) if e[1] == 0}) == list(range(96, 114)), all(kb['slots'][s] == [[ln, [bytearray(e) for e in es]] for ln, es in kf['slots'][s]] for s in (0x16, 0x17, 0x18, 0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x22, 0x23)), any(e[1] == 0x0D for e in ev(kb, 0x1A))),
      (True, True, True))
check('K2A: every motion it names exists in C_ELF.SAF', max(og.motions_of(kb)) < len(fr), True)
uj = open(os.path.join(A, 'K2UnitJob.txt'), 'rb').read().decode('latin1').replace('\r', '').split('\n')
mj = open(os.path.join(ROOT, 'assets/mauler/units/K2UnitJob.txt'), 'rb').read().decode('latin1').replace('\r', '').split('\n')
check('K2UnitJob.txt: the Maulers\' rows + 70 = Elf body + C_ELF_SPELLSWORD.K2A, count 71', (uj[0], uj[1:71] == mj[1:71], uj[71]), ('71', True, '70\t2\tC_ELF_SPELLSWORD.K2A'))
print('spellswords: %d checks, %d problems' % (n, bad))
