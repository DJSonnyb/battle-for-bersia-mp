"""Co-op Story 48, run in the built exe (net.c):
 A. cs_pub_mask (call site 0x4F9A48): player 2's pub gets his side's races when his hero's side is not the host campaign's;
    the host, and player 2 on his own side, keep the map's mask.
 B. castle exit mirror: the host leaving a castle sends 'KX' (cs_mv_host); player 2 (cs_mv_recv + cs_mv_p2) leaves his copy
    the Gate's way (real 0x5A7490 + state 7 + the +0x208 countdown) - only from the castle menu (screen 11), never twice, not
    while in the Pub, not through a closed gate; a later exit of his own uses up the pending one.
 C. cs_sl_save / cs_sl_load (call sites 0x5A1CC2 / 0x5A1CD2): not opened on player 2's PC in a story view, opened otherwise.
 D. cs_vw_pump: a message over 4096 bytes is read and dropped - the 'KX' queued behind it is still read (a break left it).
 E. cs_vw_recv: Gerald's chapter 7 map is usable on player 2's PC when the Crusaders world map is there, refused (with one
    chat line) when it is not; chapter 8 is still refused.
 F. lobby story entries: the asm map names (setup screen) of ids 100+N .. 100+N+SN-1 match net.c's cs_names (Test 59: 12 entries -
    7 heroes, Gerald, Lucretia, Kendal, Regnier, Continue), every bound that cycles / keeps them is SN entries, and each Crusaders
    entry starts its chapter (7-10) at its first co-op mission."""
import sys, struct, subprocess
from emu import *
from unicorn.x86_const import *
import os; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # Test 59 merge: was /home/claude/cswt
S = {}
for l in subprocess.run(['llvm-nm', ROOT + '/net/net.elf'], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 3: S[p[2]] = int(p[0], 16)
STB = 0x2FF00000; mu.mem_map(STB, 0x10000)
def stub(i, code): a = STB + i * 16; mu.mem_write(a, code); return a
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop=0, edx=None):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF)
    if edx is not None: mu.reg_write(UC_X86_REG_EDX, edx)
    mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
sent = []; ui_close = [0]; opened = []; chats = []; queue = []; files = set()
def h_send(): dd, n = arg(2), arg(3); sent.append(bytes(mu.mem_read(dd, n))); ret(1, 24)
def h_owner(): w32(arg(0), 55); w32(arg(0) + 4, 0); ret(arg(0), 12)   # lobby owner = the host, id 55
def h_avail():
    if queue: w32(arg(0), len(queue[0])); ret(1, 8)
    else: w32(arg(0), 0); ret(0, 8)
def h_read():   # (this, d, cb, n*, from*, ch) - Steam cuts a message to cb and removes it
    d, cb, np, fp = arg(0), arg(1), arg(2), arg(3)
    if not queue: ret(0, 20); return
    m = queue.pop(0); c = m[:cb]; mu.mem_write(d, c); w32(np, len(c)); w32(fp, 55); w32(fp + 4, 0); ret(1, 20)
def h_p2id(): ret(99, 0, 0)                     # u64 player 2 = 99
def h_uiclose(): ui_close[0] += 1; ret(0)
def h_open_save(): opened.append('save'); ret(0)
def h_open_load(): opened.append('load'); ret(0)
def h_chat(): chats.append(bytes(mu.mem_read(mu.reg_read(UC_X86_REG_ECX), 80)).split(b'\0')[0]); ret(0)
def h_fexists(): ret(1 if bytes(mu.mem_read(mu.reg_read(UC_X86_REG_ECX), 200)).split(b'\0')[0].split(b'\\')[-1] in files else 0)
def h_root(): ret(STB + 0x5000)
def h_new(): ret(0x47000000)
H = {}
tick = stub(0, b'\xc3'); w32(0x9881A4, tick); H[tick] = lambda: ret(1000)
w32(0x988134, stub(1, b'\xb8\xff\xff\xff\xff\xc2\x1c\x00'))           # netlog CreateFileA fails -> ls_log writes nothing
for i, f in enumerate((h_send, h_avail, h_read, h_owner, h_uiclose)): H[stub(2 + i, b'\xc3')] = f
vt = STB + 0x1000; w32(vt + 0, STB + 2 * 16); w32(vt + 4, STB + 3 * 16); w32(vt + 8, STB + 4 * 16); w32(vt + 35 * 4, STB + 5 * 16)
obj = STB + 0x2000; w32(obj, vt)
ctx = STB + 0x3000
for i in range(10): w32(ctx + 4 * i, obj)
w32(S['ctx'], ctx); w32(S['lobby'], 1); w32(S['lobby'] + 4, 0)
H[S['cs_p2_id']] = h_p2id; H[0x5A3E40] = h_open_save; H[0x5A3E90] = h_open_load; H[S['chat_add']] = h_chat
H[S['file_exists']] = h_fexists; H[0x6A82D0] = h_root; H[0x8D5E88] = h_new
mu.mem_write(STB + 0x5000, b'C:\\KUF\\\0')
mu.mem_map(0x47000000, 0x10000)
def hook(uc, addr, size, u):
    f = H.get(addr)
    if f: f()
mu.hook_add(UC_HOOK_CODE, hook)
bad = 0
def check(ok, what):
    global bad
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok: bad += 1
G = 0xA75198
# ---- A. pub mask
SA = 0x46000000; mu.mem_map(SA, 0x10000)
def story_army(hero):
    mu.mem_write(SA, bytes(0x2000)); w32(SA, 0x3253434B); w32(SA + 12, 2)
    r0 = SA + 16; w32(r0 + 4, 56); w32(r0 + 0x28, 3)                  # a normal troop first
    r1 = SA + 16 + 487; w32(r1 + 4, hero); w32(r1 + 0x28, 0)          # the hero second (the code must find it by role)
    w32(S['cs_sa'], SA); w32(S['cs_sa_n'], 16 + 2 * 487)
WM = 0x45000000; mu.mem_map(WM, 0x10000)
def pub(hero, host_nation, mask, host=0, view=1):
    story_army(hero); w32(G, host_nation); w32(WM + 0x1D8, mask)
    w32(S['cs_host'], host); w32(S['net_is_host'], 0); w32(S['cs_vw_on'], view)
    eax, pops, saved = call(S['cs_pub_mask'], [], ecx=WM)
    assert pops == 0 and saved
    return eax
for hero, nat, mask, want, what in (
        (26, 0, 1, 0x18, 'Urukubarr (dark) in Ellen\'s campaign, map humans only -> orcs + dark elves'),
        (33, 0, 7, 7, 'Ellen in Ellen\'s campaign -> the map\'s own mask'),
        (32, 1, 24, 7, 'Gerald (light) in Morene\'s campaign -> humans, elves, dwarves'),
        (39, 2, 1, 0x18, 'Encablossa (dark) in Walter\'s campaign -> dark races'),
        (44, 1, 16, 16, 'Leinhart in Leinhart\'s campaign -> the map\'s own (16)'),
        (68, 3, 16, 7, 'Walter (light) in Urukubarr\'s campaign -> light races'),
        (43, 0, 0, 0x18, 'Lucretia (dark), C_ map mask 0 (by nation) in a light campaign -> dark races'),
        (34, 1, 0, 0, 'Regnier (dark), mask 0 in a dark campaign -> 0 (the game picks by nation)'),
        (99, 0, 1, 1, 'unknown hero -> the map\'s own'),
        (7, 7, 0, 0, '(spare row)')):
    if hero == 7: continue
    got = pub(hero, nat, mask)
    check(got == want, 'pub: %s (got %d)' % (what, got))
check(pub(26, 0, 1, host=1) == 1, 'pub: the host\'s own pub is never changed')
check(pub(26, 0, 1, view=0) == 1, 'pub: player 2 outside a story view (normal campaign) is never changed')
# ---- B. castle exit
UI = 0x44000000; mu.mem_map(UI, 0x1000); uivt = UI + 0x100; w32(UI, uivt); w32(uivt + 0x10, STB + 6 * 16)
MG = 0x44100000; mu.mem_map(MG, 0x1000); mu.mem_write(MG + 0x3E, struct.pack('<h', 30))
NODE = 0x44200000; mu.mem_map(NODE, 0x1000); w32(NODE, 12)
CAS = 0x44300000; mu.mem_map(CAS, 0x1000)
w32(0xA62338, WM); w32(0xA73540, MG)
def wm_set(state=0, castle=True, screen=11, gate=1, timer=0):
    w32(WM + 0x28, state); w32(WM + 0x38, NODE); w32(WM + 0x3C, NODE); w32(WM + 0x74, 0 if castle else 0xFFFFFFFF)
    w32(WM + 0x78, CAS if castle else 0); w32(WM + 0x24, UI); w32(UI + 0x10, screen)
    mu.mem_write(WM + 0x184 + 60, bytes([gate])); mu.mem_write(WM + 0x208, struct.pack('<h', timer)); w32(WM + 0xA0, 0)
def p2_frame(): call(S['cs_mv_p2'], [])
def kx():
    PK = 0x43000000
    try: mu.mem_map(PK, 0x1000)
    except Exception: pass
    mu.mem_write(PK, b'KX\0\0' + struct.pack('<i', 12)); mu.reg_write(UC_X86_REG_EDX, 8); call(S['cs_mv_recv'], [], ecx=PK)
def pend(): return r32(S['cs_cx_pend'])
w32(S['cs_host'], 0); w32(S['cs_vw_on'], 1); w32(S['cs_brief'], 0); w32(S['cs_mq_n'], 0); w32(S['cs_cx_pend'], 0); w32(S['cs_cx_cas'], 0)
wm_set(); p2_frame()
check(r32(WM + 0x28) == 0, 'castle: player 2 stays in the castle while the host has not left')
kx(); check(pend() == 1, 'castle: host\'s KX counted')
wm_set(screen=13); p2_frame()
check(r32(WM + 0x28) == 0 and ui_close[0] == 0, 'castle: player 2 in the Pub is not pulled out')
wm_set(screen=11, gate=0); p2_frame()
check(r32(WM + 0x28) == 0 and ui_close[0] == 0, 'castle: a closed gate is not used (no refusal message)')
wm_set(screen=11); p2_frame()
t = struct.unpack('<h', mu.mem_read(WM + 0x208, 2))[0]
check(r32(WM + 0x28) == 7 and t == 31 and ui_close[0] == 1 and r32(WM + 0xA0) == 0xFFFFFFFF,
      'castle: back on the castle menu he leaves the Gate\'s way (state 7, countdown %d, menu closed %d)' % (t, ui_close[0]))
p2_frame()
check(ui_close[0] == 1 and r32(WM + 0x28) == 7, 'castle: the next frame does not leave twice')
wm_set(state=0, castle=False); p2_frame()
check(pend() == 0, 'castle: his exit uses up the host\'s KX')
wm_set(); p2_frame(); p2_frame()
check(r32(WM + 0x28) == 0 and ui_close[0] == 1, 'castle: entering the next castle he stays (nothing pending)')
kx(); wm_set(screen=14); p2_frame(); wm_set(state=0, castle=False); p2_frame()
check(pend() == 0, 'castle: leaving by hand from the Barracks also uses up the KX')
# host side
w32(S['cs_host'], 1); sent.clear()
wm_set(castle=True); mu.reg_write(UC_X86_REG_ECX, 1); call(S['cs_mv_host'], [], ecx=1)
mu.reg_write(UC_X86_REG_ECX, 0); call(S['cs_mv_host'], [], ecx=0)
check(not [m for m in sent if m[:2] == b'KX'], 'host: nothing sent while it stays in the castle')
wm_set(castle=False); call(S['cs_mv_host'], [], ecx=0)
kxs = [m for m in sent if m[:2] == b'KX']
check(len(kxs) == 1 and struct.unpack_from('<i', kxs[0], 4)[0] == 12, 'host: leaving the castle sends one KX with its point (%d)' % len(kxs))
call(S['cs_mv_host'], [], ecx=0)
check(len([m for m in sent if m[:2] == b'KX']) == 1, 'host: only once')
wm_set(castle=True); call(S['cs_mv_host'], [], ecx=1); wm_set(castle=False); sent.clear(); call(S['cs_mv_host'], [], ecx=1)
check(not sent, 'host: a map (re)load is not a castle exit')
# ---- C. save / load lists
w32(S['cs_host'], 0); w32(S['net_is_host'], 0); w32(S['cs_vw_on'], 1); opened.clear()
for fn in ('cs_sl_save', 'cs_sl_load'):
    eax, pops, saved = call(S[fn], [], ecx=WM); assert pops == 0 and saved
check(opened == [], 'slots: player 2 in a story view gets neither Save Game nor Load Game')
w32(S['cs_vw_on'], 0)
for fn in ('cs_sl_save', 'cs_sl_load'): call(S[fn], [], ecx=WM)
check(opened == ['save', 'load'], 'slots: his own campaign (no story view) opens both as normal')
w32(S['cs_vw_on'], 1); w32(S['cs_host'], 1); opened.clear()
for fn in ('cs_sl_save', 'cs_sl_load'): call(S[fn], [], ecx=WM)
check(opened == ['save', 'load'], 'slots: the host opens both as normal')
# ---- D. world-map pump
w32(S['cs_host'], 0); w32(S['cs_vw_on'], 1); w32(S['cs_cx_pend'], 0)
queue[:] = [b'KG' + bytes(5000 - 2), b'KX\0\0' + struct.pack('<i', 12)]
call(S['cs_vw_pump'], [])
check(not queue and pend() == 1, 'pump: a 5000-byte message is dropped and the KX behind it is read (queue left %d)' % len(queue))
# ---- E. Gerald snapshot (chapter 7)
VB = 0x42000000; mu.mem_map(VB, 0x20000)
def snap(ch):
    w32(S['cs_vw_buf'], VB); w32(S['cs_vw_ready'], 0)
    pk = bytearray(b'KG' + bytes([ch, 0]) + struct.pack('<III', 64, 0, 64) + struct.pack('<I', 110) + bytes(60))
    PK = 0x43000000; mu.mem_write(PK, bytes(pk)); mu.reg_write(UC_X86_REG_EDX, len(pk)); call(S['cs_vw_recv'], [], ecx=PK)
    return r32(S['cs_vw_ready'])
chats.clear(); files.clear()
check(snap(3) == 1, 'snapshot: Leinhart\'s chapter 3 usable')
check(snap(7) == 0 and len(chats) == 1, 'snapshot: chapter 7 without the Crusaders world map refused, one chat line')
snap(7); check(len(chats) == 1, 'snapshot: the chat line is not repeated')
files.add(b'WorldmapField_7.stg')
check(snap(7) == 1, 'snapshot: Gerald\'s chapter 7 usable with the Crusaders installer\'s files')
check(snap(8) == 0, 'snapshot: Lucretia\'s chapter 8 refused without her world map')
for ch in (8, 9, 10): files.add(b'WorldmapField_%d.stg' % ch)
check([snap(ch) for ch in (8, 9, 10)] == [1, 1, 1], 'snapshot: Test 59 - chapters 8-10 (Lucretia, Kendal, Regnier) usable with the Crusaders installer\'s files')
files.add(b'WorldmapField_11.stg')
check(snap(11) == 0, 'snapshot: chapter 11 (no campaign) still refused')
# ---- F. story lobby entries: asm side (kuf.bin) against net.c
import re as _re
lst = open(ROOT + '/newcode/kuf.lst').read().split('\n')
def lab(name):
    for i, l in enumerate(lst):
        if l.strip().endswith(name + ':'):
            for l2 in lst[i + 1:i + 4]:
                m = _re.match(r'\s*\d+\s+([0-9A-F]{8})', l2)
                if m: return 0xAE1000 + int(m.group(1), 16)
    raise SystemExit('label ' + name)
NC = 95
def cstr_(a): return bytes(mu.mem_read(a, 64)).split(b'\0')[0].decode('latin1')
SN = 12   # Test 59: 7 heroes, Gerald, Lucretia, Kendal, Regnier, Continue
cnames = [cstr_(r32(S['cs_names'] + 4 * i)) for i in range(SN)]
an = []
for i in range(SN + 1):
    mu.reg_write(UC_X86_REG_EAX, 100 + NC + i); mu.reg_write(UC_X86_REG_EDX, 0); call(lab('map_name'), [], ecx=0)
    an.append(cstr_(mu.reg_read(UC_X86_REG_EDX)))
check(an[:SN] == cnames and an[SN] == '?' and cnames[7:] == ['Story: Gerald', 'Story: Lucretia', 'Story: Kendal', 'Story: Regnier', 'Story: Continue'],
      'lobby: setup-screen names %s = lobby names, id %d unknown' % (an[:SN], 100 + NC + SN))
import capstone
cs_ = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def imms(label, n=40):
    a = lab(label); return [i.op_str for i in cs_.disasm(bytes(mu.mem_read(a, n * 8)), a)][:n]
cg = ' '.join(imms('cg_map', 12))
# Test 59 merge (2026-12-18): main's lobby map button (lb_map_next) and lobby-rows fix (lr_fix) are C - run them
nx = {c: call(S['lb_map_next'], [c, 2])[0] for c in [99] + list(range(100, 100 + NC + SN + 1))}
check(all(nx[c] == c + 1 for c in range(100, 100 + NC + SN - 1)) and nx[100 + NC + SN - 1] == 100 and nx[99] == 100 and nx[100 + NC + SN] == 100,
      'lobby: host map button (lb_map_next, Co-op) steps 100 .. %d and wraps after it' % (100 + NC + SN - 1))
check(hex(NC + SN) in cg and hex(NC + SN - 1) in cg, 'lobby: setup screen cycles %d entries after 100 (%s / %s)' % (NC + SN, hex(NC + SN - 1), hex(NC + SN)))
kept = 0
for m in range(100 + NC, 100 + NC + SN):
    w32(0xAE1DD8, m); w32(0xAE1DDC, 2); w32(0xAE1DE0, 4); call(S['lr_fix'], [])
    kept += r32(0xAE1DDC) == 2 and r32(0xAE1DE0) == 4
check(kept == SN, 'lobby: rows keep Co-op for all %d story entries (lr_fix: %d)' % (SN, kept))
camp = [struct.unpack('<H', bytes(mu.mem_read(S['cs_camp'] + 2 * i, 2)))[0] for i in range(SN - 1)]
first = [cstr_(r32(S['cs_first'] + 4 * i)) for i in range(SN - 1)]
check(camp[7:] == [7, 8, 9, 10] and first[7:] == ['H0000', 'V2000', 'E1100', 'X3100'], 'lobby: Crusaders entries -> chapters %s, first missions %s' % (camp[7:], first[7:]))
# Test 59 merge: Co-op Story's loader stubs moved from kuf.asm to net.c (.kt2) - the patch sites call them there
ins = lambda a, n: [(i.mnemonic + ' ' + i.op_str).strip() for i in cs_.disasm(bytes(mu.mem_read(a, 48)), a)][:n]
for site, sym in ((0x69B5D3, 'cs_stgh'), (0x69B4FF, 'cs_k54'), (0x69B6DC, 'cs_beb0'), (0x69E624, 'cs_pick'), (0x69EB16, 'res_loop'), (0x6A238C, 'ldr_cs')):
    i0 = ins(site, 1)[0]
    check(i0 in ('call 0x%x' % S[sym], 'jmp 0x%x' % S[sym]), 'stub: 0x%X -> %s (%s)' % (site, sym, i0))
pend = S['cs_pend']
for v in (0, 1):
    mu.mem_write(pend, bytes([v]))
    mu.mem_write(STB + 0x8000, bytes(0x100)); mu.mem_write(STB + 0x8054, b'\x07')
    mu.reg_write(UC_X86_REG_EDX, STB + 0x8000); call(S['cs_k54'], [])
    check(mu.reg_read(UC_X86_REG_EAX) == (0 if v else 7), 'stub: cs_k54 reads +0x54 as %s while a story mission %s' % ('off' if v else 'is', 'loads' if v else 'does not load'))
mu.mem_write(pend, b'\0')
print('problems', bad)
sys.exit(1 if bad else 0)
