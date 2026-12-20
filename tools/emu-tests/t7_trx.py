"""Test 40: troop expansion (net/trx.c) in the built exe, emulated.
 1) the three hooks: record pointer (in object / buffer / skipped), count store (object keeps <= 70), GetTroopRoster;
 2) two players rebuilt alternately in random orders for many rounds (as co-op does) against a model of Keaton's single-buffer
    algorithm run for each player ALONE: every player's object, buffer and roster must match his own model exactly."""
import struct, random
from unicorn import *
from unicorn.x86_const import *
import pefile
EXE = '/home/claude/battle-for-bersia-mp/dist/Heroes_MP_v1.5.1.exe'
mu = Uc(UC_ARCH_X86, UC_MODE_32)
pe = pefile.PE(EXE); img = pe.get_memory_mapped_image()
mu.mem_map(0x400000, (len(img) + 0xFFFF) & ~0xFFFF); mu.mem_write(0x400000, img)
STK = 0x100000; mu.mem_map(STK, 0x100000)
HEAP = 0x30000000; mu.mem_map(HEAP, 0x1000000); hp = [HEAP]
END = 0x2FFF0000; mu.mem_map(END, 0x1000); mu.mem_write(END, b'\xf4')
def new_hook(uc, addr, size, ud):                 # operator new 0x8D5E88 (cdecl size) -> bump heap
    sp = uc.reg_read(UC_X86_REG_ESP); ret = struct.unpack('<I', uc.mem_read(sp, 4))[0]; n = struct.unpack('<I', uc.mem_read(sp + 4, 4))[0]
    a = hp[0]; hp[0] += (n + 15) & ~15; uc.mem_write(a, b'\xAB' * n)
    uc.reg_write(UC_X86_REG_EAX, a); uc.reg_write(UC_X86_REG_ESP, sp + 4); uc.reg_write(UC_X86_REG_EIP, ret)
mu.hook_add(UC_HOOK_CODE, new_hook, begin=0x8D5E88, end=0x8D5E88)
w32 = lambda a, v: mu.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF)); r32 = lambda a: struct.unpack('<I', mu.mem_read(a, 4))[0]
def run_at(eip, stops, regs, frame):
    ebp = STK + 0x80000; mu.reg_write(UC_X86_REG_EBP, ebp); mu.reg_write(UC_X86_REG_ESP, ebp - 0x100)
    for off, v in frame.items(): w32(ebp + off, v)
    for r, v in regs.items(): mu.reg_write(r, v)
    hit = []
    def stop(uc, a, s, ud): hit.append(a); uc.emu_stop()
    hs = [mu.hook_add(UC_HOOK_CODE, stop, begin=s, end=s) for s in stops]
    mu.emu_start(eip, 0, count=200000)
    for h in hs: mu.hook_del(h)
    return hit[0] if hit else None, ebp, mu.reg_read(UC_X86_REG_ESP) - (ebp - 0x100)
OBJ = 0x2700
def new_player():
    a = hp[0]; hp[0] += OBJ; mu.mem_write(a, b'\0' * OBJ); mu.mem_write(a + 0x265c, b'\x01'); return a
def rec_ptr(pl, i):
    at, ebp, sp = run_at(0x4D0E11, (0x4D0E25, 0x4D0DC5), {}, {-0x48: i, -0x38: pl, -0x28: 0})
    assert sp == 0, 'stack moved %d' % sp
    if at == 0x4D0DC5: return None
    assert at == 0x4D0E25
    assert mu.reg_read(UC_X86_REG_EDX) == pl and mu.reg_read(UC_X86_REG_ECX) == i * 0x88
    return r32(ebp - 0x28)
def store(pl, cnt):
    at, ebp, sp = run_at(0x4D1210, (0x4D1216,), {UC_X86_REG_EAX: cnt, UC_X86_REG_EDX: pl, UC_X86_REG_EBX: 0x1234, UC_X86_REG_ESI: 0x5678}, {})
    assert at == 0x4D1216 and sp == 0 and mu.reg_read(UC_X86_REG_EBX) == 0x1234 and mu.reg_read(UC_X86_REG_ESI) == 0x5678
    mu.mem_write(pl + 0x265c, b'\0')               # what 0x4D1219 does next
def roster(pl):
    sp = STK + 0x60000; w32(sp, END); mu.reg_write(UC_X86_REG_ESP, sp); mu.reg_write(UC_X86_REG_ECX, pl)
    mu.emu_start(0x423730, END, count=100000)
    assert mu.reg_read(UC_X86_REG_ESP) == sp + 4
    return mu.reg_read(UC_X86_REG_EAX)
# ---- 1) hooks ----
p = new_player()
ok = rec_ptr(p, 5) == p + 0x12c + 5 * 0x88 and rec_ptr(p, 69) == p + 0x12c + 69 * 0x88
b100 = rec_ptr(p, 100); b70 = rec_ptr(p, 70)
ok &= b100 is not None and b100 - b70 == 30 * 0x88 and rec_ptr(p, 255) is None and rec_ptr(p, 300) is None
print('record pointer: in object below 70, buffer 70-254, skipped 255+ :', ok)
q = new_player(); h0 = hp[0]; store(q, 40)
print('70 or fewer: object count 40, roster = object, nothing allocated:', r32(q + 0x128) == 40 and roster(q) == q + 0x128 and hp[0] == h0)
for i in range(120):
    a = rec_ptr(p, i); mu.mem_write(a, struct.pack('<I', 0x7000 + i) + bytes(0x84))
store(p, 120); rp = roster(p)
print('120 troops: object keeps 70, roster count 120 with all records:', r32(p + 0x128) == 70 and r32(rp) == 120 and
      all(r32(rp + 4 + i * 0x88) == 0x7000 + i for i in range(120)))
# ---- 2) model: Keaton's algorithm, ONE buffer, run for a single player ----
class Model:
    def __init__(s): s.buf = [None] * 255; s.cnt = 0; s.keys = []; s.valid = False; s.obj = [None] * 70; s.ocnt = 0
    def rebuild(s, recs, first):
        cnt = min(len(recs), 255)
        for i in range(cnt):
            if i < 70: s.obj[i] = list(recs[i])
            else: s.buf[i] = list(recs[i])
        n = min(cnt, 70)
        if s.valid and not first and s.served:
            for j in range(min(n, len(s.keys))):
                a, b, k = s.obj[j], s.buf[j], s.keys[j]
                if a[0] and a[0] == k[0] == b[0] and a[1] == k[1] and a[2] == k[2] and (a[1] != b[1] or a[2] != b[2]): a[1], a[2] = b[1], b[2]
        for j in range(n): s.buf[j] = list(s.obj[j])
        s.keys = [(s.obj[j][0], s.obj[j][1], s.obj[j][2]) for j in range(n)]
        s.cnt = cnt; s.valid = True; s.served = cnt > 70; s.ocnt = n
def write_rec(addr, r): mu.mem_write(addr, struct.pack('<I', r[0]) + bytes(0x48) + struct.pack('<IH', r[1], r[2]) + bytes(0x88 - 0x52))
def read_rec(addr): b = bytes(mu.mem_read(addr, 0x88)); return [struct.unpack_from('<I', b, 0)[0], struct.unpack_from('<I', b, 0x4c)[0], struct.unpack_from('<H', b, 0x50)[0]]
random.seed(7); bad = 0; rounds = 0
for trial in range(12):
    pls = [new_player(), new_player()]; models = [Model(), Model()]; troops = [[0x9000 + 0x100 * k + i for i in range(200)] for k in range(2)]
    first = [True, True]
    for rnd in range(25):
        order = [0, 1] if random.random() < 0.5 else [1, 0]
        for k in order:
            n = random.choice([10, 50, 69, 70, 71, 90, 140, 200, 254, 255])
            recs = [(troops[k][i], random.choice([0, 1, 5]), random.choice([0, 3])) for i in range(min(n, 200))]
            # the rebuild keeps the per-record fields of a troop already listed (as the game's list does)
            for i in range(len(recs)):
                if i < 70 and not first[k]:
                    old = read_rec(pls[k] + 0x12c + i * 0x88)
                    if old[0] == recs[i][0]: recs[i] = (recs[i][0], old[1], old[2])
            for i, r in enumerate(recs):
                a = rec_ptr(pls[k], i)
                if a: write_rec(a, r)
            store(pls[k], len(recs)); models[k].rebuild(recs, first[k]); first[k] = False
            # consumers change +0x4C / +0x50 in what GetTroopRoster hands out
            rp = roster(pls[k]); cnt = r32(rp)
            for j in random.sample(range(min(cnt, 70)), min(cnt, 70) // 4):
                v1, v2 = random.randrange(1 << 20), random.randrange(1 << 16)
                a = rp + 4 + j * 0x88; mu.mem_write(a + 0x4c, struct.pack('<IH', v1, v2))
                if models[k].served: models[k].buf[j][1:3] = [v1, v2]
                else: models[k].obj[j][1:3] = [v1, v2]
            rounds += 1
        for k in (0, 1):
            m = models[k]; pl = pls[k]; rp = roster(pl)
            if r32(pl + 0x128) != m.ocnt: bad += 1
            if any(read_rec(pl + 0x12c + j * 0x88) != m.obj[j] for j in range(m.ocnt)): bad += 1
            if m.served:
                if rp == pl + 0x128 or r32(rp) != m.cnt or any(read_rec(rp + 4 + j * 0x88) != m.buf[j] for j in range(m.cnt)): bad += 1
            elif rp != pl + 0x128: bad += 1
print('two players rebuilt in random order, %d rebuilds: each matches his own single-player model of her fix:' % rounds, bad == 0, '(mismatches %d)' % bad)
