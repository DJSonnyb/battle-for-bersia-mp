"""t26 - Test 55 Elf Rangers' blue Tree of Healing. The built exe's real code:
  ht_cast (0x483F1A in KufAbility_HealingTree::Init): an Elf Ranger troop's (job 65) tree plays effect script 31, every other
          tree (Dark Elf Archers 18, other jobs, no caster) script 21 (0x15); back at the call 0x483F22 with ecx = the effect manager
          and the caster's effect-position argument untouched;
  ht_load (the call 0x5E2250 at 0x6BCBEA in the mission loader): loads "data\\fx\\HealingTreeB.fxb" as script 31 (type 0x4E5,
          the game's other arguments), then the game's own tree (21) with the game's arguments, returning to 0x6BCBEF;
  files:  assets/fx (HealingTreeB.fxb = HealingTree.fxb with only lines 2/3's texture names and line 3's colours changed; blue
          ramps; base textures = the game's).
usage: t26_bluetree.py [FX_DIR] [DATA3]"""
import struct, subprocess, sys, os, io, colorsys
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(ROOT, 'net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
FXD = sys.argv[1] if len(sys.argv) > 1 else '/tmp/fxz/FX'
D3 = sys.argv[2] if len(sys.argv) > 2 else '/mnt/user-data/uploads/08d52cee-data3.dat'
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
B = 0x2E000000; mu.mem_map(B, 0x400000)
FR = B + 0x200000; AB = B + 0x201000; TR = B + 0x202000; EM = 0x13572468
w32(0xA75100, EM)
# ---- ht_cast
def cast(troop, job):
    w32(FR - 0x14, AB); w32(AB + 0x24, troop)
    if troop: w32(troop + 0x1890, job)
    s0 = STK + 0x80000 - 4; w32(s0, 0xCAFE)            # the game's push ecx (effect position) just before
    mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, s0); mu.reg_write(UC_X86_REG_ECX, 0)
    st = {}
    h = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (st.__setitem__('at', a), uc.emu_stop()), begin=0x483F22, end=0x483F22)
    mu.emu_start(NM['ht_cast'], RET, count=200); mu.hook_del(h)
    e = mu.reg_read(UC_X86_REG_ESP)
    return st.get('at'), r32(e), r32(e + 4), mu.reg_read(UC_X86_REG_ECX), e == s0 - 4
check('ht_cast: Elf Ranger (65) -> script 31, at the call 0x483F22, ecx = effect manager, position arg kept', cast(TR, 65), (0x483F22, 31, 0xCAFE, EM, True))
check('ht_cast: Dark Elf Archers (18-22), Longbow, Javelineers, Maulers -> script 21', [cast(TR, j)[1] for j in (18, 19, 20, 21, 22, 1, 68, 67, 0)], [0x15] * 9)
check('ht_cast: no caster -> 21', cast(0, 0)[:2], (0x483F22, 0x15))
# ---- ht_load
calls = []
def ld(uc, a, s_, u):
    e = mu.reg_read(UC_X86_REG_ESP); ra = r32(e); args = [r32(e + 4 + 4 * i) for i in range(5)]
    p = args[2]; nm_ = bytes(mu.mem_read(p, 64)).split(b'\0')[0].decode('latin1') if p >= 0x400000 else ''
    calls.append((ra, mu.reg_read(UC_X86_REG_ECX), args[0], args[1], nm_, args[3], args[4]))
    if ra == 0x6BCBEF: uc.emu_stop(); return
    mu.reg_write(UC_X86_REG_ESP, e + 4 + 0x14); mu.reg_write(UC_X86_REG_EIP, ra); mu.reg_write(UC_X86_REG_ECX, 0x999)  # stdcall ret 0x14, clobbers ecx
hl = mu.hook_add(UC_HOOK_CODE, ld, begin=0x5E2250, end=0x5E2250)
s0 = STK + 0x80000
for x in (0, 0x15, 0x99E1D8, 0x4E5, 1)[::1]: s0 -= 4; w32(s0, x)        # pushed in this order -> 1 on top
s0 -= 4; w32(s0, 0x6BCBEF)
mu.reg_write(UC_X86_REG_ESP, s0); mu.reg_write(UC_X86_REG_ECX, EM)
mu.emu_start(NM['ht_load'], RET, count=500); mu.hook_del(hl)
gm = bytes(mu.mem_read(0x99E1D8, 32)).split(b'\0')[0].decode()
check('ht_load: first the blue tree as script 31, then the game\'s own call unchanged (returns to 0x6BCBEF)', calls,
      [(NM['ht_load'] + 0x22, EM, 1, 0x4E5, 'data\\fx\\HealingTreeB.fxb', 31, 0), (0x6BCBEF, EM, 1, 0x4E5, gm, 0x15, 0)])
check('ht_load: stack back to the game\'s 5 arguments', mu.reg_read(UC_X86_REG_ESP), s0)
check('the game\'s own tree file', gm, 'data\\fx\\HealingTree.fxb')
# ---- exe sites
import pefile, capstone
pe = pefile.PE(EXE, fast_load=True)
def rd(va, n_): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + n_]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
i0 = next(md.disasm(rd(0x6BCBEA, 5), 0x6BCBEA)); i1 = next(md.disasm(rd(0x483F1A, 5), 0x483F1A))
check('exe: 0x6BCBEA calls ht_load, the game\'s pushes before it unchanged', (i0.mnemonic, int(i0.op_str, 16), rd(0x6BCBD4, 0x16).hex()),
      ('call', NM['ht_load'], '6a006a1568d8e1990068e50400006a018b0d0051a700'))
check('exe: 0x483F1A -> ht_cast (+3 nops), the call 0x5E2050 after it unchanged', (i1.mnemonic, int(i1.op_str, 16), rd(0x483F1F, 8).hex()),
      ('jmp', NM['ht_cast'], '909090e829e11500'))
# ---- files
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); sys.path.insert(0, os.path.join(ROOT, 'tools/looks'))
import bluetree_gen as bg, pack
from PIL import Image
A = os.path.join(ROOT, 'assets/fx')
check('assets/fx files', sorted(os.listdir(A)), ['HealingTreeB.fxb', 'elfTreeEnergy2B.dds', 'elfTreeEnergy2B_ramp.dds', 'elfTreeEnergyB.dds', 'elfTreeEnergyB_ramp.dds'])
o = open(os.path.join(FXD, 'HealingTree.fxb'), 'rb').read(); b = open(os.path.join(A, 'HealingTreeB.fxb'), 'rb').read()
lo, lb = bg.lines(o), bg.lines(b)
check('fxb: same size and line layout', (len(b), lb), (len(o), lo))
diff = sorted({i for i, (p, nk) in enumerate(lo) for q in range(p, p + 0xDE + 64 * nk) if o[q] != b[q]})
check('fxb: only lines 2 and 3 differ', diff, [2, 3])
tn = lambda d, p: d[p + 0x8A:p + 0xCA].split(b'\0')[0].decode()
check('fxb: lines 2/3 textures', [tn(b, lb[i][0]) for i in (2, 3)], ['elfTreeEnergy2B.tga', 'elfTreeEnergyB.tga'])
check('fxb: models unchanged (elfTreeEnergy.smf)', [b[lb[i][0] + 0x4A:lb[i][0] + 0x8A] == o[lo[i][0] + 0x4A:lo[i][0] + 0x8A] for i in (2, 3)], [True, True])
p3, k3 = lb[3]
check('fxb: line 3 keys (0.5, 0.2, 0.3) -> (0.2, 0.35, 0.6), alpha kept',
      [(tuple(round(x, 2) for x in struct.unpack_from('<3f', b, p3 + 0xDE + 64 * k + 0x28)), struct.unpack_from('<f', b, p3 + 0xDE + 64 * k + 0x34) == struct.unpack_from('<f', o, lo[3][0] + 0xDE + 64 * k + 0x34)) for k in range(k3)],
      [((0.2, 0.35, 0.6), True)] * k3)
P = pack.Pack(D3)
for base in ('elfTreeEnergy', 'elfTreeEnergy2'):
    g = P.read(base + '.dds', folder='data\\fx\\'); gr = P.read(base + '_ramp.dds', folder='data\\fx\\')
    check(base + 'B.dds = the game\'s ' + base, open(os.path.join(A, base + 'B.dds'), 'rb').read() == g, True)
    nb = open(os.path.join(A, base + 'B_ramp.dds'), 'rb').read()
    check(base + 'B_ramp.dds: DXT1 64x64 like the game\'s, same size', (nb[84:88], struct.unpack_from('<2I', nb, 12), len(nb)), (b'DXT1', (64, 64), len(gr)))
    def hues(d):
        im = Image.open(io.BytesIO(d)).convert('RGB'); r = b_ = 0
        for px in im.getdata():
            h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in px))
            if s > 0.3 and v > 0.2:
                if h < 0.08 or h > 0.92: r += 1
                elif 0.55 < h < 0.7: b_ += 1
        return r, b_
    (gr_r, gr_b), (nb_r, nb_b) = hues(gr), hues(nb)
    check(base + ' ramp: the game\'s is red, ours has no red and is blue', (gr_r > 200, nb_r, nb_b > 200), (True, 0, True))
print('blue tree of healing: %d checks, %d problems' % (n, bad))
