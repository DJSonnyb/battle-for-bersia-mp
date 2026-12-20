"""t18 - TEST50 officer looks as named armour items. Runs the built exe's real code:
  - eq_fill (Barracks armour list): which look items a troop is offered, their names and markers; the game's name builder
    FormatShopItemName 0x4B79E0 (stubbed, recorded) must never see a variant >= 3 (its WeaponNames lookup gives NULL there);
  - RebuildShopItemName 0x4B7480 (the game's own function; its call at 0x4B74C2 now goes to lk_rename): a look item keeps
    its name and does not reach 0x4B79E0, every other item still does;
  - look_sync: the troop's soldier look (+0x38) follows a look item on a troop of the same body, 0 on another body, and
    the old grade items (Paladin winged / gold) are unchanged."""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
mu.mem_map(0, 0x1000)
B = 0x2E000000; mu.mem_map(B, 0x400000)
HEAP = [B + 0x100000]
SHOP, INFO, TBLO, PROF, TROOP, TI = B, B + 0x10000, B + 0x40000, B + 0x50000, B + 0x60000, B + 0x70000
lists = {}; names = []
w32(0xA75198 + 0x5B4, TBLO); w32(TBLO, INFO)
# WorldMap_TroopInfo armour range per job (codex units-and-troops; type ids: A_HU_NR..PL 15-19, A_DU_ON/OE/OH 32-34, A_DU_EN/EL 35-36)
RANGE = {0: (15, 16), 1: (16, 16), 2: (15, 16), 3: (15, 16), 4: (17, 17), 5: (18, 18), 6: (19, 19), 7: (16, 17), 8: (18, 18),
         10: (15, 15), 11: (15, 16), 13: (15, 17), 18: (35, 36), 19: (35, 36), 20: (35, 36), 21: (36, 36), 22: (36, 36),
         23: (32, 33), 24: (33, 33), 25: (34, 34), 26: (32, 34), 27: (34, 34), 28: (32, 32)}
w32(TI, TI + 0x100)
for j in range(64): mu.mem_write(TI + 0x100 + j * 0x18, struct.pack('<6i', -1, -1, -1, -1, *RANGE.get(j, (-1, -1))))
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, n=128): return bytes(mu.mem_read(a, n)).split(b'\0')[0].decode('latin1')
def s16(a): v = struct.unpack('<h', bytes(mu.mem_read(a, 2)))[0]; return v
def fmt(f, ap):
    out = ''; i = 0
    while i < len(f):
        if f[i] == '%' and f[i + 1] == 's': out += cstr(r32(ap)); ap += 4; i += 2
        else: out += f[i]; i += 1
    return out
troops = []
def hook(uc, a, size, u):
    ecx = mu.reg_read(UC_X86_REG_ECX)
    if a == 0x8D5E88: n = (arg(0) + 15) & ~15; p = HEAP[0]; HEAP[0] += n; ret(p, 0)          # G_NEW
    elif a == 0x8D5EB8: ret(0, 0)                                                               # G_DEL
    elif a == 0x4BA0F0: ret(len(lists.get(ecx, [])), 0)                                          # vector size
    elif a == 0x4B9670:                                                                         # vector at -> &slot
        p = HEAP[0]; HEAP[0] += 16; w32(p, lists[ecx][arg(0)]); ret(p, 4)
    elif a == 0x4B9DC0: lists[ecx] = []; ret(0, 0)                                               # clear
    elif a == 0x4BA0D0: lists.setdefault(ecx, []).append(r32(arg(0))); ret(0, 4)                  # push(&item)
    elif a == 0x4B95F0: ret(ecx, 0)                                                              # item ctor
    elif a == 0x4B79E0:                                                                         # FormatShopItemName
        it = arg(0); names.append(s16(it + 0x0C)); mu.mem_write(it + 0x40, b'Game Name\0'); ret(0, 8)
    elif a == 0x4321A0: d = fmt(cstr(arg(1)), sp() + 12).encode() + b'\0'; mu.mem_write(arg(0), d); ret(len(d) - 1, 0)
    elif a == 0x4B9770: ret(TBLO, 0)                                                             # rebuild: table owner
    elif a == 0x7AB850: ret(INFO + arg(0) * 0x12C, 4)                                            # rebuild: type info
    elif a == 0x6B6D70: ret(TI, 0)                                                               # troop info table
    elif a == 0x4372D0: ret(PROF, 0)                                                             # profile
    elif a == 0x6B1D30: ret(len(troops) if ecx == PROF + 0x1dc + 0x30 else 0, 0)                 # troops in set 0
    elif a == 0x554050:
        p = HEAP[0]; HEAP[0] += 16; w32(p, troops[arg(0)]); ret(p, 4)
    elif a == 0x6A4820: ret(0, 0)                                                                # Test 51 ea_variants: no manager -> nothing
for x in (0x6A4820, 0x6B6D70, 0x8D5E88, 0x8D5EB8, 0x4BA0F0, 0x4B9670, 0x4B9DC0, 0x4BA0D0, 0x4B95F0, 0x4B79E0, 0x4321A0, 0x4B9770, 0x7AB850, 0x4372D0, 0x6B1D30, 0x554050):
    mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
def run(fn, args=(), ecx=0):
    s_ = STK + 0x80000
    for x in reversed(args): s_ -= 4; w32(s_, x & 0xFFFFFFFF)
    s_ -= 4; w32(s_, RET); mu.reg_write(UC_X86_REG_ESP, s_); mu.reg_write(UC_X86_REG_ECX, ecx); mu.reg_write(UC_X86_REG_EBP, 0)
    mu.emu_start(fn, RET, count=50000000)
bad = n = 0
def check(name, got, want):
    global bad, n
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
EXP = {1: ['Iron Cap Orc', 'Masked Orc', 'Spike Helmet Orc', 'Horned Visor Orc', 'Skull Helm Orc', 'Great Horn Orc'],
       0: ['Full Plate', 'Black Spike Helm', 'Templar Helm', 'Raven Visor', 'Barred Helm', 'Sallet Helm', 'Great Helm Knight',
           'Horned Knight', 'Skull Knight', 'Dark Horned Knight'],
       2: ['Gilded Crown Elf', 'Black Crown Elf', 'Crested Helm Elf', 'Beaked Helm Elf', 'Plumed Helm Elf'],
       6: ['Dragon Helm Paladin']}
BODY = {23: 1, 26: 1, 24: 1, 28: 1, 2: 0, 5: 0, 7: 0, 0: 0, 13: 0, 18: 2, 19: 2, 21: 2, 22: 2, 6: 6}
def shop(job, type_=32):
    mu.mem_write(TROOP, bytes(0x600)); w32(TROOP + 0x48, job); names.clear()
    lst = SHOP + type_ * 0x14; lists[lst] = []
    run(NM['eq_fill'], (SHOP, type_, TROOP))
    its = lists[lst]
    looks = [(s16(i + 0x0C), cstr(i + 0x40)) for i in its if s16(i + 0x0C) >= 0x4C00]
    return its, looks
for job, body in sorted(BODY.items()):
    lo, hi = RANGE.get(job, (15, 15))
    for t in range(lo + 1, hi + 1):
        _, more = shop(job, t); check('job %d: no looks again under its other armour type %d (no doubles)' % (job, t), more, [])
    its, looks = shop(job, lo)
    check('job %d: look items offered (first armour type %d)' % (job, lo), [nm for v, nm in looks], EXP[body])
    check('job %d: markers = 0x4C00 + body*16 + look' % job, [v for v, nm in looks], [0x4C00 + body * 16 + 3 + k for k in range(len(EXP[body]))])
    check('job %d: the game name builder only ever saw variant 0..2' % job, max(names) < 3 if names else True, True)
for job in (9, 12, 29, 30, 60):                                               # Storm Rider, Bomber, Scorpion, Mammoth, our jobs 56+ (57 / 65: t21; 56 Battle Harness: t35)
    its, looks = shop(job); check('job %d: no look items' % job, looks, [])
its, looks = shop(23, 3)                                                       # a weapon slot type: no look items
check('weapon slot: no look items', looks, [])
# --- RebuildShopItemName (game function) through lk_rename ---
its, looks = shop(23, 32)
look_item = [i for i in its if s16(i + 0x0C) == 0x4C00 + 16 + 5][0]
mu.mem_write(look_item + 0x40, b'\0' * 64); names.clear()
run(0x4B7480, (look_item,), SHOP)
check('rebuild: look item keeps its name', cstr(look_item + 0x40), 'Spike Helmet Orc')
check('rebuild: look item never reaches 0x4B79E0', names, [])
plain = [i for i in its if s16(i + 0x0C) == 0][0]
run(0x4B7480, (plain,), SHOP)
check('rebuild: an ordinary item still goes to 0x4B79E0', (names, cstr(plain + 0x40)), ([0], 'Game Name'))
# --- look_sync ---
def mk_troop(addr, job, item_variant=None, grade=0, armour_slot=5, type_=32):
    mu.mem_write(addr, bytes(0x600)); w32(addr + 0x48, job); w32(addr + 0x34, struct.unpack_from('<i', bytes(mu.mem_read(0xA4A120 + job * 12, 4)))[0])
    for k in range(6): w32(addr + (0x88 + k * 0xc0 if k < 3 else 0x2c8 + (k - 3) * 0xc0) + 4, 0xFFFFFFFF)
    it = addr + (0x2c8 + (armour_slot - 3) * 0xc0)
    w32(it + 4, type_); mu.mem_write(it + 0x0A, struct.pack('<hh', grade, item_variant if item_variant is not None else 0))
    return addr
cases = [  # job, variant, grade, expected look
    (23, 0x4C00 + 16 + 5, 0, 5, 'Orc Infantry + Spike Helmet Orc'),
    (26, 0x4C00 + 16 + 7, 0, 7, 'Orc Axemen + Skull Helm Orc'),
    (2, 0x4C00 + 16 + 5, 0, 0, 'Human Infantry + an orc look item (moved via the storehouse) -> look 0'),
    (5, 0x4C00 + 0 + 11, 0, 11, 'Knight + Skull Knight'),
    (7, 0x4C00 + 0 + 5, 0, 5, 'Cavalry + Templar Helm'),
    (19, 0x4C00 + 32 + 4, 0, 4, 'Cavalry Archer + Black Crown Elf'),
    (6, 0x4C00 + 96 + 3, 0, 3, 'Paladin + Dragon Helm Paladin'),
    (6, None, 1, 1, 'Paladin + winged grade item (old path)'),
    (6, None, 2, 2, 'Paladin + gold grade item (old path)'),
    (23, None, 0, 0, 'Orc Infantry + plain armour'),
]
troops[:] = [mk_troop(PROF + 0x1000 + i * 0x700, j, v, g) for i, (j, v, g, e, nm) in enumerate(cases)]
for t in troops: w32(t + 0x38, 99)
run(NM['look_sync'])
for t, (j, v, g, e, nm) in zip(troops, cases): check('look_sync: ' + nm, r32(t + 0x38), e)
print('officer looks: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
