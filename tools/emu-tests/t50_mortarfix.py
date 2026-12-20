"""t50 - tank / Cannoneers firing fixes (USER 2026-12-19 16:08, Iddy's stream of Test 64b: neither fires; the tank turns side-on).
The built exe's real code:
  md_dir (0x4FDFF5): a troop of job 72 / 73 deploys facing its target (the target direction, not turned 93 degrees as the mortar
          men's); any other troop keeps the game's turned direction;
  diagnostics: the five K2MortarUnit entry hooks (deploy / reload / fire / pack / action) and the troop state machine entry run the
          original function after logging (same result, registers, stack), write one netlog line for a tank / Cannoneer only, and
          one line per change (the unit update repeats a request every tick); the view's shot event hook (0x855E52) logs and goes on;
  files:  every new Cannoneer motion keeps its root x / z where the deploy starts (no travel added to the unit when actions chain -
          the cause of "they replay their animations very quickly": the unit landed 57 from its spot); CharInfo 76 turn_speed 35.
usage: t50_mortarfix.py"""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
B = 0x2E000000; mu.mem_map(B, 0x400000)
STUBS = B + 0x3F0000
lines = []
def hook(uc, a, size, u):
    sp = mu.reg_read(UC_X86_REG_ESP); ra = r32(sp)
    def ret(v, pop): mu.reg_write(UC_X86_REG_EAX, v); mu.reg_write(UC_X86_REG_ESP, sp + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
    if a == STUBS: ret(0x66, 0x1C)                                                  # CreateFileA
    elif a == STUBS + 0x10:                                                         # WriteFile(h, buf, n, &w, 0)
        lines.append(bytes(mu.mem_read(r32(sp + 8), r32(sp + 12))).decode('latin1').strip()); w32(r32(sp + 16), r32(sp + 12)); ret(1, 0x14)
    elif a == STUBS + 0x20: ret(1234, 0)                                            # GetTickCount
import re
def cs(a_, k=400): return bytes(mu.mem_read(a_, k)).split(b'\0')[0].decode('latin1')
def fake_sprintf(uc, a, size, u):   # 0x4321A0 (the game's sprintf: needs the game's string tables - a C-style one here)
    sp = mu.reg_read(UC_X86_REG_ESP); ra = r32(sp); dst = r32(sp + 4); fmt = cs(r32(sp + 8)); ai = [12]
    def nxt():
        v = r32(sp + ai[0]); ai[0] += 4; return v
    def rep(m):
        f = m.group(0)
        if f == '%%': return '%'
        v = nxt()
        if f.endswith('s'): return cs(v)
        if f.endswith('d'): v = v - (1 << 32) if v >= 1 << 31 else v
        return (f.replace('u', 'd')) % v
    out = re.sub(r'%[-0-9]*[sdxu%]', rep, fmt).encode('latin1') + b'\0'
    mu.mem_write(dst, out); mu.reg_write(UC_X86_REG_EAX, len(out) - 1); mu.reg_write(UC_X86_REG_ESP, sp + 4); mu.reg_write(UC_X86_REG_EIP, ra)
mu.hook_add(UC_HOOK_CODE, fake_sprintf, begin=0x4321A0, end=0x4321A0)
for x in (STUBS, STUBS + 0x10, STUBS + 0x20): mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
mu.mem_write(STUBS, b'\xc3' * 0x40)
w32(0x988134, STUBS); w32(0x988140, STUBS + 0x10); w32(0x9881A4, STUBS + 0x20)
import pefile, capstone
pe = pefile.PE(EXE, fast_load=True)
def rd(va, k): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + k]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def jt(va): i = next(md.disasm(rd(va, 5), va)); return (i.mnemonic, int(i.op_str, 16))
check('exe: the eight sites jump to their hooks', [jt(v) for v in (0x4FDFF5, 0x501270, 0x501350, 0x501390, 0x5013D0, 0x501940, 0x4FDA00, 0x855E52)],
      [('jmp', NM[s]) for s in ('md_dir', 'md_dep', 'md_rel', 'md_fir', 'md_pak', 'md_act', 'md_tsm', 'md_shot')])
# ---- md_dir: run 0x4FDFF5 .. 0x4FDFFD on a fake frame
FR = B + 0x100000; T = B + 0x110000
def deploy_dir(job):
    mu.mem_write(T, bytes(0x2000)); w32(T + 0x1890, job); wf(T + 0x1AB8, [-0.052, 0.998])
    mu.reg_write(UC_X86_REG_EBP, FR); w32(FR - 4, T); wf(FR - 0x20, [0.6, 0.8])
    mu.emu_start(0x4FDFF5, 0x4FDFFD, count=200)
    return mu.reg_read(UC_X86_REG_EAX) == T + 0x1AB8, [round(x, 3) for x in rf(T + 0x1AB8, 2)]
check('md_dir: tank (72) / Cannoneer (73) troops deploy facing the target; Mortar (13) and others keep the turned direction; eax = troop + 0x1AB8 as the game',
      [deploy_dir(j) for j in (72, 73, 13, 0, 56)], [(True, [0.6, 0.8])] * 2 + [(True, [-0.052, 0.998])] * 3)
# ---- diagnostics: reload request 0x501350 on a unit that is moving (+0x138 = 1: the game's function answers 0 at once)
U = B + 0x120000; TR = B + 0x130000; VT = B + 0x140000; RS = B + 0x141000
mu.mem_write(RS, b'\xc2\x04\x00'); [w32(VT + 4 * k, RS) for k in range(80)]
def unit(ch, action=0x25, moving=1):
    mu.mem_write(U, bytes(0x200)); w32(U + 0x14, ch); w32(U + 0x18, ch); w32(U + 0x0C, action); w32(U + 0x10, 2)
    mu.mem_write(U + 0x138, bytes([moving, 1])); wf(U + 0x44, [100.0, 200.0]); wf(U + 0x13C, [103.0, 204.0]); w32(U + 0x30, TR)
    wf(U + 0x74, [9999.0, 9999.0]); w32(U, VT)                                 # formation slot far away; a vtable of `ret 4`
    mu.mem_write(TR, bytes(0x2000)); w32(TR + 0x1AB0, 4)
def req(va, ch, arg=7):
    unit(ch); lines.clear(); r = call(va, [arg], ecx=U); return (r[0] & 0xFF, r[1], r[2]), list(lines)
r13, l13 = req(0x501350, 12); r77, l77 = req(0x501350, 77)
check('reload request: the game\'s answer (0, 4 bytes popped, registers kept) with or without the hook; no line for the mortar man (12)',
      (r13, l13, r77[0], r77[1], r77[2]), ((0, 4, True), [], 0, 4, True))
check('reload request on a Cannoneer: one netlog line with its state (action 0x25, moving 1, at-spot 1, spot distance 25, troop state 4)',
      [x.split('] ', 1)[1] for x in l77],
      ['mortar diag: unit %04x char 77/77 reload request 7 | action 0x25 state 2 moving 1 at-spot 1 spot-dist 25 troop-state 4 from 0' % (U & 0xFFFF)])
unit(77); lines.clear(); call(0x501350, [9], ecx=U); call(0x501350, [9], ecx=U); w32(U + 0x0C, 0x26); call(0x501350, [9], ecx=U)
check('the same request again with nothing changed: no new line; a changed action: a line', len(lines), 2)
for va, w in ((0x501270, 'deploy'), (0x501390, 'fire'), (0x5013D0, 'pack')):
    unit(76); lines.clear(); r = call(va, [3], ecx=U)
    check('%s request on the tank: returns with its stack (%d popped) and registers kept, one line' % (w, r[1]), (r[1], r[2], len(lines), w in (lines[0] if lines else '')), (4, True, 1, True))
# troop state machine entry: a troop of job 73, state 1 -> 2 logged once per change
mu.mem_write(TR, bytes(0x2000)); w32(TR + 0x1890, 73); w32(TR + 0x1AB0, 1); w32(TR + 0x1A98, 1)   # +0x1A98 set: the game returns at once
lines.clear(); r1 = call(0x4FDA00, [], ecx=TR); call(0x4FDA00, [], ecx=TR); w32(TR + 0x1AB0, 2); call(0x4FDA00, [], ecx=TR)
w32(TR + 0x1890, 13); w32(TR + 0x1AB0, 5); call(0x4FDA00, [], ecx=TR)
check('troop state machine: returns as the game (nothing popped, registers kept); job 73 logged on each change only, a Mortar troop never',
      (r1[1], r1[2], [x.split('] ', 1)[1] for x in lines]),
      (0, True, ['mortar diag: troop %04x job 73 state -> 1 (timer 0)' % (TR & 0xFFFF), 'mortar diag: troop %04x job 73 state -> 2 (timer 0)' % (TR & 0xFFFF)]))
# ---- Test 64d: SetAction notes its caller; plant / free (view messages 0x48 / 0x47) forwarded to the unit for chars 76 / 77
check('exe: 0x855CD9 jumps to md_vmsg (then 5 nops)', (jt(0x855CD9), rd(0x855CDE, 5)), (('jmp', NM['md_vmsg']), b'\x90' * 5))
unit(77); lines.clear(); call(0x501940, [0], ecx=U)
check('action change: the line says who asked (the return address)', bool(re.search(r'action -> 0 \| .* from [0-9a-f]+$', lines[0] if lines else '')) and not lines[0].endswith(' from 0'), True)
V = B + 0x150000; STOPS = {0x855CE3, 0x855DDC, 0x855F80}
def _stop(uc, a, size, u):
    if a in STOPS: uc.emu_stop()
mu.hook_add(UC_HOOK_CODE, _stop, begin=0x855C00, end=0x856000)
def vmsg(ch, msg, moving):
    unit(ch); w32(U, 0x990B90); mu.mem_write(U + 0x138, bytes([moving, 0])); wf(U + 0x44, [321.0, 654.0])   # the game's unit vtable
    mu.mem_write(V, bytes(0x100)); w32(V + 0x10, U); w32(V + 0x40, 0)
    mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, FR - 0x200); w32(FR - 0x20, V); w32(FR - 0x24, msg); w32(FR + 8, 4)
    w32(FR + 0xC, msg); [w32(FR + o, 0) for o in (0x10, 0x14, 0x18)]
    lines.clear(); mu.mem_write(NM['md_last'], bytes(256)); mu.emu_start(0x855CD9, 0x856000, count=5000)
    return (hex(mu.reg_read(UC_X86_REG_EIP)), mu.reg_read(UC_X86_REG_ESP) == FR - 0x200, mu.mem_read(U + 0x138, 1)[0], [round(x) for x in rf(U + 0x13C, 2)], r32(V + 0x40), len(lines))
check('tank / Cannoneer: 0x48 plants the unit (+0x138 = 0, spot = where it stands) and 0x47 frees it, through the game\'s own unit handler; '
      'the view does nothing else (no ground mortar: +0x40 stays 0); one line each; a mortar man (12) goes on to the game\'s code as before',
      [vmsg(76, 0x48, 1), vmsg(77, 0x48, 1), vmsg(77, 0x47, 0), vmsg(12, 0x48, 1), vmsg(12, 0x47, 1), vmsg(77, 0x4B, 1)],
      [('0x855f80', True, 0, [321, 654], 0, 1), ('0x855f80', True, 0, [321, 654], 0, 1), ('0x855f80', True, 1, [103, 204], 0, 1),
       ('0x855ce3', True, 1, [103, 204], 0, 0), ('0x855ddc', True, 1, [103, 204], 0, 0), ('0x855ce3', True, 1, [103, 204], 0, 0)])
unit(77); w32(U, 0x990B90); vmsg(77, 0x48, 1)
check('the plant line', [x.split('] ', 1)[1].split(' |')[0] for x in lines], ['mortar diag: unit %04x char 77/77 planted (0x48) 0' % (U & 0xFFFF)])
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools'))
from orc_archer_gen import read_k2a
def evs(f, s): return [(struct.unpack_from('<H', e, 0)[0], e[3]) for e in read_k2a(open(os.path.join(ROOT, f), 'rb').read())['slots'][s][0][1]]
check('K2As: one hide (0x0B, plant) just before the deploy chains to aim, one show (0x0A, free) as the pack ends - tank and Cannoneers',
      [[x for x in evs(f, s) if x[1] in (0x0A, 0x0B, 0x08)] for f in ('assets/tank/units/C_DWARF_TANK.K2A', 'assets/cannoneer/units/C_DWARF_CANNONEER.K2A') for s in (0x24, 0x28)],
      [[(10, 0x0B), (11, 0x08)], [(10, 0x0A)], [(33, 0x0B), (34, 0x08)], [(24, 0x0A)]])
# ---- Test 64f: tank - the Bomber Wing's shell, one arc for both barrels, no hit reactions; the diag skips repeats of the current action
check('exe: 0x863F81 / 0x585A20 jump to tk_bomb / tk_react', (jt(0x863F81), jt(0x585A20)), (('jmp', NM['tk_bomb']), ('jmp', NM['tk_react'])))
VW = B + 0x160000; TRP = B + 0x170000
def poolty(job):
    mu.mem_write(TRP, bytes(0x2000)); w32(TRP + 0x1890, job); w32(VW + 8, TRP)
    mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, FR - 0x100); w32(FR - 4, VW)
    mu.emu_start(0x863F81, 0x863F88, count=100)
    sp = mu.reg_read(UC_X86_REG_ESP)
    return r32(sp), r32(sp + 4), sp == FR - 0x108, mu.reg_read(UC_X86_REG_EDX) == VW
check('tk_bomb: a tank troop (72) -> pool type 5 (K2CannonBomb, the Bomber Wing / Battaloon shell); Cannoneers 73 / Mortar 13 -> 2; push 0 kept, edx as the game',
      [poolty(72), poolty(73), poolty(13)], [(5, 0, True, True), (2, 0, True, True), (2, 0, True, True)])
def react(ch):
    unit(ch); mu.reg_write(UC_X86_REG_ESP, FR - 0x100); w32(FR - 0x100, 0xDEAD0000)
    st = {}; h = mu.hook_add(UC_HOOK_CODE, lambda uc, a_, z, u_: (st.__setitem__('at', a_), uc.emu_stop()), begin=0x585A26, end=0x585A26)
    mu.reg_write(UC_X86_REG_ECX, U); mu.reg_write(UC_X86_REG_EAX, 0x7777)
    try: mu.emu_start(NM['tk_react'], 0xDEAD0000, count=100)
    except Exception: pass
    mu.hook_del(h)
    return st.get('at'), mu.reg_read(UC_X86_REG_EIP) == 0xDEAD0000, mu.reg_read(UC_X86_REG_EAX) & 0xFF, mu.reg_read(UC_X86_REG_ESP) - (FR - 0x100)
check('tk_react: the tank (76) answers 0 = no reaction and pops its 3 arguments; Cannoneers 77 / mortar man 12 go on to the game\'s handler (0x585A26, frame built)',
      [react(76), react(77)[0], react(12)[0]], [(None, True, 0, 16), 0x585A26, 0x585A26])
def ang(ch):
    unit(ch); w32(VW + 0x10, U); mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, FR - 0x100); w32(FR - 0x20, VW)
    st = {}; hs = [mu.hook_add(UC_HOOK_CODE, lambda uc, a_, z, u_: (st.__setitem__('at', a_), uc.emu_stop()), begin=x, end=x) for x in (0x855EE8, 0x855F11)]
    mu.emu_start(0x855EDB, 0x856000, count=100)
    for h in hs: mu.hook_del(h)
    return hex(st.get('at', 0)), round(rf(FR - 0x28, 1)[0], 3)
check('tk_angle: a tank shell leaves at tk_ang with no random part (-> 0x855F11: both barrels one arc); Cannoneers / mortar men keep the random part (0x855EE8)',
      [ang(76), ang(77)[0], ang(12)[0]], [('0x855f11', 0.24), '0x855ee8', '0x855ee8'])
unit(77); w32(U + 0x0C, 0x28); mu.mem_write(U + 0x138, b'\x00'); lines.clear(); call(0x501940, [0x28], ecx=U); n_rep = len(lines); mu.mem_write(U + 0x138, b'\x01'); call(0x501940, [0], ecx=U)
check('diag: a request for the action the unit is already in writes no line (the pack asked every tick filled the 600 lines); a change does', (n_rep, len(lines)), (0, 1))
# ---- Test 64g: UseAbility refusals (Spellswords' Elemental Assault "X") are logged with the check, job, ability and the troop's list
check('exe: the four UseAbility refusal sites jump to ab_f1-4 (4 = the instant abilities\' SP, 0x560579)', [jt(v) for v in (0x5604AD, 0x5604E6, 0x560699, 0x560579)], [('jmp', NM[n]) for n in ('ab_f1', 'ab_f2', 'ab_f3', 'ab_f4')])
RQ = B + 0x180000
def refuse(site):
    mu.mem_write(TRP, bytes(0x2000)); w32(TRP + 0x1890, 69); [w32(TRP + 0x19F8 + 4 * k, v) for k, v in enumerate((6, -1, -1, -1, -1, -1, -1, -1))]
    w32(RQ, 20); mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, FR - 0x100); w32(FR - 4, TRP); w32(FR + 8, RQ); mu.reg_write(UC_X86_REG_EAX, 0x1234)
    lines.clear(); mu.emu_start(site, 0x56079F, count=20000)
    return mu.reg_read(UC_X86_REG_EAX) & 0xFF, mu.reg_read(UC_X86_REG_ESP) == FR - 0x100, [x.split('] ', 1)[1] for x in lines]
check('refusal 1 (not in list): al = 0 as the game, stack kept, one line naming the check, job 69, ability 20 and the list',
      refuse(0x5604AD), (0, True, ["ability refused (not in list / class): troop job 69 ability 20 | troop's list 6 -1 -1 -1 -1 -1 -1 -1"]))
check('refusals 2 / 3 / 4: status 6 / SP / SP instant', [refuse(0x5604E6)[2][0].split(':')[0], refuse(0x560699)[2][0].split(':')[0], refuse(0x560579)[2][0].split(':')[0]], ['ability refused (status 6)', 'ability refused (SP)', 'ability refused (SP, instant)'])
# ---- files
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools'))
import smfx_render as SR
sf = SR.parse_saf(open(os.path.join(ROOT, 'assets/cannoneer/units/C_DWARF.SAF'), 'rb').read()); b0 = sf['bones'][0]
xz = sorted({(round(k[1], 2), round(k[3], 2)) for c in range(52, 57) for k in b0['tracks'][c][0]})
check('Cannoneer motions 52-56: the root keeps one x / z (where the deploy starts) - no travel when actions chain', (b0['name'], xz), ('Bip01', [(-3.12, 2.54)]))
print('mortar fixes: %d checks, %d problems' % (n, bad))
