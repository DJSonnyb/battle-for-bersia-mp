"""t46 - Test 61b crash fix (minidump 2026-12-18 16:38, Test 61: execute fault 0x10226BD0 from RefCountedObject::Release 0x8922E0
<- CStrKernel::ReleaseResourceSlot 0x87E020 (slot -1) <- ~CStrSubMesh <- UnloadUnitEngineAssets). A mesh piece with no material
(the "booking" attachment points of weapon meshes) has material slot -1; the kernel's mesh table (+8, 1100 entries, 0..1099) ends
right before its material table (+0x1138, 1000), so "material -1" = mesh slot 1099. The Worn Battle Harness (Test 60) sat in 1099.
  - the built exe's ReleaseResourceSlot: slot -1 leaves [kernel+0x1134] alone; a real slot still releases (count 2 -> 1, kept)
    and at count 1 -> deleting destructor called and the slot cleared (the game's own behaviour);
  - eq.c: no look of ours (ea_add slot0 + cnt) uses mesh slot 1099, and no two look ranges overlap."""
import os, re, struct, sys
from emu import *
from unicorn.x86_const import *
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
B = 0x2E000000; mu.mem_map(B, 0x100000)
K = B; OBJ = B + 0x10000; OBJ2 = B + 0x11000; VT = B + 0x12000; DTOR = B + 0x13000
mu.mem_write(DTOR, b'\xb8\x01\x00\x00\x00\xc2\x04\x00')        # mov eax,1; ret 4 (stands in for the deleting destructor)
calls = []
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s, u: calls.append(a), begin=DTOR, end=DTOR)
w32(VT, DTOR)
# mesh slot 1099 (= kernel+0x1134) holds an object with count 1: a stray release would "delete" it
w32(OBJ, VT); w32(OBJ + 0x8C, 1); w32(K + 0x1134, OBJ)
r_ = call(0x87E020, [0xFFFFFFFF], ecx=K)
check('slot -1: returns with ret 4, ebx / esi / edi / ebp kept', r_[1:], (4, True))
check('slot -1: mesh slot 1099 untouched (count, pointer, no destructor call)', (r32(OBJ + 0x8C), r32(K + 0x1134), calls), (1, OBJ, []))
# a real material slot 5: count 2 -> 1, kept
w32(OBJ2, VT); w32(OBJ2 + 0x8C, 2); w32(K + 0x1138 + 5 * 4, OBJ2)
call(0x87E020, [5], ecx=K)
check('slot 5 (count 2): count 1, slot kept, no destructor', (r32(OBJ2 + 0x8C), r32(K + 0x1138 + 20), calls), (1, OBJ2, []))
call(0x87E020, [5], ecx=K)
check('slot 5 (count 1): destructor called once, slot cleared', (r32(OBJ2 + 0x8C), r32(K + 0x1138 + 20), calls), (0, 0, [DTOR]))
check('the exe site 0x87E023 jumps out (E9) + 2 nops', bytes(mu.mem_read(0x87E023, 7))[0::5], b'\xe9\x90')
# eq.c look ranges
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../net/eq.c')).read()
defs = {m.group(1): int(m.group(2)) for m in re.finditer(r'#define (\w+_SLOT0) (\d+)', src)}
rng = []
for m in re.finditer(r'ea_add\(\d+, \d+, "[^"]*", "[^"]*", (\w+), (\d+)\)', src):
    s0 = defs[m.group(1)]; rng.append((s0, s0 + int(m.group(2)) - 1, m.group(1)))
rng.sort()
check('eq.c: 9 look ranges, none reaches mesh slot 1099', (len(rng), [r for r in rng if r[1] >= 1099]), (9, []))   # + the Scorpion Catapult's SC_SLOT0 1087   # + Kendal's KX_SLOT0 1086
check('eq.c: look ranges do not overlap, all in the free 900-1098', ([(a, b) for a, b in zip(rng, rng[1:]) if a[1] >= b[0]], [r for r in rng if r[0] < 900]), ([], []))
print('mesh slot 1099: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
