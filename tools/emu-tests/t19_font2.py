"""t19 - TEST50c Font2 icons with Keaton's community Font2. Runs the built exe's real tex_fix (called when Font2.dds is read)
on Font2 files: Steam's loose file, Keaton's 1.0.3 file and the two packed data4.dat copies (DXT3: must be left alone) (Elvish runes added, empty
cells stored as a0 = 255 / a1 = 0 / all codes 1). Checks for each DXT5 file:
  - every new-job icon, both Fire at Will icons and all 6 colour icons are placed (jplaced, afw_placed; the colour cells hold the icon blocks);
  - nothing outside our own icon cells changed (her rune cells and every K2UVSpecialFontTable rectangle untouched);
  - no icon cell overlaps a rectangle of her K2UVSpecialFontTable.txt (only the purple/brown installer cells may, by design).
usage: python3 t19_font2.py [steam Font2] [community Font2] [data4 copies...]  (defaults: the files supplied by the user)"""
import struct, subprocess, sys, os, re
from emu import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../../')
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(ROOT, 'net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
FILES = sys.argv[1:] or ['/mnt/user-data/uploads/aef1061b-Font2.dds', os.path.join(ROOT, 'assets/keaton/interface/Font2.dds'),
                          '/tmp/uvchk/734df487-data4.dat_data_interface_Font2.dds', '/tmp/uvchk/660fc320-data4.dat_data_interface_Font2.dds']
TABLE = os.path.join(ROOT, 'assets/keaton/interface/K2UVSpecialFontTable.txt')
B = 0x2E000000; mu.mem_map(B, 0x200000)
NAME, BUF = B, B + 0x1000
n = bad = 0
def check(what, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', what, 'got', got, 'want', want)
# our cells, from the sources
src = open(os.path.join(ROOT, 'net/eq.c')).read()
gx, gy = (int(re.search(r'define AFW_G%s (\d+)' % c, src).group(1)) for c in 'XY')
ours = [(int(m.group(1)), int(m.group(2)), 44, 'job ' + m.group(3)) for m in
        re.finditer(r'\{\s*\d+,[^"\n]*,(\d+),(\d+),"\((J_\w+)\)"', open(os.path.join(ROOT, 'net/jobs.inc')).read())]
ours += [(216, 176, 36, 'Fire at Will'), (gx, gy, 36, 'Fire at Will grey')]
wc = {c: int(re.search(r'define WC_%s (\d+)' % c, src).group(1)) for c in ('UX', 'UY', 'GX', 'GY')}   # Test 53 War Cry
ours += [(wc['UX'], wc['UY'], 36, 'War Cry'), (wc['GX'], wc['GY'], 36, 'War Cry grey')]
ea = {c: int(re.search(r'define EA_%s (\d+)' % c, src).group(1)) for c in ('UX', 'UY', 'GX', 'GY')}   # Test 55 Elemental Assault
ours += [(ea['UX'], ea['UY'], 36, 'Elemental Assault'), (ea['GX'], ea['GY'], 36, 'Elemental Assault grey')]
ci = [tuple(map(int, p)) for p in re.findall(r'\{(\d+),(\d+)\}', re.search(r'ci_xy\[NCI\]\[2\] = \{(.*?)\};', open(os.path.join(ROOT, 'net/colicons.inc')).read()).group(1))]
ours += [(x, y, 28, 'colour %d' % k) for k, (x, y) in enumerate(ci)]
_cb = [bytes(map(int, b.split(','))) for b in re.findall(r'\{(\d+(?:,\d+){15})\}', open(os.path.join(ROOT, 'net/colicons.inc')).read())]
CI_DXT = [b''.join(_cb[k * 49:(k + 1) * 49]) for k in range(6)]
def cell(buf, x, y):   # the 7x7 DXT5 blocks of a 28x28 cell, row by row
    return b''.join(buf[128 + ((y // 4 + r) * 256 + x // 4) * 16:128 + ((y // 4 + r) * 256 + x // 4 + 7) * 16] for r in range(7))
njob = len([o for o in ours if o[3].startswith('job')])
check('colour cells listed', len(ci), 6)
rects = []
for ln in open(TABLE, 'rb').read().decode('latin1').splitlines():
    m = re.match(r'\s*(\S+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)', ln.split('//')[0])
    if m: rects.append((m.group(1), *map(int, m.groups()[1:])))
check('table rectangles (224 pictures + frames + 36 ELF)', len(rects) > 250, True)
# Test 51: pictures the PC Font2 erased and that no shipped text or program string names (codex interface-files, "20 erased on
# PC": Lock, MELEE, Starbucks, Circle5/6, TeamObserver, TeamIndex1-6; SkillUp / SkillofNormal point at nothing) - free cells
UNUSED = {'"(Lock)"', '"(MELEE)"', '"(Starbucks)"', '"(Circle5)"', '"(Circle6)"', '"(TeamObserver)"', '"(SkillUp)"', '"(SkillofNormal)"'} | {'"(TeamIndex%d)"' % i for i in range(1, 7)}
for x, y, s, nm in ours:
    hit = [r[0] for r in rects if r[0] not in UNUSED and not (x + s <= r[1] or r[3] <= x or y + s <= r[2] or r[4] <= y)]
    check('%s cell %d,%d clear of table rectangles' % (nm, x, y), hit, [])
    for x2, y2, s2, nm2 in ours:
        if nm2 != nm: check('%s / %s do not overlap' % (nm, nm2), x + s <= x2 or x2 + s2 <= x or y + s <= y2 or y2 + s2 <= y, True)
mu.mem_write(NAME, b'data\\interface\\Font2.dds\0')
# Test 53: tex_fix(name, &buffer, size) makes a 1024x512 DXT5 Font2 twice as tall: the game's malloc / free are stood in for here
HEAP2 = [0x50000000]; mu.mem_map(0x50000000, 0x2000000); freed = []
def _sp(): return mu.reg_read(UC_X86_REG_ESP)
def _ret(v):
    ra = r32(_sp()); mu.reg_write(UC_X86_REG_EAX, v); mu.reg_write(UC_X86_REG_ESP, _sp() + 4); mu.reg_write(UC_X86_REG_EIP, ra)
def _malloc(uc, a, sz, u):
    nb = r32(_sp() + 4); p_ = HEAP2[0]; HEAP2[0] += (nb + 0xFFFF) & ~0xFFFF; mu.mem_write(p_, b'\xcd' * nb); _ret(p_)
def _free(uc, a, sz, u): freed.append(r32(_sp() + 4)); _ret(0)
mu.hook_add(UC_HOOK_CODE, _malloc, begin=0x8D664F, end=0x8D664F); mu.hook_add(UC_HOOK_CODE, _free, begin=0x8D6658, end=0x8D6658)
PB = NAME + 0x800
for f in FILES:
    if not os.path.exists(f): print('skip (missing)', f); continue
    d = open(f, 'rb').read(); tag = os.path.basename(f)
    mu.mem_write(BUF, d)
    for k in range(njob): mu.mem_write(NM['jplaced'] + k, b'\0')
    w32(NM['afw_placed'], 0); w32(NM['wc_placed'], 0); w32(NM['ea_placed'], 0)
    w32(PB, BUF); freed.clear()
    sp_ = STK + 0x80000
    for a_ in reversed((NAME, PB, len(d))): sp_ -= 4; w32(sp_, a_)
    sp_ -= 4; w32(sp_, RET); mu.reg_write(UC_X86_REG_ESP, sp_)
    mu.emu_start(NM['tex_fix'], RET, count=60000000); ns = mu.reg_read(UC_X86_REG_EAX)
    nb = r32(PB)
    if d[84:88] != b'DXT5':   # the packed data4.dat copies are DXT3: tex_fix leaves them alone (the loose DXT5 file wins anyway)
        out = bytes(mu.mem_read(BUF, len(d)))
        check(tag + ': %s file left unchanged (same buffer, same size)' % d[84:88].decode(), (out == d, nb, ns), (True, BUF, len(d))); continue
    # Test 53: twice as tall - a new buffer (the old one freed), header height 1024 and linear size doubled, size returned
    check(tag + ': Font2 made 1024 x 1024 in a new buffer, old one freed', (ns, nb != BUF, freed, struct.unpack_from('<I', mu.mem_read(nb, 16), 12)[0]),
          (128 + 1024 * 1024, True, [BUF], 1024))
    full = bytes(mu.mem_read(nb, ns))
    check(tag + ': rest of the header unchanged', (full[:12], full[16:20], full[24:128]), (d[:12], d[16:20], d[24:128]))
    check(tag + ': linear size', struct.unpack_from('<I', full, 20)[0], 1024 * 1024 if struct.unpack_from('<I', d, 8)[0] & 0x80000 else struct.unpack_from('<I', d, 20)[0])
    out = full[:len(d)]
    low_own = set()
    for x, y, s_, nm in ours:
        if y >= 512:
            for by in range(y // 4, (y + s_ + 3) // 4):
                for bx in range(x // 4, (x + s_ + 3) // 4): low_own.add((bx, by))
    lowchg = [(i % 256 * 4, i // 256 * 4) for i in range(256 * 128, 256 * 256) if full[128 + i * 16:144 + i * 16] != bytes(16) and (i % 256, i // 256) not in low_own]
    check(tag + ': new bottom half empty (alpha 0) outside our icons', lowchg[:5], [])
    check(tag + ': job icons placed', sum(mu.mem_read(NM['jplaced'], njob)), njob)
    check(tag + ': Fire at Will icons placed', r32(NM['afw_placed']), 2)
    check(tag + ': War Cry icons placed (Test 53)', r32(NM['wc_placed']), 2)
    check(tag + ': Elemental Assault icons placed (Test 55)', r32(NM['ea_placed']), 2)
    check(tag + ': colour icons placed', [cell(out, x, y) == CI_DXT[k] for k, (x, y) in enumerate(ci)], [True] * 6)
    own = set()
    for x, y, s, nm in ours:
        for by in range(y // 4, (y + s + 3) // 4):
            for bx in range(x // 4, (x + s + 3) // 4): own.add((bx, by))
    changed = [(i % 256 * 4, i // 256 * 4) for i in range(256 * 128) if d[128 + i * 16:144 + i * 16] != out[128 + i * 16:144 + i * 16]
               and (i % 256, i // 256) not in own]
    check(tag + ': nothing outside our cells changed', changed[:5], [])

print('font2 icons: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
