"""t35 - Battle Harness (USER 2026-12-16 07:50: a Dwarf look from his render, armour item "Battle Harness"). The built exe's real code
and the shipped files:
  - ea_variants: the Dwarf body type (row 34, via K2UnitJob 54 C_DWARF.K2A) gets look 3 = C_HL_DH0.SMF in mesh slot 1096 (one look;
    the elf looks still three each); a second call changes nothing; a dwarf body type that is not the game's is left alone;
  - look items (USER 09:10: + the game's horned / winged helms, looks 1 / 2): key 31 for the Dwarves (codes 0x210+ are the axe / shield / dwarf-weapon variants): the Dwarf (job 56) Barracks
    armour page (type 50, A_HL_DAR) offers "Battle Harness" = variant 0x4DF3, nothing for other jobs; the shields / axes keep their
    names (lk_rename_c); look_sync gives a Dwarf troop look 3, any other job look 0;
  - lk_pre_c: a Dwarf model (54 / 72) preloading look 3 adds the look and queues look 3 again (the preload took its mesh before the
    hook); nothing for other looks or models, nothing while forced;
  - lk_view_c: Dwarf look 3 not loaded -> look 0 (and the 55g fallback now by MODEL: 7, 20, 54, 69+);
  - files: C_HL_DH0.SMFX (3 objects: the dwarves' team object unchanged, body, armour; every vertex on one bone of C_DWARF.SAF with
    weight 1, indices / UVs in range, unit normals, faces outward, materials C_HL_DH0_BODY / _ARM with their textures, none named
    _TEAM; nothing left of the hood / face above the helm's edge), the textures (DXT1, no mip-maps, 256 / 512), teamInfo.txt
    (C_HS_ir_team group + C_HL_DH0), Barracks picture UV_HU_HERO_DWARF_3_Bdy (rect in bfb_rect.inc), item picture A_HL_DAR19955."""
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
UJ_TYPE = {14: 2, 13: 2, 46: 29, 0: 0, 36: 21, 54: 34, 72: 34, 73: 34}   # 73: Thane (C_THANE.K2A on the dwarf body)
def mk_bodies(elf_first='C_DU_EL.SMF', elf_n=8, hel_n=3, dw_first='C_HL_D00.SMF', dw_n=3):
    for k, (uj, ty) in enumerate(sorted(UJ_TYPE.items())): w32(JR + uj * 0x40 + 0x24, ty)
    def vec(row, names):
        buf = HEAP[0]; HEAP[0] += len(names) * 0x44 + 16
        for i, (sid, nm) in enumerate(names):
            mu.mem_write(buf + i * 0x44, struct.pack('<i', sid) + nm.encode() + b'\0' * (64 - len(nm)))
        rec = BT + row * 0x100; w32(rec + 0x8c, buf); w32(rec + 0x90, buf + len(names) * 0x44); w32(rec + 0x94, buf + len(names) * 0x44)
    vec(2, [(17, elf_first)] + [(100 + i, 'C_DL_X%d.SMF' % i) for i in range(elf_n - 1)])
    vec(29, [(75, 'C_HL_E00.SMF'), (98, 'C_HL_E01.SMF'), (102, 'C_HL_E02.SMF')][:hel_n])
    vec(34, [(149, dw_first), (153, 'C_HL_D01.SMF'), (154, 'C_HL_D02.SMF')][:dw_n])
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
ROOT = os.path.join(HERE, '..', '..')
# ---------------- ea_variants ----------------
mk_bodies(); run(NM['ea_variants'])
v34 = variants(34)
check('Dwarf body: looks 0-2 kept + look 3 = C_HL_DH0.SMF (slot 1072), look 4 = C_HL_DH1.SMF (slot 1073, Slayer), look 5 = C_HL_DH2.SMF (slot 1074, Thane), look 6 (1075, Worn)',
      v34, [(149, 'C_HL_D00.SMF'), (153, 'C_HL_D01.SMF'), (154, 'C_HL_D02.SMF'), (1072, 'C_HL_DH0.SMF'), (1073, 'C_HL_DH1.SMF'), (1074, 'C_HL_DH2.SMF'), (1075, 'C_HL_DH3.SMF')])   # Test 61b: moved from 1096-1099 (1099 = material slot -1: crash)   # Test 60: + look 6, the Worn Battle Harness
check('the elf bodies get their looks (+ the Arein looks: 14 / 9)', (len(variants(2)), len(variants(29))), (14, 9))
b34 = r32(BT + 34 * 0x100 + 0x8c); run(NM['ea_variants'])
check('second call: nothing changes', (r32(BT + 34 * 0x100 + 0x8c), variants(34)), (b34, v34))
mk_bodies(dw_first='C_HL_X00.SMF'); run(NM['ea_variants']); check('a dwarf body whose first mesh is not C_HL_D00 is left alone', len(variants(34)), 3)
mk_bodies(dw_n=2); run(NM['ea_variants']); check('a dwarf body of another size is left alone', len(variants(34)), 2)
for uj in (54, 72): check('ea_body(%d) = 34' % uj, run(NM['ea_body'], (uj,))[0], 34)
# ---------------- Barracks items / names / look_sync ----------------
w32(0xA75198 + 0x5B4, TBLO); w32(TBLO, INFO)
RANGE = {56: (50, 50), 4: (17, 17), 2: (15, 15), 70: (15, 15)}
w32(TI, TI + 0x100)
for j in range(80): mu.mem_write(TI + 0x100 + j * 0x18, struct.pack('<6i', -1, -1, -1, -1, *RANGE.get(j, (-1, -1))))
def shop(job, type_):
    mu.mem_write(TROOP, bytes(0x600)); w32(TROOP + 0x48, job); names.clear()
    lst = SHOP + type_ * 0x14; lists[lst] = []
    run(NM['eq_fill'], (SHOP, type_, TROOP))
    return [(s16(i + 0x0C), cstr(i + 0x40)) for i in lists[lst] if s16(i + 0x0C) >= 0x4C00]
check('Dwarf (56) Barracks, armour type 50 (A_HL_DAR): the game\'s looks 1 / 2 (USER 09:10), "Battle Harness", "Slayer" = variants 0x4DF1-0x4DF4 (key 31)',
      shop(56, 50), [(0x4DF1, 'Horned Helm Dwarf'), (0x4DF2, 'Winged Helm Dwarf'), (0x4DF3, 'Battle Harness'), (0x4DF4, 'Slayer'), (0x4DF6, 'Worn Battle Harness')])   # Test 60: + look 6
check('H.Infantry (4), type 17: no dwarf looks', [nm for v, nm in shop(4, 17) if 'Dwarf' in nm or nm in ('Battle Harness', 'Slayer', 'Worn Battle Harness')], [])
check('Dwarf offered another type (17): nothing', shop(56, 17), [])
IT = B + 0xB8000
def rename(variant):
    mu.mem_write(IT, bytes(0x80)); mu.mem_write(IT + 0x0C, struct.pack('<h', variant)); names.clear()
    run(NM['lk_rename_c'], (SHOP, IT, INFO)); return cstr(IT + 0x40)
check('names: 0x4DF3 Battle Harness; the shields 0x4E20-23 / axe 0x4E10 / dwarf hammer 0x4E30 keep theirs',
      [rename(v) for v in (0x4DF3, 0x4DF4, 0x4E20, 0x4E23, 0x4E10, 0x4E30)],
      ['Battle Harness', 'Slayer', 'Lion Shield', 'Crested Heater Shield', 'Two-Handed Axe', "Rupert's War Hammer"])
def mk_troop(addr, job, variant=None, slot=2, type_=50, eqs=(44, 93)):
    mu.mem_write(addr, bytes(0x600)); w32(addr + 0x48, job)
    for k in range(6): w32(addr + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0) + 4, 0xFFFFFFFF)
    for k, t in enumerate(eqs): w32(addr + 0x88 + k * 0xc0 + 4, t & 0xFFFFFFFF)   # the Dwarf row: axe 44, 93, armour 50 in slot 2
    it = addr + (0x88 + slot * 0xc0 if slot < 3 else 0x2c8 + (slot - 3) * 0xc0)
    w32(it + 4, type_); mu.mem_write(it + 0x0A, struct.pack('<hh', 0, variant if variant is not None else 0))
    return addr
cases = [(56, 0x4DF3, 50, 3, 'Dwarf + Battle Harness -> look 3'), (56, 0x4DF4, 50, 4, 'Dwarf + Slayer -> look 4'), (56, None, 50, 0, 'Dwarf + plain dwarf armour -> look 0'),
         (56, 0x4DF1, 50, 1, 'Dwarf + Horned Helm Dwarf -> look 1'), (56, 0x4DF2, 50, 2, 'Dwarf + Winged Helm Dwarf -> look 2'),
         (2, 0x4DF3, 15, 0, 'Infantry + Battle Harness (storehouse) -> look 0'), (56, 0x4C00 + 3, 50, 0, 'Dwarf + a human look item -> look 0')]
troops[:] = [mk_troop(PROF + 0x1000 + i * 0x700, j, v, 2 if j == 56 else 5, t, (44, 93) if j == 56 else (-1, -1)) for i, (j, v, t, want, nm) in enumerate(cases)]
for t in troops: w32(t + 0x38, 99)
mk_bodies(); run(NM['look_sync'])
for t, (j, v, ty, want, nm) in zip(troops, cases): check('look_sync: ' + nm, r32(t + 0x38), want)
check('look_sync added the dwarf looks first', len(variants(34)), 7)   # Test 60: 0-6
# ---------------- preload ----------------
SELF = B + 0xB0000; A = B + 0xB1000
def preload(uj, look, ch=53, force=0, fresh=True):
    if fresh: mk_bodies()
    w32(NM['lk_force'], force); pre.clear()
    mu.mem_write(A, struct.pack('<5i', uj, look, ch, 0, 0)); run(NM['lk_pre_c'], (SELF, A))
    return [p[1] for p in pre if p[0] == uj], r32(NM['lk_force']), len(variants(34))
check('preload: Dwarf model 54 look 3 (variant not there yet): looks added, look 3 queued again', preload(54, 3), ([3], 0, 7))
check('preload: again (look already there): look 3 queued again', preload(54, 3, fresh=False), ([3], 0, 7))
check('preload: the Rupert-moves dwarf model 72, look 3: same', preload(72, 3, 73), ([3], 0, 7))
check('preload: Dwarf model 54 look 4 (Slayer): looks added, look 4 queued again', preload(54, 4), ([4], 0, 7))
check('preload: Dwarf model 72 look 4: same', preload(72, 4, 73), ([4], 0, 7))
check('preload (Thane): his model 73 look 5, character 74: looks added, look 5 queued again', preload(73, 5, 74), ([5], 0, 7))
check('preload: Dwarf look 0 / 2: nothing', (preload(54, 0)[:2], preload(54, 2)[:2]), (([], 0), ([], 0)))
check('preload: inside a forced preload: nothing', preload(54, 3, 53, 1)[:2], ([], 1))
check('preload: the elf models still queue their three', preload(14, 0, 17)[:2], ([8, 9, 10], 0))
# ---------------- view build fallback ----------------
w32(NM['lk_force'], 0)
for uj, lk, loaded, want in ((54, 3, {(54, 3)}, 1003), (54, 3, {(54, 0)}, 1000), (54, 4, {(54, 4)}, 1004), (54, 4, {(54, 0)}, 1000), (72, 3, {(72, 0)}, 1000), (7, 2, {(7, 0)}, 1000),
                             (20, 4, {(20, 0)}, 1000), (71, 5, {(71, 0)}, 1000), (9, 2, {(9, 0)}, -1), (0, 3, {(0, 0)}, -1)):
    view_loaded.clear(); view_loaded.update(loaded)
    got = struct.unpack('<i', struct.pack('<I', run(NM['lk_view_c'], (0, uj, lk))[0]))[0]
    check('view: model %d look %d (loaded %s)' % (uj, lk, sorted(loaded)), got, want)
# ---------------- files ----------------
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools'))
import numpy as np, smfw, saf, pack, math
from PIL import Image
pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
U = os.path.join(ROOT, 'assets', 'dwarfharness', 'units')
d = open(os.path.join(U, 'C_HL_DH0.SMFX'), 'rb').read(); m = smfw.read(d)
check('C_HL_DH0.SMFX reads and writes back byte for byte', smfw.write(m) == d, True)
src = smfw.read(pk.read('C_HL_D00.SMFX'))
check('3 objects; object 0 = C_HL_D00\'s team object unchanged (team colour)', (len(m['objs']), smfw.write(dict(head=src['head'], objs=[m['objs'][0]], bbox=None)) == smfw.write(dict(head=src['head'], objs=[src['objs'][0]], bbox=None))), (3, True))
_, H = saf.read_saf(open(os.path.join(ROOT, 'assets', 'dwarfmauler', 'units', 'C_DWARF.SAF'), 'rb').read()); sk = {b['name'] for b in H}
ok = []
for o in m['objs']:
    V = len(o['vb']); T = smfw.tris(o); w = o['w']; nrm = o['vb'][:, 3:6]; uv = o['vb'][:, 6:8]
    one = len(w) == V and sorted(w['v']) == list(range(V)) and np.allclose(w['w'], 1)
    cr = np.cross(o['vb'][T[:, 1], :3] - o['vb'][T[:, 0], :3], o['vb'][T[:, 2], :3] - o['vb'][T[:, 0], :3])
    outward = float(((cr * nrm[T].mean(1)).sum(1) > 0).mean())
    ok.append((o['name'], set(o['bones']) <= sk, one, int(T.max()) < V, bool((uv >= -0.001).all() and (uv <= 1.001).all()),
               bool(np.allclose(np.linalg.norm(nrm, axis=1), 1, atol=1e-3)), outward > 0.97, o['flags'], V < 65536))
check('every object: skeleton bones, one bone per vertex at weight 1, indices / UVs in range, unit normals, faces outward, skinned',
      [x[1:] for x in ok], [(True, True, True, True, True, True, 1, True)] * 3)
mats = [(smfw.cstr(o['mat'][:255]), smfw.mat_tex(o['mat'], 0), smfw.mat_tex(o['mat'], 1)) for o in m['objs']]
check('materials', mats, [('C_HL_D00_TEAM', 'C_HS_ir_team.BMP', ''), ('C_HL_DH0_BODY', 'C_HL_DH0_BODY.bmp', 'C_HL_DH0_SPEC.bmp'),
                          ('C_HL_DH0_ARM', 'C_HL_DH0_ARM.bmp', 'C_HL_DH0_ARMSPEC.bmp')])
import dwarf_harness_gen as G
b = m['objs'][1]; vb = np.zeros(len(b['vb']), int); vb[b['w']['v']] = b['w']['b']; bn = [b['bones'][i] for i in vb]
T = smfw.tris(b); hcz = 6.875
left = [t for t in T if all(bn[i] in ('Bip01 Head', 'Bip01 Neck') for i in t) and all(b['vb'][i, 1] > G.helm_bottom(math.atan2(b['vb'][i, 0], b['vb'][i, 2] - hcz)) + 0.3 for i in t)]
check('nothing of the hood / face left above the helm\'s lower edge', len(left), 0)
check('the beard (BoxBone01-05) and the moustache are kept; the back braid (Ponytail2 / 21) is gone (USER 10:56: it clipped through the helm)',
      sorted({x for x in bn if x in G.BEARD}), sorted(G.BEARD - {'Bip01 Ponytail2', 'Bip01 Ponytail21'}))
check('no triangle has a back-braid vertex', sum(1 for t in T if any(bn[i] in ('Bip01 Ponytail2', 'Bip01 Ponytail21') for i in t)), 0)
def dds(f):
    h = open(os.path.join(U, f), 'rb').read(128)
    return (h[:4], struct.unpack_from('<I', h, 12)[0], struct.unpack_from('<I', h, 16)[0], h[84:88], struct.unpack_from('<I', h, 28)[0])
def mipsize(w):
    t = 0; s_ = w
    while s_ >= 1: t += max(1, s_ // 4) ** 2 * 8; s_ //= 2
    return t
check('textures (USER 09:18 "increase fidelity"): DXT1, body 1024 (Keaton\'s upscale recoloured), armour 2048, full mip chains as the texture pack\'s (flags 0xA1007, caps 0x401008), file size = header + every level',
      [dds(f) + (struct.unpack_from('<I', open(os.path.join(U, f), 'rb').read(128), 8)[0], struct.unpack_from('<I', open(os.path.join(U, f), 'rb').read(128), 108)[0], os.path.getsize(os.path.join(U, f)) == 128 + mipsize(dds(f)[1]))
       for f in ('C_HL_DH0_BODY.dds', 'C_HL_DH0_SPEC.dds', 'C_HL_DH0_ARM.dds', 'C_HL_DH0_ARMSPEC.dds')],
      [(b'DDS ', 1024, 1024, b'DXT1', 11, 0xA1007, 0x401008, True)] * 2 + [(b'DDS ', 2048, 2048, b'DXT1', 12, 0xA1007, 0x401008, True)] * 2)
pk_h = open('/home/claude/work/texpack/KuF_Universal_texture_pack_v0.9/Data/Units/C_HL_D00_BODY.dds', 'rb').read(128) if os.path.exists('/home/claude/work/texpack/KuF_Universal_texture_pack_v0.9/Data/Units/C_HL_D00_BODY.dds') else None
if pk_h: hb_ = open(os.path.join(U, 'C_HL_DH0_BODY.dds'), 'rb').read(128); F_ = lambda h: h[:0x18] + h[0x1C:0x20] + h[0x4C:0x80]   # all but depth (unflagged) and the reserved bytes
if pk_h: check('body texture header = the texture pack\'s own 1024 dwarf texture header (format the game already loads; depth / reserved bytes aside)', F_(hb_) == F_(pk_h), True)
ti = open(os.path.join(ROOT, 'assets', 'elf', 'units', 'teamInfo.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').split('\n')
i = ti.index('C_HS_ir_team'); nmem = int(ti[i + 1])
check('teamInfo.txt: C_HL_DH0 / C_HL_DH1 / C_HL_DH2 in the C_HS_ir_team group with the other dwarf looks', (nmem, ti[i + 2:i + 2 + nmem][-7:]), (12, ['C_HL_D00', 'C_HL_D01', 'C_HL_D02', 'C_HL_DH0', 'C_HL_DH1', 'C_HL_DH2', 'C_HL_DH3']))   # Test 60: + C_HL_DH3
im = Image.open(os.path.join(ROOT, 'assets', 'body', 'UV_HU_HERO_DWARF_3_Bdy.dds'))
rc = [l for l in open(os.path.join(ROOT, 'net', 'bfb_rect.inc')).read().splitlines() if l.endswith('/* UV_HU_HERO_DWARF */')][0]
check('Barracks picture UV_HU_HERO_DWARF_3_Bdy 64 x 128 (the game\'s dwarf pictures are), rect from bfb_rect.inc row UV_HU_HERO_DWARF (bfb_t order)',
      (im.size, 'UV_HU_HERO_DWARF' in rc), ((64, 128), True))
w, h, fx, fy = map(int, rc.split('{')[1].split('}')[0].split(',')); RW, RH = w, h
a_ = np.asarray(im.convert('RGBA'))[..., 3]
ys, xs = np.nonzero(a_ > 0)
check('its outline fits the rect at the top-left, size near the game\'s dwarf (43 x 80; Test 60: up to 92 tall - the Slayer\'s mohawk shares this rect)', (xs.max() < w, ys.max() < h, 40 <= w <= 56, 74 <= h <= 92), (True,) * 4)
ip = Image.open(os.path.join(ROOT, 'assets', 'itemimage', 'A_HL_DAR19955.dds'))
check('item picture A_HL_DAR19955.dds (A_HL_DAR = Dwarf armour type 50, variant 0x4DF3 = 19955): 128 x 128', (0x4DF3, ip.size), (19955, (128, 128)))
check('item pictures of the horned / winged helms A_HL_DAR19953 / 19954: 128 x 128', [Image.open(os.path.join(ROOT, 'assets', 'itemimage', 'A_HL_DAR%d.dds' % v)).size for v in (19953, 19954)], [(128, 128)] * 2)
a2 = smfw.read(open(os.path.join(U, 'C_HL_DH0.SMFX'), 'rb').read())['objs'][2]; aw2 = np.zeros(len(a2['vb']), int); aw2[a2['w']['v']] = a2['w']['b']
ab2 = np.array(a2['bones'])[aw2]; ay2 = a2['vb'][:, 1]; sk2 = (ay2 > 30) & (ay2 < 84)
check('Battle Harness skirt (USER 13:15 clipping in motion): plate tops hang from the pelvis, only their lower edges (below the hips, y < 66) follow a thigh',
      (bool(np.all(np.isin(ab2[sk2 & (ay2 >= 66)], ['Bip01 Pelvis']))), bool(np.all(ay2[sk2 & np.isin(ab2, ['Bip01 L Thigh', 'Bip01 R Thigh'])] < 66))), (True, True))
# ---------------- Slayer (USER 2026-12-16 11:09: "another look for the dwarf based on the slayer in this image ... simply be called slayer") ----------------
d = open(os.path.join(U, 'C_HL_DH1.SMFX'), 'rb').read(); m = smfw.read(d)
check('Slayer: C_HL_DH1.SMFX reads and writes back byte for byte', smfw.write(m) == d, True)
ok = []
for o in m['objs'][:3]:
    V = len(o['vb']); T = smfw.tris(o); w = o['w']; nrm = o['vb'][:, 3:6]; uv = o['vb'][:, 6:8]
    one = len(w) == V and sorted(w['v']) == list(range(V)) and np.allclose(w['w'], 1)
    cr = np.cross(o['vb'][T[:, 1], :3] - o['vb'][T[:, 0], :3], o['vb'][T[:, 2], :3] - o['vb'][T[:, 0], :3])
    outward = float(((cr * nrm[T].mean(1)).sum(1) > 0).mean())
    ok.append((set(o['bones']) <= sk, one, int(T.max()) < V, bool((uv >= -0.001).all() and (uv <= 1.001).all()),
               bool(np.allclose(np.linalg.norm(nrm, axis=1), 1, atol=1e-3)), outward > 0.97, o['flags'], V < 65536))
check('Slayer: loincloth / body / armour - skeleton bones, one bone per vertex at weight 1, indices / UVs in range, unit normals, faces outward',
      ok, [(True, True, True, True, True, True, 1, True)] * 3)
# Test 60 (USER 2026-12-18): the Slayer rework - scripts/tools/slayer2/rework.py
ho = m['objs'][3]; V = len(ho['vb']); T = smfw.tris(ho); hw = ho['w']; uv = ho['vb'][:, 6:8]
check('Slayer HEAD object (Test 60: head, bare torso, hair): skeleton bones, weights sum 1 for every vertex, at most 3 bones a vertex (the game\'s meshes: 1-3), '
      'indices / UVs in range, unit normals, < 65536 vertices',
      (len(m['objs']), set(ho['bones']) <= sk, bool(np.allclose(np.bincount(hw['v'], weights=hw['w'], minlength=V), 1, atol=1e-3)), int(np.bincount(hw['v']).max()) <= 3,
       int(T.max()) < V, bool((uv >= -0.001).all() and (uv <= 1.001).all()), bool(np.allclose(np.linalg.norm(ho['vb'][:, 3:6], axis=1), 1, atol=1e-3)), V < 65536),
      (4, True, True, True, True, True, True, True))
mats = [(smfw.cstr(o['mat'][:255]), smfw.mat_tex(o['mat'], 0), smfw.mat_tex(o['mat'], 1)) for o in m['objs']]
check('Slayer materials: the loincloth in the dwarves\' team material (team colour), body, armour (armbands, bracers, greaves, legs), HEAD', mats,
      [('C_HL_D00_TEAM', 'C_HS_ir_team.BMP', ''), ('C_HL_DH1_BODY', 'C_HL_DH1_BODY.bmp', 'C_HL_DH1_SPEC.bmp'), ('C_HL_DH1_ARM', 'C_HL_DH1_ARM.bmp', 'C_HL_DH1_ARMSPEC.bmp'),
       ('C_HL_DH1_HEAD', 'C_HL_DH1_HEAD.bmp', 'C_HL_DH1_HEADSPEC.bmp')])
check('Slayer textures: DXT1, body 1024, armour / head 2048, full mip chains',
      [dds(f) + (struct.unpack_from('<I', open(os.path.join(U, f), 'rb').read(128), 8)[0], struct.unpack_from('<I', open(os.path.join(U, f), 'rb').read(128), 108)[0], os.path.getsize(os.path.join(U, f)) == 128 + mipsize(dds(f)[1]))
       for f in ('C_HL_DH1_BODY.dds', 'C_HL_DH1_SPEC.dds', 'C_HL_DH1_ARM.dds', 'C_HL_DH1_ARMSPEC.dds', 'C_HL_DH1_HEAD.dds', 'C_HL_DH1_HEADSPEC.dds')],
      [(b'DDS ', 1024, 1024, b'DXT1', 11, 0xA1007, 0x401008, True)] * 2 + [(b'DDS ', 2048, 2048, b'DXT1', 12, 0xA1007, 0x401008, True)] * 4)
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools', 'slayer2')); import hairgen as HG_
_ha = np.asarray(Image.open(os.path.join(U, 'C_HL_DH1_HEAD.dds')).convert('RGBA'))[..., 3] < 128
_in = np.zeros_like(_ha)
for R_ in (HG_.R_MOH, HG_.R_BRD): _in[R_[1]:R_[3], R_[0]:R_[2]] = True
check('Slayer HEAD atlas: see-through texels (the hair cards\' edges) only in the hair strand pictures', (int(_ha[_in].sum()) > 100000, int(_ha[~_in].sum())), (True, 0))
def _dom(o):
    d_ = np.zeros(len(o['vb']), int); wm_ = np.zeros(len(o['vb']))
    for a_, b_, w_ in o['w']:
        if w_ > wm_[a_]: wm_[a_] = w_; d_[a_] = b_
    return np.array(o['bones'])[d_]
b = m['objs'][1]; bT = smfw.tris(b); bd = _dom(b); ao_ = m['objs'][2]; aT = smfw.tris(ao_); ad = _dom(ao_)
check('Slayer: the old head gone (no body triangle on the head / neck / beard bones; no armour triangle on the head - the old scalp / mohawk)',
      (int(np.isin(bd[bT], list(G.BEARD) + ['Bip01 Head', 'Bip01 Neck']).any(1).sum()), int(np.isin(ad[aT], ['Bip01 Head', 'Bip01 Neck']).any(1).sum())), (0, 0))
import headgen as HD_, torsogen as TG_
HD_.build(None); ring = HD_.LAST_RING; hv = ho['vb'][:, :3].astype(float)
def _seg_d(p, A, B):
    ab = B - A; t = np.clip(((p - A) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1); return np.linalg.norm(p - (A + ab * t[:, None]), axis=1).min()
tuv = ho['vb'][:, 6:8] * 2048; cand = hv[np.abs(tuv[:, 1] - TG_.R_TORSO[1]) < 0.5]     # the torso's top row (+ hair pieces whose uv sits on that line)
on = int(sum(_seg_d(p, ring[:-1], ring[1:]) < 0.05 for p in cand))
check('Slayer: no gap at the neck (USER 11:46 "swallowed by a circular hole") - the torso\'s whole top row (one vertex per column, %d) lies on the head\'s lower edge (< 0.05)' % (TG_.NT + 1),
      on, TG_.NT + 1)
t0 = m['objs'][0]; tv0 = t0['vb'][:, :3].astype(float); bk = tv0[:, 2] < -3
import dwarf_worn_gen as WG_
_TR = b['vb'][:, :3].astype(float)[bT]; _TR = _TR[(_TR[:, :, 1].mean(1) < 88.5) & (_TR[:, :, 2].mean(1) < 0)].copy(); _TR[..., 2] *= -1
_zb = -WG_.front_z(_TR, tv0[bk, 0], tv0[bk, 1]); _ok = ~np.isnan(_zb)
check('Slayer loincloth (USER 12:20 / 12:27): the back flaps hang outside the skirt (rest pose: every back-flap vertex in front of a skirt panel is >= 1.5 behind it; the centre-back tab is gone)',
      (int(_ok.sum()) > 0, float((_zb[_ok] - tv0[bk][_ok, 2]).min()) >= 1.5), (True, True))
im4 = Image.open(os.path.join(ROOT, 'assets', 'body', 'UV_HU_HERO_DWARF_4_Bdy.dds')); a4 = np.asarray(im4.convert('RGBA'))[..., 3]; ys, xs = np.nonzero(a4 > 0)
check('Barracks picture UV_HU_HERO_DWARF_4_Bdy 64 x 128, outline inside the dwarf rect (Test 60: the reworked Slayer)', (im4.size, xs.max() < RW, ys.max() < RH), ((64, 128), True, True))
ip = Image.open(os.path.join(ROOT, 'assets', 'itemimage', 'A_HL_DAR19956.dds'))
check('item picture A_HL_DAR19956.dds (variant 0x4DF4 = 19956): 128 x 128', (0x4DF4, ip.size), (19956, (128, 128)))
pp = os.path.join(ROOT, 'assets', 'portrait', 'UV_HU_HERO_DWARF_4_Prt.dds'); ph = open(pp, 'rb').read(128); pim = Image.open(pp)
def prt_ok(pp):
    ph = open(pp, 'rb').read(128); subprocess.run(['convert', pp, '/tmp/_prt.png'], check=True); al = np.asarray(Image.open('/tmp/_prt.png').convert('RGBA'))[..., 3]
    ys_, xs_ = np.nonzero(al > 8)
    return (Image.open(pp).size, ph[84:88], struct.unpack_from('<I', ph, 28)[0], int(al.min()) == 0, int(xs_.max()) < 100, int(ys_.max()) < 100, int(ys_.max() - ys_.min()) > 70)
check('Slayer portrait UV_HU_HERO_DWARF_4_Prt (the game has 0-3; UnitUVID[53][4] is our row, so the game asks for this file): 128 x 128, DXT5, alpha outline, no mips; '
      'USER 14:22 painted, inside the top-left 100 x 100 (the portrait rectangle of the dwarf\'s look 3 row 114)', prt_ok(pp), ((128, 128), b'DXT5', 1, True, True, True, True))
inst = open(os.path.join(ROOT, 'scripts', 'exe_patcher.py')).read()
check('installer: assets/portrait -> Data\\Interface\\Portrait', "assets/portrait" in inst and "'Data\\\\Interface\\\\Portrait\\\\' + _f" in inst, True)
# ================= Thane (USER 2026-12-16 12:55: a new hero, the Battle Harness in gold, Rupert's moves / stats, Iddy's voice) =================
# his voice cue list: K2TroopViewBase's S_PLR_<hero> switch default (0x862A17) -> th_svoice
F_ = B + 0x300000
def svoice(chm26):
    w32(F_ - 0x11c, chm26); w32(F_ - 0x118, 0x7777); mu.reg_write(UC_X86_REG_EBP, F_); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000)
    st = {}; h = mu.hook_add(UC_HOOK_CODE, lambda uc, a_, z, u: (st.__setitem__('at', a_), uc.emu_stop()), begin=0x862A21, end=0x862A21)
    mu.emu_start(0x862A17, 0, count=100); mu.hook_del(h); v = r32(F_ - 0x118)
    return st.get('at'), cstr(v) if v else 0, mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000
check('voice: character 74 (switch 48) -> S_PLR_THANE; any other character outside the switch -> none, as before', [svoice(48), svoice(47), svoice(60)],
      [(0x862A21, 'S_PLR_THANE', True), (0x862A21, 0, True), (0x862A21, 0, True)])
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools')); import thane_voice as TV
# his cue list itself: Test 58 (USER 2026-12-17) - his own recordings, checked in t42_voices58 (was Iddy's dwarf takes here)
check('thane_voice: the old build on the dwarves\' takes is still reproducible (S_PLR_THANE over W_DWF_Report)',
      TV.xsb(TV.dwarf_takes(os.path.join(ROOT, 'assets', 'dwarf', 'S_HIR_DW.xsb')))[74:85], b'S_PLR_THANE')
# his weapon: Rupert's hammers -> the dwarf-sized copies in his left-hand slot 1 (eqr_fix2; other characters -> eqr_fix as before)
SL = B + 0x310000
def eqr(ch, models):
    mu.mem_write(SL, bytes(0x40))
    for k, m_ in enumerate(models): w32(SL + 4 + k * 12, m_)
    run(NM['eqr_fix2'], (ch, SL)); return [struct.unpack('<i', bytes(mu.mem_read(SL + 4 + k * 12, 4)))[0] for k in range(3)]
check('Thane\'s weapon: Rupert\'s first hammer 42 -> Thane\'s War Hammer 372 (USER 15:19); 198 / 212 -> 361 / 364 in slot 1, slot 0 empty; a long axe 366 kept; nothing -> 372',
      [eqr(74, [42, -1, -1]), eqr(74, [198, -1, -1]), eqr(74, [-1, 212, -1]), eqr(74, [366, -1, -1]), eqr(74, [-1, -1, -1])],
      [[-1, 372, -1], [-1, 361, -1], [-1, 364, -1], [-1, 366, -1], [-1, 372, -1]])
check('Thane\'s weapon: his War Hammer (372) / its black copy (373) kept', [eqr(74, [372, -1, -1]), eqr(74, [-1, 373, -1])], [[-1, 372, -1], [-1, 373, -1]])
def eqr0(ch, models):
    mu.mem_write(SL, bytes(0x40))
    for k, m_ in enumerate(models): w32(SL + 4 + k * 12, m_)
    run(NM['eqr_fix'], (ch, SL)); return [struct.unpack('<i', bytes(mu.mem_read(SL + 4 + k * 12, 4)))[0] for k in range(3)]
check('other characters through eqr_fix2 = eqr_fix (73 / 36 / 9)', [eqr(c, [42, 5, -1]) for c in (73, 36, 9)], [eqr0(c, [42, 5, -1]) for c in (73, 36, 9)])
# hero tables / exe patches
rd_ = lambda va, k: bytes(mu.mem_read(va, k))
jt = lambda va: va + 5 + struct.unpack('<i', rd_(va + 1, 4))[0]
check('patches: the two Rupert constructors and the voice switch jump to th_ctorP / th_ctorR / th_svoice',
      [jt(0x4EEA76) == NM['th_ctorP'], jt(0x4CC8D7) == NM['th_ctorR'], jt(0x862A17) == NM['th_svoice'], rd_(0x58F8A6, 4).hex()], [True, True, True, '837dfc0e'])
ht = struct.unpack('<I', rd_(0x58F8B2, 4))[0]
check('hero descriptors: 14 entries, the 14th = Thane: Rupert\'s bars, his own name text 59998', [struct.unpack('<3i', rd_(ht + 12 * i, 12)) for i in (2, 13)], [(36, 705, 131589), (74, 59998, 131589)])
OUT_ = B + 0x340000
def txt(i_):
    mu.mem_write(OUT_, b'\x55' * 64); mu.mem_write(OUT_ + 0x100, b'\x66' * 8); r_ = call(0x808AA0, [i_, 64, OUT_, OUT_ + 0x100], ecx=0x1234)
    return cstr(OUT_), rd_(OUT_ + 0x100, 1), r_
check('text 59998 (0x808AA0 -> tx_get -> th_name): "Thane", no voice cue, ret 0x10, registers kept', txt(59998), ('Thane', b'\x00', (1, 16, True)))
CH_ = B + 0x320000
def chap(h):
    mu.mem_write(CH_, struct.pack('<3i', 7, 7, 7)); call(0x6AA430, [h], ecx=CH_); return struct.unpack('<3i', rd_(CH_, 12))
check('hero -> chapter (0x6AA430): Thane 74 -> Rupert\'s chapter 1 / nation 0 (W_PLR_RUPERT bank, Rupert\'s campaign rules); Rupert / Encablossa / Ellen as before',
      [chap(74), chap(36), chap(39), chap(33)], [(0, 1, 74), (0, 1, 36), (3, 10, 39), (0, 0, 33)])
check('human_leader: Thane learns as Rupert (Holy)', [run(NM['human_leader'], (c,))[0] for c in (74, 36, 73, 34)], [1, 1, 0, 0])
TR = B + 0x330000
def keep(ldr, look):
    mu.mem_write(TR, bytes(0x80)); mu.mem_write(TR + 0x58, bytes([ldr, look])); run(NM['ldr_keep_c'], (TR,)); return list(rd_(TR + 0x58, 2))
check('a computer troop the map puts under Thane wears his look 5; others keep theirs', [keep(74, 0), keep(36, 0), keep(53, 3)], [[74, 5], [36, 0], [53, 3]])
# his files
d2 = open(os.path.join(U, 'C_HL_DH2.SMFX'), 'rb').read(); m2 = smfw.read(d2)
check('Thane: C_HL_DH2.SMFX reads and writes back byte for byte, 4 objects (team cloth + plume, body, armour, Test 60: HEAD - the new face)', (smfw.write(m2) == d2, len(m2['objs'])), (True, 4))
check('Thane: his textures (DXT1)', [dds(f)[3] for f in ('C_HL_DH2_BODY.dds', 'C_HL_DH2_SPEC.dds', 'C_HL_DH2_ARM.dds', 'C_HL_DH2_ARMSPEC.dds', 'C_HL_DH2_HEAD.dds', 'C_HL_DH2_HEADSPEC.dds')], [b'DXT1'] * 6)
# Test 60 (USER 2026-12-18 13:23 / 13:3x): the new face in his helm - the old face mask / beard off the body, no ears, no hair through the helm
h2 = m2['objs'][3]; hw2 = h2['w']; V2 = len(h2['vb'])
b2_ = m2['objs'][1]; d2_ = np.zeros(len(b2_['vb']), int); wm2 = np.zeros(len(b2_['vb']))
for a_, b_, w_ in b2_['w']:
    if w_ > wm2[a_]: wm2[a_] = w_; d2_[a_] = b_
bd2 = np.array(b2_['bones'])[d2_]
check('Thane HEAD: material C_HL_DH2_HEAD, weights sum 1 (<= 3 bones a vertex), skeleton bones; the old face mask / beard off the body',
      (smfw.cstr(h2['mat'][:255]), smfw.mat_tex(h2['mat'], 0), bool(np.allclose(np.bincount(hw2['v'], weights=hw2['w'], minlength=V2), 1, atol=1e-3)), int(np.bincount(hw2['v']).max()) <= 3,
       set(h2['bones']) <= sk, int(np.isin(bd2[smfw.tris(b2_)], list(G.BEARD) + ['Bip01 Head']).any(1).sum())),
      ('C_HL_DH2_HEAD', 'C_HL_DH2_HEAD.bmp', True, True, True, 0))
_a2 = m2['objs'][2]; _ad2 = np.zeros(len(_a2['vb']), int); _wm = np.zeros(len(_a2['vb']))
for a_, b_, w_ in _a2['w']:
    if w_ > _wm[a_]: _wm[a_] = w_; _ad2[a_] = b_
_ad2 = np.array(_a2['bones'])[_ad2]; _aT = smfw.tris(_a2); _auv = _a2['vb'][:, 6:8] * 512
_skin = (_auv[:, 0] < 96) & (_auv[:, 1] >= 400) & (_auv[:, 1] < 496)
_hel = _aT[(_ad2[_aT] == 'Bip01 Head').all(1) & ~_skin[_aT].all(1)]; _TR = _a2['vb'][:, :3].astype(float)[_hel]
_A = _TR[:, 0]; _E1 = _TR[:, 1] - _A; _E2 = _TR[:, 2] - _A
import thane as TH_
_O = TH_.C_T + np.array([0, 0, -2.0]); _hv = h2['vb'][:, :3].astype(float); _huv = h2['vb'][:, 6:8] * 2048
def _outside(p):
    d_ = p - _O; L_ = np.linalg.norm(d_); d_ = d_ / L_; pv = np.cross(d_, _E2); det = (_E1 * pv).sum(1); ok_ = np.abs(det) > 1e-9; inv = np.where(ok_, 1 / np.where(ok_, det, 1), 0)
    tv = _O - _A; u_ = (tv * pv).sum(1) * inv; qv = np.cross(tv, _E1); v_ = (d_ * qv).sum(1) * inv; t_ = (_E2 * qv).sum(1) * inv
    return bool((ok_ & (u_ >= 0) & (v_ >= 0) & (u_ + v_ <= 1) & (t_ > 0) & (t_ < L_)).any())
def _inR(R): x0, y0, x1, y1 = R; return (_huv[:, 0] >= x0 - 0.5) & (_huv[:, 0] <= x1 + 0.5) & (_huv[:, 1] >= y0 - 0.5) & (_huv[:, 1] <= y1 + 0.5)
_hair = _inR(HG_.R_BRD) | _inR(HG_.R_BRAID) | _inR(HG_.R_SILV) | _inR(HG_.R_GOLD); _ix = np.where(_hair)[0]
_oo = np.zeros(V2, bool); _oo[_ix] = [_outside(_hv[i]) for i in _ix]; _hm = np.zeros(V2, bool); _hm[_ix] = True
_th = smfw.tris(h2); _th = _th[_hm[_th].all(1)]
check('Thane (USER 13:3x "beard is phasing through the helmet"): no hair triangle crosses the helm\'s shell (a ray from inside the head); no ears (USER: hide the ears)',
      (len(_ix) > 1000, int(((_oo[_th].any(1)) & (~_oo[_th].all(1))).sum()), int(((_huv[:, 0] > __import__('headgen').EAR[0] + 1) & (_huv[:, 1] > __import__('headgen').EAR[1] + 1)).sum())), (True, 0, 0))   # (strictly inside the ear chart: the braid's uv ends on its left edge)
check('Thane portrait UV_HU_HERO_DWARF_5_Prt (nch_src: the dwarf\'s names; UnitUVID[74][5] -> our row): painted, 128 x 128 DXT5, inside the top-left 100 x 100',
      prt_ok(os.path.join(ROOT, 'assets', 'portrait', 'UV_HU_HERO_DWARF_5_Prt.dds')), ((128, 128), b'DXT5', 1, True, True, True, True))
check('Battle Harness portrait UV_HU_HERO_DWARF_3_Prt (USER 14:52, replaces the game\'s unused look-3 dwarf): painted, 128 x 128 DXT5, inside the top-left 100 x 100',
      prt_ok(os.path.join(ROOT, 'assets', 'portrait', 'UV_HU_HERO_DWARF_3_Prt.dds')), ((128, 128), b'DXT5', 1, True, True, True, True))
check('Thane barracks / troop picture UV_HU_HERO_DWARF_5_Bdy', os.path.exists(os.path.join(ROOT, 'assets', 'body', 'UV_HU_HERO_DWARF_5_Bdy.dds')), True)
# ================= Thane 2 (USER 14:52): Dwarves for his own troop; his army; the charged jump smash on Y =================
MENU = B + 0x350000; ENT = B + 0x351000
def jobok(job, role, ch, ty=0):
    mu.mem_write(ENT, bytes(0x80)); w32(ENT + 0x4c, role); w32(ENT + 0x28, ch); w32(ENT + 0x44, ty); troops[:] = [ENT]; w32(MENU + 0x4c0, 0x1234); w32(MENU + 0x4e0, 0)
    return run(NM['th_jobok'], (MENU, job))[0]
check('job change: Thane\'s own troop (role 0, character 74) may become Dwarves (56); not another job, not another troop',
      [jobok(56, 0, 74), jobok(10, 0, 74), jobok(56, 0, 36), jobok(56, 1, 74)], [1, 0, 0, 0])
check('Test 64f (USER 20:06: a leader troop made Paladins "cannot be reverted"): a leader troop that is now Paladins (troop type 14) may '
      'take Infantry 2 / Heavy Infantry 4 / Knights 5 (type 0) again - not Archers 0, Longbows 1, Spearmen 3, Mortar 13; a type-0 troop unchanged (game check)',
      [jobok(j, 0, 36, 14) for j in (2, 4, 5, 0, 1, 3, 13)] + [jobok(2, 0, 36, 0), jobok(5, 1, 36, 14)], [1, 1, 1, 0, 0, 0, 0, 0, 1])
FJ = B + 0x360000
def jobpal(job, ok):
    w32(FJ - 0x158, job); w32(FJ - 0x150, MENU); mu.mem_write(ENT, bytes(0x80)); w32(ENT + 0x28, 74 if ok else 36); troops[:] = [ENT]
    mu.reg_write(UC_X86_REG_EBP, FJ); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000); mu.reg_write(UC_X86_REG_EDX, 0x9999)
    st = {}; hs = [mu.hook_add(UC_HOOK_CODE, lambda uc, a_, z, u: (st.__setitem__('at', a_), uc.emu_stop()), begin=x, end=x) for x in (0x7047B2, 0x70480C, 0x7049BE)]
    mu.emu_start(0x7047AC, 0, count=20000)
    for h in hs: mu.hook_del(h)
    return st.get('at'), mu.reg_read(UC_X86_REG_EDX) if st.get('at') == 0x7047B2 else None, mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000
check('ValidateJobChange 0x7047AC: Paladin -> the requirement loop as before; Thane -> Dwarves past the type check to the requirement loop (Test 58: Frontal needed); others -> the type check with edx = job',
      [jobpal(6, False), jobpal(56, True), jobpal(56, False), jobpal(2, True)],
      [(0x70480C, None, True), (0x70480C, None, True), (0x7047B2, 56, True), (0x7047B2, 2, True)])
FB_ = B + 0x370000
def bsw(h):
    w32(FB_ + 0xc, h); mu.reg_write(UC_X86_REG_EBP, FB_); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000)
    st = {}; hh = mu.hook_add(UC_HOOK_CODE, lambda uc, a_, z, u: (st.__setitem__('at', a_), uc.emu_stop()), begin=0x71A8AF, end=0x71A8AF)
    mu.emu_start(0x71A8A6, 0, count=100); mu.hook_del(hh); return st.get('at'), r32(FB_ - 0xf8), r32(FB_ + 0xc)
check('new-army builder 0x71A8A6: Thane builds the human army (switch copy 36, the hero stays 74); others unchanged',
      [bsw(74), bsw(36), bsw(26)], [(0x71A8AF, 36, 74), (0x71A8AF, 36, 36), (0x71A8AF, 26, 26)])
# --- the charged jump smash: K2PlayerRupert vtable OnMessage / unit events
check('K2PlayerRupert vtable: OnMessage -> th_onmsg, unit events -> th_uev', [r32(0x98F7D4) == NM['th_onmsg'], r32(0x98F90C) == NM['th_uev']], [True, True])
UN = B + 0x380000; PL_ = B + 0x381000; PAD = B + 0x382000; HIT = B + 0x383000
calls = []
def orig(uc, a_, z, u):
    sp_ = sp(); calls.append((a_, mu.reg_read(UC_X86_REG_ECX), [r32(sp_ + 4 + 4 * i) for i in range(5 if a_ == 0x4EF830 else 3)]))
    if a_ == 0x4EF830 and r32(sp_ + 8) == 0x33: calls[-1] += (list(struct.unpack('<i5fi', bytes(mu.mem_read(r32(sp_ + 20), 28)))),)
    ret(0x77, 0x14 if a_ == 0x4EF830 else 0xc)
def padf(uc, a_, z, u): ret(PAD, 0)
for x in (0x4EF830, 0x4EF660): mu.hook_add(UC_HOOK_CODE, orig, begin=x, end=x)
mu.hook_add(UC_HOOK_CODE, padf, begin=0x4EE6F0, end=0x4EE6F0)
def unit(ch, act, held):
    mu.mem_write(UN, bytes(0x100)); w32(UN + 0x18, ch); w32(UN + 0xc, act); w32(UN + 0x34, PL_); mu.mem_write(PAD, bytes(16)); mu.mem_write(PAD + 0xc, bytes([4 if held else 0]))
def tc(fn, args):
    calls.clear(); r = run(fn, args, ecx=UN)[0]; return r, mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000, list(calls)
unit(74, 0x31, True); tc(NM['th_uev'], (0x40, 0, 0))
loops = [tc(NM['th_onmsg'], (4, 0x43, 0, 0, 0))[0] for _ in range(50)]
check('charge (USER 15:17 "at least 3 seconds"): message 0x43 in action 0x31 with Y held -> loop 48 times (x 2 frames = 3.2 s), then no; ret 0x14', (loops.count(1), loops[47], loops[48], loops[49]), (48, 1, 0, 0))
unit(74, 0x31, False); tc(NM['th_uev'], (0x40, 0, 0)); r_ = tc(NM['th_onmsg'], (4, 0x43, 0, 0, 0))
check('charge: Y released -> no loop; Rupert\'s handler not asked', (r_[0], r_[2]), (0, []))
def smash(loops_, typ, dmg, rad):
    unit(74, 0x31, True); tc(NM['th_uev'], (0x40, 0, 0))
    for _ in range(loops_): tc(NM['th_onmsg'], (4, 0x43, 0, 0, 0))
    mu.mem_write(HIT, struct.pack('<i5fi', typ, dmg, 40.0, 0.0, rad, 0.0, 0)); r_ = tc(NM['th_onmsg'], (4, 0x33, 0, 0, HIT))
    got = r_[2][0][3]; return r_[0], r_[1], [round(v, 2) if isinstance(v, float) else v for v in got], list(struct.unpack('<i5fi', rd_(HIT, 28)))[1]
check('impact: the splash (type 1) uncharged = radius 110, damage x1; full charge = radius 300, damage x2.5; half = 205 / x1.75; the K2A data untouched',
      [smash(0, 1, 10.0, 110.0), smash(48, 1, 10.0, 110.0), smash(24, 1, 10.0, 110.0)],
      [(0x77, True, [1, 10.0, 40.0, 0.0, 110.0, 0.0, 0], 10.0), (0x77, True, [1, 25.0, 40.0, 0.0, 300.0, 0.0, 0], 10.0), (0x77, True, [1, 17.5, 40.0, 0.0, 205.0, 0.0, 0], 10.0)])
check('impact: the centre blow (type 11) full charge = damage x2, radius as it is', smash(48, 11, 12.0, 60.0)[2], [11, 24.0, 40.0, 0.0, 60.0, 0.0, 0])
def passthru(ch, act, msg):
    unit(ch, act, True); r_ = tc(NM['th_onmsg'], (4, msg, 5, 6, HIT)); return r_[0], r_[1], [(hex(c[0]), c[1] == UN, c[2]) for c in r_[2]]
check('OnMessage for anyone else / any other action / message -> Rupert\'s, same arguments',
      [passthru(36, 0x31, 0x43), passthru(74, 0x2f, 0x43), passthru(74, 0x31, 0x34)],
      [(0x77, True, [('0x4ef830', True, [4, 0x43, 5, 6, HIT])]), (0x77, True, [('0x4ef830', True, [4, 0x43, 5, 6, HIT])]), (0x77, True, [('0x4ef830', True, [4, 0x34, 5, 6, HIT])])])
def uev(ch, code):
    unit(ch, 0x31, True); r_ = tc(NM['th_uev'], (code, 7, 8)); return r_[0], r_[1], [(hex(c[0]), c[2]) for c in r_[2]]
check('unit events: Thane 0x40 handled here; Rupert\'s codes and other units -> Rupert\'s handler (ret 0xc)',
      [uev(74, 0x40), uev(74, 17), uev(36, 0x40)], [(1, True, []), (0x77, True, [('0x4ef660', [17, 7, 8])]), (0x77, True, [('0x4ef660', [0x40, 7, 8])])])
VW = B + 0x390000; AP = B + 0x391000; WM = B + 0x392000; fxs = []
def wmat(uc, a_, z, u): ret(WM, 0)
def spawn(uc, a_, z, u):
    m_ = struct.unpack('<16f', bytes(mu.mem_read(r32(sp() + 16), 64))); fxs.append((r32(sp() + 4), round(m_[0], 3), round(m_[14], 1), mu.reg_read(UC_X86_REG_ECX))); ret(0, 0x14)
mu.hook_add(UC_HOOK_CODE, wmat, begin=0x880810, end=0x880810); mu.hook_add(UC_HOOK_CODE, spawn, begin=0x87A470, end=0x87A470)
mu.mem_write(WM, struct.pack('<16f', 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)); w32(0xA75BC4, 0x5150)
def impact(loops_):
    unit(74, 0x31, True); w32(UN + 4, VW); w32(VW + 8, AP); tc(NM['th_uev'], (0x40, 0, 0))
    for _ in range(loops_): tc(NM['th_onmsg'], (4, 0x43, 0, 0, 0))
    fxs.clear(); tc(NM['th_uev'], (0x41, 0, 0)); return list(fxs)
check('impact effects: shockwave sized to the splash (110 / 150 .. 300 / 150), soil burst, big dust only past half charge; 40 ahead',
      [impact(0), impact(48)], [[(144, 0.733, 40.0, 0x5150), (17, 0.8, 40.0, 0x5150)], [(144, 2.0, 40.0, 0x5150), (17, 1.5, 40.0, 0x5150), (61, 2.5, 40.0, 0x5150)]])
# C_THANE.K2A action 0x31
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools')); from orc_archer_gen import read_k2a
kt = read_k2a(open(os.path.join(ROOT, 'assets', 'dwarfmauler', 'units', 'C_THANE.K2A'), 'rb').read())
ev_ = [(struct.unpack_from('<H', e, 0)[0], e[3], struct.unpack_from('<4i', e, 4)) for e in kt['slots'][0x31][0][1]]
mot = [e for e in ev_ if e[1] == 0]; fin = [(struct.unpack_from('<H', e, 0)[0], e[3], struct.unpack_from('<4i', e, 4)) for e in kt['slots'][0x27][0][1]]
check('C_THANE.K2A 0x31: the jump copy (51) of the finisher 0x27\'s motion 42 (Test 61e); reset at 1, conditional loop 7 -> 5, impact event at 24 with two blows, no combo window (event 0)',
      ([(f, o, p[0]) for f, o, p in mot] == [(f, o, 51) for f, o, p in fin if o == 0] and [p[0] for f, o, p in fin if o == 0] == [42], (1, 9, (0x40, 0, 0, -1)) in ev_, (7, 5, (5, 1, 1, -1)) in ev_, (24, 9, (0x41, 0, 0, -1)) in ev_,
       len([e for e in ev_ if e[0] == 24 and e[1] == 3]), [e for e in ev_ if e[1] == 9 and e[2][0] == 0]),
      (True, True, True, True, 2, []))
# Test 61e (USER 2026-12-19 "apply all"): Thane's speeds (SET_SPEED 0x0E right after the frame-0 PLAY_MOTION, back to 100 at the chain /
# the end / the first blow) and the Y-slam jump motion (C_DWARF.SAF 52 motions: 0-50 as before, 51 = 42 with the root raised 150 at the top)
def spd(s_):
    out = []
    for ln, evs in kt['slots'][s_]:
        e2 = [(struct.unpack_from('<H', e, 0)[0], e[3], struct.unpack_from('<i', e, 4)[0]) for e in evs]
        out.append((e2[0][1], e2[1][1:], [(f, v) for f, o, v in e2 if o == 0x0E]))
    return out
check('C_THANE.K2A speeds: stuns 0x16 (135 -> 100 at its chain 10) / 0x0B stunned / 0x18 airborne, flinch / stagger / burn 130, wind-ups 120 until the first blow',
      [spd(0x16), spd(0x0B), spd(0x18), spd(0x14), spd(0x15), spd(0x17), spd(0x25), spd(0x27), spd(0x2F)],
      [[(0, (14, 135), [(0, 135), (10, 100)])], [(0, (14, 135), [(0, 135), (39, 100)])], [(0, (14, 135), [(0, 135), (74, 100)])],
       [(0, (14, 130), [(0, 130), (15, 100)])], [(0, (14, 130), [(0, 130), (15, 100)])], [(0, (14, 130), [(0, 130), (15, 100)])],
       [(0, (14, 120), [(0, 120), (11, 100)])], [(0, (14, 120), [(0, 120), (8, 100)])], [(0, (14, 120), [(0, 120), (6, 100)])]])
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); import saf as _saf
_fr, _B = _saf.read_saf(open(os.path.join(ROOT, 'assets', 'dwarfmauler', 'units', 'C_DWARF.SAF'), 'rb').read())
_h = [round(float(_saf.pose(_B, 51, f)['Bip01'][3, 1] - _saf.pose(_B, 42, f)['Bip01'][3, 1]), 1) for f in (4, 8, 16, 24, 30)]
check('C_DWARF.SAF: 52 motions, 51 as long as 42, root raised 0 / 0 / 150 / 0 / 0 at frames 4 / 8 / 16 / 24 / 30', (len(_fr), _fr[51] == _fr[42], _h), (52, True, [0.0, 0.0, 150.0, 0.0, 0.0]))
# Thane's War Hammer (USER 15:17 / 15:19)
IT = B + 0x3A0000
mu.mem_write(IT, bytes(0xC0)); mu.mem_write(IT + 0x0C, struct.pack('<h', 0x4E40)); run(NM['lk_rename_c'], (SHOP, IT, INFO))
check('the shop item TW_MARK 0x4E40 is named "Thane\'s War Hammer" (lk_rename_c); its picture E_HS_RP_R20032', (cstr(IT + 0x40), 0x4E40, os.path.exists(os.path.join(ROOT, 'assets', 'itemimage', 'E_HS_RP_R20032.dds'))), ("Thane's War Hammer", 20032, True))
check('the shop item TW_MARK + 1 is named "Thane\'s Black War Hammer"; its picture E_HS_RP_R20033 (USER 15:35 "Offer both")',
      (rename(0x4E41), os.path.exists(os.path.join(ROOT, 'assets', 'itemimage', 'E_HS_RP_R20033.dds'))), ("Thane's Black War Hammer", True))
# his weapon page (type 54): a fake mesh list - variant 0 = Rupert's first hammer 42, variant 1 = 198
ML = B + 0x3B0000; PR = B + 0x3B1000
w32(NM['eq_fw'], NM['eq_world']); w32(NM['eq_world'] + 0x1F8, ML); w32(ML, 0x63); w32(ML + 4, ML + 0x100)
w32(ML + 0x100 + 54 * 8, 2); w32(ML + 0x100 + 54 * 8 + 4, PR); mu.mem_write(PR, struct.pack('<4i', 1, 42, 99, 198))
mu.mem_write(INFO + 54 * 0x12C + 0x2A, struct.pack('<h', 0))
def wshop(role, ch):
    mu.mem_write(TROOP, bytes(0x600)); w32(TROOP + 0x48, 0); w32(TROOP + 0x4c, role); w32(TROOP + 0x28, ch); names.clear()
    lst = SHOP + 54 * 0x14; lists[lst] = []
    run(NM['eq_fill'], (SHOP, 54, TROOP))
    return [(s16(i + 0x0C), s16(i + 0x0E), cstr(i + 0x40) if s16(i + 0x0C) >= 0x4E10 else '') for i in lists[lst]]
check('weapon page of Thane\'s own troop: "Thane\'s War Hammer" (372) in place of Rupert\'s first hammer, Rupert\'s other hammer kept, + "Thane\'s Black War Hammer" (373) + the three two-handed axes (USER 15:41; dwarf-sized 365-367, the Maulers\' axe items); Rupert\'s troop / a soldier troop of Thane: as before',
      [wshop(0, 74), wshop(0, 36), wshop(1, 74)],
      [[(0x4E40, 372, "Thane's War Hammer"), (1, 198, ''), (0x4E41, 373, "Thane's Black War Hammer"), (0x4E10, 365, 'Two-Handed Axe'), (0x4E11, 366, 'Dwarven Long Axe'), (0x4E12, 367, 'Dwarven Long Twin Axe')],
       [(0, 42, ''), (1, 198, '')], [(0, 42, ''), (1, 198, '')]])
check('Thane\'s axes in battle: 365 / 366 / 367 kept in his hand slot', [eqr(74, [m_, -1, -1]) for m_ in (365, 366, 367)], [[-1, 365, -1], [-1, 366, -1], [-1, 367, -1]])
# 2026-12-19 (USER 14:59 / 15:00): the Dwarven Cannoneers' cannon looks on the Dwarven Cannon list (type 45; WeaponMeshList -> 174)
PR2 = B + 0x3B2000
w32(ML + 0x100 + 45 * 8, 1); w32(ML + 0x100 + 45 * 8 + 4, PR2); mu.mem_write(PR2, struct.pack('<2i', 1, 174))
mu.mem_write(INFO + 45 * 0x12C + 0x2A, struct.pack('<h', 0))
def cshop(job):
    mu.mem_write(TROOP, bytes(0x600)); w32(TROOP + 0x48, job); names.clear()
    lst = SHOP + 45 * 0x14; lists[lst] = []
    run(NM['eq_fill'], (SHOP, 45, TROOP))
    return [(s16(i + 0x0C), s16(i + 0x0E), cstr(i + 0x40) if s16(i + 0x0C) >= 0x4E10 else '') for i in lists[lst]]
CNN = ['Bronze Dwarven Cannon', 'Black and Gold Dwarven Cannon', 'Runed Dwarven Cannon', 'Verdigris Dwarven Cannon', 'Long Dwarven Cannon', 'Dwarven Blunderbuss']
check('Dwarven Cannon list: the Cannoneers (73) get the game\'s cannon (174) + the six looks (variants 0x4E80-85, meshes 382-387); the Dwarves (56) only the game\'s',
      [cshop(73), cshop(56)], [[(0, 174, '')] + [(0x4E80 + i, 382 + i, CNN[i]) for i in range(6)], [(0, 174, '')]])
check('cannon look names (lk_rename_c) + their item pictures ItemImage E_HL_DC20096-20101 (DXT1 128, no mip-maps, as the game\'s E_HL_DC00)',
      ([rename(0x4E80 + i) for i in range(6)], [os.path.getsize(os.path.join(ROOT, 'assets', 'itemimage', 'E_HL_DC%d.dds' % (0x4E80 + i))) for i in range(6)]), (CNN, [8320] * 6))
check('Cannoneers in battle (eqr_fix): cannon set 77 - the look\'s hand mesh into slot 0 (his R Hand slot), slot 1 cleared, its back copy into slot 2; '
      'no cannon item / the game\'s 174 -> 174 / 381; a back id (388-393) maps back to its hand; axe set 78 - axes kept, back copy in slot 2',
      [eqr(77, [151, -1, -1]), eqr(77, [151, 150, 174]), eqr(77, [151, -1, 384]), eqr(77, [-1, -1, 391]), eqr(78, [151, 150, 386]), eqr(78, [151, -1, 174]), eqr(78, [151, -1, -1]),
       eqr(53, [151, -1, 384])],
      [[174, -1, 381], [174, -1, 381], [384, -1, 390], [385, -1, 391], [151, 150, 392], [151, -1, 381], [151, -1, 381], [151, -1, 384]])
w32(NM['eq_fw'], 0)
import thane_hammer_gen as TH
for nm_ in ('E_DW_THANE', 'E_DW_THANE_B'):
    d_ = open(os.path.join(ROOT, 'assets', 'dwarfmauler', 'units', nm_ + '.SMFX'), 'rb').read(); m_ = smfw.read(d_); o_ = m_['objs'][0]; v_ = o_['vb']
    t_ = smfw.tris(o_); a_, b_, c_ = v_[t_[:, 0], :3], v_[t_[:, 1], :3], v_[t_[:, 2], :3]; nn_ = np.cross(b_ - a_, c_ - a_)
    check('%s: one textured object (%s.BMP / _SPEC) + the two trail points, every face wound to its normal, UVs in 0..1' % (nm_, nm_),
          (smfw.write(m_) == d_, [o['name'] for o in m_['objs']], smfw.mat_tex(o_['mat'], 0), smfw.mat_tex(o_['mat'], 1), bool(((nn_ * v_[t_[:, 0], 3:6]).sum(1) > 0).all()),
           bool(v_[:, 6:8].min() >= 0 and v_[:, 6:8].max() <= 1), [open(os.path.join(ROOT, 'assets', 'dwarfmauler', 'units', nm_ + x), 'rb').read(128)[84:88] for x in ('.dds', '_SPEC.dds')]),
          (True, [nm_, 'booking00', 'booking01'], nm_ + '.BMP', nm_ + '_SPEC.BMP', True, True, [b'DXT1', b'DXT1']))
# ---- 2026-12-16: mesh slot collisions. The game loads every mesh into a slot 0..1099 by its number: K2UnitType ids, WeaponList ids,
# props (K2PropData id + 400), and the K2CorpseList meshes in file order from 314 (35 of them: 314-348). Our weapon ids 314-337 sat on
# the corpse / distance meshes -> moved to 350-373; armies saved with an old id are translated (eqr_fix2, dm_fix_c).
import re as _re
wl_ = open(os.path.join(ROOT, 'assets', 'dwarfmauler', 'units', 'WeaponList.txt'), 'rb').read().decode('latin1').split('\r\n')
wid_ = [int(l.split('\t')[0]) for l in wl_[1:] if l.strip()]
ut_ = [int(m_.group(1)) for m_ in _re.finditer(r'^(\d+)\t\S+\.SMF', open('/tmp/uz/Units/K2UnitType.txt', 'rb').read().decode('latin1'), _re.M | _re.I)]
cl_ = open('/tmp/uz/Units/K2CorpseList.txt', 'rb').read().decode('latin1').split()
ncorpse = sum(1 for t_ in cl_ if t_.upper().endswith('.SMF'))
ours_ = [27] if False else []
check('mesh slots: the installed WeaponList ids are unique, none in the corpse slots 314-%d, the prop slots 401-899 or the unit ids, our looks 1089-1098 free too' % (313 + ncorpse),
      (len(wid_) == len(set(wid_)), [i for i in wid_ if 314 <= i < 314 + ncorpse], [i for i in wid_ if 401 <= i <= 899], sorted(set(wid_) & set(ut_)), [i for i in range(1089, 1099) if i in wid_ or i in ut_]),
      (True, [], [], [], []))
def eqr2(ch, models):
    mu.mem_write(SL, bytes(0x40))
    for k, m_ in enumerate(models): w32(SL + 4 + k * 12, m_)
    run(NM['eqr_fix2'], (ch, SL)); return [struct.unpack('<i', bytes(mu.mem_read(SL + 4 + k * 12, 4)))[0] for k in range(3)]
check('old ids from saved armies translated (eqr_fix2, every character): Sergeant 314 / 318 -> 350 / 354, Walter shield 332 -> 368; dwarf 325 -> 361; Thane 336 -> 372, 329 -> 365',
      [eqr2(72, [314, 318, -1]), eqr2(72, [315, 332, -1]), eqr2(73, [325, -1, -1]), eqr2(74, [336, -1, -1]), eqr2(74, [-1, 329, -1])],
      [[350, 354, -1], [351, 368, -1], [361, -1, -1], [-1, 372, -1], [-1, 365, -1]])
# ---------------- Test 60: the Worn Battle Harness (look 6, C_HL_DH3, scripts/tools/dwarf_worn_gen.py) ----------------
d = open(os.path.join(U, 'C_HL_DH3.SMFX'), 'rb').read(); m3 = smfw.read(d); m0 = smfw.read(open(os.path.join(U, 'C_HL_DH0.SMFX'), 'rb').read())
check('Worn Battle Harness: C_HL_DH3.SMFX reads and writes back byte for byte', smfw.write(m3) == d, True)
mats = [(smfw.cstr(o['mat'][:255]), smfw.mat_tex(o['mat'], 0), smfw.mat_tex(o['mat'], 1)) for o in m3['objs']]
check('Worn Battle Harness materials: team, body, armour (its own textures)', mats,
      [('C_HL_D00_TEAM', 'C_HS_ir_team.BMP', ''), ('C_HL_DH3_BODY', 'C_HL_DH3_BODY.bmp', 'C_HL_DH3_SPEC.bmp'), ('C_HL_DH3_ARM', 'C_HL_DH3_ARM.bmp', 'C_HL_DH3_ARMSPEC.bmp')])
a0, a3 = m0['objs'][2], m3['objs'][2]; nA = len(a0['vb']); bvb = a3['vb'][nA:]
wb = a3['w'][a3['w']['v'] >= nA]; wsum = np.bincount(wb['v'] - nA, weights=wb['w'], minlength=len(bvb))
check('Worn Battle Harness: the Battle Harness geometry kept (team / body vertices identical, armour = its armour + the beard), the beard weighted to BoxBone05 / Bip01 Spine2 (sums 1), in front of the chest down to the belt',
      (bool(np.array_equal(m3['objs'][0]['vb'], m0['objs'][0]['vb']) and np.array_equal(m3['objs'][1]['vb'], m0['objs'][1]['vb'])), bool(np.array_equal(a3['vb'][:nA], a0['vb'])),
       sorted({a3['bones'][i] for i in wb['b']}), bool(np.allclose(wsum, 1)), bool(bvb[:, 1].min() < 80 and bvb[:, 1].max() > 125), len(a3['vb']) < 65536),
      (True, True, ['Bip01 Spine2', 'BoxBone05'], True, True, True))
# USER 10:04 ("the side braids are poking through the helmet"): the side braids (BoxBone01-04) off the Worn look only; every other body
# triangle kept; the beard's roots inside the helm's lower opening; the hair-lock picture's 1-bit alpha only inside R_BEARD
b0, b3 = m0['objs'][1], m3['objs'][1]
def _dom(o):
    d = np.zeros(len(o['vb']), int); wm = np.zeros(len(o['vb']))
    for v_, b_, w_ in o['w']:
        if w_ > wm[v_]: wm[v_] = w_; d[v_] = b_
    return np.array(o['bones'])[d]
SB = ['BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04']
T0, T3 = smfw.tris(b0), smfw.tris(b3); br0 = np.isin(_dom(b0), SB)[T0].any(1)
check('Worn Battle Harness: the side braids gone (BoxBone01-04), every other body triangle as the Battle Harness, the Battle Harness keeps its braids',
      (int(br0.sum()) > 0, bool(np.array_equal(T3, T0[~br0])), int(np.isin(_dom(b3), SB)[T3].any(1).sum())), (True, True, 0))
_rim = np.array([G.helm_bottom(math.atan2(x, z - 9.6)) for x, z in zip(bvb[:, 0], bvb[:, 2])]); top = bvb[bvb[:, 1] > _rim - 2.0]
check('Worn Battle Harness: no beard vertex above the helm\'s lower rim; the roots (within 2 of the rim) inside the helm opening (|x| < 9.5, behind the helm front)',
      (int((bvb[:, 1] > _rim).sum()), len(top) > 0, bool(np.abs(top[:, 0]).max() < 9.5), bool((top[:, 2] < 9.6 + 13.6 * np.sqrt(np.clip(1 - (np.abs(top[:, 0]) / 12.0) ** 2, 0, 1))).all())), (0, True, True, True))
_ad = np.asarray(Image.open(os.path.join(U, 'C_HL_DH3_ARM.dds')).convert('RGBA'))[..., 3]; _tr = _ad < 128
check('Worn Battle Harness armour picture: see-through texels (the locks\' edges) only inside the beard picture (x < 1152, y >= 1600)',
      (int(_tr[1600:, :1152].sum()) > 50000, int(_tr.sum() - _tr[1600:, :1152].sum())), (True, 0))
# USER 2026-12-18 ("tidy up the hands ... blocky/clay looking"; "Worn + Battle Harness"): dwarf_hands - one subdivision of the fists on
# the Battle Harness and the Worn look only (185 -> 740 hand triangles; the Slayer / Thane keep 185), crack-free (the body's open edges,
# position-welded, as before: 243 on the Battle Harness), the painted gauntlet differs from the game's texture only on the hand island
from collections import Counter as _C
def _hand(n):
    o = smfw.read(open(os.path.join(U, n + '.SMFX'), 'rb').read())['objs'][1]; T = smfw.tris(o); bn = _dom(o)
    ht = int(sum(all(b.endswith('Hand') for b in bn[t]) for t in T))
    P = np.round(o['vb'][:, :3], 4); key = {}; pid = np.array([key.setdefault(tuple(q), len(key)) for q in P])
    E = _C(tuple(sorted((pid[t[a]], pid[t[b]]))) for t in T for a, b in ((0, 1), (1, 2), (2, 0)))
    return ht, sum(1 for c in E.values() if c == 1)
check('Hands: Battle Harness / Worn fists subdivided (740 hand triangles), Slayer twice (2960, USER 12:22 "more detail ... fingers"), Thane unchanged (185), no new cracks (Battle Harness open edges 243)',
      [_hand(n)[0] for n in ('C_HL_DH0', 'C_HL_DH3', 'C_HL_DH1', 'C_HL_DH2')] + [_hand('C_HL_DH0')[1]], [740, 740, 2960, 185, 243])
check('Worn Battle Harness textures: DXT1, body 1024, armour 2048',
      [dds(f)[:3] for f in ('C_HL_DH3_BODY.dds', 'C_HL_DH3_SPEC.dds', 'C_HL_DH3_ARM.dds', 'C_HL_DH3_ARMSPEC.dds')],
      [(b'DDS ', 1024, 1024)] * 2 + [(b'DDS ', 2048, 2048)] * 2)
ip = Image.open(os.path.join(ROOT, 'assets', 'itemimage', 'A_HL_DAR19958.dds')); pp6 = Image.open(os.path.join(ROOT, 'assets', 'portrait', 'UV_HU_HERO_DWARF_6_Prt.dds'))
b6 = Image.open(os.path.join(ROOT, 'assets', 'body', 'UV_HU_HERO_DWARF_6_Bdy.dds'))
check('Worn Battle Harness pictures: item A_HL_DAR19958 (0x4DF6) 128 x 128, portrait UV_HU_HERO_DWARF_6_Prt 128 x 128, Barracks UV_HU_HERO_DWARF_6_Bdy 64 x 128',
      (0x4C00 + 31 * 16 + 6, ip.size, pp6.size, b6.size), (19958, (128, 128), (128, 128), (64, 128)))
print('battle harness: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
