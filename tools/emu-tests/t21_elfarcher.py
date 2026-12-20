"""t21 - Test 51 Elf Archer and team-coloured light elves. Runs the built exe's real code:
  - ea_variants: the Elf body type (via K2UnitJob 14) gets looks 8-10 = C_HL_EA0-2.SMF (mesh slots 1089-1091), the Human Elf
    Leader body type (K2UnitJob 46) looks 3-5 = C_HL_EW0-2.SMF (1092-1094); a second call changes nothing; a body type that is not
    the expected one (other first mesh / other size) is left alone;
  - nj_look and the soldier hook at 0x55D354 (ogre_var stub): job 65 soldiers wear 8-10, job 57 3-5, other jobs unchanged, the
    Ogre colours still work;
  - lk_pre_c (preload 0x6BB010, stubbed + recorded): an Elf / Human Elf Leader model also queues the three elf looks, nothing
    for other models, nothing when the record already carries one of them, nothing while lk_force is set;
  - lk_view_c (view build 0x82BF10 stubbed): an elf look that is not loaded falls back to the plain look;
  - Barracks (eq_fill) and look_sync: Elf Archer (job 65, Longbow armour A_HU_LI) offered only the three light-elf looks, the
    Dark Elves (body 2 too) never those; Elf Warrior (job 57, armour A_HL_EL = type 49) offered its three; look_sync keeps each
    job's looks and gives the elf jobs their first look for any other armour."""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
mu.mem_map(0, 0x1000)
B = 0x2E000000; mu.mem_map(B, 0x400000)
HEAP = [B + 0x200000]
MGR, SHOP, INFO, TBLO, PROF, TROOP, TI, REC = B, B + 0x1000, B + 0x10000, B + 0x40000, B + 0x50000, B + 0x60000, B + 0x70000, B + 0x80000
BT, JR = B + 0x90000, B + 0xA0000
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, k=128): return bytes(mu.mem_read(a, k)).split(b'\0')[0].decode('latin1')
def s16(a): return struct.unpack('<h', bytes(mu.mem_read(a, 2)))[0]
def fmt(f, ap):
    out = ''; i = 0
    while i < len(f):
        if f[i] == '%' and f[i + 1] == 's': out += cstr(r32(ap)); ap += 4; i += 2
        else: out += f[i]; i += 1
    return out
# ---- fake body types: K2UnitJob uj -> record (+0x24 body type), body type row (+0x8c vector of 0x44-byte {id, name[64]}) ----
UJ_TYPE = {14: 2, 13: 2, 46: 29, 0: 0, 36: 21}
def mk_bodies(elf_first='C_DU_EL.SMF', elf_n=8, hel_n=3):
    for k, (uj, ty) in enumerate(sorted(UJ_TYPE.items())): w32(JR + uj * 0x40 + 0x24, ty)
    def vec(row, names):
        buf = HEAP[0]; HEAP[0] += len(names) * 0x44 + 16
        for i, (sid, nm) in enumerate(names):
            mu.mem_write(buf + i * 0x44, struct.pack('<i', sid) + nm.encode() + b'\0' * (64 - len(nm)))
        rec = BT + row * 0x100; w32(rec + 0x8c, buf); w32(rec + 0x90, buf + len(names) * 0x44); w32(rec + 0x94, buf + len(names) * 0x44)
    vec(2, [(17, elf_first)] + [(100 + i, 'C_DL_X%d.SMF' % i) for i in range(elf_n - 1)])
    vec(29, [(75, 'C_HL_E00.SMF'), (98, 'C_HL_E01.SMF'), (102, 'C_HL_E02.SMF')][:hel_n])
def variants(row):
    rec = BT + row * 0x100; b, e = r32(rec + 0x8c), r32(rec + 0x90)
    return [(struct.unpack('<i', bytes(mu.mem_read(b + i * 0x44, 4)))[0], cstr(b + i * 0x44 + 4, 64)) for i in range((e - b) // 0x44)]
pre = []; view_loaded = set(); lists = {}; names = []; troops = []
def hook(uc, a, size, u):
    ecx = mu.reg_read(UC_X86_REG_ECX)
    if a == 0x6A4820: ret(MGR, 0)
    elif a == 0x6C30D0: ret(BT + UJ_TYPE.get(arg(0), 0) * 0x100, 4)
    elif a == 0x6C3010: ret(JR + arg(0) * 0x40, 4)
    elif a == 0x8D5E88: k = (arg(0) + 15) & ~15; p = HEAP[0]; HEAP[0] += k; ret(p, 0)
    elif a == 0x8D5EB8: ret(0, 0)
    elif a == 0x6BB010: pre.append((arg(0), arg(1), arg(2))); ret(0, 0x14)
    elif a == 0x6A3F90: ret(0, 0)                                                                # not Live
    elif a == 0x82BF10:
        uj, lk = arg(0), arg(1); ret(-1 if (uj, lk) not in view_loaded else 1000 + lk, 0)
    elif a == 0x4BA0F0: ret(len(lists.get(ecx, [])), 0)
    elif a == 0x4B9670: p = HEAP[0]; HEAP[0] += 16; w32(p, lists[ecx][arg(0)]); ret(p, 4)
    elif a == 0x4B9DC0: lists[ecx] = []; ret(0, 0)
    elif a == 0x4BA0D0: lists.setdefault(ecx, []).append(r32(arg(0))); ret(0, 4)
    elif a == 0x4B95F0: ret(ecx, 0)
    elif a == 0x4B79E0: it = arg(0); names.append(s16(it + 0x0C)); mu.mem_write(it + 0x40, b'Game Name\0'); ret(0, 8)
    elif a == 0x4321A0: d = fmt(cstr(arg(1)), sp() + 12).encode() + b'\0'; mu.mem_write(arg(0), d); ret(len(d) - 1, 0)
    elif a == 0x6B6D70: ret(TI, 0)
    elif a == 0x4372D0: ret(PROF, 0)
    elif a == 0x6B1D30: ret(len(troops) if ecx == PROF + 0x1dc + 0x30 else 0, 0)
    elif a == 0x554050: p = HEAP[0]; HEAP[0] += 16; w32(p, troops[arg(0)]); ret(p, 4)
for x in (0x6A4820, 0x6C30D0, 0x6C3010, 0x8D5E88, 0x8D5EB8, 0x6BB010, 0x6A3F90, 0x82BF10, 0x4BA0F0, 0x4B9670, 0x4B9DC0, 0x4BA0D0,
          0x4B95F0, 0x4B79E0, 0x4321A0, 0x6B6D70, 0x4372D0, 0x6B1D30, 0x554050):
    mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
def nolog(uc, a, size, u): ret(0, 0)
mu.hook_add(UC_HOOK_CODE, nolog, begin=NM['ls_log'], end=NM['ls_log'])   # logging: straight back (cdecl)
# ls_log is also inlined: its imports get stubs - CreateFileA -> INVALID_HANDLE (no log file), 0x988140 -> 1, GetTickCount -> 0
STUBS = B + 0xC0000
mu.mem_write(STUBS, bytes.fromhex('b8ffffffffc21c00') + bytes.fromhex('b801000000c21400') + bytes.fromhex('31c0c3'))
w32(0x988134, STUBS); w32(0x988140, STUBS + 8); w32(0x9881A4, STUBS + 16)
def run(fn, args=(), ecx=0, edx=0):
    s_ = STK + 0x80000
    for x in reversed(args): s_ -= 4; w32(s_, x & 0xFFFFFFFF)
    s_ -= 4; w32(s_, RET); mu.reg_write(UC_X86_REG_ESP, s_); mu.reg_write(UC_X86_REG_ECX, ecx); mu.reg_write(UC_X86_REG_EDX, edx)
    mu.reg_write(UC_X86_REG_EBP, STK + 0x90000)
    try: mu.emu_start(fn, RET, count=50000000)
    except UcError as e:
        print('EMU ERROR', e, 'eip', hex(mu.reg_read(UC_X86_REG_EIP)), 'esp', hex(mu.reg_read(UC_X86_REG_ESP)), 'ebp', hex(mu.reg_read(UC_X86_REG_EBP)), 'ecx', hex(mu.reg_read(UC_X86_REG_ECX))); raise
    return mu.reg_read(UC_X86_REG_EAX), mu.reg_read(UC_X86_REG_EDX)
# ---------------- ea_variants ----------------
mk_bodies()
run(NM['ea_variants'])
EA = [(1089, 'C_HL_EA0.SMF'), (1090, 'C_HL_EA1.SMF'), (1091, 'C_HL_EA2.SMF')]
EW = [(1092, 'C_HL_EW0.SMF'), (1093, 'C_HL_EW1.SMF'), (1094, 'C_HL_EW2.SMF')]
v2, v29 = variants(2), variants(29)
check('Elf body: 8 looks kept + Elf Archer looks 8-10 (+ the Arein looks 11-13, t36)', (len(v2), v2[0], v2[8:11]), (14, (17, 'C_DU_EL.SMF'), EA))
check('Human Elf Leader body: 3 looks kept + Elf Warrior looks 3-5 (+ Arein 6-8, t36)', (v29[:3], v29[3:6]), ([(75, 'C_HL_E00.SMF'), (98, 'C_HL_E01.SMF'), (102, 'C_HL_E02.SMF')], EW))
b2 = r32(BT + 2 * 0x100 + 0x8c); run(NM['ea_variants'])
check('second call: nothing changes', (r32(BT + 2 * 0x100 + 0x8c), variants(2), variants(29)), (b2, v2, v29))
mk_bodies(elf_first='C_SOMETHING.SMF'); run(NM['ea_variants'])
check('a body type whose first mesh is not C_DU_EL is left alone', len(variants(2)), 8)
mk_bodies(elf_n=9); run(NM['ea_variants'])
check('an Elf body type of another size is left alone', len(variants(2)), 9)
for uj, ty in ((14, 2), (13, 2), (46, 29), (0, 0)):
    check('ea_body(%d)' % uj, run(NM['ea_body'], (uj,))[0], ty)
mk_bodies(); run(NM['ea_variants'])
# ---------------- nj_look / soldier hook ----------------
def rec(job, look, ch=17):
    mu.mem_write(REC, bytes(0x200)); struct.pack_into
    mu.mem_write(REC + 0x194, struct.pack('<hh', ch, look)); mu.mem_write(REC + 0x1c4, struct.pack('<h', job)); mu.mem_write(REC + 0x52, b'\x00')
for job, looks, want in ((65, [0, 1, 2, 5, 7, 8, 9, 10, 11, 13, 14, -1], [8, 9, 10, 8, 8, 8, 9, 10, 11, 13, 8, 8]),   # + the Arein looks 11-13 (t36)
                         (57, [0, 1, 2, 3, 4, 5, 6, 8, 9], [3, 4, 5, 3, 4, 5, 6, 8, 3]),                               # + 6-8
                         (18, [0, 1, 4, 8], [0, 1, 4, 8]), (1, [0, 1], [0, 1])):
    got = []
    for lk in looks: rec(job, lk); got.append(struct.unpack('<i', struct.pack('<I', run(NM['nj_look'], (REC, lk))[0]))[0])
    check('nj_look job %d' % job, got, want)
# the hook itself: call at 0x55D354 -> kuf stub (ogre_var) -> nj_look; edx = the soldier's look
op = bytes(mu.mem_read(0x55D354, 5)); check('0x55D354 patched to a call', op[0], 0xE8)
stub = (0x55D354 + 5 + struct.unpack('<i', op[1:5])[0]) & 0xFFFFFFFF
for job, ch, lk, want in ((65, 17, 0, 8), (65, 17, 2, 10), (57, 45, 1, 4), (18, 17, 0, 0), (5, 1, 3, 3)):
    rec(job, lk, ch); _, edx = run(stub, (), ecx=REC)
    check('soldier hook: job %d char %d look %d' % (job, ch, lk), edx, want)
ogre = set()
for s in range(12):
    rec(27, 0, 26); mu.mem_write(REC + 0x52, bytes([s % 3])); mu.mem_write(STK + 0x90000 - 0x14, struct.pack('<i', s))
    _, edx = run(stub, (), ecx=REC); ogre.add(edx)
check('soldier hook: Ogre soldiers still get colours 1-3', sorted(ogre) and set(ogre) <= {1, 2, 3}, True)
# ---------------- preload ----------------
SELF = B + 0xB0000; A = B + 0xB1000
def preload(uj, look, ch=17, force=0):
    w32(NM['lk_force'], force); pre.clear()
    mu.mem_write(A, struct.pack('<5i', uj, look, ch, 0, 0)); run(NM['lk_pre_c'], (SELF, A))
    return [p[1] for p in pre if p[0] == uj], r32(NM['lk_force'])
check('preload: Dark Elf Archer model (14) look 0 also queues 8-10', preload(14, 0), ([8, 9, 10], 0))
check('preload: its sword set (13) too', preload(13, 1), ([8, 9, 10], 0))
check('preload: record already in an elf look: nothing more', preload(14, 9), ([], 0))
check('preload: Human Elf Leader model (46) look 0 queues 3-5', preload(46, 0, 45), ([3, 4, 5], 0))
check('preload: Human Elf Leader look 4: nothing more', preload(46, 4, 45), ([], 0))
check('preload: a human model (0): nothing', preload(0, 0, 1), ([], 0))
check('preload: inside a forced preload: nothing', preload(14, 0, 17, 1), ([], 1))
# ---------------- view build fallback ----------------
w32(NM['lk_force'], 0)
for uj, lk, loaded, want in ((14, 8, {(14, 8)}, 1008), (14, 9, {(14, 0)}, 1000), (46, 4, {(46, 1)}, 1001), (46, 4, {(46, 4)}, 1004),
                             (14, 4, {(14, 0)}, -1), (0, 8, {(0, 0)}, -1)):
    view_loaded.clear(); view_loaded.update(loaded)
    got = struct.unpack('<i', struct.pack('<I', run(NM['lk_view_c'], (0, uj, lk))[0]))[0]
    check('view: model %d look %d (loaded %s)' % (uj, lk, sorted(loaded)), got, want)
# ---------------- Barracks + look_sync ----------------
w32(0xA75198 + 0x5B4, TBLO); w32(TBLO, INFO)
RANGE = {65: (16, 16), 57: (49, 49), 18: (35, 36), 1: (16, 16), 5: (18, 18)}
w32(TI, TI + 0x100)
for j in range(80): mu.mem_write(TI + 0x100 + j * 0x18, struct.pack('<6i', -1, -1, -1, -1, *RANGE.get(j, (-1, -1))))
def shop(job, type_):
    mu.mem_write(TROOP, bytes(0x600)); w32(TROOP + 0x48, job); names.clear()
    lst = SHOP + type_ * 0x14; lists[lst] = []
    run(NM['eq_fill'], (SHOP, type_, TROOP))
    return [(s16(i + 0x0C), cstr(i + 0x40)) for i in lists[lst] if s16(i + 0x0C) >= 0x4C00]
L3 = ['Golden Braid Elf', 'Leaf Clasp Elf', 'Antler Crown Elf']
check('Elf Archer (65) Barracks: the three light-elf looks (+ the Arein three, t36)', shop(65, 16)[:3], [(0x4C00 + 32 + 8 + k, L3[k]) for k in range(3)])
check('Dark Elf Archer (18): its own five looks, no light-elf ones', [nm for v, nm in shop(18, 35)],
      ['Gilded Crown Elf', 'Black Crown Elf', 'Crested Helm Elf', 'Beaked Helm Elf', 'Plumed Helm Elf'])
check('Elf Warrior (57) Barracks, armour A_HL_EL (49): its three looks (+ the Arein three, t36)', shop(57, 49)[:3], [(0x4C00 + 29 * 16 + 3 + k, L3[k]) for k in range(3)])
check('Knight (5) offered type 49: no elf looks', shop(5, 49), [])
check('Longbow (1): the human looks as before (Test 50), none of the elf ones', [v - 0x4C00 for v, nm in shop(1, 16)], list(range(3, 13)))
def mk_troop(addr, job, variant=None, grade=0, slot=5, type_=16, eqs=(-1, -1)):
    mu.mem_write(addr, bytes(0x600)); w32(addr + 0x48, job)
    for k in range(6): w32(addr + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0) + 4, 0xFFFFFFFF)
    for k, t in enumerate(eqs): w32(addr + 0x88 + k * 0xc0 + 4, t & 0xFFFFFFFF)
    it = addr + (0x88 + slot * 0xc0 if slot < 3 else 0x2c8 + (slot - 3) * 0xc0)
    w32(it + 4, type_); mu.mem_write(it + 0x0A, struct.pack('<hh', grade, variant if variant is not None else 0))
    return addr
EWEQ = (43, 94, 49)   # slot0 sword, slot1, troop armour A_HL_EL (plain) - what njeq_fix wants
cases = [   # job, variant, grade, slot, type, equipment, expected look
    (65, 0x4C00 + 32 + 9, 0, 5, 16, (-1, -1), 9, 'Elf Archer + Leaf Clasp Elf'),
    (65, None, 0, 5, 16, (-1, -1), 8, 'Elf Archer + plain Longbow armour -> first light-elf look'),
    (65, 0x4C00 + 32 + 4, 0, 5, 16, (-1, -1), 8, 'Elf Archer + a Dark Elf helmet look (storehouse) -> its first look'),
    (18, 0x4C00 + 32 + 9, 0, 5, 35, (-1, -1), 0, 'Dark Elf Archer + a light-elf look item -> look 0'),
    (18, 0x4C00 + 32 + 5, 0, 5, 35, (-1, -1), 5, 'Dark Elf Archer + Crested Helm Elf (unchanged)'),
    (57, 0x4C00 + 29 * 16 + 4, 0, 2, 49, EWEQ, 4, 'Elf Warrior + Leaf Clasp Elf (armour slot)'),
    (57, None, 0, 2, 49, EWEQ, 3, 'Elf Warrior + plain elf armour -> team-coloured look 3'),
    (57, 0x4C00 + 29 * 16 + 5, 0, 5, 49, EWEQ, 5, 'Elf Warrior: a look item on the officer armour page (58h: counts when the troop page has none)'),
    (2, None, 0, 5, 15, (-1, -1), 0, 'Infantry + plain armour (unchanged)'),
]
troops[:] = [mk_troop(PROF + 0x1000 + i * 0x700, j, v, g, s, t, e) for i, (j, v, g, s, t, e, want, nm) in enumerate(cases)]
for t in troops: w32(t + 0x38, 99)
mk_bodies(); run(NM['look_sync'])
for t, (j, v, g, s, ty, e, want, nm) in zip(troops, cases): check('look_sync: ' + nm, r32(t + 0x38), want)
check('look_sync added the looks first', len(variants(2)), 14)   # + the Arein looks 11-13
# Test 58h (USER 22:17, Iddy: gold armour on the High Knights came out blue): an Arein High Knight (job 71) with an Arein armour item
# (key 30, A_HL_EL type 49) in its armour page (item 2) -> that look; before, only the Elf Warrior's type 49 was synced
HKEQ = (51, -1, 49)
hk = [mk_troop(PROF + 0x9000 + i * 0x700, 71, 0x4C00 + 30 * 16 + lk, 0, 2, 49, HKEQ) for i, lk in enumerate((3, 4, 5))]
hk_dw = mk_troop(PROF + 0x9000 + 3 * 0x700, 71, 0x4C00 + 31 * 16 + 4, 0, 2, 49, HKEQ)     # a Dwarf look item on a High Knight -> 0
troops[:] = hk + [hk_dw]
for t in troops: w32(t + 0x38, 99)
run(NM['look_sync'])
check('58h look_sync: High Knights + Arein Soldier / Captain / High Elf armour -> looks 3 / 4 / 5; a Dwarf look item -> their first (3)',
      [r32(t + 0x38) for t in troops], [3, 4, 5, 3])
DWEQ = (44, 93, 50)
dw = [mk_troop(PROF + 0x9000 + i * 0x700, 56, 0x4C00 + 31 * 16 + lk, 0, 2, 50, DWEQ) for i, lk in enumerate((3, 4))]
dw.append(mk_troop(PROF + 0x9000 + 2 * 0x700, 56, 0x4C00 + 31 * 16 + 3, 0, 5, 50, DWEQ))     # Battle Harness in item 5
troops[:] = dw
for t in troops: w32(t + 0x38, 99)
dw.append(mk_troop(PROF + 0x9000 + 3 * 0x700, 56, 0x4C00 + 31 * 16 + 4, 0, 5, 50, (44, 93, 50)))        # Slayer on the officer page,
mu.mem_write(dw[3] + 0x88 + 2 * 0xc0 + 0x0C, struct.pack('<h', 0x4C00 + 31 * 16 + 3))                  # Battle Harness on the troop's
dw.append(mk_troop(PROF + 0x9000 + 4 * 0x700, 56, 0x4C00 + 31 * 16 + 4, 0, 2, 50, DWEQ))                # Slayer on the troop page,
w32(dw[4] + 0x2c8 + 2 * 0xc0 + 4, 50)                                                                  # a plain officer armour 50
hk5 = mk_troop(PROF + 0x9000 + 5 * 0x700, 71, 0x4C00 + 30 * 16 + 5, 0, 5, 49, HKEQ)                    # High Elf armour, officer page
troops[:] = dw + [hk5]
for t in troops: w32(t + 0x38, 99)
run(NM['look_sync'])
check('58h look_sync: Dwarves Battle Harness / Slayer (troop page) 3 / 4; Battle Harness on the officer page 3; both pages -> the troop page (3); '
      'Slayer + a plain officer armour 4; High Knights High Elf armour on the officer page 5', [r32(t + 0x38) for t in troops], [3, 4, 3, 3, 4, 5])
# Test 58g: an emptied item (job change, USER 21:50 "nothing equipped") stays empty - njeq_fix used to refill it with the job's
# default (njeq_set; a wrong job's item is still swapped there - unchanged, not run here: no item tables in this test)
te = mk_troop(PROF + 0x8000, 57, None, 0, 5, 16, (-1, -1))
troops[:] = [te]; run(NM['look_sync'])
check('58g look_sync / njeq_fix: Elf Warrior with empty items 0-2 left empty', [r32(te + 0x88 + k * 0xc0 + 4) for k in range(3)], [0xFFFFFFFF] * 3)
# ---------------- Test 58: pre_ea at 0x6BB043 (the preload adds our looks before it reads the look count / clamps) ----------------
def jt(va): return va + 5 + struct.unpack('<i', bytes(mu.mem_read(va + 1, 4)))[0] if bytes(mu.mem_read(va, 1)) == b'\xe9' else None
check('0x6BB043 -> pre_ea (+1 nop)', (jt(0x6BB043), bytes(mu.mem_read(0x6BB048, 1))), (NM['pre_ea'], b'\x90'))
mk_bodies()                                                           # body types as a stage load leaves them: the game's looks only
EBP = STK + 0x90000; mu.reg_write(UC_X86_REG_EBP, EBP); mu.reg_write(UC_X86_REG_ESP, EBP - 0x200)
for r_, v_ in ((UC_X86_REG_EAX, BT + 29 * 0x100), (UC_X86_REG_EBX, 0x1111), (UC_X86_REG_ECX, 0x2222), (UC_X86_REG_EDX, 0x3333), (UC_X86_REG_ESI, 0x4444), (UC_X86_REG_EDI, 0x5555)): mu.reg_write(r_, v_)
mu.emu_start(0x6BB043, 0x6BB049, count=5000000)
check('pre_ea: [ebp-0xD4] = the body type, registers / stack kept',
      (r32(EBP - 0xd4), [mu.reg_read(r_) for r_ in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)], mu.reg_read(UC_X86_REG_ESP) == EBP - 0x200),
      (BT + 29 * 0x100, [BT + 29 * 0x100, 0x1111, 0x2222, 0x3333, 0x4444, 0x5555], True))
check('pre_ea: Human Elf Leader body now has 9 looks (Arein 6-8 present before the clamp), Elf body 14', (len(variants(29)), len(variants(2))), (9, 14))
print('elf archer: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
