"""t48 - Kendal's KUF2 look (USER 2026-12-19 08:25: a second look for Kendal from the KUF2 Kendal.blend; 09:1x Barracks armour item,
team-colour tabard). The built exe's real code and the shipped files:
  - ea_variants: Kendal's body type (row 16, via K2UnitJob 31 C_KENDAL.K2A, look 0 = C_HP_KD.SMF mesh 63) gets look 1 = C_HP_KDX0.SMF
    in mesh slot 1086; again -> unchanged; a body whose first mesh is not C_HP_KD (or with 2 looks) is left alone;
  - Barracks: Kendal's hero armour page (type 62, A_HP_KD; hero record +0x4c 0, character 37) offers "Kendal's Templar Plate" =
    variant 0x4E60; not for another hero, not for a troop, not on another type; lk_rename_c names it;
  - look_sync: Kendal wearing it -> leader look (+0x30) 1; his own armour -> 0; another hero's +0x30 untouched;
  - lk_pre_c: model 31 look 1 -> look added and queued again; look 0 nothing; lk_view_c: look 1 not loaded -> look 0;
  - weapons (USER 09:1x "Yes, as weapon items"): his right / left weapon pages (types 60 / 61) offer the KUF2 mace (0x4E70, mesh
    379) / warhammer (0x4E71, mesh 380); E_HP_KDX_R / _L.SMFX as the game's weapon of that hand, WeaponList + 379 / 380, pictures;
  - files: C_HP_KDX0.SMFX (body + team tabard, Kendal's bones, <= 3 weights summing to 1, faces outward, materials / textures),
    textures (body / spec 1024 x 4096, 7 team textures), teamInfo group, item / Barracks / portrait pictures."""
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
UJ_TYPE = {31: 16, 54: 34}
def mk_bodies(kd_first='C_HP_KD.SMF', kd_n=1):
    for uj, ty in UJ_TYPE.items(): w32(JR + uj * 0x40 + 0x24, ty)
    def vec(row, names):
        buf = HEAP[0]; HEAP[0] += len(names) * 0x44 + 16
        for i, (sid, nm) in enumerate(names):
            mu.mem_write(buf + i * 0x44, struct.pack('<i', sid) + nm.encode() + b'\0' * (64 - len(nm)))
        rec = BT + row * 0x100; w32(rec + 0x8c, buf); w32(rec + 0x90, buf + len(names) * 0x44); w32(rec + 0x94, buf + len(names) * 0x44)
    vec(16, [(63, kd_first), (64, 'C_HP_KDZ.SMF')][:kd_n])
    vec(34, [(149, 'C_HL_D00.SMF'), (153, 'C_HL_D01.SMF'), (154, 'C_HL_D02.SMF')])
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
v16 = variants(16)
check('Kendal body (row 16): look 0 kept + look 1 = C_HP_KDX0.SMF in slot 1086', v16, [(63, 'C_HP_KD.SMF'), (1086, 'C_HP_KDX0.SMF')])
check('the dwarf looks still added alongside', len(variants(34)), 7)
b16 = r32(BT + 16 * 0x100 + 0x8c); run(NM['ea_variants'])
check('second call: nothing changes', (r32(BT + 16 * 0x100 + 0x8c), variants(16)), (b16, v16))
mk_bodies(kd_first='C_HP_XX.SMF'); run(NM['ea_variants']); check('a body whose first mesh is not C_HP_KD is left alone', len(variants(16)), 1)
mk_bodies(kd_n=2); run(NM['ea_variants']); check('a Kendal body with 2 looks already (not ours) is left alone', len(variants(16)), 2)
# ---------------- Barracks ----------------
w32(0xA75198 + 0x5B4, TBLO); w32(TBLO, INFO)
w32(TI, TI + 0x100)
for j in range(80): mu.mem_write(TI + 0x100 + j * 0x18, struct.pack('<6i', -1, -1, -1, -1, -1, -1))
def shop(ch, type_, hero=True):
    mu.mem_write(TROOP, bytes(0x600)); w32(TROOP + 0x28, ch); w32(TROOP + 0x4c, 0 if hero else 1); w32(TROOP + 0x48, 0); names.clear()
    lst = SHOP + type_ * 0x14; lists[lst] = []
    run(NM['eq_fill'], (SHOP, type_, TROOP))
    return [(s16(i + 0x0C), cstr(i + 0x40)) for i in lists[lst] if s16(i + 0x0C) >= 0x4C00]
check('Kendal (37) hero armour page, type 62: + "Kendal\'s Templar Plate" = variant 0x4E60', shop(37, 62), [(0x4E60, "Kendal's Templar Plate")])
check('his page keeps the game\'s armour item first', len(lists[SHOP + 62 * 0x14]), 2)
check('Gerald (32), type 62: nothing', shop(32, 62), [])
check('Kendal as a troop record (+0x4c set): nothing', shop(37, 62, False), [])
check('Kendal\'s right-weapon page (type 60): + "Kendal\'s Templar Mace" = variant 0x4E70, mesh 379 (no armour item)', (shop(37, 60), [r32(i + 0x0C) >> 16 for i in lists[SHOP + 60 * 0x14] if s16(i + 0x0C) == 0x4E70]), ([(0x4E70, "Kendal's Templar Mace")], [379]))
check('Kendal\'s left-weapon page (type 61): + "Kendal\'s Templar Warhammer" = variant 0x4E71, mesh 380', (shop(37, 61), [r32(i + 0x0C) >> 16 for i in lists[SHOP + 61 * 0x14] if s16(i + 0x0C) == 0x4E71]), ([(0x4E71, "Kendal's Templar Warhammer")], [380]))
check('Gerald (32) / a Kendal troop record, type 60: no KUF2 weapon', (shop(32, 60), shop(37, 60, False)), ([], []))
IT = B + 0xB8000
def rename(variant):
    mu.mem_write(IT, bytes(0x80)); mu.mem_write(IT + 0x0C, struct.pack('<h', variant)); names.clear()
    run(NM['lk_rename_c'], (SHOP, IT, INFO)); return cstr(IT + 0x40)
check('names: 0x4E60 / 0x4E70 / 0x4E71 -> the plate / mace / warhammer; Thane\'s hammer 0x4E40 unchanged', [rename(0x4E60), rename(0x4E70), rename(0x4E71), rename(0x4E40)],
      ["Kendal's Templar Plate", "Kendal's Templar Mace", "Kendal's Templar Warhammer", "Thane's War Hammer"])
# ---------------- look_sync ----------------
def mk_rec(addr, ch, variant, slot=2, type_=62, look=5):
    mu.mem_write(addr, bytes(0x600)); w32(addr + 0x28, ch); w32(addr + 0x2c, ch); w32(addr + 0x4c, 0); w32(addr + 0x48, 0); w32(addr + 0x30, look)
    for k in range(6): w32(addr + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0) + 4, 0xFFFFFFFF)
    w32(addr + 0x88 + 4, 60); w32(addr + 0x88 + 0xc0 + 4, 61)
    it = addr + (0x88 + slot * 0xc0 if slot < 3 else 0x2c8 + (slot - 3) * 0xc0)
    w32(it + 4, type_); mu.mem_write(it + 0x0A, struct.pack('<hh', 0, variant))
    return addr
cases = [(37, 0x4E60, 2, 1, 'Kendal wearing the Templar Plate -> look 1'), (37, 0, 2, 0, 'Kendal in his own armour -> look 0'),
         (37, 0x4E60, 5, 1, 'Kendal, the item on the second armour page -> look 1'), (32, 0x4E60, 2, 5, 'Gerald (+0x30 = 5): untouched')]
troops[:] = [mk_rec(PROF + 0x1000 + i * 0x700, ch, v, sl) for i, (ch, v, sl, want, nm) in enumerate(cases)]
mk_bodies(); run(NM['look_sync'])
for t, (ch, v, sl, want, nm) in zip(troops, cases): check('look_sync: ' + nm, r32(t + 0x30), want)
w32(troops[0] + 0x88 + 2 * 0xc0 + 0x0C, 0); run(NM['look_sync'])
check('look_sync: Kendal takes the plate off again -> look 0', r32(troops[0] + 0x30), 0)
# ---------------- preload / view ----------------
SELF = B + 0xB0000; A = B + 0xB1000
def preload(uj, look, ch=37, force=0, fresh=True):
    if fresh: mk_bodies()
    w32(NM['lk_force'], force); pre.clear()
    mu.mem_write(A, struct.pack('<5i', uj, look, ch, 0, 0)); run(NM['lk_pre_c'], (SELF, A))
    return [p[1] for p in pre if p[0] == uj], r32(NM['lk_force']), len(variants(16))
check('preload: model 31 look 1 (variant not there yet): look added, look 1 queued again', preload(31, 1), ([1], 0, 2))
check('preload: model 31 look 0: nothing', preload(31, 0)[:2], ([], 0))
check('preload: inside a forced preload: nothing', preload(31, 1, 37, 1)[:2], ([], 1))
w32(NM['lk_force'], 0)
for uj, lk, loaded, want in ((31, 1, {(31, 1)}, 1001), (31, 1, {(31, 0)}, 1000), (31, 0, {(31, 0)}, 1000)):
    view_loaded.clear(); view_loaded.update(loaded)
    got = struct.unpack('<i', struct.pack('<I', run(NM['lk_view_c'], (0, uj, lk))[0]))[0]
    check('view: model %d look %d (loaded %s)' % (uj, lk, sorted(loaded)), got, want)
# ---------------- files ----------------
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import numpy as np, smfw, saf, pack
from PIL import Image
pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
U = os.path.join(ROOT, 'assets', 'kendal', 'units')
d = open(os.path.join(U, 'C_HP_KDX0.SMFX'), 'rb').read(); m = smfw.read(d)
check('C_HP_KDX0.SMFX reads and writes back byte for byte', smfw.write(m) == d, True)
_, H = saf.read_saf(pk.read('C_KENDAL.SAF')); sk0 = {b['name'] for b in H}
# Test 64c: Kendal's banners and head streamers move - our own C_KENDAL.SAF = the game's bones (all kept, same order) + 5 cloth chains
_, H2 = saf.read_saf(open(os.path.join(U, 'C_KENDAL.SAF'), 'rb').read()); sk = {b['name'] for b in H2}
check('our C_KENDAL.SAF keeps every game bone in order and adds the cloth chains (banners on the forearms, 3 head streamers)',
      ([b['name'] for b in H2[:len(H)]] == [b['name'] for b in H], len(H2) <= 112,
       sorted({b['name'].rstrip('0123456789') for b in H2[len(H):]})), (True, True, ['KD_BanL', 'KD_BanR', 'KD_StrA', 'KD_StrB', 'KD_StrC']))
# Test 64h (USER 2026-12-20 08:23: all of Kendal's weapons floated at his head / shoulders): the engine numbers bones in tree order
# (depth first) and the K2A weapon slots name them by that number - our file must BE in tree order, hands at 20 / 13 as the game's
_kids = {}
for _b in H2: _kids.setdefault(_b['parent'], []).append(_b['name'])
_ord = []
def _dfs(n_):
    _ord.append(n_); [_dfs(c_) for c_ in _kids.get(n_, []) if c_ != n_]
_dfs(H2[0]['name'])
check('our C_KENDAL.SAF is in tree order (as the engine numbers it): weapon bones 20 Dummy08_Rhand / 13 Dummy07_Lhand; cloth chains hang from the root',
      (_ord == [b['name'] for b in H2], _ord[20], _ord[13], sorted({b['parent'] for b in H2[len(H):] if not b['parent'].startswith('KD_')})),
      (True, 'Dummy08_Rhand', 'Dummy07_Lhand', ['Bip01']))
ok = []
for o in m['objs']:
    V = len(o['vb']); T = smfw.tris(o); w = o['w']; nrm = o['vb'][:, 3:6]; uv = o['vb'][:, 6:8]
    cnt = np.bincount(w['v'], minlength=V); sm = np.bincount(w['v'], w['w'], minlength=V)
    cr = np.cross(o['vb'][T[:, 1], :3] - o['vb'][T[:, 0], :3], o['vb'][T[:, 2], :3] - o['vb'][T[:, 0], :3])
    ok.append((set(o['bones']) <= sk, int(cnt.min()) >= 1 and int(cnt.max()) <= 3, bool(np.allclose(sm, 1, atol=1e-4)), int(T.max()) < V,
               bool((uv >= -0.001).all() and (uv <= 1.001).all()), bool(np.allclose(np.linalg.norm(nrm, axis=1), 1, atol=1e-3)),
               float(((cr * nrm[T].mean(1)).sum(1) > 0).mean()) > 0.97, o['flags'], V < 65536, o['prim']))
check('both objects: Kendal\'s bones, 1-3 weights summing to 1, indices / UVs in range, unit normals, faces outward, skinned, lists',
      ok, [(True, True, True, True, True, True, True, 1, True, 0)] * 2)
mats = [(o['name'], smfw.cstr(o['mat'][:255]), smfw.mat_tex(o['mat'], 0), smfw.mat_tex(o['mat'], 1)) for o in m['objs']]
check('materials', mats, [('C_HP_KDX0_0', 'C_HP_KDX0_Body', 'C_HP_KDX0_Body.BMP', 'C_HP_KDX0_Spec.BMP'), ('C_HP_KDX0_1', 'C_HP_KDX0_Team', 'C_HP_KDX0_TEAM.bmp', '')])
check('the team object (tabard) rides on the Heroes tabard chain only, as C_HP_KD\'s', sorted(m['objs'][1]['bones']), ['BoxBone_s01', 'BoxBone_s02', 'BoxBone_s03', 'BoxBone_s04'])
check('the helmet is on BoxBone_mask, the pauldrons on BoxBone_L01 / L03 (C_HP_KD\'s own)', {'BoxBone_mask', 'BoxBone_L01', 'BoxBone_L03'} <= set(m['objs'][0]['bones']), True)
P = m['objs'][0]['vb'][:, :3]
check('size as C_HP_KD (height 225-240, feet at the ground)', (225 < P[:, 1].max() < 240, -6 < P[:, 1].min() < 2), (True, True))
def dds(f):
    b = open(f, 'rb').read(); h, w = struct.unpack_from('<II', b, 12); return w, h, b[84:88]
check('body / spec textures 1024 x 4096 DXT1', [dds(os.path.join(U, 'C_HP_KDX0_%s.dds' % k)) for k in ('Body', 'Spec')], [(1024, 4096, b'DXT1')] * 2)
check('team textures: neutral + 6, 256 x 1024', [dds(os.path.join(U, 'C_HP_KDX0_TEAM%s.dds' % s)) for s in [''] + ['_%d' % i for i in range(1, 7)]], [(256, 1024, b'DXT1')] * 7)
ti = open(os.path.join(ROOT, 'assets', 'elf', 'units', 'teamInfo.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').split('\n')
i = ti.index('C_HP_KDX0_TEAM'); n_groups = sum(1 for k, l in enumerate(ti[1:]) if l.strip() and ti[k].strip() == '' )
check('teamInfo: group C_HP_KDX0_TEAM = { C_HP_KDX0 }', ti[i:i + 3], ['C_HP_KDX0_TEAM', '1', 'C_HP_KDX0'])
check('teamInfo: the group count line matches', int(ti[0]), sum(1 for k in range(1, len(ti) - 1) if ti[k - 1].strip() == '' and ti[k].strip() and not ti[k].strip().isdigit()) + 1)
A = os.path.join(ROOT, 'assets')
check('pictures: item A_HP_KD20064 128 DXT1, Barracks 64 x 128, portrait 128 x 256', [dds(os.path.join(A, p))[:2] for p in ('itemimage/A_HP_KD20064.dds', 'body/UV_HU_HERO_KENDAL_1_Bdy.dds', 'portrait/UV_HU_HERO_KENDAL_1_Prt.dds')], [(128, 128), (64, 128), (128, 256)])
# weapons
_, H2 = saf.read_saf(pk.read('C_KENDAL.SAF')); Bw = {b['name']: np.linalg.inv(b['ib']) for b in H2}
for wn, tpl, head in (('E_HP_KDX_R', 'E_HP_KD1_R.SMFX', 1), ('E_HP_KDX_L', 'E_HP_KD2_L.SMFX', -1)):
    d = open(os.path.join(U, wn + '.SMFX'), 'rb').read(); wm = smfw.read(d); tp = smfw.read(pk.read(tpl))
    o = [x for x in wm['objs'] if not x['name'].startswith('booking')][0]; P = o['vb'][:, :3]; T = smfw.tris(o)
    cr = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); out_ = float(((cr * o['vb'][T, 3:6].mean(1)).sum(1) > 0).mean())
    near = P[np.linalg.norm(P[:, [0, 2]] - np.median(P[:, [0, 2]], 0), axis=1) < 4]   # the shaft's vertices: on the y axis
    b1 = [x for x in wm['objs'] if x['name'] == 'booking01'][0]['vb'][:, 1].mean()
    check(wn + ': reads back; objects as ' + tpl + ' (mesh + booking00 / 01, unskinned); material / texture ' + wn,
          (smfw.write(wm) == d, [x['name'] if x['name'].startswith('booking') else 'mesh' for x in wm['objs']], [x['name'] if x['name'].startswith('booking') else 'mesh' for x in tp['objs']],
           o['flags'], smfw.mat_tex(o['mat'], 0)), (True, [x['name'] if x['name'].startswith('booking') else 'mesh' for x in tp['objs']], [x['name'] if x['name'].startswith('booking') else 'mesh' for x in tp['objs']], 0, wn + '.BMP'))
    check(wn + ': faces outward, handle through the grip (origin), head end as the game\'s (%+d y), booking01 at that tip' % head,
          (out_ > 0.97, bool(np.abs(np.median(near[:, [0, 2]], 0)).max() < 1.5), (abs(P[:, 1].max()) > abs(P[:, 1].min())) == (head > 0), abs(b1 - (P[:, 1].max() if head > 0 else P[:, 1].min())) < 12), (True, True, True, True))   # booking01: the game's sits ~8 past the tip
    check(wn + '.dds 512 DXT1', dds(os.path.join(U, wn + '.dds')), (512, 512, b'DXT1'))
wl = open(os.path.join(U, 'WeaponList.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').strip().split('\n')
hk = open(os.path.join(ROOT, 'assets', 'highknight', 'units', 'WeaponList.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').strip().split('\n')
check('WeaponList: the High Knights\' + 379 E_HP_KDX_R / 380 E_HP_KDX_L, count line', (wl[1:-2] == hk[1:], wl[-2:], int(wl[0]) == len(wl) - 1), (True, ['379\tE_HP_KDX_R.SMF', '380\tE_HP_KDX_L.SMF'], True))
check('weapon item pictures E_HP_KD_R20080 / E_HP_KD_L20081 128 DXT1', [dds(os.path.join(A, 'itemimage', p)) for p in ('E_HP_KD_R20080.dds', 'E_HP_KD_L20081.dds')], [(128, 128, b'DXT1')] * 2)
# 12 team colours (USER 09:41 "there are 12 team colours"): game colours 0-4 read _2.._6 (ours, hues as C_HU_W1_Team's); brown and
# the 6 new colours ask for _7.._13, which tc_name turns into _1 and tex_fix recolours - run that real path on our _1
NMB = B + 0x300000; PBB = NMB + 0x800; BUFB = B + 0x310000
d1 = open(os.path.join(U, 'C_HP_KDX0_TEAM_1.dds'), 'rb').read(); means = []
for num in range(7, 14):
    mu.mem_write(NMB, ('Data\\Units\\C_HP_KDX0_TEAM_%d.dds' % num).encode() + b'\0' * 16); r_tc = run(NM['tc_name'], (NMB,))[0]
    mu.mem_write(BUFB, d1); w32(PBB, BUFB); run(NM['tex_fix'], (NMB, PBB, len(d1)))
    outb = bytes(mu.mem_read(r32(PBB), len(d1))); open('/tmp/_kt.dds', 'wb').write(outb)
    a_ = np.asarray(Image.open('/tmp/_kt.dds').convert('RGB')).astype(float); means.append((r_tc, outb != d1, a_.reshape(-1, 3).mean(0)))
check('team colours 5, 7-12: tc_name takes our _1 and tex_fix recolours it (7 of 7)', [(r, c) for r, c, m in means], [(1, True)] * 7)
allm = [np.asarray(Image.open(os.path.join(U, 'C_HP_KDX0_TEAM_%d.dds' % k)).convert('RGB')).astype(float).reshape(-1, 3).mean(0) for k in range(2, 7)] + [m for r, c, m in means]
dmin = min(np.linalg.norm(allm[i] - allm[j]) for i in range(12) for j in range(i + 1, 12))
check('all 12 team colours of the tabard differ (smallest mean-colour distance > 8)', dmin > 8, True)
print('kendal look: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
