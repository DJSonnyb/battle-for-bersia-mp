"""t24 - Test 53 Heavy Maulers (job 67, soldier character 70) and War Cry (AbilityInfo row 14). The built exe's real code on
the game's own files (USER's SOX upload):
  sox_fopen: TroopInfo 67 = Knight (5) + the agreed changes (melee 25, taken melee 70 / ranged 110, lightning 300 kept, HP 800 +40,
             speed 100, 5x3); JobInfo place col 1 row 0 of the human tree (free, no link line through it), Melee 18, tag, picture;
             AbilityByJob 67 = War Cry only; WorldMap_TroopInfo 67 = the Knight's equipment; English name and description;
  abil_fopen: AbilityInfo row 14 = War Cry (immediate, 400 SP, power 15, icon tag, Enrage picture), row 10 Fire at Will still,
             every other row byte-identical; AbilityInfo_ENG rows 10 / 14;
  mauler.c:  hm_mesh (character 70's weapon slot 0 takes the K2A hammer), wc_act (Enrage reads the cast row's power; War Cry
             starts the cry), wc_upd (+0.1 attack factor while the cry lasts, 450 updates, no refresh while it runs, new battle
             clears it); the ability factory jump table sends 14 to Enrage's case; patch sites in the built exe;
  files:     assets/mauler/units (C_HUMAN.SAF 0-141 unchanged + 142-155, C_HUMAN_MAULER.K2A, E_HS_MAULER.SMFX, WeaponList.txt,
             K2UnitJob.txt rows 20 + 69).
usage: t24_maulers.py [SOX_DIR]"""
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
check('TroopInfo rows 56-67', (cnt, [r[0] for r in rows[56:]]), (75, list(range(56, 75))))   # USER 2026-12-20: + Scorpion Catapult 74 (t51)   # + Dwarven Cannoneers 73 (t49)   # Dwarf Battle Tank: + 72 (t45)   # Arein High Knights: + 71 (t37)   # Test 55: + Spellswords 69
kn, hm = list(rows[5]), list(rows[67])
want = kn[:]; want[0] = 67
for c, v in {2: 100, 10: 25, 14: 70, 15: 90, 25: 800, 27: 4, 28: 4, 29: 40}.items(): want[c] = v   # Test 55g: 5 x 3 -> 4 x 4 (USER: 16, flush rows of 4)
check('TroopInfo 67 = Knight with the agreed changes', hm, want)
check('TroopInfo 67: melee 25 (Knight 13, Ogre job 60 30), lightning 300 kept, ranged 90 (Knight 72 < 90 < 100), 16 soldiers x 800 HP (Test 55g; Ogre 10 x 1200 = 12000)',
      (hm[10], kn[10], rows[60][10], hm[20], hm[15], hm[27] * hm[28], hm[27] * hm[28] * hm[25], rows[60][27] * rows[60][28] * rows[60][25]),
      (25, 13, 30, 300, 90, 16, 12800, 12000))
check('TroopInfo 67 ranged between the Knight and normal', kn[15] < hm[15] < 100, True)
check('TroopInfo 5 (Knight) unchanged', kn, list(struct.unpack_from('<37i', open(os.path.join(SOX, 'TroopInfo.sox'), 'rb').read(), 8 + 148 * 5)))
# ---- JobInfo
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[67]
check('JobInfo 67: col 1 row 0, link E Infantry (USER 2026-12-18), Melee 18, tag, picture', (f[1], f[2], f[3:11], f[11:17], tag, pic),
      (1, 0, (-1, -1, 2, -1, -1, -1, -1, -1), (0, 18, -1, -1, -1, -1), '@(J_HMauler)', 'IL_job_J_HMauler.tga'))
hu = {k: ff for k, (ff, _, _) in jr.items() if k < 18 and k != 15 or k in (56, 57, 65)}   # human tree (18-22 dark elves; 15 = cut Harpoon)
check('human tree: nothing else on col 1 row 0', [k for k, ff in hu.items() if ff[1:3] == (1, 0)], [])
segs = []; jobpos = {(ff[1], ff[2]) for ff in hu.values()}
for a, fa in hu.items():
    for b in fa[3:11]:
        if b in hu: segs.append(((fa[1], fa[2]), (hu[b][1], hu[b][2])))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q not in jobpos
check('human tree: no link line through col 1 row 0', [sg for sg in segs if on(sg, (1, 0))], [])
check('human tree: the line check sees links at all', len(segs) > 10, True)
# ---- AbilityByJob / WorldMap_TroopInfo / names
ab = table('AbilityByJob.sox'); cnt = struct.unpack_from('<i', ab, 4)[0]
ar = {struct.unpack_from('<i', ab, 8 + 24 * i)[0]: struct.unpack_from('<6i', ab, 8 + 24 * i) for i in range(cnt)}
check('AbilityByJob 67: War Cry (14) only', ar[67][1:], (14, -1, -1, -1, -1))
check('AbilityByJob 5 (Knight) unchanged, 66 still Enrage + Fire Arrow + Fire at Will', (ar[5][1:], ar[66][1:]), ((-1,) * 5, (7, 8, 10, -1, -1)))
check('War Cry: the Heavy Maulers (67) and, Test 58 (USER 2026-12-17 10:52), the Dwarves (56) only', [k for k, r in ar.items() if 14 in r[1:]], [56, 67])
w = table('WorldMap_TroopInfo.sox'); cnt = struct.unpack_from('<i', w, 4)[0]
wr = {struct.unpack_from('<i', w, 8 + 28 * i)[0]: struct.unpack_from('<7i', w, 8 + 28 * i) for i in range(cnt)}
check('WorldMap_TroopInfo 67: Rupert\'s hammer (54) - no Knight sword (2) - and Full Plate 18; Knight row unchanged', (wr[67][1:], wr[5][1:]), ((54, -1, -1, -1, 18, 18), (2, -1, -1, -1, 18, 18)))
check('WeaponMeshList: item type 54 = Rupert\'s five hammer looks 42 198 199 211 212', [l.split()[1] for l in open('/tmp/ua/Units/WeaponMeshList.txt', 'rb').read().decode('latin1').replace('\r', '').split('//ITM_H_RUPERT_HAMMER')[1].split('//')[0].strip().split('\n')[:5]], ['42', '198', '199', '211', '212'])
l = table('ENG\\TroopInfo_ENG.sox'); p = 8; names = {}
while p + 6 <= len(l):
    i = struct.unpack_from('<i', l, p)[0]; s_, p2 = sstr(l, p + 4)
    if p2 > len(l): break
    names[i] = s_; p = p2
    if i == 67: break
check('TroopInfo_ENG 67', names.get(67), 'Heavy Maulers')
m = table('ENG\\Worldmap_TroopInfo_ENG.sox'); p = 8; desc = {}
while p + 6 <= len(m):
    i = struct.unpack_from('<i', m, p)[0]; a, p2 = sstr(m, p + 4); b, p3 = sstr(m, p2)
    if p3 > len(m): break
    desc[i] = (a, b); p = p3
    if i == 67: break
d67 = desc.get(67, ('', ''))
check('WorldMap_TroopInfo_ENG 67 name / description (Hironeiden, Rupert)', (d67[0], d67[1].startswith('Hammer unit from Hironeiden'), 'Rupert' in d67[1]), ('Heavy Maulers', True, True))
# ---- AbilityInfo / AbilityInfo_ENG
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
check('AbilityInfo: same row count, trailer', (len(ni), nt), (len(oi), ot))
check('AbilityInfo 14 = War Cry: immediate troop ability, 400 SP, power 15, needs nothing, tag, Enrage picture',
      ni[14][:3], ((14, 1, 0, 1, -1, -1, -1, 15, 400, 0, 0, -1, -1, -1, -1), '@(WarCry)', 'IL_ABL_ENRAGE_HEAL.TGA'))
check('AbilityInfo 14 = Enrage (row 7) apart from id and power', [v for i, v in enumerate(ni[14][0]) if i not in (0, 7)], [v for i, v in enumerate(oi[7][0]) if i not in (0, 7)])
check('AbilityInfo 10 still Fire at Will', ni[10][:3], ((10, 1, 0, 1, -1, -1, -1, 0, 0, 0, 0, 1, 1, -1, -1), '@(FireAtWill)', 'IL_ABL_DIRECT_ARROW.TGA'))
check('AbilityInfo: every other row byte-identical (Test 55: 20 = Elemental Assault, t27)', [i for i in range(len(oi)) if i not in (10, 14, 20) and oi[i][3] != ni[i][3]], [])
ol, olt = arows(open(os.path.join(SOX, 'ENG', 'AbilityInfo_ENG.sox'), 'rb').read(), 'N')
nl, nlt = arows(table('ENG\\AbilityInfo_ENG.sox'), 'N')
check('AbilityInfo_ENG 10 / 14 names', (nl[10][1], nl[14][0], nl[14][1], '15%' in nl[14][2] and '10%' in nl[14][2] and '15 seconds' in nl[14][2]), ('Fire at Will', (14,), 'War Cry', True))
check('AbilityInfo_ENG: every other row byte-identical, trailer', ([i for i in range(len(ol)) if i not in (10, 14, 20) and ol[i][3] != nl[i][3]], nlt), ([], olt))

# ---- mauler.c: hm_mesh
STOP = {}
def stop_at(addrs):
    def h(uc, a, size, u): STOP['at'] = a; uc.emu_stop()
    return [mu.hook_add(UC_HOOK_CODE, h, begin=x, end=x) for x in addrs]
FR = B + 0x200000; SLOT = B + 0x201000
def hm(char, idx, mesh, mesh1=-1):
    w32(FR + 8, char); w32(FR - 8, idx); w32(FR + 0x10, SLOT); w32(SLOT + 4, mesh); w32(SLOT + 0x10, mesh1)
    mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000); STOP.clear()
    hs = stop_at((0x6BB791, 0x6BB79B)); mu.emu_start(NM['hm_mesh'], RET, count=2000)
    for h_ in hs: mu.hook_del(h_)
    sg = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    return STOP.get('at'), sg(r32(SLOT + 4)), sg(r32(SLOT + 0x10)), mu.reg_read(UC_X86_REG_EDX) == SLOT, mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000
# Test 54: items land in the slot of their hand column - Rupert's hammer (type 54, hand 1) is in slot 1 (Test 53 looked at slot 0
# only, so the Barracks look was ignored); eqr_fix moves the look to slot 0 as its scaled copy and empties slot 1
for gm, om in ((42, 303), (198, 304), (199, 305), (211, 306), (212, 307)):
    check('hm_mesh: Mauler (70), Rupert hammer look %d in slot 1 (hand 1) -> slot 0 = its scaled copy %d, slot 1 emptied' % (gm, om), hm(70, 0, 0, gm), (0x6BB79B, om, -1, True, True))
check('hm_mesh: Mauler, look in slot 0 (older data) -> copy too', hm(70, 0, 198), (0x6BB79B, 304, -1, True, True))
check('hm_mesh: Mauler resolved twice (303 already in slot 0) stays', hm(70, 0, 305, -1), (0x6BB79B, 305, -1, True, True))
check('hm_mesh: Mauler with an old sword (28) or no item -> -1 = the K2A hammer 303', (hm(70, 0, 28), hm(70, 0, 0)), ((0x6BB79B, -1, -1, True, True), (0x6BB79B, -1, -1, True, True)))
check('hm_mesh: slots 1 / 2 (idx > 0) untouched', (hm(70, 1, 5, 7), hm(9, 2, 12, 7)), ((0x6BB79B, 5, 7, True, True), (0x6BB79B, 12, 7, True, True)))
check('hm_mesh: Knight (10) keeps the sword; mesh 0 -> the game\'s own "0 -> -1" path; Rupert (36) keeps his hammer', (hm(10, 0, 28, 5), hm(10, 0, 0), hm(36, 0, 0, 42)), ((0x6BB79B, 28, 5, True, True), (0x6BB791, 0, -1, True, True), (0x6BB791, 0, 42, True, True)))
check('hm_mesh: other characters (4, 69, 71) untouched', (hm(4, 0, 9, 11), hm(69, 0, 13, 135), hm(71, 0, 3)), ((0x6BB79B, 9, 11, True, True), (0x6BB79B, 13, 135, True, True), (0x6BB79B, 3, -1, True, True)))
# Test 54: the Javelineer's spear item (type 5, hand 0) is in slot 0 -> its look becomes the javelin in slot 1, slot 0 -> -1 (K2A sword)
check('hm_mesh: Javelineer (9) spear look 1 (12) -> javelin 308 in slot 1, slot 0 -> K2A sword', hm(9, 0, 12), (0x6BB79B, -1, 308, True, True))
check('hm_mesh: Javelineer spear look 2 (169) -> javelin 309', hm(9, 0, 169), (0x6BB79B, -1, 309, True, True))
check('hm_mesh: Javelineer with no item -> javelin 308', hm(9, 0, 0), (0x6BB79B, -1, 308, True, True))
check('hm_mesh: Javelineer resolved twice (sword 9 in slot 0, 309 in slot 1) stays', hm(9, 0, 9, 309), (0x6BB79B, -1, 309, True, True))
# ---- wc_act / wc_start
BM = B + 0x202000; REQ = B + 0x203000; TBL = B + 0x204000; TROOP = B + 0x205000; TROOP2 = B + 0x206000
w32(0xA62334, BM); w32(0xA62390, 1000); w32(NM['ls_logh'], 0)   # no log file in the emulator (ls_log is inlined into wc_start)
lsl = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: ret(0, 0), begin=NM['ls_log'], end=NM['ls_log'])
# the log line in wc_start (ls_log inlined): GetTickCount / WriteFile stubs (the harness's CreateFileA gives handle 0x66)
LOGW = []
w32(0x9881A4, STUBS + 0x40); w32(0x988140, STUBS + 0x50)
gtc = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: ret(0, 0), begin=STUBS + 0x40, end=STUBS + 0x40)
wfl = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (LOGW.append(bytes(mu.mem_read(arg(1), arg(2)))), ret(1, 0x14)), begin=STUBS + 0x50, end=STUBS + 0x50)
def act(aid, troop):
    w32(REQ, aid); w32(REQ + 4, troop); w32(FR + 8, REQ); w32(FR - 0x20, TBL)
    mu.reg_write(UC_X86_REG_EBP, FR); sp0 = STK + 0x80000; mu.reg_write(UC_X86_REG_ESP, sp0); STOP.clear()
    hs = stop_at((0x4887C0,)); mu.emu_start(NM['wc_act'], RET, count=100000)
    for h_ in hs: mu.hook_del(h_)
    esp = mu.reg_read(UC_X86_REG_ESP)
    return STOP.get('at'), r32(esp), r32(esp + 4), mu.reg_read(UC_X86_REG_ECX), mu.reg_read(UC_X86_REG_EBP) == FR, esp == sp0 - 8
def wc(): return r32(NM['wc_n']), [(r32(NM['wc_t'] + 4 * i), r32(NM['wc_end'] + 4 * i)) for i in range(r32(NM['wc_n']))]
run(NM['afw_reset'])
check('afw_reset clears the cry list', (r32(NM['wc_n']), r32(NM['wc_bm'])), (0, 0))
check('wc_act Enrage (7): row 7 to 0x4887C0, back to 0x4842E9, ecx = table, no cry', (act(7, TROOP), wc()), ((0x4887C0, 0x4842E9, 7, TBL, True, True), (0, [])))
check('wc_act War Cry (14): row 14 (power 15) to 0x4887C0, cry until update 1450', (act(14, TROOP), wc()), ((0x4887C0, 0x4842E9, 14, TBL, True, True), (1, [(TROOP, 1450)])))
w32(0xA62390, 1200); act(14, TROOP)
check('War Cry again while the cry lasts: no refresh', wc(), (1, [(TROOP, 1450)]))
act(14, TROOP2)
check('a second troop gets its own cry', wc(), (2, [(TROOP, 1450), (TROOP2, 1650)]))
w32(0xA62390, 1450); act(14, TROOP)
check('War Cry after the cry ended: a new 15 s', wc(), (2, [(TROOP, 1900), (TROOP2, 1650)]))
# ---- wc_upd / wc_tick (TroopBuffTracker::Update stubbed: attack factor +0x58 = 1.0)
ST = B + 0x207000; ST2 = B + 0x208000; ST3 = B + 0x209000
upd = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (mu.mem_write(mu.reg_read(UC_X86_REG_ECX) + 0x58, struct.pack('<f', 1.0)), ret(0, 0)), begin=0x49A790, end=0x49A790)
def up(st, troop):
    w32(st, troop); mu.reg_write(UC_X86_REG_ECX, st); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000 - 4); w32(STK + 0x80000 - 4, RET)
    mu.emu_start(NM['wc_upd'], RET, count=100000)
    return round(struct.unpack('<f', mu.mem_read(st + 0x58, 4))[0], 4), mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000, mu.reg_read(UC_X86_REG_ECX) == st
w32(0xA62390, 1600)
check('wc_upd: crying troops x1.1, others x1.0; stack and ecx kept', (up(ST, TROOP), up(ST2, TROOP2), up(ST3, B + 0x20A000)), ((1.1, True, True), (1.1, True, True), (1.0, True, True)))
w32(0xA62390, 1650)
check('wc_upd: the cry ends after 450 updates (troop 2 at 1650), troop 1 still on', (up(ST, TROOP), up(ST2, TROOP2)), ((1.1, True, True), (1.0, True, True)))
w32(0xA62334, BM + 0x100)
check('wc_upd: a new battle (other battle manager) drops the list', (up(ST, TROOP), r32(NM['wc_n'])), ((1.0, True, True), 0))
w32(0xA62334, BM)
check('wc_start logs each new cry to the net log', [l.split(b'] ')[-1].strip() for l in LOGW][:2], [b'war cry (turn 1000)', b'war cry (turn 1200)'])
mu.hook_del(upd); mu.hook_del(lsl); mu.hook_del(gtc); mu.hook_del(wfl)
# ---- built exe: patch sites
import pefile, capstone
pe = pefile.PE(EXE, fast_load=True)
def rd(va, n_): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + n_]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def first(va): i = next(md.disasm(rd(va, 16), va)); return i.mnemonic, int(i.op_str, 16)
check('exe: 0x6BB788 -> hm_mesh, 0x4842DF -> wc_act, 0x55FCC7 calls wc_upd', (first(0x6BB788), first(0x4842DF), first(0x55FCC7)),
      (('jmp', NM['hm_mesh']), ('jmp', NM['wc_act']), ('call', NM['wc_upd'])))
jt = struct.unpack('<30I', rd(0x48C57C, 120))
check('exe: ability factory jump table - 14 -> Enrage\'s case 0x48BDB7, 7 unchanged, 10 still default', (jt[14 - 6], jt[7 - 6], jt[10 - 6]), (0x48BDB7, 0x48BDB7, 0x48C4A5))
check('exe: the Enrage case builds KufAbility_Enrage (0x484230)', [i.op_str for i in md.disasm(rd(0x48BDB7, 0x30), 0x48BDB7) if i.mnemonic == 'call'][:2], ['0x8d5e88', '0x484230'])
# ---- files
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); sys.path.insert(0, os.path.join(ROOT, 'tools/looks'))
import mauler_gen as mg, orc_archer_gen as og, pack, saf
A = os.path.join(ROOT, 'assets/mauler/units'); P = pack.Pack('/mnt/user-data/uploads/data1.dat')
hum = P.read('C_HUMAN.SAF'); new = open(os.path.join(A, 'C_HUMAN.SAF'), 'rb').read()
na0, nb0, r0 = og.saf_raw(hum); na1, nb1, r1 = og.saf_raw(new)
check('C_HUMAN.SAF: 142 + 14 motions, 22 bones, header', (na0, na1, nb0, nb1, new[:0x20] == hum[:0x20], new[0x2C:0x34] == hum[0x2C:0x34]), (142, 156, 22, 22, True, True))
check('C_HUMAN.SAF: motions 0-141 byte-identical on every bone', all(a[1] == b[1] and a[2][:142] == b[2][:142] for a, b in zip(r0, r1)), True)
frR, R = saf.read_saf(P.read('C_RUPERT.SAF')); fr1, H1 = saf.read_saf(new)
check('C_HUMAN.SAF 142-155 = Rupert motions %s, same frame counts' % mg.MOTS, fr1[142:], [frR[m] for m in mg.MOTS])
Rn = {b['name']: b for b in R}; Hn = {b['name']: b for b in H1}
import numpy as np
def q(b, m, f): return og.local(b, m, f)[1]
errs = [abs(abs(float(np.dot(q(Hn[nm], 142 + i, f), q(Rn[nm], m, f) / np.linalg.norm(q(Rn[nm], m, f))))) - 1) for i, m in enumerate(mg.MOTS) for nm in ('Bip01 L Hand', 'Bip01 Spine1', 'Bip01 R Thigh') for f in (0, frR[m] // 2)]
check('retarget: human bones take Rupert\'s local rotations', max(errs) < 1e-5, True)
rt = [(og.local(Hn['Bip01'], 150, f)[0], og.local(Rn['Bip01'], 13, f)[0]) for f in (0, 60, 118)]
check('retarget: root = Rupert\'s x 94.9/110.6 (lunge kept: motion 13 ends ~334 forward)', (all(np.allclose(a, b * mg.SC, atol=1e-3) for a, b in rt), round(float(rt[2][0][2])), round(float(rt[2][1][2]) * mg.SC)), (True, 334, 334))
k = og.read_k2a(open(os.path.join(A, 'C_HUMAN_MAULER.K2A'), 'rb').read())
kn_ = og.read_k2a(open('/tmp/ua/Units/C_HUMAN_KNIGHT.K2A', 'rb').read())
check('K2A: hammer word = mesh 303, attach at spawn, bone 11 (Bip01 L Hand)', (k['eq'], H1[11]['name']), ([(303 << 16) | (8 << 12) | 11], 'Bip01 L Hand'))
ops = lambda vs: [struct.unpack_from('<b', e, 3)[0] for ln, ev in vs for e in ev]
mot = lambda vs: [struct.unpack_from('<i', e, 4)[0] for ln, ev in vs for e in ev if struct.unpack_from('<b', e, 3)[0] == 0]
check('K2A: every PLAY_MOTION inside the 156 motions', max(og.motions_of(k)), 155)
check('K2A: attacks 0x0C / 0x0D = Rupert\'s two AI moves (motions 13, 25 -> 150, 154), special 0x10 = 150', (mot(k['slots'][0x0C]), mot(k['slots'][0x0D]), mot(k['slots'][0x10])), ([150, 154], [150, 154], [150]))
check('K2A: every slot the Knight has is filled', [s for s in range(60) if kn_['slots'][s] and not k['slots'][s]], [])
check('K2A: deaths 0x1A-0x1E end the unit (DEATH_DONE)', [s for s in range(0x1A, 0x1F) if not all(0x0D in ops([v]) for v in k['slots'][s])], [])
check('K2A: no hero-only events left (unit events, trails, rumble, camera shake, 2-D sound) and no chain to an empty slot',
      (sorted({o for s in range(60) if s in mg.RUP_SLOTS or s == 0x0C for o in ops(k['slots'][s]) if o in mg.DROP}),
       [s for s in range(60) for ln, ev in k['slots'][s] for e in ev if struct.unpack_from('<b', e, 3)[0] == 8 and not k['slots'][struct.unpack_from('<i', e, 4)[0]]]), ([], []))
hits = [struct.unpack('<8h', bytes(e[4:20])) for ln, ev in k['slots'][0x0D] for e in ev if e[3] == 3]
rhits = [struct.unpack('<8h', bytes(e[4:20])) for ln, ev in og.read_k2a(open('/tmp/ua/Units/C_RUPERT.K2A', 'rb').read())['slots'][0x0D] for e in ev if e[3] == 3]
check('K2A: hit reach / radius x 0.858 (hammer and body scaled alike), damage and knock-back kept', [(h[3], h[5], h[2], h[6]) for h in hits],
      [(round(r[3] * mg.SC), round(r[5] * mg.SC), r[2], r[6]) for r in rhits])
check('K2A: knight slots kept as they are (0x16 0x18 0x19 0x1B-0x1E 0x39-0x3B)', [s for s in (0x16, 0x18, 0x19, 0x1B, 0x1C, 0x1D, 0x1E, 0x39, 0x3A, 0x3B) if [(ln, [bytes(e) for e in ev]) for ln, ev in k['slots'][s]] != [(ln, [bytes(e) for e in ev]) for ln, ev in kn_['slots'][s]]], [])
snd = sorted({struct.unpack_from('<i', e, 4)[0] for vs in k['slots'] for ln, ev in vs for e in ev if e[3] == 1})
check('K2A: sounds only from the Knight\'s set (no Rupert voice 226 / 227)', (k['snd'], 226 in snd or 227 in snd or 55 in snd), ([9], False))
from elf_gen import walk
for gm, om, gf, of in mg.HAMMERS:
    hs = P.read(gf + '.SMFX'); hn = open(os.path.join(A, of + '.SMFX'), 'rb').read()
    o0, _ = walk(hs); o1, _ = walk(hn)
    ok = len(o0) == len(o1) and len(hn) == len(hs)
    for a0, a1 in zip(o0, o1):
        v0 = np.frombuffer(hs[a0['vb_off']:a0['vb_off'] + a0['V'] * a0['stride']], np.float32).reshape(a0['V'], -1)
        v1 = np.frombuffer(hn[a1['vb_off']:a1['vb_off'] + a1['V'] * a1['stride']], np.float32).reshape(a1['V'], -1)
        ok = ok and np.allclose(v1[:, :3], v0[:, :3] * mg.HAMMER, atol=1e-4) and np.array_equal(v1[:, 3:], v0[:, 3:])
    check('%s.SMFX (%d) = %s (%d) x 0.858, the rest as is' % (of, om, gf, gm), ok, True)
lines = lambda b: b.decode('latin1').replace('\r\n', '\n').strip().split('\n')
gu = lines(open('/tmp/ua/Units/K2UnitJob.txt', 'rb').read()); nu = lines(open(os.path.join(A, 'K2UnitJob.txt'), 'rb').read())
check('K2UnitJob.txt: 70 rows = the game\'s, row 20 Sand-Stalkers (Orc body), + row 69 Human body C_HUMAN_MAULER.K2A',
      (nu[0], [l for l in nu[1:] if l not in gu[1:]], [l for l in gu[1:] if l not in nu[1:]]), ('70', ['20\t1\tC_ORC_ARCHER.K2A', '69\t0\tC_HUMAN_MAULER.K2A'], ['20\t5\tC_ELF_ARCHER_HORSE.K2A']))
gw = lines(open('/tmp/ua/Units/WeaponList.txt', 'rb').read()); nw = lines(open(os.path.join(A, 'WeaponList.txt'), 'rb').read())
check('WeaponList.txt: the game\'s + 303-307 E_HS_MAULER*.SMF + 311-313 the axes (Test 55)', (nw[0], nw[1:-8] == gw[1:], nw[-8:]), ('166', True, ['303\tE_HS_MAULER.SMF', '304\tE_HS_MAULER02.SMF', '305\tE_HS_MAULER04.SMF', '306\tE_HS_MAULER03.SMF', '307\tE_HS_MAULER05.SMF', '311\tE_HS_MAULER_AX.SMF', '312\tE_HS_MAULER_DX.SMF', '313\tE_HS_MAULER_DX2.SMF']))
# ---- Test 55: the two-handed axe (USER 14:11, Iddy)
ga = P.read('E_HU_2S2_R.SMFX'); na_ = open(os.path.join(A, 'E_HS_MAULER_AX.SMFX'), 'rb').read()
o0, _ = walk(ga); o1, _ = walk(na_); ok = len(o0) == len(o1) and len(na_) == len(ga); R_ = np.diag([1.0, -1.0, -1.0])
for a0, a1 in zip(o0, o1):
    v0 = np.frombuffer(ga[a0['vb_off']:a0['vb_off'] + a0['V'] * a0['stride']], np.float32).reshape(a0['V'], -1)
    v1 = np.frombuffer(na_[a1['vb_off']:a1['vb_off'] + a1['V'] * a1['stride']], np.float32).reshape(a1['V'], -1)
    ok = ok and np.allclose(v1[:, :3], (v0[:, :3] @ R_.T) * 1.2, atol=1e-3) and np.allclose(v1[:, 3:6], v0[:, 3:6] @ R_.T, atol=1e-5) and np.array_equal(v1[:, 6:], v0[:, 6:])
check('E_HS_MAULER_AX.SMFX (311) = the Knight\'s two-handed axe E_HU_2S2_R (163) turned 180 deg about X and x 1.2 (normals turned, UVs kept)', ok, True)
va = np.concatenate([np.frombuffer(na_[a1['vb_off']:a1['vb_off'] + a1['V'] * a1['stride']], np.float32).reshape(a1['V'], -1)[:, :3] for a1 in o1])
vh = np.concatenate([np.frombuffer(open(os.path.join(A, 'E_HS_MAULER.SMFX'), 'rb').read()[a1['vb_off']:a1['vb_off'] + a1['V'] * a1['stride']], np.float32).reshape(a1['V'], -1)[:, :3] for a1 in walk(open(os.path.join(A, 'E_HS_MAULER.SMFX'), 'rb').read())[0]])
check('axe: head end on the hammer\'s side of the grip (-Y), grip-to-head like the hammer\'s (147 vs 149)', (round(-va[:, 1].min()), round(-vh[:, 1].min()), bool(va[:, 1].max() < 40)), (147, 149, True))
check('hm_mesh: Mauler with the axe look (163) in slot 1 -> slot 0 = 311, slot 1 emptied; resolved twice stays', (hm(70, 0, 0, 163), hm(70, 0, 311, -1)), ((0x6BB79B, 311, -1, True, True), (0x6BB79B, 311, -1, True, True)))
check('hm_mesh: a Knight (10) / Rupert (36) with the axe 163 keeps the game\'s mesh', (hm(10, 0, 163, -1), hm(36, 0, 0, 163)), ((0x6BB79B, 163, -1, True, True), (0x6BB791, 0, 163, True, True)))
IT = B + 0x207000
def ren(var):
    mu.mem_write(IT, b'\0' * 0xC0); mu.mem_write(IT + 0x0C, struct.pack('<h', var)); mu.mem_write(IT + 0x40, b'old\0')
    hk = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: ret(0, 8), begin=0x4B79E0, end=0x4B79E0)   # the game's namer (thiscall, 2 args)
    run(NM['lk_rename_c'], (0x1111, IT, 0x2222)); mu.hook_del(hk)
    return bytes(mu.mem_read(IT + 0x40, 32)).split(b'\0')[0].decode()
check('lk_rename_c: the axe items (variants 0x4E10-0x4E12) are named; a hammer look and 0x4E13 keep the game\'s name', (ren(0x4E10), ren(0x4E11), ren(0x4E12), ren(0), ren(0x4E13)), ('Two-Handed Axe', 'Dwarven Long Axe', 'Dwarven Long Twin Axe', 'old', 'old'))
for gm, om, gf, of, h0 in mg.DWARF:
    gd = P.read(gf + '.SMFX'); nd = open(os.path.join(A, of + '.SMFX'), 'rb').read(); o0, _ = walk(gd); o1, _ = walk(nd)
    v0 = np.concatenate([np.frombuffer(gd[a0['vb_off']:a0['vb_off'] + a0['V'] * a0['stride']], np.float32).reshape(a0['V'], -1) for a0 in o0])
    v1 = np.concatenate([np.frombuffer(nd[a1['vb_off']:a1['vb_off'] + a1['V'] * a1['stride']], np.float32).reshape(a1['V'], -1) for a1 in o1])
    y = v0[:, 1]; hd = y >= h0
    wy = -np.where(y < 0, y * 2, np.where(hd, mg.DW_H0 + (y - h0) * mg.DW_K, y * mg.DW_H0 / h0))
    wx = np.where(hd, mg.DW_XC + (v0[:, 0] - mg.DW_XC) * mg.DW_K, v0[:, 0]); wz = -np.where(hd, v0[:, 2] * mg.DW_K, v0[:, 2])
    check('%s (%d) = %s (%d) long-handled: head from %d at 89.5 x1.3, butt x2, turned like the axe; normals turned, UVs kept; head end 145 / butt 33-34 like the axe' % (of, om, gf, gm, h0),
          (len(nd) == len(gd), np.allclose(v1[:, 0], wx, atol=1e-3) and np.allclose(v1[:, 1], wy, atol=1e-3) and np.allclose(v1[:, 2], wz, atol=1e-3),
           np.allclose(v1[:, 3:6], v0[:, 3:6] * [1, -1, -1], atol=1e-5), np.array_equal(v1[:, 6:], v0[:, 6:]), round(-v1[:, 1].min()), 33 <= round(v1[:, 1].max()) <= 34),
          (True, True, True, True, 145, True))
    check('hm_mesh: Mauler with the dwarf axe look %d -> %d; a Dwarf soldier (53) keeps %d' % (gm, om, gm), (hm(70, 0, 0, gm), hm(53, 0, gm, -1)), ((0x6BB79B, om, -1, True, True), (0x6BB79B, gm, -1, True, True)))
for v_ in (19985, 19986):
    d_ = open(os.path.join(ROOT, 'assets/itemimage/E_HS_RP_R%d.dds' % v_), 'rb').read()
    check('ItemImage E_HS_RP_R%d.dds: 128 x 128 DXT1, 8320 bytes like the game\'s pictures' % v_, (d_[84:88], struct.unpack_from('<2I', d_, 12), len(d_)), (b'DXT1', (128, 128), 8320))
gi = pack.Pack('/mnt/user-data/uploads/a33c38e3-data4.dat').read('e_hu_2s01.dds', folder='data\\interface\\itemimage\\')
check('ItemImage E_HS_RP_R19984.dds (type 54 model + variant 0x4E10) = the game\'s picture of the axe look (e_hu_2s01)', open(os.path.join(ROOT, 'assets/itemimage/E_HS_RP_R19984.dds'), 'rb').read() == gi, True)
print('heavy maulers: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
