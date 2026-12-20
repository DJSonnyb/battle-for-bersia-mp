"""TEST46: map colour layers (net/tint.c) run in the built exe with the game's functions stubbed.
Checks:
  1. loading: tn_loadmap reads the 'TINT' chunk of a map buffer (RLE with literal and repeat runs, all three layers or some),
     picks the shader texts (ours only with a ground / vegetation layer, the game's otherwise), always calls the game's
     loader with the same arguments and returns its result; damaged or mismatching chunks are refused; a map without the
     chunk clears everything.
  2. tn_at = bilinear colour between cell centres (checked against a Python model at many points, +-1).
  3. ground: the colour texture (DDS handed to the game's CreateTextureFromMemory) - size, header, every texel; the stage 2
     set-up and its exact undo (saved sampler states / stage 3 put back); c96 / c97 per patch = world x / z scaled.
  4. props / grass: an object placed by a prop view (or the grass view) gets its layer's colour at its position; while it
     draws, light 0 (diffuse / specular / ambient) and the ambient render state are multiplied by colour / 128 and put back
     after (Restore path and tremble path); objects not placed this frame, units and neutral colours are untouched.
  5. trees: the queued matrix carries the colour in _24 (0 = none), and each batch uploads c100 + i = colour / 128 before
     the game's draw.
  6. the two shader texts = the game's texts plus only the expected lines.
usage: t14_tint.py"""
import sys, os, struct, subprocess, random
from emu import *
from unicorn.x86_const import *
ROOT = '/home/claude/battle-for-bersia-mp'
S = {}
for l in subprocess.run(['llvm-nm', ROOT + '/net/net.elf'], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 3: S[p[2]] = int(p[0], 16)
STB = 0x2FF00000; mu.mem_map(STB, 0x10000)
BIG = 0x40000000; mu.mem_map(BIG, 0x4000000); heap = [BIG]
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ecx(): return mu.reg_read(UC_X86_REG_ECX)
def ret(v, pop=0):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, n=400): return bytes(mu.mem_read(a, n)).split(b'\0')[0].decode('latin1')
fails = []
def check(c, msg):
    if not c: fails.append(msg); print('FAIL', msg)
log = []; rec = []
def h_new():
    n = arg(0); a = heap[0]; heap[0] += (n + 15) & ~15; mu.mem_write(a, b'\xcd' * min(n, 0x400000)); ret(a)
freed = []
def h_free(): freed.append(arg(0)); ret(0)
def h_load(): rec.append(('load', ecx(), arg(0), arg(1))); ret(0x5A, 8)
def h_shadow(): rec.append(('shadow', ecx(), arg(0))); ret(0, 4)
dds = []
TEX = STB + 0x3000
def h_mktex():
    rec.append(('mktex', ecx(), arg(2), arg(3), arg(4))); dds.append(bytes(mu.mem_read(arg(0), arg(1)))); ret(TEX, 20)
def h_tss(): rec.append(('tss', ecx(), arg(0), arg(1), arg(2))); ret(0, 12)
def h_ss(): rec.append(('ss', ecx(), arg(0), arg(1), arg(2))); ret(0, 12)
def h_settex(): rec.append(('settex', ecx(), arg(0), arg(1))); ret(0, 8)
def h_patch(): rec.append(('patchorig', ecx(), arg(0), arg(1))); ret(0, 8)
def h_xf(): rec.append(('xf', ecx(), arg(0), arg(1))); ret(0, 8)
def h_ars(): rec.append(('ars', ecx(), arg(0))); ret(0, 4)
def h_rrs(): rec.append(('rrs', ecx(), arg(0))); ret(0, 4)
def h_trem(): rec.append(('trem', ecx(), arg(0))); ret(0, 4)
LIGHT = [3] + [0.7, 0.6, 0.5, 1.0] + [0.2, 0.3, 0.4, 1.0] + [0.1, 0.15, 0.2, 1.0] + [0.0] * 6 + [1e4, 1.0, 1.0, 0.0, 0.0, 0.5, 0.6]
AMB = 0xFF405060
light_now = [None]; amb_now = [AMB]
def h_getlight():
    mu.mem_write(arg(1), struct.pack('<I25f', LIGHT[0], *LIGHT[1:]) if light_now[0] is None else light_now[0]); ret(0, 8)
def h_setlight(): light_now[0] = bytes(mu.mem_read(arg(1), 104)); rec.append(('setlight', ecx(), arg(0), light_now[0])); ret(0, 8)
def h_getrs(): w32(arg(1), amb_now[0] if arg(0) == 0x8B else 0); ret(0, 8)
def h_setrs():
    if arg(0) == 0x8B: amb_now[0] = arg(1)
    rec.append(('setrs', ecx(), arg(0), arg(1))); ret(0, 8)
def h_tb(): rec.append(('treeb', ecx(), arg(0))); ret(0, 4)
def h_tf(): rec.append(('treef', ecx(), arg(0))); ret(0, 4)
import re as _re
def h_sprintf():   # the game's sprintf (cdecl): enough of printf for the netlog lines
    out, fmt, ai = arg(0), cstr(arg(1)), 2
    def sub(m):
        nonlocal ai
        spec = m.group(0)
        if spec == '%%': return '%'
        v = arg(ai); ai += 1
        if spec.endswith('s'): return cstr(v)
        if spec.endswith('u') or spec.endswith('x'): return (spec[:-1] + ('d' if spec.endswith('u') else 'x')) % v
        return spec % (v - (1 << 32) if v & 0x80000000 else v)
    t = _re.sub(r'%[0-9]*[dusx%]', sub, fmt).encode('latin1') + b'\0'
    mu.mem_write(out, t); ret(len(t) - 1)
PTD = STB + 0x6000
def h_ptd(): ret(PTD)   # CRT _getptd (thread data via TLS), as t13
H = {0x4321A0: h_sprintf, 0x93F342: h_ptd, 0x8D664F: h_new, 0x8D6658: h_free, 0x4BCC60: h_load, 0x8A1900: h_shadow, 0x875460: h_mktex, 0x8772D0: h_tss, 0x877130: h_ss,
     0x877210: h_settex, 0x8A15E0: h_patch, 0x87E290: h_xf, 0x898260: h_ars, 0x897A80: h_rrs, 0x8A20A0: h_trem,
     0x875F90: h_getlight, 0x876D10: h_setlight, 0x875FB0: h_getrs, 0x876F30: h_setrs, 0x8B3130: h_tb, 0x8B35F0: h_tf}
# netlog (ls_log): CreateFileA / WriteFile / GetTickCount through the import table
def h_cf(): ret(0x9900, 28)
def h_wf():
    log.append(bytes(mu.mem_read(arg(1), arg(2))).decode('latin1').strip())
    if arg(3): w32(arg(3), arg(2))
    ret(1, 20)
def h_tick(): ret(1000)
# the game's D3DXAssembleShader import (0x988540): tint.c asks it once per shader text
asm_ok = [True]; asm_seen = []; BUFVT = STB + 0x3400; BUFO = STB + 0x3500; ERRO = STB + 0x3520; ERRMSG = STB + 0x3600
def h_asm():
    asm_seen.append(cstr(arg(0), 3000))
    if asm_ok[0]: w32(arg(5), BUFO); w32(arg(6), 0); ret(0, 28)
    else: w32(arg(5), 0); w32(arg(6), ERRO); ret(0x80004005, 28)
buf_rel = []
def h_brel(): buf_rel.append(arg(0)); ret(0, 4)
def h_bptr(): ret(ERRMSG, 4)
def h_nope(): fails.append('unexpected buffer call'); ret(0, 4)
for i, f in enumerate((h_nope, h_nope, h_brel, h_bptr, h_nope)):
    a = STB + 0x3700 + 16 * i; mu.mem_write(a, b'\xc3'); w32(BUFVT + 4 * i, a); H[a] = f
w32(BUFO, BUFVT); w32(ERRO, BUFVT)
mu.mem_write(ERRMSG, b'memory(12,5): error X5302: ' + b'x' * 400 + b'\0')
for i, (iat, f) in enumerate(((0x988134, h_cf), (0x988140, h_wf), (0x9881A4, h_tick), (0x988540, h_asm))):
    a = STB + 0x400 + 16 * i; mu.mem_write(a, b'\xc3'); w32(iat, a); H[a] = f
# raw Direct3D device: vtable of stubs (only the methods tint.c may call are allowed)
D3D = STB + 0x1000; VT = STB + 0x1100; samp = {}; tss_raw = {}; consts = {}
def h_gss():
    v = samp.get((arg(1), arg(2)), 0x77); w32(arg(3), v); rec.append(('gss', arg(1), arg(2))); ret(0, 16)
def h_gts():
    v = tss_raw.get((arg(1), arg(2)), 0x66); w32(arg(3), v); rec.append(('gts', arg(1), arg(2))); ret(0, 16)
def h_vsc():
    r, p, n = arg(1), arg(2), arg(3)
    for i in range(n): consts[r + i] = struct.unpack('<4f', mu.mem_read(p + 16 * i, 16))
    rec.append(('vsc', r, n)); ret(0, 16)
VIEW = [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]]
def h_gtr():
    check(arg(1) == 2, 'GetTransform asks for the view'); mu.mem_write(arg(2), struct.pack('<16f', *VIEW[0])); ret(0, 12)
def h_bad(): fails.append('unexpected D3D call'); print('FAIL unexpected D3D call at', hex(mu.reg_read(UC_X86_REG_EIP))); ret(0, 4)
for i in range(120):
    a = STB + 0x2000 + 16 * i; mu.mem_write(a, b'\xc3'); w32(VT + 4 * i, a)
    H[a] = {0x110 // 4: h_gss, 0x108 // 4: h_gts, 0x178 // 4: h_vsc, 0xB4 // 4: h_gtr}.get(i, h_bad)
w32(D3D, VT)
# texture object (Release at vtable slot 2)
TVT = STB + 0x3100; released = []
def h_rel(): released.append(arg(0)); ret(0, 4)
for i in range(4): a = STB + 0x3200 + 16 * i; mu.mem_write(a, b'\xc3'); w32(TVT + 4 * i, a); H[a] = h_rel if i == 2 else h_bad
w32(TEX, TVT)
def hook(uc, addr, size, u): H[addr]()
for a in H: mu.hook_add(UC_HOOK_CODE, hook, begin=a, end=a)
# kernel, C3DDevice, object table
KERN = BIG + 0x3000000; DEV = BIG + 0x3100000; OBJT = BIG + 0x3200000
w32(0xA85E38, KERN); w32(KERN + 0x44D0, DEV); w32(DEV + 8, D3D); w32(KERN + 4, 100); w32(KERN + 0x13268, OBJT)
def bigcall(fn, args, ecx_=None):
    s = STK + 0x80000
    for a in reversed(args): s -= 4; w32(s, a)
    s -= 4; w32(s, RET); mu.reg_write(UC_X86_REG_ESP, s)
    for r, v in ((UC_X86_REG_EBX, 0x11111111), (UC_X86_REG_ESI, 0x22222222), (UC_X86_REG_EDI, 0x33333333), (UC_X86_REG_EBP, 0x44444444)): mu.reg_write(r, v)
    if ecx_ is not None: mu.reg_write(UC_X86_REG_ECX, ecx_)
    try: mu.emu_start(fn, RET, count=200000000)
    except Exception as e:
        print('EMU ERR at', hex(mu.reg_read(UC_X86_REG_EIP)), 'esp', hex(mu.reg_read(UC_X86_REG_ESP)), e, [hex(r32(mu.reg_read(UC_X86_REG_ESP)+4*i)) for i in range(24)]); raise
    pops = mu.reg_read(UC_X86_REG_ESP) - (s + 4)
    kept = all(mu.reg_read(r) == v for r, v in ((UC_X86_REG_EBX, 0x11111111), (UC_X86_REG_ESI, 0x22222222), (UC_X86_REG_EDI, 0x33333333), (UC_X86_REG_EBP, 0x44444444)))
    return mu.reg_read(UC_X86_REG_EAX), pops, kept
def put(data):
    a = heap[0]; heap[0] += (len(data) + 15) & ~15; mu.mem_write(a, data); return a

# ---- reference model ----
def rle(px):   # px: list of (r,g,b)
    out = bytearray(); i = 0; n = len(px)
    while i < n:
        j = i
        while j + 1 < n and px[j + 1] == px[i] and j - i < 128: j += 1
        if j > i: out.append(0x80 + (j - i + 1) - 2); out += bytes(px[i]); i = j + 1; continue
        k = i
        while k < n and k - i < 128 and not (k + 1 < n and px[k + 1] == px[k]): k += 1
        if k == i: k = i + 1
        out.append(k - i - 1)
        for q in px[i:k]: out += bytes(q)
        i = k
    return bytes(out)
def unrle(b, npx):
    o = []; i = 0
    while len(o) < npx:
        c = b[i]; i += 1
        if c < 0x80: o += [tuple(b[i + 3 * j:i + 3 * j + 3]) for j in range(c + 1)]; i += 3 * (c + 1)
        else: o += [tuple(b[i:i + 3])] * (c - 0x80 + 2); i += 3
    assert len(o) == npx and i == len(b); return o
def mkmap(W, H, layers, extra=b'', bad=None):
    c0 = bytearray(264 + 2 * W * H + 2 * (W + 1) * (H + 1)); c0[:18] = b'area02_maptile.tga'; struct.pack_into('<II', c0, 256, W, H)
    c1 = struct.pack('<I', 0); c2 = struct.pack('<II', W, H) + bytes(W * H)
    chunks = [(0, bytes(c0)), (1, c1), (2, c2)]
    if layers is not None:
        fl = 0; body = b''
        for k in range(3):
            if layers[k] is not None:
                fl |= 1 << k; r = rle(layers[k]); body += struct.pack('<I', len(r)) + r
        t = struct.pack('<IIII', 1, W, H, fl) + body + extra
        if bad == 'version': t = struct.pack('<I', 2) + t[4:]
        if bad == 'size': t = t[:4] + struct.pack('<I', W + 1) + t[8:]
        if bad == 'cut': t = t[:-5]
        if bad == 'rle': t = t[:20] + bytes([0x7F]) + t[21:]
        chunks.append((0x544E4954, t))
    hdr = 8 + 8 * len(chunks) + 8
    out = bytearray(struct.pack('<II', 0x6D, len(chunks))); off = hdr; body = b''
    for cid, c in chunks: out += struct.pack('<II', cid, off); off += len(c); body += c
    out += b'PINF' + struct.pack('<I', 0) + body
    return bytes(out)
def at_ref(L, W, H, x, y):
    if L is None: return (128, 128, 128)
    fx = max(0.0, x / 125 - 0.5); fy = max(0.0, y / 125 - 0.5); fx = min(fx, W - 1); fy = min(fy, H - 1)
    c0, r0 = int(fx), int(fy); c1 = min(c0 + 1, W - 1); r1 = min(r0 + 1, H - 1); u, v = fx - c0, fy - r0
    o = []
    for ch in range(3):
        a, b, c, d = L[r0 * W + c0][ch], L[r0 * W + c1][ch], L[r1 * W + c0][ch], L[r1 * W + c1][ch]
        t = (a + (b - a) * u) + ((c + (d - c) * u) - (a + (b - a) * u)) * v + 0.5
        o.append(max(0, min(255, int(t))))
    return tuple(o)
def close(a, b, tol=1): return all(abs(x - y) <= tol for x, y in zip(a, b))
random.seed(46)
def rnd_layer(W, H, mode):
    if mode == 'flat': return [(128, 128, 128)] * (W * H)
    if mode == 'soft':   # a soft round brush stroke and noise: literal and repeat runs both
        o = []
        for r in range(H):
            for c in range(W):
                d = ((c - W * 0.4) ** 2 + (r - H * 0.6) ** 2) ** 0.5; k = max(0.0, 1 - d / (W * 0.3))
                o.append((int(128 + 100 * k), int(128 - 60 * k), int(128 - 90 * k) if (r * 7 + c) % 11 else 128))
        return o
    return [(random.randrange(256), random.randrange(256), random.randrange(256)) for _ in range(W * H)]

# ---- 1. loading ----
HFORIG = r32(0xA52084); TRORIG = r32(0xA525E4)
LAND = put(b'\0' * 64)
W, Hh = 23, 17
lay = [rnd_layer(W, Hh, 'soft'), rnd_layer(W, Hh, 'random'), rnd_layer(W, Hh, 'soft')[::-1]]
for L in lay: assert unrle(rle(L), W * Hh) == L
def load(buf):
    a = put(buf); stream = put(struct.pack('<IIII', 0x9A2678, a, 0, len(buf)))
    rec.clear(); r, pops, kept = bigcall(S['tn_loadmap'], [stream, 7], LAND)
    check(pops == 8 and kept, 'tn_loadmap stack / registers')
    check(rec and rec[-1] == ('load', LAND, stream, 7) and (r & 0xFF) == 0x5A, 'tn_loadmap calls the game loader with the same arguments and returns its result')
def layer(k):
    p = r32(S['tn_l'] + 4 * k)
    if not p: return None
    b = bytes(mu.mem_read(p, 3 * W * Hh)); return [tuple(b[3 * i:3 * i + 3]) for i in range(W * Hh)]
load(mkmap(W, Hh, lay))
check([layer(k) for k in range(3)] == lay, 'three layers decoded exactly')
check(r32(S['tn_w']) == W and r32(S['tn_h']) == Hh, 'map size kept')
check(r32(0xA52084) == S['tn_hfvs'] and r32(0xA525E4) == S['tn_trvs'], 'our shader texts chosen for ground + vegetation layers')
for which, exp in (((lay[0], None, None), (1, 0)), ((None, lay[1], None), (0, 0)), ((None, None, lay[2]), (0, 1))):
    load(mkmap(W, Hh, list(which)))
    check([layer(k) for k in range(3)] == list(which), 'single layer %s decoded' % str(exp))
    check((r32(0xA52084) == S['tn_hfvs']) == bool(exp[0]) and (r32(0xA52084) == HFORIG) == (not exp[0]), 'terrain shader choice %s' % str(exp))
    check((r32(0xA525E4) == S['tn_trvs']) == bool(exp[1]) and (r32(0xA525E4) == TRORIG) == (not exp[1]), 'tree shader choice %s' % str(exp))
check(len(asm_seen) == 2 and asm_seen[0] == cstr(S['tn_hfvs'], 3000) and asm_seen[1] == cstr(S['tn_trvs'], 3000), 'each shader text checked once with the game\'s assembler (%d calls)' % len(asm_seen))
# refused by the assembler: never used, the map loads without that layer's drawing, a short netlog line
w32(S['tn_vs'], 0); w32(S['tn_vs'] + 4, 0); asm_ok[0] = False; log.clear(); buf_rel.clear()
load(mkmap(W, Hh, lay))
check(r32(0xA52084) == HFORIG and r32(0xA525E4) == TRORIG, 'assembler refuses our texts: the game\'s own shaders stay')
check(len([l for l in log if 'shader refused' in l]) == 2 and all(len(l) < 256 for l in log) and buf_rel == [ERRO, ERRO], 'refusal logged (short) and the message buffer released')
rec.clear(); bigcall(S['tn_stage_on'], [D3D], put(b'\0' * 0x800))
check([x[0] for x in rec if x[0] in ('settex', 'tss')] == [], 'refused: no colour stage on the terrain')
load(mkmap(W, Hh, lay)); check(r32(0xA52084) == HFORIG and len(asm_seen) == 4, 'refused once = not asked again this game')
w32(S['tn_vs'], 0); w32(S['tn_vs'] + 4, 0); asm_ok[0] = True; load(mkmap(W, Hh, lay))
check(r32(0xA52084) == S['tn_hfvs'] and r32(0xA525E4) == S['tn_trvs'], 'accepted again after a fresh start')
print('assembler check: done', [l for l in log if 'refused' in l][:1])
for bad in ('version', 'size', 'cut', 'rle'):
    load(mkmap(W, Hh, lay, bad=bad))
    check([layer(k) for k in range(3)] == [None] * 3 and r32(0xA52084) == HFORIG and r32(0xA525E4) == TRORIG, 'damaged chunk refused: ' + bad)
load(mkmap(W, Hh, None))
check([layer(k) for k in range(3)] == [None] * 3 and r32(0xA52084) == HFORIG and r32(0xA525E4) == TRORIG, 'map without colours: nothing kept, game shaders')
load(b'not a map at all')
check([layer(k) for k in range(3)] == [None] * 3, 'not a map: nothing')
print('loading: done; netlog lines:', [l for l in log if 'colours' in l][-3:])

# ---- 2. sampling (tn_at, through a one-tree batch with the identity view: c100 = colour / 128) ----
MG = put(b'\0' * 0x30); ARR = put(b'\0' * 4 * 40); w32(MG + 0x28, ARR)
def sample(x, z):
    VIEW[0] = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    w32(ARR, put(struct.pack('<16f', 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, 0.0, z, 1))); consts.clear()
    bigcall(S['tn_tree_b'], [1], MG)
    c = consts[100]; return tuple(int(round(v * 128)) for v in c[:3])
pts = [(random.uniform(-300, W * 125 + 300), random.uniform(-300, Hh * 125 + 300)) for _ in range(400)] + [(62.5, 62.5), (W * 125 - 62.5, Hh * 125 - 62.5), (0, 0)]
bad = 0
for k in range(3):
    load(mkmap(W, Hh, [None, None, lay[k]]))
    for x, y in pts:
        if not close(sample(x, y), at_ref(lay[k], W, Hh, x, y)): bad += 1
    check(sample(62.5, 62.5) == lay[k][0] and sample((W - 0.5) * 125, (Hh - 0.5) * 125) == lay[k][-1], 'cell centres give the painted cell colour (layer data %d)' % k)
check(bad == 0, 'tn_at matches the bilinear model (%d off)' % bad)
load(mkmap(W, Hh, lay))
print('sampling: %d points x 3 layers' % len(pts))

# ---- 3. ground ----
HF = put(b'\0' * 0x800)
samp.update({(2, 1): 1, (2, 2): 1, (2, 5): 2, (2, 6): 2, (2, 7): 0}); tss_raw[(3, 1)] = 4
rec.clear(); dds.clear()
r, pops, kept = bigcall(S['tn_stage_on'], [D3D], HF)
check(pops == 4 and kept and rec[0] == ('shadow', HF, D3D), 'stage_on: game shadow stage first')
check(len(dds) == 1, 'ground texture built once')
d = dds[0]; hd = struct.unpack('<32I', d[:128]); tw, th = hd[4], hd[3]
check(hd[0] == 0x20534444 and hd[1] == 124 and hd[2] == 0x100F and tw == 32 and th == 32 and hd[5] == 128 and hd[19] == 32 and hd[20] == 0x40 and hd[22] == 32 and hd[23:27] == (0xFF0000, 0xFF00, 0xFF, 0) and hd[27] == 0x1000 and len(d) == 128 + tw * th * 4, 'DDS header (X8R8G8B8 %dx%d)' % (tw, th))
mk = [x for x in rec if x[0] == 'mktex'][0]
check(mk[1] == DEV and mk[2:] == (0, 0, 1), 'CreateTextureFromMemory(dev, data, size, full mips, plain)')
bad = 0
for j in range(th):
    for i in range(tw):
        v = struct.unpack_from('<I', d, 128 + 4 * (j * tw + i))[0]
        exp = at_ref(lay[0], W, Hh, (i + 0.5) * W * 125 / tw, (j + 0.5) * Hh * 125 / th)
        if v >> 24 != 0xFF or not close((v >> 16 & 255, v >> 8 & 255, v & 255), exp): bad += 1
check(bad == 0, 'every texel = the layer colour at that point, row 0 = south (%d off)' % bad)
st = [x[1:] for x in rec if x[0] in ('tss', 'ss', 'settex')]
want = [(DEV, 2, TEX), (DEV, 2, 1, 5), (DEV, 2, 2, 2), (DEV, 2, 3, 1), (DEV, 2, 4, 2), (DEV, 2, 5, 1), (DEV, 2, 0xB, 2), (DEV, 3, 1, 1),
        (DEV, 2, 1, 3), (DEV, 2, 2, 3), (DEV, 2, 5, 2), (DEV, 2, 6, 2), (DEV, 2, 7, 2)]
check(st == want, 'stage 2 set-up sequence')
# per patch
M = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1250.0, 0, 875.0, 1]
mp = put(struct.pack('<16f', *M)); rec.clear()
r, pops, kept = bigcall(S['tn_patch'], [D3D, mp], HF)
check(pops == 8 and kept and rec[0] == ('patchorig', HF, D3D, mp), 'tn_patch: game constants first')
sx, sy = 1 / (W * 125), 1 / (Hh * 125)
c96, c97 = consts.get(96), consts.get(97)
def dp4(c, v): return sum(a * b for a, b in zip(c, v))
okp = c96 and c97 and all(abs(dp4(c96, (vx, vy, vz, 1)) - (vx + 1250) * sx) < 1e-5 and abs(dp4(c97, (vx, vy, vz, 1)) - (vz + 875) * sy) < 1e-5 for vx, vy, vz in ((0, 0, 0), (125, 300, -250), (1250, -40, -1250)))
check(okp, 'c96 / c97: vertex -> (world x / map width, world z / map height)')
rec.clear()
r, pops, kept = bigcall(S['tn_stage_off'], [1, 1, 1], DEV)
st = [x[1:] for x in rec if x[0] in ('tss', 'ss', 'settex')]
want = [(DEV, 1, 1, 1), (DEV, 2, 1, 1), (DEV, 2, 4, 1), (DEV, 2, 0xB, 2), (DEV, 3, 1, 4), (DEV, 2, 0), (DEV, 2, 1, 1), (DEV, 2, 2, 1), (DEV, 2, 5, 2), (DEV, 2, 6, 2), (DEV, 2, 7, 0)]
check(pops == 12 and kept and st == want, 'stage_off: game call, then stage 2 off and sampler / stage 3 put back as they were')
rec.clear(); bigcall(S['tn_stage_off'], [1, 1, 1], DEV)
check([x[1:] for x in rec] == [(DEV, 1, 1, 1)], 'stage_off when not on: only the game call')
# a map with no ground layer: texture released, nothing set
load(mkmap(W, Hh, [None, lay[1], lay[2]])); rec.clear(); released.clear()
bigcall(S['tn_stage_on'], [D3D], HF)
check(released == [TEX] and [x[0] for x in rec] == ['shadow'], 'no ground layer: old texture released, stage 2 untouched')
rec.clear(); bigcall(S['tn_patch'], [D3D, mp], HF)
check([x[0] for x in rec] == ['patchorig'], 'no ground layer: no constants')
print('ground: done')

# ---- 4. props / grass ----
load(mkmap(W, Hh, lay)); light_now[0] = None; amb_now[0] = AMB
def obj(x, z):
    o = put(b'\0' * 0x80); mu.mem_write(o + 0x34, struct.pack('<fff', x, 10.0, z)); return o
objs = [obj(random.uniform(0, W * 125), random.uniform(0, Hh * 125)) for _ in range(6)]
for i, o in enumerate(objs): w32(OBJT + 4 * i, o)
w32(KERN + 4, 200)
for i in range(3): rec.clear(); r, pops, kept = bigcall(S['tn_xf_p'], [i, 0x1234], KERN); check(pops == 8 and kept and rec[0] == ('xf', KERN, i, 0x1234), 'xf_p calls the game')
for i in range(3, 5): bigcall(S['tn_xf_v'], [i, 0], KERN)
w32(KERN + 4, 201)   # the draw is in the next frame number (PrepareAndRenderScene counts first)
def unpack_light(b): return list(struct.unpack('<I25f', b))
base = unpack_light(struct.pack('<I25f', LIGHT[0], *LIGHT[1:]))
def draw(o, path='rrs'):
    rec.clear(); light_now[0] = None; amb_now[0] = AMB
    bigcall(S['tn_ars'], [DEV], o)
    lit = light_now[0]; amb = amb_now[0]
    if path == 'rrs': bigcall(S['tn_rrs'], [DEV], o)
    else: bigcall(S['tn_trem'], [DEV], o)
    return lit, amb, list(rec)
for i in range(6):
    o = objs[i]; x, z = struct.unpack('<fff', mu.mem_read(o + 0x34, 12))[0], struct.unpack('<fff', mu.mem_read(o + 0x34, 12))[2]
    k = 1 if i < 3 else 2 if i < 5 else None
    exp = at_ref(lay[k], W, Hh, x, z) if k else (128, 128, 128)
    lit, amb, rr = draw(o, 'rrs' if i % 2 == 0 else 'trem')
    names = [q[0] for q in rr]
    if k is None or exp == (128, 128, 128):
        check(lit is None and amb == AMB and 'setlight' not in names, 'object %d (%s): untouched' % (i, 'not placed by a prop / grass view' if k is None else 'neutral colour there'))
        continue
    L = unpack_light(lit); f = [c / 128 for c in exp]
    okl = all(abs(L[1 + c] - base[1 + c] * f[c]) < 1e-5 and abs(L[5 + c] - base[5 + c] * f[c]) < 1e-5 and abs(L[9 + c] - base[9 + c] * f[c]) < 1e-5 for c in range(3))
    okl = okl and L[4] == base[4] and L[8] == base[8] and L[12] == base[12] and L[13:] == base[13:] and L[0] == base[0]
    ea = 0xFF000000 | sum(min(255, int((AMB >> (16 - 8 * c) & 255) * f[c] + 0.5)) << (16 - 8 * c) for c in range(3))
    check(okl, 'object %d (%s): light 0 colours x colour/128' % (i, 'prop' if k == 1 else 'grass'))
    check(amb == ea, 'object %d: ambient %08x -> %08x (expected %08x)' % (i, AMB, amb, ea))
    # undo
    check(light_now[0] == struct.pack('<I25f', LIGHT[0], *LIGHT[1:]) and amb_now[0] == AMB, 'object %d: light and ambient put back after the draw (%s path)' % (i, 'restore' if i % 2 == 0 else 'tremble'))
    order = [q[0] for q in rr]
    if i % 2 == 0: check(order.index('setrs', order.index('setlight', 2)) < order.index('rrs'), 'restore: ours before the game restore')
    else: check(order.index('trem') < order.index('setlight', order.index('trem')), 'tremble: put back after the game draw')
# stale: placed 3+ frames ago -> untouched
w32(KERN + 4, 205); lit, amb, rr = draw(objs[0])
check(lit is None and amb == AMB, 'object placed several frames ago: untouched')
# leak guard: apply without restore, then the next object's apply restores first
w32(KERN + 4, 200); bigcall(S['tn_xf_p'], [0, 0], KERN); w32(KERN + 4, 201)
light_now[0] = None; amb_now[0] = AMB; bigcall(S['tn_ars'], [DEV], objs[0])
rec.clear(); bigcall(S['tn_ars'], [DEV], objs[5])
check(light_now[0] == struct.pack('<I25f', LIGHT[0], *LIGHT[1:]) and amb_now[0] == AMB, 'apply without restore: the next object puts light / ambient back first')
rec.clear(); bigcall(S['tn_rrs'], [DEV], objs[5]); check([q[0] for q in rec] == ['rrs'], 'nothing pending: restore only calls the game')
# neutral colour: no change
load(mkmap(W, Hh, [None, rnd_layer(W, Hh, 'flat'), None])); w32(KERN + 4, 300); bigcall(S['tn_xf_p'], [1, 0], KERN); w32(KERN + 4, 301)
lit, amb, rr = draw(objs[1]); check(lit is None and amb == AMB, 'neutral 128 colour: light untouched')
# no layers at all: nothing
load(mkmap(W, Hh, None)); w32(KERN + 4, 400); bigcall(S['tn_xf_p'], [2, 0], KERN); w32(KERN + 4, 401)
lit, amb, rr = draw(objs[2]); check(lit is None and amb == AMB, 'map without colours: props untouched')
print('props / grass: done')

# ---- 5. trees: instance matrices are world x view at draw time; the colour comes from the world position ----
load(mkmap(W, Hh, lay))
import math
def mmul(A, B): return [sum(A[4 * i + k] * B[4 * k + j] for k in range(4)) for i in range(4) for j in range(4)]
def view_m(yaw, pitch, tx, ty, tz):   # a camera-like rigid transform (rotation + translation), row-vector convention
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    Ry = [cy, 0, -sy, 0, 0, 1, 0, 0, sy, 0, cy, 0, 0, 0, 0, 1]; Rx = [1, 0, 0, 0, 0, cp, sp, 0, 0, -sp, cp, 0, 0, 0, 0, 1]
    M = mmul(Ry, Rx); M[12], M[13], M[14] = tx, ty, tz; return M
for vi, V in enumerate((view_m(0.7, 0.5, -1200.0, -300.0, 2500.0), view_m(-2.1, 0.9, 400.0, -900.0, -150.0))):
    VIEW[0] = V
    trees = [(random.uniform(0, W * 125), random.uniform(0, Hh * 125)) for _ in range(20)]
    for i, (x, z) in enumerate(trees):
        sc = 1.0 + 0.04 * (i % 8); yaw = i * 0.39
        Wm = [math.cos(yaw), 0, -math.sin(yaw), 0, 0, sc, 0, 0, math.sin(yaw), 0, math.cos(yaw), 0, x, 37.0, z, 1]
        w32(ARR + 4 * i, put(struct.pack('<16f', *mmul(Wm, V))))
    for fn, tag in (('tn_tree_b', 'treeb'), ('tn_tree_f', 'treef')):
        consts.clear(); rec.clear()
        r, pops, kept = bigcall(S[fn], [20], MG)
        check(pops == 4 and kept and rec[-1] == (tag, MG, 20) and ('vsc', 100, 20) in rec and rec.index(('vsc', 100, 20)) < rec.index((tag, MG, 20)), fn + ': c100.. uploaded before the game draw')
        okc = all(close(tuple(int(round(v * 128)) for v in consts[100 + i][:3]), at_ref(lay[2], W, Hh, x, z)) and consts[100 + i][3] == 1.0 for i, (x, z) in enumerate(trees))
        check(okc, fn + ' view %d: c100 + i = colour at the tree\'s world position / 128' % vi)
# matrices are only read
snap = bytes(mu.mem_read(r32(ARR), 64)); bigcall(S['tn_tree_b'], [20], MG); check(bytes(mu.mem_read(r32(ARR), 64)) == snap, 'instance matrices not changed')
# no vegetation layer: every tree 1,1,1,1 and the view is not even read
load(mkmap(W, Hh, [lay[0], None, None])); consts.clear(); rec.clear(); bigcall(S['tn_tree_b'], [20], MG)
check(all(consts.get(100 + i) == (1.0, 1.0, 1.0, 1.0) for i in range(20)), 'no vegetation layer: c100.. = 1,1,1,1 (trees draw as before)')
print('trees: done')

# ---- 6. shader texts ----
hf = cstr(S['tn_hfvs'], 2000); tr = cstr(S['tn_trvs'], 2000); hfo = cstr(HFORIG, 2000); tro = cstr(TRORIG, 2000)
def lines(t): return [l.strip() for l in t.splitlines() if l.strip()]
check([l for l in lines(hf) if l not in ('dp4 oT2.x, v0, c96', 'dp4 oT2.y, v0, c97')] == lines(hfo), 'terrain text = the game\'s + two oT2 lines')
lo = lines(tro); ln = lines(tr)
exp = lo[:lo.index('mad oD0, r10.x, c94, r3')] + ['mad r7, r10.x, c94, r3', 'mova a0.x, v3.y', 'mov oFog, c60[a0.x].x', 'mul oD0, r7, c100[a0.x]', 'mov oT0.xy, v2']
check(ln == exp and lo[lo.index('mad oD0, r10.x, c94, r3') + 1:] == ['mova a0.x, v3.y', 'mov oFog, c60[a0.x].x', 'mov oT0.xy, v2'], 'tree text = the game\'s with the colour multiply')
print('\n'.join(ln))

# ---- 7. a map written by Map Forge (core.js buildMap, node) read by the game code: same layers, same colours ----
JS = ROOT + '/tools/map-editor/core.js'
script = """const C = require(%r), fs = require('fs');
const m = C.parseMap(fs.readFileSync(%r));
let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) >>> 0) / 4294967296;
m.tint = [0, 1, 2].map(k => { const L = new Uint8Array(m.W * m.H * 3).fill(128);
  for (let i = 0; i < 3000; i++) { const c = (rnd() * m.W) | 0, r = (rnd() * m.H) | 0; for (let dr = -3; dr <= 3; dr++) for (let dc = -3; dc <= 3; dc++) {
    const rr = r + dr, cc = c + dc; if (rr < 0 || cc < 0 || rr >= m.H || cc >= m.W) continue; const q = 3 * (rr * m.W + cc);
    L[q] = (60 + k * 50 + dc * 9) & 255; L[q + 1] = (200 - dr * 7) & 255; L[q + 2] = (90 + i) & 255; } }
  return L; });
m.tint[1] = null;
fs.writeFileSync('/tmp/t14_forge.map', C.buildMap(m));
const pts = []; for (let i = 0; i < 300; i++) pts.push([rnd() * m.W * 125, rnd() * m.H * 125]);
fs.writeFileSync('/tmp/t14_forge.json', JSON.stringify({ W: m.W, H: m.H, pts: pts.map(([x, y]) => [x, y, C.tintAt(m, 0, x, y), C.tintAt(m, 2, x, y)]),
  l0: Array.from(m.tint[0]), l2: Array.from(m.tint[2]) }));
""" % (JS, '/home/claude/game/Data/Mission/Live/9_IceStorm.map')
open('/tmp/t14_forge.js', 'w').write(script)
subprocess.run(['node', '/tmp/t14_forge.js'], check=True)
import json
fj = json.load(open('/tmp/t14_forge.json')); W, Hh = fj['W'], fj['H']
load(open('/tmp/t14_forge.map', 'rb').read())
g0 = r32(S['tn_l']); g1 = r32(S['tn_l'] + 4); g2 = r32(S['tn_l'] + 8)
check(g0 and not g1 and g2 and list(mu.mem_read(g0, 3 * W * Hh)) == fj['l0'] and list(mu.mem_read(g2, 3 * W * Hh)) == fj['l2'], 'Map Forge map: the game reads the same ground and vegetation layers, no props layer')
check(r32(0xA52084) == S['tn_hfvs'] and r32(0xA525E4) == S['tn_trvs'], 'Map Forge map: our shaders chosen')
bad = 0
for x, y, c0, c2 in fj['pts']:
    if sample(x, y) != tuple(c2): bad += 1
check(bad == 0, 'Map Forge tintAt = game tn_at at %d points (%d differ)' % (len(fj['pts']), bad))
print('Map Forge map: done')
print('RESULT:', 'all passed' if not fails else '%d FAILED' % len(fails))
sys.exit(1 if fails else 0)
