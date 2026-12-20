"""t36 - the Arein looks (USER 2026-12-16 11:09 / 15:46 / 16:49 / 16:58 / 17:06: "Arein Soldier / Captain / High Elf Armor" for the
light elves; slim, a tailor-made helm, a team-coloured cape like Gerald's). The built exe's real code and the shipped files:
  - ea_variants: Elf body (row 2) + looks 11-13 = C_HL_AA0-2.SMF (slots 1080-1082) after the Elf Archer's 8-10; Human Elf Leader
    (row 29) + looks 6-8 = C_HL_AW0-2.SMF (1083-1085) after 3-5; a second call changes nothing;
  - nj_map keeps 11-13 (Elf Archer) / 6-8 (Elf Warrior); the Barracks armour pages offer the three looks to those jobs only (by
    name, variants 0x4C00 + body * 16 + look); look_sync gives the look on its own job, 0 elsewhere; preload / view fallback;
  - files: both skeletons = the base file's bones / motions byte for byte + 12 cape bones (tracks for every motion and frame); the six
    meshes (one bone a vertex, weight 1, bones in their skeleton, the cape the only _TEAM material and first, textures present,
    faces / UVs in range), teamInfo groups, textures, item / Barracks pictures, bfb_t entry, free mesh slots."""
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

ROOT = os.path.join(HERE, '..', '..')
# ---------------- ea_variants ----------------
mk_bodies(); run(NM['ea_variants'])
v2, v29 = variants(2), variants(29)
check('Elf body: 8 game looks + 8-10 C_HL_EA0-2 + 11-13 C_HL_AA0-2 (slots 1080-1082)', v2[8:], [(1089, 'C_HL_EA0.SMF'), (1090, 'C_HL_EA1.SMF'), (1091, 'C_HL_EA2.SMF'), (1080, 'C_HL_AA0.SMF'), (1081, 'C_HL_AA1.SMF'), (1082, 'C_HL_AA2.SMF')])
check('Human Elf Leader: 3 + 3-5 C_HL_EW0-2 + 6-8 C_HL_AW0-2 (slots 1083-1085)', v29[3:], [(1092, 'C_HL_EW0.SMF'), (1093, 'C_HL_EW1.SMF'), (1094, 'C_HL_EW2.SMF'), (1083, 'C_HL_AW0.SMF'), (1084, 'C_HL_AW1.SMF'), (1085, 'C_HL_AW2.SMF')])
b2 = r32(BT + 2 * 0x100 + 0x8c); run(NM['ea_variants'])
check('second call: nothing changes', (r32(BT + 2 * 0x100 + 0x8c), variants(2), variants(29)), (b2, v2, v29))
def nj(job, look): return struct.unpack('<i', struct.pack('<I', run(NM['nj_map'], (job, look))[0]))[0]
check('nj_map: Elf Archer 11-13 kept, 14 -> 8, 0-2 -> 8-10; Elf Warrior 6-8 kept, 9 -> 3, 1 -> 4; others untouched',
      ([nj(65, l) for l in (11, 12, 13, 14, 0, 2)], [nj(57, l) for l in (6, 7, 8, 9, 1)], nj(2, 12)), ([11, 12, 13, 8, 8, 10], [6, 7, 8, 3, 4], 12))
# ---------------- Barracks items / names / look_sync ----------------
w32(0xA75198 + 0x5B4, TBLO); w32(TBLO, INFO)
RANGE = {65: (16, 16), 57: (49, 49), 18: (35, 36), 2: (15, 15)}
w32(TI, TI + 0x100)
for j in range(80): mu.mem_write(TI + 0x100 + j * 0x18, struct.pack('<6i', -1, -1, -1, -1, *RANGE.get(j, (-1, -1))))
def shop(job, type_):
    mu.mem_write(TROOP, bytes(0x600)); w32(TROOP + 0x48, job); names.clear()
    lst = SHOP + type_ * 0x14; lists[lst] = []
    run(NM['eq_fill'], (SHOP, type_, TROOP))
    return [(s16(i + 0x0C), cstr(i + 0x40)) for i in lists[lst] if s16(i + 0x0C) >= 0x4C00]
IT = B + 0xB8000
def rename(variant):
    mu.mem_write(IT, bytes(0x80)); mu.mem_write(IT + 0x0C, struct.pack('<h', variant)); names.clear()
    run(NM['lk_rename_c'], (SHOP, IT, INFO)); return cstr(IT + 0x40)
def mk_troop(addr, job, variant=None, slot=2, type_=50, eqs=(44, 93)):
    mu.mem_write(addr, bytes(0x600)); w32(addr + 0x48, job)
    for k in range(6): w32(addr + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0) + 4, 0xFFFFFFFF)
    for k, t in enumerate(eqs): w32(addr + 0x88 + k * 0xc0 + 4, t & 0xFFFFFFFF)   # the Dwarf row: axe 44, 93, armour 50 in slot 2
    it = addr + (0x88 + slot * 0xc0 if slot < 3 else 0x2c8 + (slot - 3) * 0xc0)
    w32(it + 4, type_); mu.mem_write(it + 0x0A, struct.pack('<hh', 0, variant if variant is not None else 0))
    return addr
arein = lambda lst: [(v, nm) for v, nm in lst if nm.startswith('Arein')]
check('Elf Archer (65) Barracks armour (type 16, A_HU_LI): the three Arein looks = variants 0x4C2B-0x4C2D', arein(shop(65, 16)),
      [(0x4C2B, 'Arein Soldier Armor'), (0x4C2C, 'Arein Captain Armor'), (0x4C2D, 'Arein High Elf Armor')])
check('Elf Warrior (57) Barracks armour (type 49, A_HL_EL): the three = variants 0x4DD6-0x4DD8', arein(shop(57, 49)),
      [(0x4DD6, 'Arein Soldier Armor'), (0x4DD7, 'Arein Captain Armor'), (0x4DD8, 'Arein High Elf Armor')])
check('Dark Elf Archer (18, type 35), Infantry (2, type 15): no Arein looks', (arein(shop(18, 35)), arein(shop(2, 15))), ([], []))
check('names (lk_rename_c)', [rename(v) for v in (0x4C2B, 0x4C2D, 0x4DD7)], ['Arein Soldier Armor', 'Arein High Elf Armor', 'Arein Captain Armor'])
def mk_troop2(addr, job, variant=None, slot=5, type_=16, eqs=(-1, -1)):
    mu.mem_write(addr, bytes(0x600)); w32(addr + 0x48, job)
    for k in range(6): w32(addr + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0) + 4, 0xFFFFFFFF)
    for k, t in enumerate(eqs): w32(addr + 0x88 + k * 0xc0 + 4, t & 0xFFFFFFFF)
    it = addr + (0x88 + slot * 0xc0 if slot < 3 else 0x2c8 + (slot - 3) * 0xc0)
    w32(it + 4, type_); mu.mem_write(it + 0x0A, struct.pack('<hh', 0, variant if variant is not None else 0))
    return addr
EWEQ = (43, 94, 49)
cases = [(65, 0x4C2C, 5, 16, (-1, -1), 12, 'Elf Archer + Arein Captain -> look 12'), (57, 0x4DD8, 2, 49, EWEQ, 8, 'Elf Warrior + Arein High Elf -> look 8'),
         (57, 0x4C2B, 2, 49, EWEQ, 3, 'Elf Warrior + the Archer\'s Arein item -> its first look (3)'), (18, 0x4C2B, 5, 35, (-1, -1), 0, 'Dark Elf Archer + an Arein item -> look 0')]
troops[:] = [mk_troop2(PROF + 0x1000 + i * 0x700, j, v, sl, t, e) for i, (j, v, sl, t, e, want, nm) in enumerate(cases)]
for t in troops: w32(t + 0x38, 99)
mk_bodies(); run(NM['look_sync'])
for t, (j, v, sl, ty, e, want, nm) in zip(troops, cases): check('look_sync: ' + nm, r32(t + 0x38), want)
SELF = B + 0xB0000; A = B + 0xB1000
def preload(uj, look, ch=17):
    mk_bodies(); w32(NM['lk_force'], 0); pre.clear()
    mu.mem_write(A, struct.pack('<5i', uj, look, ch, 0, 0)); run(NM['lk_pre_c'], (SELF, A)); return [p[1] for p in pre if p[0] == uj]
check('preload: Elf model 14 look 12 / Human Elf Leader 46 look 7: their own look only; look 0: the three plain archer looks',
      (preload(14, 12), preload(46, 7, 75), preload(14, 0)), ([], [], [8, 9, 10]))
w32(NM['lk_force'], 0)
for uj, lk, loaded, want in ((14, 12, {(14, 12)}, 1012), (14, 12, {(14, 0)}, 1000), (46, 7, {(46, 1)}, 1001), (46, 4, {(46, 1)}, 1001), (46, 8, {(46, 2)}, 1002)):
    view_loaded.clear(); view_loaded.update(loaded)
    got = struct.unpack('<i', struct.pack('<I', run(NM['lk_view_c'], (0, uj, lk))[0]))[0]
    check('view: model %d look %d (loaded %s)' % (uj, lk, sorted(loaded)), got, want)
# ---------------- files ----------------
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools'))
import numpy as np, smfw, saf, pack, re
from orc_archer_gen import saf_raw
pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
U = os.path.join(ROOT, 'assets', 'arein', 'units')
CAPE = ['AR_Cape%d%d' % (c, k) for c in range(3) for k in range(4)]
sk = {}
for nm, base in (('C_HUMAN_ELF_LEADER.SAF', pk.read('C_HUMAN_ELF_LEADER.SAF')), ('C_ELF.SAF', open(os.path.join(ROOT, 'assets', 'spellsword', 'units', 'C_ELF.SAF'), 'rb').read())):
    new = open(os.path.join(U, nm), 'rb').read()
    na0, nb0, r0 = saf_raw(base); na1, nb1, r1 = saf_raw(new)
    fr, H = saf.read_saf(new); sk[nm] = (fr, {b['name']: b for b in H})
    trk = all(len(r1[nb0 + i][2]) == na1 for i in range(12))
    keys = all(len(H[nb0 + i]['tracks'][a][1]) == fr[a] for i in range(12) for a in range(na1))
    check(nm + ': the base bones / tracks byte for byte, motions unchanged, + the 12 cape bones (parents Spine2 / the bone above), a rotation key every frame, <= 45 bones',
          (na1 == na0, nb1, [x[0] for x in r1[:nb0]] == [x[0] for x in r0], all(r1[i][1] == r0[i][1] and r1[i][2] == r0[i][2] for i in range(nb0)),
           new[0x34:0x34 + 4 * na0] == base[0x34:0x34 + 4 * na0], [b['name'] for b in H[nb0:]], [b['parent'] for b in H[nb0:]], trk, keys, nb1 <= 45),
          (True, nb0 + 12, True, True, True, CAPE, ['Bip01 Spine2' if k == 0 else 'AR_Cape%d%d' % (c, k - 1) for c in range(3) for k in range(4)], True, True, True))
files = set(os.listdir(U))
for k in range(3):
    for pre_, sn in (('C_HL_AW', 'C_HUMAN_ELF_LEADER.SAF'), ('C_HL_AA', 'C_ELF.SAF')):
        m = smfw.read(open(os.path.join(U, '%s%d.SMFX' % (pre_, k)), 'rb').read()); fr, Hn = sk[sn]
        ok_w = ok_b = ok_i = ok_n = True; mats = []; tex_ok = True
        for o in m['objs']:
            w = o['w']; ok_w &= len(w) == len(o['vb']) and len(set(w['v'])) == len(o['vb']) and bool(np.all(w['w'] == 1.0))
            ok_b &= all(b in Hn or b in ('Bip01 L Toe0', 'Bip01 R Toe0') and sn == 'C_HUMAN_ELF_LEADER.SAF' for b in o['bones'])
            ok_i &= int(o['idx'].max()) < len(o['vb']) and bool(np.all(np.isfinite(o['vb'])))
            ok_n &= bool(np.allclose(np.linalg.norm(o['vb'][:, 3:6], axis=1), 1, atol=2e-3))
            mats.append(smfw.cstr(o['mat'][:255]))
            for s_ in (0, 1):
                t = smfw.mat_tex(o['mat'], s_)
                if t: tex_ok &= (t.rsplit('.', 1)[0] + '.dds') in files
        team = [i for i, n_ in enumerate(mats) if '_TEAM' in n_.upper()]
        check('%s%d: 4 objects (cape, body, limbs, armour), one bone a vertex at weight 1, bones in %s, indices / numbers in range, unit normals, the cape the only _TEAM material (first), textures present'
              % (pre_, k, sn), (len(m['objs']), ok_w, ok_b, ok_i, ok_n, team, tex_ok), (4, True, True, True, True, [0], True))
ti = open(os.path.join(ROOT, 'assets', 'elf', 'units', 'teamInfo.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').split('\n')
grp = {}; i = 1
while i < len(ti):
    if ti[i].strip() and i + 1 < len(ti) and ti[i + 1].strip().isdigit():
        n_ = int(ti[i + 1]); grp[ti[i].strip()] = ti[i + 2:i + 2 + n_]; i += 2 + n_
    else: i += 1
check('teamInfo.txt: the count line = the groups; C_HL_AR0-2_TEAM = { C_HL_AA<k>, C_HL_AW<k> }', (int(ti[0]), [grp.get('C_HL_AR%d_TEAM' % k) for k in range(3)]),
      (len(grp), [['C_HL_AA%d' % k, 'C_HL_AW%d' % k] for k in range(3)]))
dd = lambda f: open(os.path.join(U, f), 'rb').read()
check('textures: DXT1, armour 2048, body / limbs 1024, specs 1024 / 512, team 1-6 512 x 1024',
      all(dd(f)[84:88] == b'DXT1' for f in files if f.endswith('.dds')) and all(struct.unpack_from('<II', dd('C_HL_AR%d_%s.dds' % (k, t)), 12) == s_
          for k in range(3) for t, s_ in (('ARM', (2048, 2048)), ('ASPEC', (1024, 1024)), ('BODY', (1024, 1024)), ('BSPEC', (512, 512)), ('LIMB', (1024, 1024)), ('LSPEC', (512, 512))))
      and all(struct.unpack_from('<II', dd('C_HL_AR%d_TEAM_%d.dds' % (k, n_)), 12) == (1024, 512) for k in range(3) for n_ in range(1, 7)), True)
pics = [os.path.exists(os.path.join(ROOT, 'assets', 'itemimage', '%s%d.dds' % (b, 0x4C00 + body * 16 + lk))) for b, body, lks in (('A_HU_LI', 2, (11, 12, 13)), ('A_HL_EL', 29, (6, 7, 8))) for lk in lks]
bdy = [os.path.exists(os.path.join(ROOT, 'assets', 'body', 'UV_DU_DARK_ARCHER_%d_Bdy.dds' % lk)) for lk in (11, 12, 13)]
bt = [struct.unpack('<hhhh', bytes(mu.mem_read(NM['bfb_t'] + i * 12, 8))) for i in range(8)]
check('item pictures A_HU_LI19499-19501 / A_HL_EL19926-19928, Barracks pictures UV_DU_DARK_ARCHER_11-13_Bdy, bfb_t archer entry looks 8-13',
      (pics, bdy, (17, 17, 8, 13) in bt), ([True] * 6, [True] * 3, True))
wl = [int(l.split('\t')[0]) for l in dd('../../dwarfmauler/units/WeaponList.txt').decode('latin1').split('\r\n')[1:] if l.strip()]
check('mesh slots 1080-1085: no weapon / unit type / prop id there, below our 1089-1098', [i for i in wl if 1080 <= i <= 1098], [])
print('arein looks: %d checks, %d problems' % (n, bad))
