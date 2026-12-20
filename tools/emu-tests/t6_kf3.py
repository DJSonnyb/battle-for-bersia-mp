"""Test 40: check the Community Patch 1.0.3 port in the built exe against her DLL as it runs (harness snapshot).
Independent of the generator: starting at every exe site her setup changed, the built exe's code is walked side by side with
the original exe + her DLL. Same instructions, same constants; every address must lead to equivalent code (followed), equal
data (first bytes), or the same import (exe IAT or a lazy GetProcAddress slot naming the same function).
Usage: python3 t6_kf3.py RESULT.pkl HER_DLL ORIGINAL_EXE"""
import sys, struct, pickle, re
import pefile, capstone
RES = pickle.load(open(sys.argv[1], 'rb')); DLLF = sys.argv[2]; EXEF = sys.argv[3]
BUILT = '/home/claude/battle-for-bersia-mp/dist/Heroes_MP_v1.5.1.exe'
B = 0x10000000; SKIP = {0x69073B}
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.detail = True
dpe = pefile.PE(DLLF)
IMPS = {im.address: im.name.decode() for d in dpe.DIRECTORY_ENTRY_IMPORT for im in d.imports}
A = bytearray(pefile.PE(EXEF).get_memory_mapped_image())
for a, o, n in RES['diff']:
    if a not in SKIP: A[a - 0x400000:a - 0x400000 + len(n)] = bytes(n)
SNAP = bytearray(RES['dll'])
VB = {p: b for p, b in RES['valloc']}
bpe = pefile.PE(BUILT); BI = bpe.get_memory_mapped_image()
EIAT = {im.address: im.name.decode() for d in bpe.DIRECTORY_ENTRY_IMPORT for im in d.imports if im.name}
def rdA(v, n):
    if 0x400000 <= v < 0x400000 + len(A): return bytes(A[v - 0x400000:v - 0x400000 + n])
    if B <= v < B + len(SNAP): return bytes(SNAP[v - B:v - B + n])
    for p, b in VB.items():
        if p <= v < p + len(b): return bytes(b[v - p:v - p + n])
    return None
def rdB(v, n): return bytes(BI[v - 0x400000:v - 0x400000 + n]) if 0x400000 <= v < 0x400000 + len(BI) else None
inDLL = lambda v: B <= v < B + len(SNAP) or 0x34000000 <= v < 0x35000000
def lazy_name(slot):                      # lazy slot -> its thunk -> pushed name string
    t = struct.unpack('<I', rdB(slot, 4))[0]; c = rdB(t, 32)
    if c[:2] != b'\x60\x68' or c[12] != 0x68: return None
    s = struct.unpack('<I', c[13:17])[0]; raw = rdB(s, 64); return raw[:raw.index(b'\0')].decode()
def imp_name_B(v):
    if v in EIAT: return EIAT[v]
    try: return lazy_name(v)
    except Exception: return None
ADDR = re.compile(r'0x[0-9a-f]+')
BASES = {}; PTRS = []
done = set(); todo = []; errs = []; ncode = 0; ndata = 0; nimp = 0; ntls = 0
def pair(a, b, why):
    if (a, b) not in done: done.add((a, b)); todo.append((a, b, why))
def ops(i): return [o for o in ADDR.findall(i.op_str)]
def walk(a, b, why, limit=4000):
    global ncode, ntls
    ca = rdA(a, 0x6000); cb = rdB(b, 0x6000)
    if ca is None or cb is None: errs.append(('unreadable', hex(a), hex(b), why)); return
    ia = md.disasm(ca, a); ib = md.disasm(cb, b); far_a = a; n = 0
    for x in ia:
        try: y = next(ib)
        except StopIteration: errs.append(('B ended', hex(x.address))); return
        n += 1
        if x.mnemonic == 'mov' and x.bytes[:1] == b'\x64' and '0x2c' in x.op_str:     # TLS array read -> static array
            if not (y.mnemonic == 'mov' and y.op_str.split(',')[0] == x.op_str.split(',')[0]): errs.append(('tls', hex(x.address), y.mnemonic, y.op_str))
            ntls += 1
            ib = md.disasm(cb[y.address - b + x.size:], y.address + x.size)            # B used mov imm + nops, same length
            continue
        if x.mnemonic != y.mnemonic or x.size != y.size:
            if x.mnemonic == 'int3' and x.address > far_a: return
            errs.append(('insn', hex(x.address), x.mnemonic, x.op_str, hex(y.address), y.mnemonic, y.op_str)); return
        if x.mnemonic == 'int3' and x.address > far_a: return
        oa, ob = ops(x), ops(y)
        if len(oa) != len(ob): errs.append(('ops', hex(x.address), x.op_str, y.op_str)); return
        isbr = x.mnemonic.startswith('j') or x.mnemonic in ('call', 'loop')
        for sa, sb in zip(oa, ob):
            va, vb = int(sa, 16), int(sb, 16)
            if isbr and x.op_str.startswith('0x'):
                if a <= va < a + 0x6000 and va - a == vb - b:                          # same relative place
                    far_a = max(far_a, va)
                    if inDLL(va) or va == vb: continue
                if inDLL(va) or (0x400000 <= va < 0x1000000 and va != vb): ncode += 1; pair(va, vb, 'from %x' % x.address)
                elif va != vb: errs.append(('branch', hex(x.address), sa, sb))
                continue
            if va == vb and not inDLL(va): continue
            if not inDLL(va): errs.append(('const', hex(x.address), x.op_str, y.op_str)); continue
            if va in IMPS:
                if imp_name_B(vb) != IMPS[va]: errs.append(('import', hex(x.address), IMPS[va], hex(vb), imp_name_B(vb)))
                globals()['nimp'] += 1; continue
            if x.mnemonic in ('call', 'jmp') and not x.op_str.startswith('0x'): pass
            da, db = rdA(va, 8), rdB(vb, 8)
            sec = [s for s in dpe.sections if s.VirtualAddress <= va - B < s.VirtualAddress + s.Misc_VirtualSize]
            if sec and sec[0].Name.startswith(b'.text'): ncode += 1; pair(va, vb, 'ref %x' % x.address); continue
            sa_ = [q for q in dpe.sections if q.VirtualAddress <= va - B < q.VirtualAddress + q.Misc_VirtualSize]
            if sa_: BASES.setdefault(sa_[0].Name, set()).add(vb - (va - B - sa_[0].VirtualAddress))
            if da != db:                                   # only pointer fields may differ: DLL address in A -> its copy in B
                for w in range(va & ~3, va + 8, 4):          # aligned dwords of the window (B copy keeps the alignment)
                    pa, pb = rdA(w, 4), rdB(vb + (w - va), 4)
                    if pa != pb: PTRS.append((hex(x.address), w, struct.unpack('<I', pa)[0], struct.unpack('<I', pb)[0]))
            globals()['ndata'] += 1
        if x.mnemonic in ('ret',) and x.address >= far_a: return
        if x.mnemonic == 'jmp' and not x.op_str.startswith('0x') and x.address >= far_a: return
        if n >= limit: return
# start: every changed exe range (from the instruction that covers its first byte)
import json, bisect
FN = json.load(open('/home/claude/battle-for-bersia-mp/kport/v103/fnstarts.json'))
def istart(a):
    st = FN[bisect.bisect_right(FN, a) - 1]
    for i in md.disasm(bytes(A[st - 0x400000:a - 0x400000 + 16]), st):
        if i.address + i.size > a: return i.address
    return a
sites = 0; ends = {}
for a, o, nb in RES['diff']:
    if a in SKIP: continue
    sites += 1; s0 = istart(a); ends[s0] = max(ends.get(s0, 0), a + len(nb)); pair(s0, s0, 'site')
seen = set()
while todo:
    a, b, why = todo.pop()
    if (a, b) in seen: continue
    seen.add((a, b))
    if a in ends and a == b:
        n = 0
        for i in md.disasm(bytes(A[a - 0x400000:ends[a] - 0x400000 + 16]), a):
            if i.address >= ends[a]: break
            n += 1
        walk(a, b, why, limit=n); continue
    walk(a, b, why)
print('sites', sites, 'code pairs', len(seen), 'branches/refs followed', ncode, 'data refs', ndata, 'imports', nimp, 'tls', ntls)
EXPECT = {0x1002251d: 'security cookie check -> ret', 0x10024f90: 'memset', 0x10026ba0: 'strcpy_s', 0x10026c30: 'strcat_s',
          0x10026da0: '_stricmp', 0x100247d4: 'strrchr', 0x1003c710: 'sqrt_precise (x<0 only) -> sqrtsd',
          0x1003c3ab: 'cos: always SSE2 path', 0x1003c56b: 'sin: always SSE2 path'}
exp = [e for e in errs if e[0] == 'insn' and int(e[1], 16) in EXPECT]
errs = [e for e in errs if e not in exp]
for e in exp: print('   replaced as intended:', e[1], EXPECT[int(e[1], 16)])
print('section copies', {k.rstrip(b'\0').decode(): [hex(v) for v in vs] for k, vs in BASES.items()})
for at, where, ua, ub in PTRS:                     # each differing dword in referenced data must be a DLL pointer moved with its section
    q = [z for z in dpe.sections if z.VirtualAddress <= ua - B < z.VirtualAddress + z.Misc_VirtualSize]
    if not q or len(BASES.get(q[0].Name, ())) != 1 or ub != list(BASES[q[0].Name])[0] + (ua - B - q[0].VirtualAddress):
        errs.append(('pointer', at, hex(where), hex(ua), hex(ub)))
print('PROBLEMS', len(errs))
for e in errs[:40]: print('  ', e)
